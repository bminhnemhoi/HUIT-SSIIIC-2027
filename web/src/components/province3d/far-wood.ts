/**
 * Cây ngoài vùng nhìn gần: đúng những cây của lớp gần, đứng đúng chỗ đó. Mỗi cây do một trong hai lớp vẽ, đổi lớp ở một khoảng cách
 * riêng (nearness), nên không có vạch ranh. Càng xa càng thưa, cây còn lại to lên cho tán vẫn kín, rồi tan vào ảnh vệ tinh.
 */
import { BufferAttribute, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Sphere, Vector3, type Frustum, type IUniform, type Scene } from "three";
import { TREE_FRAG, TREE_VERT } from "./trees-shader";

/** Từ khoảng này (m) cây thưa dần; quá `SPARSE_M` thì thưa nhanh hơn. */
const THIN_M = 1100;
const SPARSE_M = 5200;
const LEAST = 0.06;
const WIDEST = 2.2;
/** Trong khoảng này (m) một cây chỉ còn chừng một điểm ảnh: nhỏ dần rồi thôi vẽ. */
const MELT_M = [9000, 14000] as const;
const RANKS = 24;
const BORN_MS = 900;

/** Phần cây còn giữ khi mắt cách `d` mét, và cây còn lại to lên bao nhiêu. Lớp gần dùng chung nên mật độ hai bên ranh bằng nhau. */
export const thin = (d: number) => Math.min(Math.max((THIN_M / d) * Math.min(SPARSE_M / d, 1), LEAST), 1);
export const grow = (keep: number) => Math.min(1 / Math.sqrt(keep), WIDEST);
/** Thứ tự bớt cây, 0–1: số nhỏ còn lại lâu nhất. `kind` là số thứ tư của cây (loài + hạt). */
export const rankOf = (kind: number) => ((kind % 1) * 13.7) % 1;

/** Xếp cây (8 số mỗi cái) theo thứ tự bớt, để lùi xa thì chỉ cần vẽ ít hơn từ đầu danh sách. `upTo[i]`: số cây có thứ tự dưới (i + 1) / RANKS. */
export function sortByRank(parts: Float32Array[]) {
  const upTo = new Uint32Array(RANKS);
  const slot = (kind: number) => Math.min(Math.floor(rankOf(kind) * RANKS), RANKS - 1);
  for (const p of parts) for (let q = 0; q < p.length; q += 8) upTo[slot(p[q + 3])]++;
  const next = new Uint32Array(RANKS);
  for (let i = 1; i < RANKS; i++) {
    upTo[i] += upTo[i - 1];
    next[i] = upTo[i - 1];
  }
  const n = upTo[RANKS - 1];
  const [at, shape] = [new Float32Array(n * 4), new Float32Array(n * 4)];
  for (const p of parts)
    for (let q = 0; q < p.length; q += 8) {
      const j = next[slot(p[q + 3])]++ * 4;
      at.set(p.subarray(q, q + 4), j);
      shape.set(p.subarray(q + 4, q + 8), j);
    }
  return { n, at, shape, upTo };
}

/** Số cây phải vẽ của một mảng khi điểm gần nhất của nó cách mắt `d` mét. */
export const countAt = (upTo: ArrayLike<number>, d: number) => (d > MELT_M[1] ? 0 : upTo[Math.min(Math.ceil(thin(d) * RANKS), RANKS) - 1]);

const swap = (src: string, from: string, to: string) => {
  if (!src.includes(from)) throw new Error(`shader đổi, không còn đoạn: ${from.slice(0, 40)}`);
  return src.replace(from, to);
};
const vert = [
  ["uniform float uLift;", "uniform float uLift;\nuniform float uBorn;"],
  [
    "  float sz = aShape.y / BODY[k].x;\n  float sx = clamp(aShape.x / BODY[k].y, sz * 0.75, sz * 1.45);",
    `  float dist = distance(aAt.xyz, uEye);
  float keep = clamp(${THIN_M}.0 / dist * min(${SPARSE_M}.0 / dist, 1.0), ${LEAST}, 1.0);
  // Cây sắp bị bớt thì nhỏ dần, cây mới tới thì lớn dần: không cây nào bật lên hay biến mất.
  float size = keep > 0.999 ? 1.0 : smoothstep(keep, keep * 0.85, fract(seed * 13.7));
  size *= smoothstep(${MELT_M[1]}.0, ${MELT_M[0]}.0, dist) * smoothstep(0.0, 0.4, uBorn * 1.4 - seed);
  float wide = min(1.0 / sqrt(keep), ${WIDEST});
  float sz = aShape.y / BODY[k].x * (1.0 + (wide - 1.0) * 0.35) * size;
  float sx = clamp(aShape.x * wide * size / BODY[k].y, sz * 0.75, sz * 1.45);`,
  ],
  ["if (seed * 0.98 + 0.01 > nearness(aAt.xy))", "if (size < 0.02 || seed * 0.98 + 0.01 <= nearness(aAt.xy))"],
].reduce((s, [a, b]) => swap(s, a, b), TREE_VERT);

type Chunk = { left: number; parts: Float32Array[]; mesh: Mesh | null; sphere: Sphere; upTo: Uint32Array; born: number };

/** `card`: tấm vẽ một cây. `like`: vật liệu cây gần, để hai lớp trộn mép lá như nhau. */
export function createFarWood(scene: Scene, uniforms: Record<string, IUniform>, card: BufferAttribute, like: ShaderMaterial) {
  const born = { value: 1 };
  const material = new ShaderMaterial({ vertexShader: vert, fragmentShader: TREE_FRAG, uniforms: { ...uniforms, uBorn: born }, side: like.side });
  for (const k of ["alphaToCoverage", "blending", "blendSrc", "blendDst", "blendSrcAlpha", "blendDstAlpha"] as const) Object.assign(material, { [k]: like[k] });
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const chunks = new Map<string, Chunk>();
  const age = (c: Chunk) => (still ? 1 : Math.min((performance.now() - c.born) / BORN_MS, 1));
  let drawn = 0;

  const make = (c: Chunk) => {
    const { n, at, shape, upTo } = sortByRank(c.parts);
    c.parts = [];
    if (!n) return;
    const [lo, hi] = [new Vector3(Infinity, Infinity, Infinity), new Vector3(-Infinity, -Infinity, -Infinity)];
    const v = new Vector3();
    for (let j = 0; j < at.length; j += 4) {
      v.fromArray(at, j);
      lo.min(v);
      hi.max(v);
    }
    c.sphere.center.copy(lo).add(hi).multiplyScalar(0.5);
    c.sphere.radius = lo.distanceTo(hi) / 2 + 20;
    const g = new InstancedBufferGeometry();
    g.setAttribute("position", card);
    for (const [name, data] of [["aAt", at], ["aShape", shape]] as const) g.setAttribute(name, new InstancedBufferAttribute(data, 4));
    g.instanceCount = 0;
    c.upTo = upTo;
    c.born = performance.now();
    c.mesh = new Mesh(g, material);
    c.mesh.frustumCulled = c.mesh.visible = false;
    c.mesh.onBeforeRender = () => {
      born.value = age(c);
      material.uniformsNeedUpdate = true;
    };
    scene.add(c.mesh);
  };

  return {
    /** Báo trước một ô sẽ có cây thuộc mảng `chunk`; mảng chỉ hiện khi đủ mọi ô. */
    expect(chunk: string) {
      const c = chunks.get(chunk);
      if (c) c.left++;
      else chunks.set(chunk, { left: 1, parts: [], mesh: null, sphere: new Sphere(), upTo: new Uint32Array(RANKS), born: 0 });
    },
    put(chunk: string, trees: Float32Array) {
      const c = chunks.get(chunk);
      if (!c) return;
      c.parts.push(trees);
      if (--c.left === 0) make(c);
    },
    /** Chọn mảng lọt vào khung nhìn và số cây của từng mảng. `near`: tâm và bán kính vùng nhìn gần. */
    cull(frustum: Frustum, eye: Vector3, near: Vector3) {
      drawn = 0;
      for (const c of chunks.values()) {
        if (!c.mesh) continue;
        const { center, radius } = c.sphere;
        const inside = Math.hypot(center.x - near.x, center.y - near.y) + radius < near.z * 0.6;
        const n = inside || !frustum.intersectsSphere(c.sphere) ? 0 : countAt(c.upTo, Math.max(eye.distanceTo(center) - radius, 1));
        c.mesh.visible = n > 0;
        (c.mesh.geometry as InstancedBufferGeometry).instanceCount = n;
        drawn += n;
      }
    },
    /** Còn mảng nào đang mọc lên không. */
    growing: () => [...chunks.values()].some((c) => c.mesh?.visible && age(c) < 1),
    drawn: () => drawn,
    dispose() {
      for (const c of chunks.values()) c.mesh?.geometry.dispose();
      material.dispose();
    },
  };
}
