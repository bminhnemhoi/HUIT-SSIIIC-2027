/**
 * Đồ vật nhỏ trên mặt đất, chỉ có quanh mắt: rác dạt theo mép nước lũ, bụi chuối và hàng rào tre trước nhà, khóm lúa dọc bờ.
 *
 * Mép nước lấy từ bản đồ độ sâu của ngày đang xem nên dải rác chạy theo thanh ngày và mức nước giả định; nơi nước vừa rút thì
 * còn ít rác nằm lại. Món rác nào nằm ở đâu, nhà nào có chuối hay hàng rào là minh họa, không phải số liệu.
 * Mẫu do data/tools/blender_do_vat_3d.py dựng.
 */
import { BufferAttribute, BufferGeometry, DoubleSide, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, type IUniform, type Scene, type Vector3 } from "three";
import { onWater, spareAt, type Houses, type World3D } from "./data";
import { PROJECT } from "./detail-shaders";
import type { createGround } from "./ground";
import { bundStrips } from "./ground-paddy";
import { CELL_M, PER_CELL, type Paths } from "./ground-path";
import { SHADE } from "./shade";
import { COMMON, DEPTH_VERT } from "./shaders";

/** Thứ tự mẫu trong do-vat.bin, khớp KINDS của blender_do_vat_3d.py. `draft`: phần chìm (m), `foot`: nửa dài, nửa rộng bóng (m). */
export const PROPS = [
  { name: "bag", max: 420, draft: 0.2, foot: [0.42, 0.42] },
  { name: "bags", max: 420, draft: 0.15, foot: [0.55, 0.36] },
  { name: "foam", max: 260, draft: 0.05, foot: [0.36, 0.26] },
  { name: "lid", max: 260, draft: 0.02, foot: [0.46, 0.3] },
  { name: "carton", max: 220, draft: 0.12, foot: [0.34, 0.3] },
  { name: "bottles", max: 420, draft: 0.03, foot: [0.32, 0.2] },
  { name: "jerry", max: 160, draft: 0.09, foot: [0.24, 0.24] },
  { name: "crate", max: 160, draft: 0.1, foot: [0.28, 0.22] },
  { name: "basin", max: 160, draft: 0.05, foot: [0.32, 0.32] },
  { name: "tyre", max: 120, draft: 0.08, foot: [0.33, 0.33] },
  { name: "sandals", max: 160, draft: 0.01, foot: [0.2, 0.12] },
  { name: "wood", max: 420, draft: 0.05, foot: [0.75, 0.25] },
  { name: "hyacinth", max: 420, draft: 0.02, foot: [0.75, 0.5] },
  { name: "banana", max: 260, draft: 0, foot: [1.9, 1.7] },
  { name: "fence", max: 1100, draft: 0, foot: [1.5, 0.1] },
  { name: "rice", max: 5200, draft: 0, foot: [0, 0] },
] as const;
const BANANA = 13;
const FENCE = 14;
const RICE = 15;

/** Quanh mắt bao xa thì còn rải (m). Xa hơn, cái túi rác chỉ còn vài điểm ảnh. */
const REACH_M = 620;
const PLANT_M = 760;
/** Khóm lúa chỉ dựng quanh giữa màn, và chỉ khi mắt đủ gần để thấy từng khóm (m). */
const RICE_M = 135;
const RICE_EYE_M = 300;
/** Mắt cao hơn mức này thì thôi vẽ. */
const HIGH_M = 640;
const GRID_M = 9;
const TILE_M = 60;
const MAX_CLUSTERS = 420;
/** Dải rác nằm quanh chỗ nước sâu chừng này (m). */
const EDGE_M = 0.14;

const rand = (a: number, b: number) => {
  const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

export type PropRow = { kind: number; x: number; y: number; angle: number; days: [number, number, number]; spare: [number, number, number]; scale: number; /** Độ chín của lúa 0–1. */ ripe?: number };
type Site = Pick<World3D, "meta" | "water" | "ground" | "free" | "sea">;

/** Độ sâu (m) ba ngày tại một điểm, nội suy như bộ lọc của card đồ họa. */
export function depthsAt({ meta, water }: Pick<World3D, "meta" | "water">, x: number, y: number): [number, number, number] {
  const [x0, , x1, y1] = meta.extent;
  const cell = (x1 - x0) / water.width;
  const c = Math.min(Math.max((x - x0) / cell - 0.5, 0), water.width - 1.001);
  const r = Math.min(Math.max((y1 - y) / cell - 0.5, 0), water.height - 1.001);
  const [i, j] = [Math.floor(c), Math.floor(r)];
  const [fx, fy] = [c - i, r - j];
  const at = (d: number) => {
    const k = (j * water.width + i) * 4 + d;
    const below = k + water.width * 4;
    return ((water.data[k] * (1 - fx) + water.data[k + 4] * fx) * (1 - fy) + (water.data[below] * (1 - fx) + water.data[below + 4] * fx) * fy) * 0.02;
  };
  return [at(0), at(1), at(2)];
}

const mix3 = (d: readonly number[], t: number) => (t < 1 ? d[0] + (d[1] - d[0]) * t : d[1] + (d[2] - d[1]) * (t - 1));

/** Tra nhanh: điểm này có nằm trong nhà nào không. */
export function housesAround(H: Pick<Houses, "n" | "x" | "y" | "length" | "width" | "angle">) {
  const SIZE = 40;
  const key = (x: number, y: number) => Math.floor(x / SIZE) * 65536 + Math.floor(y / SIZE);
  const grid = new Map<number, number[]>();
  for (let i = 0; i < H.n; i++) {
    const k = key(H.x[i], H.y[i]);
    const l = grid.get(k);
    if (l) l.push(i);
    else grid.set(k, [i]);
  }
  return {
    count: (x: number, y: number) => grid.get(key(x, y))?.length ?? 0,
    inside(x: number, y: number, pad: number) {
      for (let a = -1; a <= 1; a++)
        for (let b = -1; b <= 1; b++)
          for (const i of grid.get(key(x + a * SIZE, y + b * SIZE)) ?? []) {
            const c = Math.cos(H.angle[i]);
            const s = Math.sin(H.angle[i]);
            const dx = x - H.x[i];
            const dy = y - H.y[i];
            if (Math.abs(dx * c + dy * s) < H.length[i] / 2 + pad && Math.abs(dy * c - dx * s) < H.width[i] / 2 + pad) return true;
          }
      return false;
    },
  };
}
type Near = ReturnType<typeof housesAround>;

/** Quanh khu dân cư nhiều đồ nhựa; ngoài đồng chủ yếu củi và bèo. Số là phần cộng dồn. */
const TOWN = [0.1, 0.19, 0.29, 0.39, 0.47, 0.63, 0.67, 0.71, 0.75, 0.77, 0.81, 0.93, 1];
const FIELD = [0.05, 0.1, 0.14, 0.19, 0.21, 0.31, 0.33, 0.35, 0.36, 0.38, 0.4, 0.7, 1];

/** Rải rác dọc mép nước quanh (cx, cy), gần trước xa sau. `time` 0–2 là ngày, `rise` là mức nước lên thêm giả định. */
export function placeDebris(site: Site, near: Near, cx: number, cy: number, reach: number, time: number, rise: number, tiles = new Map<number, boolean>()): PropRow[] {
  const spares = (x: number, y: number): [number, number, number] => [spareAt(site, 0, x, y), spareAt(site, 1, x, y), spareAt(site, 2, x, y)];
  const depth = (x: number, y: number) => {
    const d = mix3(depthsAt(site, x, y), time);
    if (rise < 0.01) return d;
    return d > 0.04 ? d + rise : Math.max(mix3(spares(x, y), time) + rise, 0);
  };
  /** Ô 60 m không có mép nước ở ngày nào thì bỏ qua cả ô. */
  const lively = (tx: number, ty: number) => {
    if (rise > 0.01) return true;
    const k = tx * 65536 + ty;
    let on = tiles.get(k);
    if (on === undefined) {
      let low = Infinity;
      let high = 0;
      for (let a = 0; a <= 6; a++)
        for (let b = 0; b <= 6; b++) {
          const d = depthsAt(site, tx * TILE_M + a * 10, ty * TILE_M + b * 10);
          low = Math.min(low, ...d);
          high = Math.max(high, ...d);
        }
      on = low < 0.1 && high > 0.08;
      tiles.set(k, on);
    }
    return on;
  };
  const spots: { x: number; y: number; tx: number; ty: number; seed: number; left: boolean; d: number }[] = [];
  const n = Math.ceil(reach / GRID_M);
  const [gx, gy] = [Math.floor(cx / GRID_M), Math.floor(cy / GRID_M)];
  for (let j = gy - n; j <= gy + n; j++)
    for (let i = gx - n; i <= gx + n; i++) {
      let x = (i + 0.15 + 0.7 * rand(i, j)) * GRID_M;
      let y = (j + 0.15 + 0.7 * rand(j, i + 9)) * GRID_M;
      const away = Math.hypot(x - cx, y - cy);
      if (away > reach || !lively(Math.floor(x / TILE_M), Math.floor(y / TILE_M))) continue;
      const seed = rand(i * 3 + 1, j * 7 + 2);
      const homes = near.count(x, y);
      if (seed > 0.2 + 0.09 * Math.min(homes, 6)) continue;
      const here = depth(x, y);
      if (here > 0.9) continue;
      const dx = (depth(x + 5, y) - depth(x - 5, y)) / 10;
      const dy = (depth(x, y + 5) - depth(x, y - 5)) / 10;
      const g = Math.hypot(dx, dy);
      if (g > 0.004) {
        // Dời về đúng đường mép nước, rồi trải dọc theo nó.
        const want = (EDGE_M - here) / g;
        const move = Math.min(Math.max(want, -7), 7);
        // Bãi thoải: chỗ còn cách mép nước quá xa thì chỉ giữ vài cụm trôi lẻ.
        if (Math.abs(want) > 14 && rand(seed * 41, 3) > 0.04) continue;
        spots.push({ x: x + (dx / g) * move, y: y + (dy / g) * move, tx: -dy / g, ty: dx / g, seed, left: false, d: away });
        continue;
      }
      // Đã ngập ở mốc trước, nay khô: rác nằm lại, thưa hơn nhiều.
      const days = depthsAt(site, x, y);
      const past = Math.max(time > 0.3 ? days[0] : 0, time > 1.3 ? days[1] : 0);
      if (here > 0.03 || past < 0.3 || seed > (homes ? 0.045 : 0.008)) continue;
      const a = seed * 80;
      x += Math.cos(a);
      y += Math.sin(a);
      spots.push({ x, y, tx: Math.cos(a), ty: Math.sin(a), seed, left: true, d: away });
    }
  spots.sort((a, b) => a.d - b.d);
  const out: PropRow[] = [];
  for (const s of spots.slice(0, MAX_CLUSTERS)) {
    const table = near.count(s.x, s.y) > 1 ? TOWN : FIELD;
    const count = s.left ? 2 + Math.floor(s.seed * 60) : 4 + Math.floor(rand(s.seed, 5) * 8);
    for (let q = 0; q < count; q++) {
      const [a, b, c] = [rand(s.seed * 91, q), rand(q + 3, s.seed * 57), rand(s.seed * 23, q + 11)];
      const along = (a - 0.5) * (s.left ? 4 : 9);
      const across = (b - 0.5) * (b + c) * 1.7;
      const x = s.x + s.tx * along - s.ty * across;
      const y = s.y + s.ty * along + s.tx * across;
      if (near.inside(x, y, 0.5) || onWater(site.sea, site.meta.sea.box, x, y)) continue;
      const pick = rand(c * 37, a * 53);
      const kind = table.findIndex((p) => pick <= p);
      // Củi và ván nằm dọc theo mép nước, món khác quay tự do.
      const free = kind === 11 ? Math.atan2(s.ty, s.tx) + (c - 0.5) * 0.9 : c * 6.283;
      out.push({ kind, x, y, angle: free, days: depthsAt(site, x, y), spare: spares(x, y), scale: 0.95 + b * 0.35 });
    }
  }
  return out;
}

/** Trả về hàm dựng sân của nhà có lối thứ i: chuối sau hoặc bên nhà, rào tre dọc mặt tiền chừa lối vào. Chỉ đặt trong vòng tròn chưa chạm đường nào quanh nhà. */
export function yardMaker(H: Pick<Houses, "x" | "y" | "length" | "width" | "angle">, paths: Paths, near: Near, [x0, y0]: readonly number[]) {
  let out: PropRow[] = [];
  const dry = { days: [0, 0, 0], spare: [-99, -99, -99] } as const;
  const put = (kind: number, x: number, y: number, angle: number, scale: number) => out.push({ kind, x, y, angle, scale, days: [...dry.days], spare: [...dry.spare] });
  /** Có lối của nhà khác chạy qua trong vòng `r` mét không: tra đúng lưới mà shader dùng để vẽ lối. */
  const crossed = (x: number, y: number, r: number, self: number) => {
    const k = (Math.floor((y - y0) / CELL_M) * paths.cols + Math.floor((x - x0) / CELL_M)) * PER_CELL;
    for (let j = 0; j < PER_CELL; j++) {
      const i = (paths.grid[k + j] ?? 0) - 1;
      if (i < 0) break;
      if (i === self) continue;
      const [ax, ay, bx, by] = paths.seg.subarray(i * 4, i * 4 + 4);
      const [dx, dy] = [bx - ax, by - ay];
      const t = Math.min(Math.max(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0), 1);
      if ((ax + dx * t - x) ** 2 + (ay + dy * t - y) ** 2 < r * r) return true;
    }
    return false;
  };
  return (i: number): PropRow[] => {
    out = [];
    const h = paths.home[i];
    const [ax, ay, bx, by] = paths.seg.subarray(i * 4, i * 4 + 4);
    const free = Math.hypot(bx - H.x[h], by - H.y[h]) - 2.4;
    const len = Math.hypot(bx - ax, by - ay);
    const ux = (bx - ax) / len;
    const uy = (by - ay) / len;
    const [p, q] = [rand(h, 4), rand(h, 8)];
    if (p < 0.34) {
      // Thử vài chỗ quanh nhà, lấy chỗ trống đầu tiên.
      for (let t = 0; t < 5; t++) {
        const a = Math.atan2(-uy, -ux) + (t % 2 ? 1 : -1) * t * 0.55 + (q - 0.5) * 0.8;
        const r = (H.length[h] + H.width[h]) / 4 + 2.6 + t * 0.4;
        const x = H.x[h] + Math.cos(a) * r;
        const y = H.y[h] + Math.sin(a) * r;
        if (r > free - 1.5 || near.inside(x, y, 1.5) || crossed(x, y, 2.4, -1)) continue;
        put(BANANA, x, y, q * 6.283, 0.85 + 0.4 * rand(h, 12));
        break;
      }
    }
    if (q < 0.42 && len > 4.5) {
      const bays = q < 0.16 ? 1 : 2;
      const wide = 1.3 + bays * 3;
      const reach = Math.sqrt(Math.max(free * free - wide * wide, 0));
      const wall = Math.hypot(ax - H.x[h], ay - H.y[h]);
      const at = Math.min(reach, wall + 7);
      if (at < wall + 1.8) return out;
      const fx = H.x[h] + ux * at;
      const fy = H.y[h] + uy * at;
      const line: [number, number, number][] = [];
      let ok = true;
      for (const side of [1, -1])
        for (let k = 0; ok && k < bays; k++) {
          const from = 1.3 + k * 3;
          for (const m of [0, 1.5, 3]) {
            const x = fx - uy * side * (from + m);
            const y = fy + ux * side * (from + m);
            ok = ok && !near.inside(x, y, 0.4) && !crossed(x, y, 1.3, i);
          }
          line.push([fx - uy * side * from, fy + ux * side * from, Math.atan2(ux * side, -uy * side)]);
        }
      if (ok) for (const [x, y, a] of line) put(FENCE, x, y, a, 1);
    }
    return out;
  };
}

/** Đọc do-vat.bin: [số đỉnh, số chỉ số, đỉnh 16 byte, chỉ số u16, đệm tròn 4 byte]. */
export function parseProps(buf: ArrayBuffer): BufferGeometry[] {
  const out: BufferGeometry[] = [];
  let at = 0;
  while (at < buf.byteLength) {
    const [nv, ni] = new Uint32Array(buf, at, 2);
    const pos = new Float32Array(nv * 3);
    const nor = new Float32Array(nv * 3);
    const col = new Float32Array(nv * 4);
    const v = new DataView(buf, at + 8, nv * 16);
    for (let i = 0; i < nv; i++) {
      const o = i * 16;
      for (let k = 0; k < 3; k++) {
        pos[i * 3 + k] = v.getInt16(o + k * 2, true) / 1000;
        nor[i * 3 + k] = v.getInt8(o + 8 + k) / 127;
        col[i * 4 + k] = (v.getUint8(o + 12 + k) / 255) ** 2;
      }
      col[i * 4 + 3] = v.getUint8(o + 11) / 255;
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(pos, 3));
    g.setAttribute("normal", new BufferAttribute(nor, 3));
    g.setAttribute("aColor", new BufferAttribute(col, 4));
    const from = at + 8 + nv * 16;
    g.setIndex(new BufferAttribute(new Uint16Array(buf.slice(from, from + ni * 2)), 1));
    out.push(g);
    at += Math.ceil((8 + nv * 16 + ni * 2) / 4) * 4;
  }
  return out;
}

const LIE = /* glsl */ `
${DEPTH_VERT}
${PROJECT}
attribute vec4 aAt; // gốc, góc
attribute vec4 aDays; // độ sâu ba ngày, phần chìm
attribute vec4 aSpare; // mực dư ba ngày (-99: vật đứng yên), co giãn
uniform float uLift;
uniform float uClock;
float deep, afloat, grow;
vec3 lieAt() {
  float seed = fract(aAt.x * 7.31 + aAt.y * 3.17);
  deep = houseDepth(aDays.xyz, aSpare.xyz);
  bool still = aSpare.x < -90.0;
  afloat = still ? 0.0 : smoothstep(aDays.w * 0.7, aDays.w * 1.3 + 0.02, deep);
  // Trôi xa bờ thì mất dần, trừ vài món lẻ; nhìn xa cũng thu lại thay vì tắt phụt.
  grow = still ? 1.0 : max(smoothstep(1.4, 0.7, deep), step(0.88, seed)) * uFlood;
  grow *= smoothstep(${PLANT_M.toFixed(1)}, ${(PLANT_M * 0.85).toFixed(1)}, distance(uEye, aAt.xyz)) * aSpare.w;
  // Nâng thêm 5 cm để đồ mỏng không chìm lẫn vào mặt nước.
  float bob = afloat * (0.05 + sin(uClock * 1.7 + seed * 40.0) * 0.02 + sin(uClock * 0.9 + aAt.x) * 0.02);
  return aAt.xyz + vec3(0.0, 0.0, max(deep - aDays.w, 0.0) * (still ? 0.0 : 1.0) + bob + uLift);
}`;

const PROP_VERT = /* glsl */ `
attribute vec4 aColor; // màu, độ bóng
${LIE}
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  vec3 base = lieAt();
  float seed = fract(aAt.x * 5.13 + aAt.y * 9.71);
  float c = cos(aAt.w), s = sin(aAt.w);
  vec3 l = position * grow;
  // Đồ nổi chao theo sóng.
  l.z += dot(l.xy, vec2(sin(uClock * 1.3 + seed * 30.0), cos(uClock * 1.1 + seed * 50.0))) * 0.09 * afloat;
#ifdef SWAY
  l.xy += vec2(sin(uClock * 1.4 + aAt.x * 0.12 + l.z), cos(uClock * 1.1 + aAt.y * 0.12 + l.x)) * l.z * l.z * SWAY;
#endif
  vWorld = base + vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z);
  vN = vec3(normal.x * c - normal.y * s, normal.x * s + normal.y * c, normal.z);
  vCol = vec4(aColor.rgb * mix(0.78, 1.18, seed), aColor.a);
#ifdef RICE
  // Thửa xanh hay vàng theo đúng độ chín mà mặt ruộng đang vẽ.
  vCol.rgb = aColor.rgb * mix(vec3(0.72, 0.92, 0.80), vec3(1.10, 1.02, 0.95), aDays.w) * mix(0.90, 1.10, seed);
  // Pháp tuyến ngả lên trời: khóm bắt nắng như thảm lúa, không thành vách tối.
  vN = vec3(vN.xy * 0.35, 1.0);
#endif
  gl_Position = grow < 0.02 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECT(vWorld);
}`;

const PROP_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${SHADE}
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  vec3 n = normalize(vN), v = normalize(uEye - vWorld);
  if (dot(n, v) < 0.0) n = -n;
  float sh = shade(vWorld + n * 0.05);
  vec3 lit = sunlit(vCol.rgb, n, sh, 1.0);
#ifdef SWAY
  // Lá mỏng cho nắng xuyên qua: mặt khuất vẫn xanh sáng.
  lit += vCol.rgb * vec3(0.95, 1.0, 0.35) * max(-dot(n, uSun), 0.0) * sh * 0.75;
#endif
  // Nhựa bóng: phản trời ở góc nghiêng và một vệt nắng.
  vec3 r = reflect(-v, n);
  float rim = 0.05 + 0.95 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
  lit += vCol.a * (rim * mix(vec3(0.20, 0.19, 0.17), vec3(0.62, 0.68, 0.74), smoothstep(-0.1, 0.7, r.z)) * 0.8 + vec3(1.0, 0.94, 0.82) * pow(max(dot(r, uSun), 0.0), 28.0) * sh * 0.55);
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

/** Bóng mềm dưới chân mỗi món: món nằm trên đất mà không có bóng thì trông như dán vào ảnh. */
const BLOB_VERT = /* glsl */ `
attribute vec4 aFoot; // nửa dài, nửa rộng, cao, đậm
${LIE}
uniform vec3 uSun;
varying vec2 vAt;
varying float vDark;
varying vec3 vWorld;
void main() {
  vec3 base = lieAt();
  float c = cos(aAt.w), s = sin(aAt.w);
  vec2 l = position.xy * (aFoot.xy + 0.12) * 1.25 * grow;
  vec2 p = vec2(l.x * c - l.y * s, l.x * s + l.y * c);
  // Kéo dài về phía khuất nắng theo chiều cao món đồ.
  vec2 away = -normalize(uSun.xy);
  float throwOut = aFoot.z * grow * length(uSun.xy) / uSun.z * 0.55;
  p += away * throwOut * (0.5 + 0.5 * dot(normalize(p + away * 0.001), away));
  vAt = position.xy;
  vDark = aFoot.w * (1.0 - 0.45 * afloat);
  vWorld = vec3(base.xy + p, base.z + (afloat > 0.0 ? aDays.w : 0.0) + 0.03);
  gl_Position = grow < 0.02 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECT(vWorld);
}`;
const BLOB_FRAG = /* glsl */ `
precision highp float;
${COMMON}
varying vec2 vAt;
varying float vDark;
varying vec3 vWorld;
void main() {
  float a = smoothstep(1.0, 0.25, length(vAt)) * vDark;
  if (a < 0.01) discard;
  gl_FragColor = vec4(haze(vec3(0.035, 0.032, 0.03), vWorld), a);
}`;

/** Chiều cao để đổ bóng, độ đậm bóng. */
const TALL = [0.6, 0.5, 0.36, 0.06, 0.3, 0.08, 0.3, 0.26, 0.15, 0.15, 0.05, 0.12, 0.12, 2.4, 1.1];

/**
 * Tự cập nhật theo mắt trong lượt vẽ, tự dọn khi `signal` ngắt. `land` là mặt đất của ground.ts: chuối và rào đợi lối mòn, lúa đợi
 * bản đồ đất trồng.
 */
export function createGroundProps(world: World3D, shared: Record<string, IUniform>, scene: Scene, zAt: (x: number, y: number) => number, land: Pick<ReturnType<typeof createGround>, "paths" | "paddies">, signal: AbortSignal, onReady: () => void) {
  const material = (vertexShader: string, fragmentShader: string, defines = {}) => new ShaderMaterial({ vertexShader, fragmentShader, uniforms: shared, side: DoubleSide, defines });
  const solid = material(PROP_VERT, PROP_FRAG);
  const plant = material(PROP_VERT, PROP_FRAG, { SWAY: "0.008" });
  const crop = material(PROP_VERT, PROP_FRAG, { SWAY: "0.07", RICE: 1 });
  const dark = material(BLOB_VERT, BLOB_FRAG);
  dark.transparent = true;
  dark.depthWrite = false;

  const rows = (max: number, names: Record<string, number>) => {
    const g = new InstancedBufferGeometry();
    g.instanceCount = 0;
    const a = Object.fromEntries(
      Object.entries(names).map(([name, size]) => {
        const b = new InstancedBufferAttribute(new Float32Array(max * size), size);
        b.setUsage(DynamicDrawUsage);
        g.setAttribute(name, b);
        return [name, b];
      }),
    );
    return { g, a, max };
  };
  const lie = { aAt: 4, aDays: 4, aSpare: 4 };
  const add = (g: InstancedBufferGeometry, m: ShaderMaterial, order: number) => {
    const mesh = new Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    scene.add(mesh);
    return mesh;
  };
  const sets = PROPS.map((p, k) => {
    const s = rows(p.max, lie);
    return { ...s, mesh: add(s.g, k === BANANA ? plant : k === RICE ? crop : solid, 0) };
  });
  const blobs = rows(PROPS.reduce((n, p) => n + (p.name === "rice" ? 0 : p.max), 0), { ...lie, aFoot: 4 });
  blobs.g.setAttribute("position", new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  blobs.g.setIndex([0, 1, 2, 0, 2, 3]);
  const shadow = add(blobs.g, dark, 0.6);

  const near = housesAround(world.houses);
  const tiles = new Map<number, boolean>();
  let yards: { paths: Paths; make: (i: number) => PropRow[]; known: Map<number, (PropRow & { z: number })[]> } | null = null;
  let field: ((x: number, y: number) => boolean) | null = null;
  land
    .paddies()
    .then((f) => (field = f))
    .catch((e: unknown) => !signal.aborted && console.warn("Không đọc được bản đồ ruộng:", e));
  let ready = false;
  const done = { fx: Infinity, fy: Infinity, field: false, x: Infinity, y: Infinity, time: -1, rise: -1, flood: -1, yards: false, on: false };

  const fill = (eye: Vector3) => {
    const flood = shared.uFlood.value as number;
    const list: (PropRow & { z?: number })[] = done.on && flood > 0.5 ? placeDebris(world, near, eye.x, eye.y, REACH_M, done.time, done.rise, tiles) : [];
    if (done.on) {
      const close: { r: PropRow; d: number }[] = [];
      const { x, y } = world.houses;
      for (let i = 0; yards && i < yards.paths.n; i++) {
        const h = yards.paths.home[i];
        const d = (x[h] - eye.x) ** 2 + (y[h] - eye.y) ** 2;
        if (d > PLANT_M * PLANT_M) continue;
        let made = yards.known.get(i);
        if (!made) yards.known.set(i, (made = yards.make(i).filter((r) => !onWater(world.sea, world.meta.sea.box, r.x, r.y)).map((r) => ({ ...r, z: zAt(r.x, r.y) }))));
        for (const r of made) close.push({ r, d });
      }
      close.sort((a, b) => a.d - b.d);
      for (const e of close) list.push(e.r);
    }
    const focus = shared.uNear.value as Vector3;
    if (done.on && field && focus.z > 1 && Math.hypot(eye.x - focus.x, eye.y - focus.y, eye.z - zAt(focus.x, focus.y)) < RICE_EYE_M)
      for (const s of bundStrips(focus.x, focus.y, RICE_M))
        // Cả hai đầu dải đều phải nằm trong ruộng, và không mọc giữa đường hay trong nhà.
        if (field(s.x, s.y) && field(s.x + Math.cos(s.angle) * 4, s.y + Math.sin(s.angle) * 4) && field(s.x - Math.cos(s.angle) * 4, s.y - Math.sin(s.angle) * 4) && !near.inside(s.x, s.y, 1))
          list.push({ kind: RICE, x: s.x, y: s.y, angle: s.angle + (rand(s.x, s.y) < 0.5 ? Math.PI : 0), days: [0, 0, 0], spare: [-99, -99, -99], scale: 0.92 + 0.16 * rand(s.y, s.x), ripe: s.ripe });
    const count = new Array<number>(PROPS.length).fill(0);
    let all = 0;
    for (const r of list) {
      const s = sets[r.kind];
      if (count[r.kind] >= s.max) continue;
      const z = r.z ?? zAt(r.x, r.y);
      const j = count[r.kind]++;
      const { draft, foot } = PROPS[r.kind];
      for (const [a, at] of r.kind === RICE ? ([[s.a, j]] as const) : ([[s.a, j], [blobs.a, all]] as const)) {
        a.aAt.setXYZW(at, r.x, r.y, z, r.angle);
        a.aDays.setXYZW(at, r.days[0], r.days[1], r.days[2], r.ripe ?? draft);
        a.aSpare.setXYZW(at, r.spare[0], r.spare[1], r.spare[2], r.scale);
      }
      if (r.kind === RICE) continue;
      // Hàng rào là khoang dài 3 m bắt đầu từ gốc: bóng nằm giữa khoang.
      if (r.kind === FENCE) blobs.a.aAt.setXY(all, r.x + Math.cos(r.angle) * 1.5, r.y + Math.sin(r.angle) * 1.5);
      blobs.a.aFoot.setXYZW(all++, foot[0], foot[1], TALL[r.kind], r.kind === FENCE ? 0.3 : r.kind === BANANA ? 0.42 : 0.6);
    }
    for (const [s, n] of [...sets.map((s, k) => [s, count[k]] as const), [blobs, all] as const]) {
      s.g.instanceCount = n;
      for (const b of Object.values(s.a)) {
        b.clearUpdateRanges();
        b.addUpdateRange(0, n * b.itemSize);
        b.needsUpdate = true;
      }
    }
    sets.forEach((s, k) => (s.mesh.visible = count[k] > 0));
  };

  // Tấm bóng luôn được duyệt tới, kể cả khi chưa có món nào, nên dùng nó làm nhịp cập nhật.
  shadow.onBeforeRender = () => {
    if (!ready) return;
    const eye = shared.uEye.value as Vector3;
    const time = shared.uTime.value as number;
    const rise = shared.uRise.value as number;
    const flood = shared.uFlood.value as number;
    const focus = shared.uNear.value as Vector3;
    const on = eye.z - zAt(eye.x, eye.y) < HIGH_M;
    if (on === done.on && (!on || (Math.hypot(eye.x - done.x, eye.y - done.y) < 40 && Math.abs(time - done.time) < 0.04 && Math.abs(rise - done.rise) < 0.04 && Math.hypot(focus.x - done.fx, focus.y - done.fy) < 15 && (field != null) === done.field && flood === done.flood && (yards != null) === done.yards))) return;
    Object.assign(done, { fx: focus.x, fy: focus.y, field: field != null, x: eye.x, y: eye.y, time, rise, flood, yards: yards != null, on });
    fill(eye);
  };

  fetch("/geo3d/vat-lieu/do-vat.bin", { signal })
    .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))))
    .then((buf) => {
      if (signal.aborted) return null;
      parseProps(buf).forEach((from, k) => {
        for (const name of ["position", "normal", "aColor"]) sets[k].g.setAttribute(name, from.getAttribute(name));
        sets[k].g.setIndex(from.getIndex());
      });
      ready = true;
      onReady();
      return land.paths;
    })
    .then((p) => {
      if (!p || signal.aborted) return;
yards = { paths: p, make: yardMaker(world.houses, p, near, world.meta.extent), known: new Map() };
      onReady();
    })
    .catch((e: unknown) => {
      if (!signal.aborted) console.warn("Không nạp được đồ vật trên mặt đất:", e);
    });
  signal.addEventListener("abort", () => {
    for (const s of [...sets, blobs]) s.g.dispose();
    for (const m of [solid, plant, crop, dark]) m.dispose();
  });
}
