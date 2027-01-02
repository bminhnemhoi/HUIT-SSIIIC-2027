/**
 * Căn nhà đầu tiên mà tia nhìn chạm tới. Bấm lên tường một tòa cao thì điểm mặt đất dưới con trỏ nằm tận phía sau tòa đó, nên xét
 * theo mặt đất sẽ chọn nhầm nhà. `pos`: x, y, z chân; `size`: dài, rộng, cao, góc; `limit`: xa nhất được nhận, tính theo bội của `dir`.
 */
export function houseOnRay(pos: ArrayLike<number>, size: ArrayLike<number>, n: number, eye: readonly number[], dir: readonly number[], limit: number): { index: number; t: number } | null {
  let [index, best] = [-1, limit];
  for (let i = 0; i < n; i++) {
    const [c, s] = [Math.cos(size[i * 4 + 3]), Math.sin(size[i * 4 + 3])];
    const [ox, oy] = [eye[0] - pos[i * 3], eye[1] - pos[i * 3 + 1]];
    const high = size[i * 4 + 2];
    const from = [ox * c + oy * s, oy * c - ox * s, eye[2] - pos[i * 3 + 2] - high / 2];
    const along = [dir[0] * c + dir[1] * s, dir[1] * c - dir[0] * s, dir[2]];
    const half = [size[i * 4] / 2, size[i * 4 + 1] / 2, high / 2];
    let [enter, leave] = [0, best];
    for (let k = 0; k < 3 && enter <= leave; k++) {
      if (Math.abs(along[k]) < 1e-9) {
        if (Math.abs(from[k]) > half[k]) leave = -1;
        continue;
      }
      const [p, q] = [(-half[k] - from[k]) / along[k], (half[k] - from[k]) / along[k]];
      enter = Math.max(enter, Math.min(p, q));
      leave = Math.min(leave, Math.max(p, q));
    }
    if (enter <= leave && enter < best) [index, best] = [i, enter];
  }
  return index < 0 ? null : { index, t: best };
}
