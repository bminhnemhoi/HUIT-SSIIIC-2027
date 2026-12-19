/**
 * Lũ quét minh họa: nước chảy xuống địa hình theo mô hình "ống ảo" (virtual pipes, O'Brien và Hodgins 1995; Mei và cộng sự
 * 2007) trên một lưới phủ sa bàn. Mỗi ô nối với bốn ô cạnh bằng bốn ống; dòng qua ống tăng theo chênh mực nước hai ô, và
 * thể tích ra khỏi ô không bao giờ vượt thể tích đang có. Bảo toàn khối lượng, không âm, nhưng KHÔNG phải mô hình thủy lực
 * đã hiệu chỉnh: hệ số ống chọn để dòng chảy trông hợp lý, không đo từ sông suối nào. Biên hở: nước tới mép lưới thì thoát.
 * Logic thuần, không dùng WebGL.
 */
import { at, type Elevation } from "./elevation";
import type { EventLevel } from "./events";

export const FLOW_GRID = 96;
/** Nửa cạnh vùng lưới phủ (m), bằng bán kính sa bàn. */
export const FLOW_HALF_M = 250;
const G = 9.81;
/** Bước thời gian mô phỏng (giây): đủ nhỏ cho ô 4,7 m và nước sâu vài mét. */
export const FLOW_DT_S = 0.1;
/** Giây mô phỏng trôi qua mỗi giây thật: tua nhanh để người xem không phải chờ lũ đi hết vùng. */
export const FLOW_TIME_SCALE = 2;
/** Lưu lượng đổ vào từ thượng lưu (m³/s) theo mức. */
export const FLASH_INFLOW_M3S: Record<EventLevel, number> = { 1: 25, 2: 70, 3: 160 };
/** Giữ lại phần vận tốc mỗi bước (ma sát nhẹ), để dòng không dao động mãi. */
const DAMPING = 0.98;
/** Vận tốc tối đa (m/s) qua một ống: giữ cho bước thời gian luôn ổn định. */
const MAX_SPEED_MS = 15;
/** Dưới độ sâu này (m) ô coi là khô và không giữ động lượng. */
const DRY_M = 1e-4;

export type FlowSim = {
  n: number;
  cell: number;
  depth: Float32Array;
  /** Tốc độ dòng (m/s) mỗi ô: lớn nhất trong bốn ống ra khỏi ô; chỉ dùng để tô bọt nước. */
  speed: () => Float32Array;
  step: (dt: number) => void;
  volume: () => number;
  maxDepth: () => number;
};

export type FlowOptions = {
  n: number;
  /** Cạnh ô (m). */
  cell: number;
  /** Độ cao nền mỗi ô, hàng theo z rồi cột theo x. */
  terrain: Float32Array;
  /** Nguồn nước: chỉ số ô (cột `i`, hàng `j`), bán kính ô và lưu lượng m³/s; bỏ trống thì không có nguồn. */
  source?: { i: number; j: number; half: number; q: number };
};

/**
 * Mỗi ống giữ một vận tốc (m/s), tăng theo chênh mực nước hai ô (gia tốc g·Δh/ô) và chỉ chảy từ ô cao sang ô thấp. Lưu lượng qua
 * ống = vận tốc × độ sâu ô đầu nguồn × bề ngang ô, nên nước nông chảy chậm và đầu lũ đi cỡ √(g·h) như sóng nước nông.
 */
export function createFlowSim({ n, cell, terrain, source }: FlowOptions): FlowSim {
  const size = n * n;
  const depth = new Float32Array(size);
  const vL = new Float32Array(size);
  const vR = new Float32Array(size);
  const vU = new Float32Array(size);
  const vD = new Float32Array(size);
  const speedBuf = new Float32Array(size);
  const area = cell * cell;
  const srcCells: number[] = [];
  if (source) {
    for (let j = source.j - source.half; j <= source.j + source.half; j++)
      for (let i = source.i - source.half; i <= source.i + source.half; i++) if (i >= 0 && j >= 0 && i < n && j < n) srcCells.push(j * n + i);
  }
  const accel = G / cell;
  const accelerate = (v: number, dh: number, dt: number) => Math.min(MAX_SPEED_MS, Math.max(0, v * DAMPING + dt * accel * dh));

  const step = (dt: number) => {
    if (source && srcCells.length > 0) {
      const add = (source.q * dt) / (srcCells.length * area);
      for (const k of srcCells) depth[k] += add;
    }
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const k = j * n + i;
        const d = depth[k];
        if (d < DRY_M) {
          vL[k] = vR[k] = vU[k] = vD[k] = 0;
          continue;
        }
        const h = terrain[k] + d;
        // Ra ngoài mép lưới: coi như ô bên kia thấp bằng nền ô này (nước thoát theo độ sâu).
        vL[k] = accelerate(vL[k], i > 0 ? h - terrain[k - 1] - depth[k - 1] : d, dt);
        vR[k] = accelerate(vR[k], i < n - 1 ? h - terrain[k + 1] - depth[k + 1] : d, dt);
        vU[k] = accelerate(vU[k], j > 0 ? h - terrain[k - n] - depth[k - n] : d, dt);
        vD[k] = accelerate(vD[k], j < n - 1 ? h - terrain[k + n] - depth[k + n] : d, dt);
        // Thể tích ra khỏi ô không vượt thể tích đang có.
        const out = (vL[k] + vR[k] + vU[k] + vD[k]) * d * cell * dt;
        const have = d * area;
        if (out > have && out > 0) {
          const s = have / out;
          vL[k] *= s;
          vR[k] *= s;
          vU[k] *= s;
          vD[k] *= s;
        }
      }
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const k = j * n + i;
        const into =
          (i > 0 ? vR[k - 1] * depth[k - 1] : 0) +
          (i < n - 1 ? vL[k + 1] * depth[k + 1] : 0) +
          (j > 0 ? vD[k - n] * depth[k - n] : 0) +
          (j < n - 1 ? vU[k + n] * depth[k + n] : 0);
        const out = (vL[k] + vR[k] + vU[k] + vD[k]) * depth[k];
        depth[k] = Math.max(0, depth[k] + (dt * cell * (into - out)) / area);
      }
  };

  return {
    n,
    cell,
    depth,
    speed() {
      for (let k = 0; k < size; k++) speedBuf[k] = Math.max(vL[k], vR[k], vU[k], vD[k]);
      return speedBuf;
    },
    step,
    volume() {
      let v = 0;
      for (let k = 0; k < size; k++) v += depth[k];
      return v * area;
    },
    maxDepth() {
      let m = 0;
      for (let k = 0; k < size; k++) m = Math.max(m, depth[k]);
      return m;
    },
  };
}

/** Lấy độ cao nền cho lưới phủ [-half, half]² (mét cục bộ), tại tâm từng ô. */
export function sampleTerrain(ground: Elevation, n: number, half: number): Float32Array {
  const t = new Float32Array(n * n);
  const cell = (2 * half) / n;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) t[j * n + i] = at(ground, -half + (i + 0.5) * cell, -half + (j + 0.5) * cell);
  return t;
}

/**
 * Chọn ô nguồn ở thượng lưu: điểm cao nhất trên vòng bán kính `ringFrac` của vùng phủ. Nền phẳng (không chỗ nào cao hơn) thì
 * lấy phía tây, nơi gió bão cũng thổi từ đó tới, để kết quả ổn định.
 */
export function findSource(terrain: Float32Array, n: number, ringFrac = 0.8): { i: number; j: number } {
  const c = (n - 1) / 2;
  let best = { i: Math.round(c - c * ringFrac), j: Math.round(c) };
  let bestH = terrain[best.j * n + best.i];
  for (let a = 0; a < 64; a++) {
    const ang = (a / 64) * 2 * Math.PI;
    const i = Math.round(c + c * ringFrac * Math.cos(ang));
    const j = Math.round(c + c * ringFrac * Math.sin(ang));
    const h = terrain[j * n + i];
    if (h > bestH + 1e-3) {
      best = { i, j };
      bestH = h;
    }
  }
  return best;
}

/** Thời gian mô phỏng (giây) chạy sẵn cho trạng thái "đã ổn định" khi tắt chuyển động và khi đếm nhà bị nước tràn. */
export const STATIC_FLOW_S = 45;
/** Thời gian mô phỏng (giây) sau đó lũ đứng yên ở trạng thái cuối, để vòng vẽ lại dừng. */
export const MAX_FLOW_S = 120;
/** Độ sâu (m) từ đó coi nhà bị nước tràn qua. */
export const HOUSE_WET_M = 0.3;

export type FlashStats = { houses: number; wet: number; maxDepth: number };

/** Dựng mô phỏng cho một mức: nguồn ở điểm cao nhất của vòng thượng lưu, nửa bề rộng nguồn 1 ô. */
export function createFlashFlood(ground: Elevation, level: EventLevel): FlowSim {
  const half = FLOW_HALF_M;
  const terrain = sampleTerrain(ground, FLOW_GRID, half);
  const src = findSource(terrain, FLOW_GRID);
  return createFlowSim({ n: FLOW_GRID, cell: (2 * half) / FLOW_GRID, terrain, source: { ...src, half: 1, q: FLASH_INFLOW_M3S[level] } });
}

export function runFlow(sim: FlowSim, seconds: number): void {
  for (let t = 0; t < seconds - 1e-9; t += FLOW_DT_S) sim.step(FLOW_DT_S);
}

/** Số nhà bị nước tràn qua sau `STATIC_FLOW_S` giây (trạng thái ổn định), tính ở độ sâu của ô chứa nhà. */
export function flashFloodStats(objects: readonly { type: string; x: number; z: number }[], ground: Elevation, level: EventLevel): FlashStats {
  const sim = createFlashFlood(ground, level);
  runFlow(sim, STATIC_FLOW_S);
  const { n, cell } = sim;
  const stats: FlashStats = { houses: 0, wet: 0, maxDepth: 0 };
  for (const o of objects) {
    if (o.type !== "nha_thap" && o.type !== "cao_oc") continue;
    stats.houses++;
    const i = Math.min(n - 1, Math.max(0, Math.floor((o.x + FLOW_HALF_M) / cell)));
    const j = Math.min(n - 1, Math.max(0, Math.floor((o.z + FLOW_HALF_M) / cell)));
    const d = sim.depth[j * n + i];
    if (d >= HOUSE_WET_M) stats.wet++;
    stats.maxDepth = Math.max(stats.maxDepth, d);
  }
  return stats;
}
