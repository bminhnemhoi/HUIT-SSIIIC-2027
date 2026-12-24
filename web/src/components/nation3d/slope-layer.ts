/**
 * Sườn núi: vân đá, đất, cỏ chiếu theo ba trục trên đúng lưới tam giác MapLibre đang vẽ, nên không đổi độ cao đo được. Chỗ thoải để
 * nguyên ảnh vệ tinh; càng dốc và càng gần thì vân càng rõ. Màu gốc lấy theo ảnh tại chỗ (tone-map.ts); mảng ảnh đen thì được thay.
 * Ruộng bậc thang: bậc đi theo đường đồng mức của chính sườn đó, chỉ nơi bản đồ đất ghi là ruộng.
 */
import { BufferAttribute, Camera, CustomBlending, DataArrayTexture, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, OneMinusSrcAlphaFactor, RepeatWrapping, RGBAFormat, Scene, ShaderMaterial, SrcAlphaFactor, Vector3, Vector4, type IUniform, type WebGLRenderer } from "three";
import { COMMON, DEPTH_VERT } from "../province3d/shaders";
import { SHADE } from "../province3d/shade";
import { GROUND_GLSL, type Frame, type GroundMap } from "./ground-map";
import { CANOPY_LIT } from "./near-tiles";
import { EARTH_M } from "./tiles";
import { TONE_GLSL, type ToneMap } from "./tone-map";

const URL = "/geo3d/vat-lieu";
const SIDE = 512;
/** Thứ tự lớp trong da.webp, xem data/tools/build_da_3d.py. */
export const ROCK = { face: 0, lime: 1, cliff: 2, grass: 3 } as const;
/** Số đoạn trên một cạnh ô mặt đất của MapLibre. */
const MESH = 128;
const MAX_TILES = 120;
/** Quá mức này (m) thì trả hẳn lại ảnh vệ tinh và bóng núi. */
export const SLOPE_MELT_M = [26000, 42000] as const;

/** Đi xa mốc hơn mức này (m) mới dời mốc: vân đá neo theo mốc nên không trôi khi kéo bản đồ. */
const ANCHOR_M = 25000;

export const NOISE = /* glsl */ `
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
`;

/** Phần sườn dốc che ảnh vệ tinh tại một điểm. Tấm đất nhìn gần cũng gọi hàm này để nhường chỗ, nên hai bên khớp nhau. */
export const SLOPE_GLSL = /* glsl */ `
${GROUND_GLSL}
${TONE_GLSL}
// Pháp tuyến của mặt đang vẽ. Bước rộng cỡ số đo gốc để không lộ từng mặt tam giác.
vec3 slopeNormal(vec2 p, float z, float e) {
  return normalize(vec3(groundAt(p - vec2(e, 0.0), z) - groundAt(p + vec2(e, 0.0), z), groundAt(p - vec2(0.0, e), z) - groundAt(p + vec2(0.0, e), z), 2.0 * e));
}
// Ruộng trên sườn: 14 đến 37 độ thì làm bậc; chỉ vùng núi phía Bắc.
float terraceAt(vec4 land, float up, float z) {
  return smoothstep(0.35, 0.7, land.r) * smoothstep(0.995, 0.975, up) * smoothstep(0.76, 0.84, up) * smoothstep(250.0, 420.0, z) * step(20.5, uToneAt.w);
}
float badPhoto(vec4 tone) { return max(1.0 - smoothstep(0.1, 0.5, tone.a), smoothstep(0.20, 0.11, dot(tone.rgb, vec3(0.30, 0.59, 0.11)))); }
// Thêm mây mỏng: đất rừng, đất cỏ mà ảnh sáng và xám đều thì không phải màu đất.
float lostPhoto(vec4 tone, vec4 land) {
  float l = dot(tone.rgb, vec3(0.30, 0.59, 0.11)), span = max(tone.r, max(tone.g, tone.b)) - min(tone.r, min(tone.g, tone.b));
  return max(badPhoto(tone), smoothstep(0.38, 0.50, l) * smoothstep(0.15, 0.08, span) * (1.0 - max(land.r, max(land.g, land.a))));
}
float slopeCover(float up, vec4 tone, vec4 land) {
  float steep = smoothstep(0.93, 0.79, up);
  // Ảnh đen, mây hay bóng núi quá tối: không có gì để giữ, che cả chỗ thoải và đất rừng bằng phẳng.
  float lost = lostPhoto(tone, land) * max(smoothstep(0.985, 0.95, up), smoothstep(0.4, 0.8, land.b));
  // Đất rừng nhận màu tán, nhất là nơi ảnh ngả lam: cây đứng trên nền cùng tông thì không thành đốm.
  float wild = 1.0 - max(land.r, max(land.g, land.a)), blue = blueCast(tone, land);
  float wood = max(smoothstep(0.35, 0.75, land.b) * mix(0.42, 0.94, blue), wild * blue * 0.92);
  return max(steep, max(lost, wood)) * (1.0 - land.a) * (1.0 - land.g * 0.7);
}
`;

/** Màu đá theo ba trục. Vách trên sườn và gờ đá Blender (rocks.ts) dùng chung nên liền một màu. */
export const STONE_GLSL = /* glsl */ `
uniform sampler2DArray uRock;
uniform sampler2DArray uRockN;
vec3 axes(vec3 n) {
  vec3 w = pow(abs(n), vec3(4.0));
  return w / (w.x + w.y + w.z);
}
vec3 three(sampler2DArray map, vec3 p, float size, float layer, vec3 w) {
  return texture(map, vec3(p.yz / size, layer)).rgb * w.x + texture(map, vec3(p.xz / size, layer)).rgb * w.y + texture(map, vec3(p.xy / size, layer)).rgb * w.z;
}
vec3 bend(vec3 n, vec3 t, vec3 w, float k) {
  vec2 q = (t.rb * 2.0 - 1.0) * k;
  return normalize(n + vec3(q.x * w.y + q.x * w.z, q.x * w.x + q.y * w.z, q.y * (w.x + w.y)));
}
// here: màu ảnh tại chỗ; f1, f2: vân lớn và vân nhỏ còn thấy được bao nhiêu.
vec3 stoneAt(vec3 at, vec3 w, vec3 here, float f1, float f2) {
  // Hai cỡ vân xen nhau theo nhiễu: mắt không nhận ra ảnh lặp thành cột.
  float pick = smoothstep(0.35, 0.65, vnoise(vec2(at.x + at.y, at.z * 1.7) / 47.0));
  vec3 cliff = mix(three(uRock, at, 58.0, ${ROCK.cliff}.0, w), three(uRock, at * vec3(1.0, 1.0, 0.8) + 23.0, 97.0, ${ROCK.lime}.0, w), pick);
  vec3 stone = mix(vec3(dot(here, vec3(0.30, 0.59, 0.11))), here, 0.35) * 0.45 + vec3(0.205, 0.200, 0.188);
  return stone * mix(vec3(1.0), cliff * 2.0, 0.85 * f1) * mix(vec3(1.0), three(uRock, at, 11.0, ${ROCK.face}.0, w) * 2.0, 0.9 * f2);
}
`;

const VERT = /* glsl */ `
${DEPTH_VERT}
${GROUND_GLSL}
attribute vec3 aTile; // góc tây bắc, cạnh ô (m)
varying vec3 vWorld;
void main() {
  vec2 p = aTile.xy + vec2(position.x, -position.y) * aTile.z;
  float z = groundAt(p, -9000.0);
  vWorld = vec3(p, z);
  gl_Position = z < -8000.0 ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(vWorld);
}`;

const FRAG = /* glsl */ `
precision highp float;
precision highp sampler2DArray;
${COMMON}
${NOISE}
${SHADE}
${SLOPE_GLSL}
${STONE_GLSL}
uniform vec4 uToNear; // sang hệ mét của lớp nhìn gần, để đọc bóng đổ
varying vec3 vWorld;
// Bụi cây thấp, mỗi ô một bụi tròn: xy là hướng nghiêng của tán, z là độ nhô (0 ở kẽ giữa các bụi).
vec3 shrub(vec2 p, float size, float full) {
  vec2 q = p / size, base = floor(q - 0.5);
  vec3 best = vec3(0.0);
  for (int k = 0; k < 4; k++) {
    vec2 c = base + vec2(float(k & 1), float(k >> 1));
    float h1 = hash(c), h2 = hash(c + 57.3);
    vec2 e = (q - c - 0.5 - (vec2(h1, h2) - 0.5) * 0.5) / (0.24 + 0.41 * fract(h1 * 7.9));
    float up = 1.0 - dot(e, e);
    if (up > best.z && fract(h2 * 9.7) < full) best = vec3(e, up);
  }
  return vec3(best.xy, sqrt(best.z));
}
void main() {
  float d = length(uEye - vWorld);
  float melt = smoothstep(${SLOPE_MELT_M[1]}.0, ${SLOPE_MELT_M[0]}.0, d);
  if (melt < 0.01) discard;
  vec2 p = vWorld.xy;
  float px = length(fwidth(vWorld));
  vec4 tone = texture2D(uTone, toneUv(p)), land = texture2D(uLand, toneUv(p));
  // Mắt lưới của MapLibre rộng khoảng 17 m: bước nhỏ hơn sẽ lộ từng cột tam giác trên vách.
  vec3 n = slopeNormal(p, vWorld.z, clamp(px, 17.0, 40.0));
  // Ruộng: ảnh vệ tinh bên dưới đã có bờ ruộng thật, ở đây chỉ dựng thêm bờ đất khi mỗi bậc rộng quá năm điểm ảnh.
  float high = mix(1.3, 2.1, vnoise(p / 260.0)), fw = max(fwidth(vWorld.z) / high, 0.0001);
  float known = toneOn(p), field = terraceAt(land, n.z, vWorld.z) * known, step1 = field * smoothstep(0.20, 0.09, fw);
  float cover = slopeCover(n.z, tone, land) * (1.0 - field) * melt * known;
  if (max(cover, step1) < 0.01) discard;
  vec3 w = axes(n);
  vec3 wild = wildTone(vWorld.z);
  vec3 here = mix(tone.rgb, wild, badPhoto(tone));
  // Khe rãnh nước chảy: sọc dọc sườn, hai cỡ, mờ dần khi nhỏ hơn một điểm ảnh.
  float big = vnoise(p / 90.0) * 0.6 + vnoise(p / 31.0) * 0.4;
  vec2 along = vec2(w.x, w.y) / max(w.x + w.y, 0.001);
  // Uốn theo nhiễu để khe ngoằn ngoèo và nhập vào nhau, không thẳng hàng như sọc mưa.
  vec2 bent = p + (vec2(vnoise(vWorld.yz / 37.0), vnoise(vWorld.xz / 37.0)) - 0.5) * 34.0;
  float g1 = vnoise(vec2(bent.y / 17.0, vWorld.z / 60.0)) * along.x + vnoise(vec2(bent.x / 17.0, vWorld.z / 60.0)) * along.y;
  float g2 = vnoise(vec2(bent.y / 5.3, vWorld.z / 21.0)) * along.x + vnoise(vec2(bent.x / 5.3, vWorld.z / 21.0)) * along.y;
  float f1 = clamp(1.5 - px / 9.0, 0.0, 1.0), f2 = clamp(1.5 - px / 2.6, 0.0, 1.0), f3 = clamp(1.5 - px / 0.5, 0.0, 1.0);
  float gully = (abs(g1 - 0.5) * 2.0 - 0.5) * f1 * 0.42 + (abs(g2 - 0.5) * 2.0 - 0.5) * f2 * 0.4;
  float steep = 1.0 - n.z;
  gully *= smoothstep(0.08, 0.3, steep);
  // Đá lộ ở chỗ rất dốc; ngoài vùng đá vôi, sườn có rừng phải gần dựng đứng mới lộ; còn lại là cỏ, bụi bám sườn.
  float lime = textureLod(uToneOn, toneUv(p), 0.0).g;
  float bare = smoothstep(0.24, 0.46, steep + (big - 0.5) * 0.22 - gully * 0.10 - land.b * mix(0.30, 0.08, lime) + lime * 0.09 - 0.04);
  // Cây bụi bám khe và gờ đá: vách thật loang xanh, không trơn một mảng từ trên xuống.
  vec2 wall = vec2(w.x > w.y ? p.y : p.x, vWorld.z);
  float ledge = vnoise(wall / vec2(26.0, 11.0)) * 0.55 + vnoise(wall / vec2(8.0, 5.0) + 31.0) * 0.3 + vnoise(bent / 21.0) * 0.15 - gully * 0.22;
  float cling = smoothstep(0.50, 0.62, ledge) * lime * f1;
  bare *= 1.0 - 0.80 * cling;
  float soil = smoothstep(0.62, 0.80, big + gully * 0.35) * (1.0 - land.b * 0.8) * (1.0 - bare);
  vec3 turf = three(uRock, vWorld, 17.0, ${ROCK.grass}.0, w);
  vec3 stone = stoneAt(vWorld, w, here, f1, f2);
  // Đất dưới tán rừng nằm trong bóng cây: sáng như bãi cỏ thì sườn loang trắng giữa rừng.
  vec3 grass = leafTone(p, vWorld.z) * mix(1.0, 0.94, land.b) * mix(vec3(1.0), vec3(dot(turf, vec3(0.667))), 0.7 * f2) * (0.86 + 0.28 * vnoise(p / 6.0) * f2 + 0.14 * (1.0 - f2));
  // Bụi và tán thấp: nơi không có số liệu cây (ngoài biên giới, sườn trống) cũng không trơn như nhựa.
  grass *= 1.0 + ((vnoise(p / 27.0) - 0.5) * 0.42 + (vnoise(p / 9.0) - 0.5) * 0.46 * (1.0 - 0.6 * f2)) * f1;
  // Sườn trống không có cây che bớt nắng thì cỏ dễ xanh gắt: bớt sắc.
  grass = mix(grass, vec3(dot(grass, vec3(0.30, 0.59, 0.11))), 0.18 - 0.10 * land.b);
  float wildly = f2 * (1.0 - bare) * (1.0 - soil) * (1.0 - 0.7 * land.r);
  vec3 leafy = vec3(0.0);
  if (wildly > 0.02) {
    // Hai cỡ xoay lệch nhau và uốn theo nhiễu để không lộ hàng lối.
    float cliffy = smoothstep(0.20, 0.36, steep);
    float full = 0.30 + 0.85 * vnoise(p / 43.0);
    vec2 sway = p + (vec2(vnoise(p / 11.0), vnoise(p / 11.0 + 70.0)) - 0.5) * 9.0;
    vec3 s1 = shrub(mat2(0.80, 0.60, -0.60, 0.80) * sway, 6.7, full), s2 = shrub(mat2(0.28, -0.96, 0.96, 0.28) * sway, 3.1, full);
    s1.xy = mat2(0.80, -0.60, 0.60, 0.80) * s1.xy;
    s2.xy = mat2(0.28, 0.96, -0.96, 0.28) * s2.xy;
    leafy = s1.z > s2.z * 0.6 ? s1 : s2 * vec3(1.0, 1.0, 0.6);
    // Trên vách, bụi chiếu theo mặt đứng.
    if (cliffy > 0.01) leafy = mix(leafy, shrub(wall + (vec2(vnoise(wall / 7.0), vnoise(wall / 7.0 + 40.0)) - 0.5) * 6.0, 4.3, 0.95), cliffy);
    grass *= mix(1.0, 0.76 + 0.36 * leafy.z, wildly);
  }
  vec3 dirt = mix(vec3(0.40, 0.33, 0.25), here, 0.4) * mix(vec3(1.0), turf * 2.0, 0.6 * f2);
  vec3 col = mix(mix(grass, dirt, soil), stone, bare);
  col *= 1.0 + gully * mix(0.55, 0.30, wildly);
  vec3 m = bend(n, three(uRockN, vWorld, 58.0, ${ROCK.cliff}.0, w), w, 0.75 * f1 * bare);
  m = bend(m, three(uRockN, vWorld, 11.0, ${ROCK.face}.0, w), w, 0.8 * f2 * mix(0.35, 1.0, bare));
  m = normalize(m + vec3(leafy.xy * 0.42, 0.0) * wildly);
  vec3 q = vec3((p - uToNear.xy) * uToNear.z, vWorld.z);
  // Nắng xiên sát mặt thì bóng cây kéo thành vệt dài: cho tan bớt.
  float sh = mix(0.75, mix(0.35, 1.0, shade(q + n * 0.6)), smoothstep(0.08, 0.40, dot(n, uSun)));
  vec3 lit = sunlit(col, m, sh, 1.18 - max(-gully, 0.0) * 0.5);
  // Sườn khuất nắng vẫn nhận ánh trời và ánh hắt từ sườn đối diện.
  lit = max(lit, col * (0.80 + 0.10 * m.z));
  // Xa thì nền rừng về đúng độ sáng của tán cây xa.
  lit = mix(lit, grass * ${CANOPY_LIT} * reliefOf(-dot(n.xy, normalize(uSun.xy)) / max(n.z, 0.2)), 0.75 * max(land.b, blueCast(tone, land)) * (1.0 - bare) * (1.0 - soil) * smoothstep(700.0, 3600.0, d));
  // Chỗ thoải hơn thì còn thấy ảnh vệ tinh bên dưới; xa thì nhường nhiều hơn.
  float a = cover * mix(mix(0.62, 0.80, smoothstep(24000.0, 9000.0, d)), 0.97, max(smoothstep(5200.0, 1800.0, d), lostPhoto(tone, land)));
  if (step1 > 0.01) {
    float f = fract(vWorld.z / high + (vnoise(p / 23.0) - 0.5) * 0.5);
    float bank = smoothstep(0.24 + fw, 0.24 - fw, f) * smoothstep(0.0, fw, f), lip = smoothstep(0.24, 0.32, f) * smoothstep(0.46, 0.34, f);
    float b = step1 * melt * (bank * 0.52 + lip * 0.20);
    lit = mix(lit, mix(here * vec3(0.52, 0.50, 0.40), here * 1.25 + 0.05, lip), b / max(a + b, 0.001));
    a = max(a, b);
  }
  gl_FragColor = vec4(haze(lit, vWorld), a);
}`;

const grid = () => {
  const g = new InstancedBufferGeometry();
  const pos = new Float32Array((MESH + 1) ** 2 * 3);
  for (let j = 0, k = 0; j <= MESH; j++) for (let i = 0; i <= MESH; i++, k += 3) pos.set([i / MESH, j / MESH, 0], k);
  const index = new Uint16Array(MESH * MESH * 6);
  // Chia ô theo đường chéo tây bắc – đông nam, đúng như lưới của MapLibre.
  for (let j = 0, k = 0; j < MESH; j++)
    for (let i = 0; i < MESH; i++, k += 6) {
      const a = j * (MESH + 1) + i;
      index.set([a, a + MESH + 1, a + MESH + 2, a, a + MESH + 2, a + 1], k);
    }
  g.setAttribute("position", new BufferAttribute(pos, 3));
  g.setIndex(new BufferAttribute(index, 1));
  return g;
};

const flat = (v: number[]) => {
  const t = new DataArrayTexture(new Uint8Array(Array.from({ length: 4 }, () => v).flat()), 1, 1, 4);
  t.needsUpdate = true;
  return t;
};
async function layers(name: string, signal: AbortSignal) {
  const r = await fetch(`${URL}/${name}`, { signal });
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const g = new OffscreenCanvas(SIDE, SIDE * 4).getContext("2d", { willReadFrequently: true })!;
  g.drawImage(bmp, 0, 0);
  bmp.close();
  const t = new DataArrayTexture(new Uint8Array(g.getImageData(0, 0, SIDE, SIDE * 4).data.buffer), SIDE, SIDE, 4);
  t.format = RGBAFormat;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** `shared`: uniform bóng đổ và nắng của lớp nhìn gần. */
export function createSlopeLayer(ground: GroundMap, shared: Record<string, IUniform>, tone: ToneMap, repaint: () => void) {
  const abort = new AbortController();
  const u: Record<string, IUniform> = {
    ...shared,
    ...tone.uniforms,
    ...ground.maps,
    ...ground.at(),
    uToneAt: { value: new Vector4() },
    uEye: { value: new Vector3() },
    uFogFar: { value: 30000 },
    uToNear: { value: new Vector4(0, 0, 1, 0) },
    uRock: { value: flat([128, 128, 128, 255]) },
    uRockN: { value: flat([128, 128, 128, 255]) },
  };
  const mat = new ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: u, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: SrcAlphaFactor, blendDst: OneMinusSrcAlphaFactor });
  const geo = grid();
  const at = new InstancedBufferAttribute(new Float32Array(MAX_TILES * 3), 3);
  at.setUsage(DynamicDrawUsage);
  geo.setAttribute("aTile", at);
  geo.instanceCount = 0;
  const mesh = new Mesh(geo, mat);
  mesh.frustumCulled = false;
  const scene = new Scene();
  scene.add(mesh);
  const camera = new Camera();
  camera.matrixAutoUpdate = false;
  const m = new Matrix4();
  const eye4 = new Vector4();
  let state: "not" | "building" | "done" = "not";
  let c: Frame = { x: NaN, y: NaN, unit: 1 };
  Promise.all([layers("da.webp", abort.signal), layers("da-n.webp", abort.signal)])
    .then(([a, b]) => {
      for (const [k, t] of [["uRock", a], ["uRockN", b]] as const) {
        (u[k].value as DataArrayTexture).dispose();
        u[k].value = t;
      }
      repaint();
    })
    .catch((e: unknown) => void (abort.signal.aborted || console.warn("Không nạp được vân đá, sườn núi dùng màu trơn:", e)));

  return {
    /** Vân đá, để gờ đá dùng chung. */
    rock: { uRock: u.uRock, uRockN: u.uRockN } as Record<string, IUniform>,
    /** `mid`: tâm nhìn theo Mercator; `near`: gốc và đơn vị của lớp nhìn gần. Gọi mỗi khung hình trước `render`. */
    update(renderer: WebGLRenderer, main: ArrayLike<number>, mid: { x: number; y: number }, up: number, near: Frame) {
      if (!(Math.hypot(mid.x - c.x, mid.y - c.y) / c.unit < ANCHOR_M)) c = { x: mid.x, y: mid.y, unit: 1 / (2 * Math.PI * EARTH_M * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - 2 * mid.y))))) };
      tone.place(u.uToneAt.value as Vector4, c);
      if (state === "not") {
        state = "building";
        const done = () => {
          state = "done";
          repaint();
        };
        renderer.compileAsync(scene, new Camera()).then(done, done);
      }
      camera.projectionMatrix.fromArray(main as number[]).multiply(m.makeTranslation(c.x, c.y, 0)).multiply(m.makeScale(c.unit, -c.unit, up));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      const eye = u.uEye.value as Vector3;
      eye.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      u.uFogFar.value = Math.max(26000, eye.z * 7);
      ground.place(u, c);
      (u.uToNear.value as Vector4).set((near.x - c.x) / c.unit, (c.y - near.y) / c.unit, c.unit / near.unit, 0);
      let n = 0;
      for (const [z, x, y] of ground.tiles()) {
        const size = 1 / 2 ** z / c.unit;
        const [left, top] = [(x / 2 ** z - c.x) / c.unit, (c.y - y / 2 ** z) / c.unit];
        const [dx, dy] = [Math.max(left - eye.x, eye.x - left - size, 0), Math.max(top - size - eye.y, eye.y - top, 0)];
        if (n < MAX_TILES && Math.hypot(dx, dy) < SLOPE_MELT_M[1]) at.setXYZ(n++, left, top, size);
      }
      geo.instanceCount = n;
      at.needsUpdate = true;
    },
    render(renderer: WebGLRenderer) {
      if (state === "done" && geo.instanceCount) renderer.render(scene, camera);
    },
    dispose() {
      abort.abort();
      geo.dispose();
      mat.dispose();
      for (const k of ["uRock", "uRockN"]) (u[k].value as DataArrayTexture).dispose();
    },
  };
}
