/**
 * Rải điểm Poisson-disk trong một đĩa, theo Bridson (2007), "Fast Poisson Disk Sampling in Arbitrary Dimensions",
 * SIGGRAPH Sketches. Thời gian O(n): lưới phụ cạnh r/√2 giữ tối đa một điểm mỗi ô, nên kiểm láng giềng chỉ cần 5 × 5 ô.
 * Dùng cho cây: rừng trông tự nhiên, không thẳng hàng như lưới cộng nhiễu, mà vẫn không cây nào chồng lên cây nào.
 */
export type Point = { x: number; z: number };

export function poissonDisk({
  radius,
  minDist,
  rand,
  k = 30,
  max = Number.POSITIVE_INFINITY,
}: {
  radius: number;
  minDist: number;
  rand: () => number;
  /** Số lần thử quanh mỗi điểm hoạt động trước khi loại nó (Bridson đề xuất 30). */
  k?: number;
  max?: number;
}): Point[] {
  const cell = minDist / Math.SQRT2;
  const n = Math.ceil((2 * radius) / cell);
  const grid = new Int32Array(n * n).fill(-1);
  const points: Point[] = [];
  const active: number[] = [];
  const cellOf = (v: number) => Math.min(n - 1, Math.max(0, Math.floor((v + radius) / cell)));
  const r2 = minDist * minDist;

  const fits = (x: number, z: number) => {
    if (x * x + z * z > radius * radius) return false;
    const ci = cellOf(x);
    const cj = cellOf(z);
    for (let i = Math.max(0, ci - 2); i <= Math.min(n - 1, ci + 2); i++)
      for (let j = Math.max(0, cj - 2); j <= Math.min(n - 1, cj + 2); j++) {
        const p = grid[i * n + j];
        if (p < 0) continue;
        const dx = points[p].x - x;
        const dz = points[p].z - z;
        if (dx * dx + dz * dz < r2) return false;
      }
    return true;
  };
  const add = (x: number, z: number) => {
    grid[cellOf(x) * n + cellOf(z)] = points.length;
    active.push(points.length);
    points.push({ x, z });
  };

  // Điểm đầu rải đều trong đĩa (căn bậc hai bán kính để không dồn về tâm).
  const r0 = radius * Math.sqrt(rand());
  const a0 = rand() * 2 * Math.PI;
  add(r0 * Math.cos(a0), r0 * Math.sin(a0));

  while (active.length > 0 && points.length < max) {
    const slot = Math.floor(rand() * active.length);
    const p = points[active[slot]];
    let placed = false;
    for (let t = 0; t < k; t++) {
      // Thử trong vành khuyên [r, 2r] quanh điểm hoạt động, rải đều theo diện tích.
      const rr = Math.sqrt(r2 + rand() * 3 * r2);
      const a = rand() * 2 * Math.PI;
      const x = p.x + rr * Math.cos(a);
      const z = p.z + rr * Math.sin(a);
      if (fits(x, z)) {
        add(x, z);
        placed = true;
        break;
      }
    }
    if (!placed) {
      active[slot] = active[active.length - 1];
      active.pop();
    }
  }
  return points;
}
