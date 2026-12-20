/** Khuôn cây: tán lá nhiều cụm, cây dừa, bụi thấp và cột điện. Gốc ở z = 0, cao 1, bán kính tán 1. */
import { BufferAttribute, IcosahedronGeometry } from "three";

export const FLORA = { tree: 0, palm: 1, bush: 2, pole: 3 } as const;
export type FloraId = (typeof FLORA)[keyof typeof FLORA];
export type FloraTemplate = { position: BufferAttribute; normal: BufferAttribute; part: BufferAttribute };

type Out = { p: number[]; n: number[]; k: number[] };
const push = (o: Out, k: number, v: number[], n: number[]) => {
  o.p.push(...v);
  o.n.push(...n);
  o.k.push(k);
};
/** Cụm lá: khối cầu gồ ghề; pháp tuyến tỏa từ tâm tán để cả cây bắt nắng như một khối. */
const blob = (o: Out, cx: number, cy: number, cz: number, r: number, rz: number, detail: number, seed: number) => {
  const g = new IcosahedronGeometry(1, detail);
  const a = g.getAttribute("position");
  for (let i = 0; i < a.count; i++) {
    const [x, y, z] = [a.getX(i), a.getY(i), a.getZ(i)];
    const f = 1 + 0.17 * Math.sin(x * 5.1 + seed) * Math.cos(y * 4.7 + seed * 2) + 0.1 * Math.sin(z * 8.3 + seed * 3);
    push(o, 0, [cx + x * r * f, cy + y * r * f, cz + z * rz * f], [x, y, z]);
  }
  g.dispose();
};
const stem = (o: Out, r0: number, r1: number, z0: number, z1: number, k: number, sides: number) => {
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * Math.PI * 2, ((i + 1) / sides) * Math.PI * 2];
    const v = (t: number, r: number, z: number) => [Math.cos(t) * r, Math.sin(t) * r, z];
    for (const q of [v(a, r0, z0), v(b, r0, z0), v(b, r1, z1), v(a, r0, z0), v(b, r1, z1), v(a, r1, z1)]) push(o, k, q, [Math.cos((a + b) / 2), Math.sin((a + b) / 2), 0]);
  }
};

export function floraTemplates(): FloraTemplate[] {
  const out: Out[] = Array.from({ length: 4 }, () => ({ p: [], n: [], k: [] }));
  const t = out[FLORA.tree];
  stem(t, 0.07, 0.05, -0.1, 0.5, 1, 5);
  blob(t, 0.08, 0.02, 0.7, 0.72, 0.29, 1, 1.3);
  blob(t, -0.44, 0.22, 0.55, 0.5, 0.2, 1, 2.9);
  blob(t, 0.38, -0.42, 0.53, 0.5, 0.2, 1, 4.7);
  const p = out[FLORA.palm];
  stem(p, 0.05, 0.035, -0.05, 0.9, 1, 5);
  for (let i = 0; i < 11; i++) {
    const a = (i / 11) * Math.PI * 2 + (i % 2) * 0.2;
    const up = i % 3 === 0 ? 0.1 : 0.04;
    const at = (s: number, w: number) => {
      const z = 0.9 + up * Math.sin(s * 2.4) - 0.2 * s * s;
      return [Math.cos(a) * s - Math.sin(a) * w, Math.sin(a) * s + Math.cos(a) * w, z - Math.abs(w) * 0.12];
    };
    const width = [0.03, 0.13, 0.12, 0.02];
    for (let j = 0; j < 3; j++) {
      const [s0, s1] = [j / 3, (j + 1) / 3];
      for (const side of [-1, 1]) {
        const q = [at(s0, 0), at(s1, 0), at(s1, side * width[j + 1]), at(s0, 0), at(s1, side * width[j + 1]), at(s0, side * width[j])];
        for (const v of q) push(p, 2, v, [Math.cos(a) * 0.3, Math.sin(a) * 0.3, 0.9]);
      }
    }
  }
  const b = out[FLORA.bush];
  blob(b, 0, 0, 0.42, 0.95, 0.5, 1, 6.1);
  const c = out[FLORA.pole];
  stem(c, 0.018, 0.011, -0.1, 1, 3, 6);
  for (const z of [0.93, 0.86]) {
    const v = (x: number, y: number, dz: number) => [x, y, z + dz];
    for (const s of [-0.012, 0.012])
      for (const q of [v(s, -0.11, 0), v(s, 0.11, 0), v(s, 0.11, 0.012), v(s, -0.11, 0), v(s, 0.11, 0.012), v(s, -0.11, 0.012)]) push(c, 3, q, [Math.sign(s), 0, 0]);
  }
  return out.map((o) => ({ position: new BufferAttribute(new Float32Array(o.p), 3), normal: new BufferAttribute(new Float32Array(o.n), 3), part: new BufferAttribute(new Float32Array(o.k), 1) }));
}
