/** Xe cứu hộ và xuồng máy dựng từ vài khối hộp; chạy dọc tuyến, chỗ nước sâu thì đổi sang xuồng có vệt nước. */
import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Vector4, type IUniform } from "three";
import { MOVER_FRAG, MOVER_VERT, WAKE_FRAG, WAKE_VERT } from "./detail-shaders";

type V3 = [number, number, number];

/** Các khối hộp; `nose` thu hẹp đầu trước (mũi xuồng). */
function boxes(list: { c: V3; from: V3; to: V3; nose?: number }[]) {
  const p: number[] = [];
  const k: number[] = [];
  for (const { c, from, to, nose = 1 } of list) {
    const my = (from[1] + to[1]) / 2;
    const v = (i: number, j: number, m: number): V3 => [i ? to[0] : from[0], my + ((j ? to[1] : from[1]) - my) * (i ? nose : 1), m ? to[2] : from[2]];
    const q = (a: V3, b: V3, d: V3, e: V3) => {
      for (const x of [a, b, d, a, d, e]) {
        p.push(...x);
        k.push(...c);
      }
    };
    q(v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1));
    q(v(1, 1, 0), v(0, 1, 0), v(0, 1, 1), v(1, 1, 1));
    q(v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1));
    q(v(0, 1, 0), v(0, 0, 0), v(0, 0, 1), v(0, 1, 1));
    q(v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1));
  }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3));
  g.setAttribute("aColor", new BufferAttribute(new Float32Array(k), 3));
  return g;
}

const WHITE: V3 = [0.95, 0.95, 0.92];
const GREEN: V3 = [0.2, 0.62, 0.44];
const DARK: V3 = [0.16, 0.18, 0.2];
const VEST: V3 = [0.98, 0.72, 0.22];

export function createMover(u: Record<string, IUniform>) {
  const at = { value: new Vector4() };
  const truck = boxes([
    { c: DARK, from: [-3.4, -1.1, 0.2], to: [3.3, 1.1, 0.9] },
    { c: WHITE, from: [-3.6, -1.25, 0.9], to: [1.2, 1.25, 3.0] },
    { c: GREEN, from: [-3.63, -1.28, 1.5], to: [1.22, 1.28, 2.0] },
    { c: WHITE, from: [1.4, -1.15, 0.8], to: [3.5, 1.15, 2.5] },
    { c: DARK, from: [2.4, -1.17, 1.6], to: [3.53, 1.17, 2.3] },
  ]);
  const boat = boxes([
    { c: GREEN, from: [-2.8, -1.05, -0.2], to: [2.0, 1.05, 0.5] },
    { c: GREEN, from: [2.0, -1.05, -0.1], to: [3.8, 1.05, 0.65], nose: 0.15 },
    { c: DARK, from: [-2.3, -0.75, 0.5], to: [1.7, 0.75, 0.53] },
    { c: DARK, from: [-3.3, -0.25, -0.2], to: [-2.8, 0.25, 0.95] },
    { c: VEST, from: [-1.9, -0.3, 0.5], to: [-1.4, 0.3, 1.5] },
    { c: VEST, from: [0.6, -0.65, 0.5], to: [1.05, -0.1, 1.4] },
    { c: VEST, from: [0.3, 0.1, 0.5], to: [0.75, 0.65, 1.4] },
  ]);
  const wake = new BufferGeometry();
  const w: number[] = [];
  const N = 16;
  for (let i = 0; i < N; i++) {
    const a = i / N;
    const b = (i + 1) / N;
    w.push(a, -1, 0, b, -1, 0, b, 1, 0, a, -1, 0, b, 1, 0, a, 1, 0);
  }
  wake.setAttribute("position", new BufferAttribute(new Float32Array(w), 3));
  const mat = (afloat: number) => new ShaderMaterial({ vertexShader: MOVER_VERT, fragmentShader: MOVER_FRAG, uniforms: { ...u, uMover: at, uAfloat: { value: afloat } }, side: DoubleSide });
  const mats = [mat(0), mat(1), new ShaderMaterial({ vertexShader: WAKE_VERT, fragmentShader: WAKE_FRAG, uniforms: { ...u, uMover: at }, transparent: true, depthWrite: false, side: DoubleSide })];
  const geos = [truck, boat, wake];
  const meshes = geos.map((g, i) => {
    const m = new Mesh(g, mats[i]);
    m.frustumCulled = false;
    m.visible = false;
    m.renderOrder = i === 2 ? 1.5 : 5;
    return m;
  });
  return {
    meshes,
    hide() {
      for (const m of meshes) m.visible = false;
    },
    place(x: number, y: number, z: number, angle: number, afloat: boolean) {
      at.value.set(x, y, z, angle);
      meshes[0].visible = !afloat;
      meshes[1].visible = meshes[2].visible = afloat;
    },
    dispose() {
      for (const g of geos) g.dispose();
      for (const m of mats) m.dispose();
    },
  };
}
