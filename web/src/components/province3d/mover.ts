/** Xe bán tải cứu hộ và xuồng máy chạy dọc tuyến; chỗ nước sâu thì đổi sang xuồng có vệt nước. Mẫu dựng trong Blender. */
import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Vector4, type IUniform } from "three";
import { MOVER_FRAG, MOVER_VERT, WAKE_FRAG, WAKE_VERT } from "./detail-shaders";

/** Màu (sRGB 0-1) và độ bóng theo mã vật liệu trong data/tools/blender_cuu_ho_cau_3d.py. */
const PAINT: Record<number, [r: number, g: number, b: number, gloss: number]> = {
  5: [0.8, 0.83, 0.85, 0.5],
  10: [0.13, 0.17, 0.2, 0.85],
  11: [0.48, 0.34, 0.24, 0.05],
  12: [0.58, 0.64, 0.66, 0.2],
  13: [0.3, 0.31, 0.32, 0.2],
  17: [0.9, 0.9, 0.87, 0.1],
  18: [0.15, 0.15, 0.16, 0.05],
  21: [0.93, 0.93, 0.91, 0.45],
  22: [0.8, 0.16, 0.13, 0.4],
  23: [0.13, 0.13, 0.14, 0.04],
  24: [0.98, 0.96, 0.88, 0.6],
  25: [0.95, 0.18, 0.14, 0.6],
  26: [0.98, 0.5, 0.12, 0.06],
  27: [0.72, 0.53, 0.42, 0.03],
  28: [0.4, 0.47, 0.35, 0.03],
  29: [0.74, 0.72, 0.67, 0.03],
  30: [0.33, 0.33, 0.34, 0.03],
  31: [0.42, 0.2, 0.12, 0.4],
  32: [0.88, 0.46, 0.17, 0.3],
};
const OTHER = [0.6, 0.6, 0.6, 0.1] as const;

/** Đọc cuu-ho.bin, cau.bin: mỗi mẫu [số đỉnh, số chỉ số, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte]. Mẫu quay mặt về -Y, web chạy theo +X. */
export function parseSolids(buf: ArrayBuffer, sink: number[]): BufferGeometry[] {
  const out: BufferGeometry[] = [];
  let at = 0;
  while (at < buf.byteLength) {
    const [nv, ni] = new Uint32Array(buf, at, 2);
    const v = new Int16Array(buf, at + 8, nv * 8);
    const pos = new Float32Array(nv * 3);
    const nor = new Float32Array(nv * 3);
    const col = new Float32Array(nv * 4);
    const down = sink[out.length] ?? 0;
    for (let i = 0; i < nv; i++) {
      const o = i * 8;
      pos.set([-v[o + 1] / 1000, v[o] / 1000, v[o + 2] / 1000 - down], i * 3);
      nor.set([-v[o + 4] / 32767, v[o + 3] / 32767, v[o + 5] / 32767], i * 3);
      col.set(PAINT[v[o + 6]] ?? OTHER, i * 4);
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(pos, 3));
    g.setAttribute("normal", new BufferAttribute(nor, 3));
    g.setAttribute("aColor", new BufferAttribute(col, 4));
    g.setIndex(new BufferAttribute(new Uint16Array(buf.slice(at + 8 + nv * 16, at + 8 + nv * 16 + ni * 2)), 1));
    out.push(g);
    at += Math.ceil((8 + nv * 16 + ni * 2) / 4) * 4;
  }
  return out;
}

/** Thứ tự mẫu trong cuu-ho.bin và phần chìm dưới nước (m). */
const BOAT = 0;
const PICKUP = 1;
const SINK = [0.25];

export function createMover(u: Record<string, IUniform>, onReady: () => void) {
  const at = { value: new Vector4() };
  const wake = new BufferGeometry();
  const w: number[] = [];
  const N = 16;
  for (let i = 0; i < N; i++) {
    const a = i / N;
    const b = (i + 1) / N;
    w.push(a, -1, 0, b, -1, 0, b, 1, 0, a, -1, 0, b, 1, 0, a, 1, 0);
  }
  wake.setAttribute("position", new BufferAttribute(new Float32Array(w), 3));
  const mat = (afloat: number) => new ShaderMaterial({ vertexShader: MOVER_VERT, fragmentShader: MOVER_FRAG, uniforms: { ...u, uMover: at, uAfloat: { value: afloat } } });
  const mats = [mat(0), mat(1), new ShaderMaterial({ vertexShader: WAKE_VERT, fragmentShader: WAKE_FRAG, uniforms: { ...u, uMover: at }, transparent: true, depthWrite: false, side: DoubleSide })];
  const meshes = [new BufferGeometry(), new BufferGeometry(), wake].map((g, i) => {
    const m = new Mesh(g, mats[i]);
    m.frustumCulled = false;
    m.visible = false;
    m.renderOrder = i === 2 ? 1.5 : 5;
    return m;
  });
  let ready = false;
  let show: "none" | "land" | "water" = "none";
  const apply = () => {
    meshes[0].visible = ready && show === "land";
    meshes[1].visible = meshes[2].visible = ready && show === "water";
  };
  const abort = new AbortController();
  fetch("/geo3d/vat-lieu/cuu-ho.bin", { signal: abort.signal })
    .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))))
    .then((buf) => {
      if (abort.signal.aborted) return;
      const solids = parseSolids(buf, SINK);
      meshes[0].geometry = solids[PICKUP];
      meshes[1].geometry = solids[BOAT];
      ready = true;
      apply();
      onReady();
    })
    .catch((e: unknown) => {
      if (!abort.signal.aborted) console.warn("Không nạp được mẫu xe, xuồng 3D:", e);
    });
  return {
    meshes,
    hide() {
      show = "none";
      apply();
    },
    place(x: number, y: number, z: number, angle: number, afloat: boolean) {
      at.value.set(x, y, z, angle);
      show = afloat ? "water" : "land";
      apply();
    },
    dispose() {
      abort.abort();
      for (const m of meshes) m.geometry.dispose();
      for (const m of mats) m.dispose();
    },
  };
}
