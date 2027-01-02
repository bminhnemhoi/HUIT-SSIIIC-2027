/**
 * Giả định "nước lên thêm": lấy cao độ mặt nước của chỗ ngập gần nhất loang ra vùng khô, rồi so với cao độ đất.
 * Kết quả là mực dư (m): dương là đã ngập, âm là còn cao hơn mặt nước bao nhiêu. Nền cao độ 30 m nên chỉ để tham khảo.
 */
export type Grid = { w: number; h: number };
/** Ngoài tầm loang. */
export const FAR = -50;
const REACH = 60;

/**
 * `ground`: cao độ thật (m). `depth`: độ sâu (m) cùng lưới. `sea`: ô nào là biển. Nước lũ ra tới biển thì thoát đi,
 * nên biển không làm nguồn và không cho nước loang qua để vòng vào chỗ khác.
 */
export function headroom(grid: Grid, ground: Float32Array, depth: Float32Array, sea?: Uint8Array): Float32Array {
  const { w, h } = grid;
  const surface = new Float32Array(w * h).fill(NaN);
  const out = new Float32Array(w * h).fill(FAR);
  let ring: number[] = [];
  for (let i = 0; i < out.length; i++)
    if (depth[i] > 0.05) {
      surface[i] = ground[i] + depth[i];
      out[i] = depth[i];
      if (!sea?.[i]) ring.push(i);
    }
  for (let step = 0; step < REACH && ring.length; step++) {
    const next: number[] = [];
    for (const i of ring) {
      const x = i % w;
      for (const j of [x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, i - w, i + w]) {
        if (j < 0 || j >= out.length || !Number.isNaN(surface[j])) continue;
        // Mặt nước thoải dần khi đi xa chỗ ngập, và không vượt qua gò cao hơn 3 m.
        const s = surface[i] - 0.02;
        if (ground[j] - s > 3) continue;
        surface[j] = s;
        out[j] = Math.min(s - ground[j], -0.05);
        if (!sea?.[j]) next.push(j);
      }
    }
    ring = next;
  }
  return out;
}

/** Nội suy thẳng trên lưới; tọa độ tính theo số ô. */
export function sampleGrid(grid: Grid, v: Float32Array, c: number, r: number): number {
  const cc = Math.min(Math.max(c, 0), grid.w - 1.001);
  const rr = Math.min(Math.max(r, 0), grid.h - 1.001);
  const [i, j] = [Math.floor(cc), Math.floor(rr)];
  const [fx, fy] = [cc - i, rr - j];
  const k = j * grid.w + i;
  return (v[k] * (1 - fx) + v[k + 1] * fx) * (1 - fy) + (v[k + grid.w] * (1 - fx) + v[k + grid.w + 1] * fx) * fy;
}

/** Độ sâu giả định của một căn: đang ngập thì cộng thẳng, còn khô thì chỉ ngập khi nước vượt mực dư. */
export const raisedDepth = (depth: number, free: number, rise: number) => (rise <= 0 ? depth : depth > 0.04 ? depth + rise : Math.max(free + rise, 0));
