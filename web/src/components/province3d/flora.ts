/** Khuôn cột điện: gốc ở z = 0, cao 1. Cây là ảnh chụp nhiều góc, xem trees-shader.ts. */
import { BufferAttribute } from "three";

/** Mã loài khi trồng: 0–3 là cây chụp (materials.ts), 4 là cột điện. */
export const POLE = 4;
export type FloraTemplate = { position: BufferAttribute; normal: BufferAttribute; part: BufferAttribute };

type Out = { p: number[]; n: number[]; k: number[] };
const push = (o: Out, k: number, v: number[], n: number[]) => {
  o.p.push(...v);
  o.n.push(...n);
  o.k.push(k);
};
const stem = (o: Out, r0: number, r1: number, z0: number, z1: number, k: number, sides: number) => {
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * Math.PI * 2, ((i + 1) / sides) * Math.PI * 2];
    const v = (t: number, r: number, z: number) => [Math.cos(t) * r, Math.sin(t) * r, z];
    for (const q of [v(a, r0, z0), v(b, r0, z0), v(b, r1, z1), v(a, r0, z0), v(b, r1, z1), v(a, r1, z1)]) push(o, k, q, [Math.cos((a + b) / 2), Math.sin((a + b) / 2), 0]);
  }
};

export function poleTemplate(): FloraTemplate {
  const o: Out = { p: [], n: [], k: [] };
  stem(o, 0.018, 0.011, -0.1, 1, 3, 6);
  for (const z of [0.93, 0.86]) {
    const v = (x: number, y: number, dz: number) => [x, y, z + dz];
    for (const s of [-0.012, 0.012])
      for (const q of [v(s, -0.11, 0), v(s, 0.11, 0), v(s, 0.11, 0.012), v(s, -0.11, 0), v(s, 0.11, 0.012), v(s, -0.11, 0.012)]) push(o, 3, q, [Math.sign(s), 0, 0]);
  }
  return { position: new BufferAttribute(new Float32Array(o.p), 3), normal: new BufferAttribute(new Float32Array(o.n), 3), part: new BufferAttribute(new Float32Array(o.k), 1) };
}
