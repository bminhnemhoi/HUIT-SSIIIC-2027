/**
 * Cây ở khoảng nhìn xa: phủ mọi ô đang thấy, cùng chỗ đứng và cùng dáng với cây của lớp nhìn gần. Mỗi ô dựng một lần; lùi xa
 * thì bớt cây ngay trên card đồ họa và cho tán lớn lên để tổng độ phủ không đổi. Vào vùng nhìn gần thì từng cây nhường chỗ.
 */
import { CustomBlending, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, BufferAttribute, OneFactor, ShaderMaterial, ZeroFactor, type IUniform } from "three";
import { TREE_FRAG, TREE_VERT } from "@/components/province3d/trees-shader";
import { GROUND_GLSL } from "./ground-map";
import { TONE_GLSL } from "./tone-map";
import { LEAF_FAR_GLSL, LEAF_TINT, PX, SUB, LAND, canopy, palmShare, sprouts, surfaceAt, thinRank, treeShape } from "./near-tiles";

/** Nhiều nhất từng này cây một ô z14 (rộng khoảng 2,4 km). */
const CAP = 14000;
const THIN_M = 900;
const FLOOR = 0.02;
/** Quá mức này (m) một cây chỉ còn vài điểm ảnh, ảnh vệ tinh đã cho thấy rừng: thưa nhanh hơn, rồi tan hẳn vào ảnh. */
const SPARSE_M = 3000;
const MELT_M = [8000, 13000] as const;
/** Mỗi khung hình, mọi ô đang trồng cây chung nhau một suất (ms): đang kéo bản đồ thì nhỏ để không khựng, đứng yên thì lớn cho mau xong. */
const SLICE_MS = { moving: 1, still: 12 };
let until = 0;
let turn: Promise<void> | null = null;
const nextTurn = (ms: number) =>
  (turn ??= new Promise((ok) =>
    requestAnimationFrame(() =>
      setTimeout(() => {
        turn = null;
        until = performance.now() + ms;
        ok();
      }),
    ),
  ));

const swap = (src: string, from: string, to: string) => {
  if (!src.includes(from)) throw new Error(`shader đổi, không còn đoạn: ${from.slice(0, 40)}`);
  return src.replace(from, to);
};

const vert = [
  ["attribute vec4 aShape; // bán kính, cao, góc, đậm nhạt", "attribute vec4 aShape; // bán kính, cao, góc, phần cây ô này giữ được\nuniform float uBorn;\nuniform float uReach;\nuniform vec3 uSun;\nflat varying vec3 vTone;\n" + GROUND_GLSL + TONE_GLSL],
  [
    "  float sz = aShape.y / BODY[k].x;\n  float sx = clamp(aShape.x / BODY[k].y, sz * 0.75, sz * 1.45);",
    `  vec3 root = (modelMatrix * vec4(aAt.xyz, 1.0)).xyz;
  root.z = groundAt(root.xy, root.z);
  vTone = leafTone(root.xy, root.z);
  vec2 toSun = normalize(uSun.xy) * 22.0;
  vTone *= reliefOf((groundAt(root.xy + toSun, root.z) - groundAt(root.xy - toSun, root.z)) / 44.0);
  float far = distance(root, uEye);
  float rank = fract(seed * 13.7);
  float keep = min(clamp(${THIN_M}.0 / far * min(${SPARSE_M}.0 / far, 1.0), ${FLOOR}, 1.0), aShape.w);
  // Cây sắp bị bớt thì nhỏ dần, cây mới tới thì lớn dần: không cây nào bật lên hay biến mất.
  float size = keep > 0.999 ? 1.0 : smoothstep(keep, keep * 0.8, rank);
  size *= smoothstep(${MELT_M[1]}.0, ${MELT_M[0]}.0, far);
  size *= smoothstep(0.0, 0.4, uBorn * 1.4 - seed) * smoothstep(uReach, uReach * 0.8, length(root.xy));
  float wide = min(1.0 / sqrt(keep), 3.2);
  float sz = aShape.y / BODY[k].x * (1.0 + (min(wide, 2.4) - 1.0) * 0.35) * size;
  float sx = clamp(aShape.x * wide * size / BODY[k].y, sz * 0.75, sz * 2.2);`,
  ],
  ["vec3 base = aAt.xyz + vec3(0.0, 0.0, uLift - 0.1);", "vec3 base = root;"],
  ["vKind = vec3(seed, aShape.w, rad * sx);", "vKind = vec3(seed, 0.5, rad * sx);"],
  ["  float wet = atTime(textureLod(uDepth, vec2(aAt.x - uBox.x, uBox.y - aAt.y) * uBox.zw, 0.0).rgb * 5.1);\n  if (wet > 0.04 && wet + uRise > aShape.y * 0.45) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);", ""],
  ["if (seed * 0.98 + 0.01 > nearness(aAt.xy))", "if (size < 0.02 || seed * 0.98 + 0.01 <= nearness(root.xy))"],
].reduce((s, [a, b]) => swap(s, a, b), TREE_VERT);
/** Ngoài tầm tấm bóng đổ: coi như nắng đều, bớt nhẹ cho khớp cây gần vốn che bóng nhau. */
const frag = [
  ["flat varying vec3 vKind;", "flat varying vec3 vKind;\nflat varying vec3 vTone;"],
  LEAF_TINT,
  ["  gl_FragColor = vec4(haze(lit, vWorld), clamp(a", `${LEAF_FAR_GLSL}  gl_FragColor = vec4(haze(lit, vWorld), clamp(a`],
  ["float sh = shade(p + n * 0.3);", "float sh = 0.82;"],
  ["  // Nắng xuyên lá", "  lit += col * vec3(0.92, 1.0, 0.78) * leaf * 0.72;\n  // Nắng xuyên lá"],
].reduce((s, [a, b]) => swap(s, a, b), TREE_FRAG);

export function farTreeMaterial(uniforms: Record<string, IUniform>) {
  const m = new ShaderMaterial({ vertexShader: vert, fragmentShader: frag, uniforms, side: DoubleSide });
  m.alphaToCoverage = true;
  Object.assign(m, { blending: CustomBlending, blendSrc: OneFactor, blendDst: ZeroFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor });
  return m;
}

const CARD = new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 1, 0]), 3);

export type Grove = { geometry: InstancedBufferGeometry; n: number; share: number };

/** Dựng cây của ô z14 (x, y) từ ảnh bề mặt. `side`: cạnh ô (m); `z`: độ cao tại vị trí 0–1 trong ô. */
export async function plantTile(x: number, y: number, surf: ArrayLike<number>, side: number, lat: number, z: (fx: number, fy: number) => number, alive: () => boolean, moving: () => boolean): Promise<Grove | null> {
  const area = (side / 256) ** 2;
  const counts = new Float32Array(65536);
  let total = 0;
  const breathe = async () => {
    while (alive() && performance.now() >= until) await nextTurn(moving() ? SLICE_MS.moving : SLICE_MS.still);
  };
  await breathe();
  for (let r = 0; r < 256; r++) {
    for (let c = 0; c < 256; c++) {
      const s = surfaceAt(surf, c, r);
      if (s.land !== LAND.water) total += counts[r * 256 + c] = canopy(s.cover, s.height, area).count;
    }
    await breathe();
    if (!alive()) return null;
  }
  if (total < 1) return null;
  const share = Math.min(CAP / total, 1);
  const rows: [number, number[]][] = [];
  for (let r = 0; r < 256; r++) {
    for (let c = 0; c < 256; c++) {
      const count = counts[r * 256 + c];
      if (!count) continue;
      const s = surfaceAt(surf, c, r);
      sprouts(x * SUB + Math.floor(c / PX), y * SUB + Math.floor(r / PX), c % PX, r % PX, count, (t) => {
        const rank = thinRank(Math.min(t.s, 0.98));
        if (rank > share) return;
        const [fx, fy] = [(c + t.fx) / 256, (r + t.fy) / 256];
        const ground = z(fx, fy);
        const [kind, wide, high] = treeShape(t, s.height, canopy(s.cover, s.height, area).radius, palmShare(lat, ground, s.land, s.belt), s.belt);
        rows.push([rank, [(fx - 0.5) * side, (0.5 - fy) * side, ground, kind, wide, high, t.size * 6.28, share]]);
      });
    }
    await breathe();
    if (!alive()) return null;
  }
  // Cây ở lại lâu nhất đứng đầu: ô ở xa chỉ cần vẽ phần đầu của danh sách.
  rows.sort((a, b) => a[0] - b[0]);
  const at = new Float32Array(rows.length * 4);
  const shape = new Float32Array(rows.length * 4);
  rows.forEach(([, v], i) => {
    at.set(v.slice(0, 4), i * 4);
    shape.set(v.slice(4), i * 4);
  });
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute("position", CARD);
  geometry.setAttribute("aAt", new InstancedBufferAttribute(at, 4));
  geometry.setAttribute("aShape", new InstancedBufferAttribute(shape, 4));
  geometry.instanceCount = rows.length;
  return { geometry, n: rows.length, share };
}

/** Số cây cần vẽ của một ô khi điểm gần mắt nhất của nó cách `near` mét. */
export const treesToDraw = (g: Pick<Grove, "n" | "share">, near: number) => {
  if (near > MELT_M[1]) return 0;
  const d = Math.max(near, 1);
  return Math.ceil(g.n * Math.min(Math.min(Math.max((THIN_M / d) * Math.min(SPARSE_M / d, 1), FLOOR), 1) / g.share, 1));
};
