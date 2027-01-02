/**
 * Lớp tùy biến MapLibre vẽ nhà, bóng đổ, mặt nước và cột sáng bằng three.js, chung bộ đệm độ sâu với địa hình.
 * Nhà chia mảng 1,2 km: mảng ngoài tầm nhìn bỏ qua, mảng xa không vẽ bóng; chi tiết cửa và mái tôn tan dần theo khoảng
 * cách ngay trong shader nên không có cú "bật" khi lại gần.
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import {
  BufferAttribute,
  BufferGeometry,
  Camera,
  Color,
  DataTexture,
  DataUtils,
  DoubleSide,
  Frustum,
  HalfFloatType,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LessDepth,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  NormalBlending,
  RGBAFormat,
  RGFormat,
  RedFormat,
  Scene,
  ShaderMaterial,
  Sphere,
  Vector3,
  Vector4,
  WebGLRenderer,
  AdditiveBlending,
} from "three";
import { CLASS_DEPTH_M, EARTH_M, type World3D } from "./data";
import { createDetailLayer } from "./detail-layer";
import { createGauge } from "./gauge-mesh";
import { createMaterials } from "./materials";
import { createMover } from "./mover";
import { DEPTH_TONE, ROUTE_TONE, SKY, SUN } from "./palette";
import { createRoofImagery } from "./roof-imagery";
import { BEAM_FRAG, BEAM_VERT, HOUSE_FRAG, HOUSE_VERT, ROUTE_FRAG, ROUTE_VERT, SEA_FRAG, SEA_VERT, SHADOW_FRAG, SHADOW_VERT, WATER_FRAG, WATER_VERT } from "./shaders";

const CHUNK_M = 1200;
const SHADOW_FAR_M = 4200;

/** `safe`, `short`: tuyến dựng sẵn của phường. `house`: tuyến tới nhà đang chọn. `area`: viền vùng khoanh tay. */
export type RouteKey = "safe" | "short" | "house" | "area";
export type Beam = { lngLat: [number, number]; color: string; strength: number };

export type WorldLayer = CustomLayerInterface & {
  setTime: (t: number) => void;
  /** Giả định nước lên thêm bao nhiêu mét. */
  setRise: (m: number) => void;
  /** Đặt tuyến tới nhà đang chọn (mét cục bộ); null để bỏ. */
  setHouseRoute: (pts: [number, number][] | null) => void;
  /** Viền vùng khoanh (mét cục bộ, tự khép kín); null để bỏ. */
  setArea: (pts: [number, number][] | null) => void;
  /** Tô các đoạn đường không qua được; null để bỏ. */
  setBlocked: (lines: [number, number][][] | null) => void;
  /** Tuyến của phương án điều động (mét cục bộ), vẽ nổi trên nhà và cây; mảng rỗng để bỏ. */
  setPlanLines: (lines: { points: [number, number][]; color: string; stroke: "solid" | "long" | "short" }[]) => void;
  /** Chia đôi màn để so hai ngày: trái là ngày `a`, phải là ngày `b`, vạch ở phần `x` (0–1) bề ngang. */
  setSplit: (s: { a: number; b: number; x: number } | null) => void;
  /** Đặt xe hoặc xuồng tại phần `v` của tuyến; null để ẩn. */
  setMover: (key: RouteKey, v: number | null) => void;
  /** 0 nhà chìm trong đất, 1 nhà đủ cao. */
  setGrow: (v: number) => void;
  setWaterAlpha: (v: number) => void;
  /** Bật tắt trận lũ 11/2025: mặt nước, màu nhà ngập và cây chìm. */
  setFlood: (on: boolean) => void;
  setSelected: (i: number) => void;
  /** Khoảng mực nước (m) vẽ lên nhà đang chọn và thước đo; `strength` 0–1 là mức hiện, nhà xung quanh nhạt theo. */
  setGauge: (lo: number, hi: number, strength: number) => void;
  /** Hướng nhìn (độ) để thấy mặt tiền của căn nhà. */
  bearingTo: (i: number) => number;
  setBeams: (beams: Beam[], height?: number) => void;
  /** Hiện tuyến tới phần `v` (0–1) chiều dài; 0 là ẩn. */
  setRoute: (key: RouteKey, v: number) => void;
  /** Điểm trên tuyến tại phần `v`, để đặt dấu đội đang đi. */
  routePoint: (key: RouteKey, v: number) => [number, number];
  setMotion: (on: boolean) => void;
  setShadows: (on: boolean) => void;
  /** Bật tắt phần dựng chi tiết khi lại gần. */
  setClose: (on: boolean) => void;
  toLocal: (lngLat: [number, number]) => [number, number];
  toLngLat: (x: number, y: number) => [number, number];
  /** Cao độ mặt đất đã phóng cao (m) tại một điểm cục bộ. */
  groundAt: (x: number, y: number) => number;
  stats: () => { calls: number; triangles: number; houses: number; flora: number; wood: number; prepared: number };
};

export const WORLD_LAYER_ID = "toan-canh-3d";

function houseTemplate() {
  const p: number[] = [];
  const n: number[] = [];
  const part: number[] = [];
  const tri = (a: number[], b: number[], c: number[], nn: number[], k: number) => {
    p.push(...a, ...b, ...c);
    n.push(...nn, ...nn, ...nn);
    part.push(k, k, k);
  };
  const quad = (a: number[], b: number[], c: number[], d: number[], nn: number[], k: number) => {
    tri(a, b, c, nn, k);
    tri(a, c, d, nn, k);
  };
  const h = 0.5;
  quad([-h, -h, 0], [h, -h, 0], [h, -h, 1], [-h, -h, 1], [0, -1, 0], 0);
  quad([h, h, 0], [-h, h, 0], [-h, h, 1], [h, h, 1], [0, 1, 0], 0);
  quad([h, -h, 0], [h, h, 0], [h, h, 1], [h, -h, 1], [1, 0, 0], 0);
  quad([-h, h, 0], [-h, -h, 0], [-h, -h, 1], [-h, h, 1], [-1, 0, 0], 0);
  tri([h, -h, 1], [h, h, 1], [h, 0, 2], [1, 0, 0], 2);
  tri([-h, h, 1], [-h, -h, 1], [-h, 0, 2], [-1, 0, 0], 2);
  quad([-h, -h, 1], [h, -h, 1], [h, 0, 2], [-h, 0, 2], [0, -1, 1], 1);
  quad([h, h, 1], [-h, h, 1], [-h, 0, 2], [h, 0, 2], [0, 1, 1], 1);
  return { position: new BufferAttribute(new Float32Array(p), 3), normal: new BufferAttribute(new Float32Array(n), 3), part: new BufferAttribute(new Float32Array(part), 1) };
}

export function createWorldLayer(
  mercator: typeof import("maplibre-gl").MercatorCoordinate,
  world: World3D,
  hooks: { onError?: (e: unknown) => void; /** Máy vẽ bằng CPU: bỏ bóng đổ và phần dựng chi tiết ngay từ đầu. */ lite?: boolean; imageryUrl?: (z: number, x: number, y: number) => string } = {},
): WorldLayer {
  const { meta, houses: H, ground, water } = world;
  const [x0, y0, x1, y1] = meta.extent;
  const origin = mercator.fromLngLat(meta.origin, 0);
  // Mặt bằng theo đúng hệ của dữ liệu; chiều cao theo MapLibre để khớp với địa hình nền.
  const unit = 1 / (2 * Math.PI * EARTH_M * Math.cos((meta.origin[1] * Math.PI) / 180));
  const local = new Matrix4().makeTranslation(origin.x, origin.y, 0).scale(new Vector3(unit, -unit, origin.meterInMercatorCoordinateUnits()));

  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  let motion = true;
  let shadowsOn = true;
  const startedAt = performance.now();
  const camera = new Camera();
  const mvp = new Matrix4();
  const frustum = new Frustum();
  const eye = new Vector3();
  const eye4 = new Vector4();
  let drawn = { calls: 0, triangles: 0 };

  const [seaLeft, seaTop, seaSide] = meta.sea.box;
  const seaTex = new DataTexture(world.sea.rg as Uint8Array<ArrayBuffer>, world.sea.size, world.sea.size, RGFormat);
  seaTex.magFilter = LinearFilter;
  seaTex.minFilter = LinearMipmapLinearFilter;
  seaTex.generateMipmaps = true;
  seaTex.needsUpdate = true;
  const seaFarTex = new DataTexture(world.seaFar.r as Uint8Array<ArrayBuffer>, world.seaFar.size, world.seaFar.size, RedFormat);
  seaFarTex.magFilter = LinearFilter;
  seaFarTex.minFilter = LinearMipmapLinearFilter;
  seaFarTex.generateMipmaps = true;
  seaFarTex.needsUpdate = true;
  const u = {
    uSea: { value: seaTex },
    uSeaBox: { value: new Vector3(seaLeft, seaTop, 1 / seaSide) },
    uSeaFar: { value: seaFarTex },
    uSeaFarBox: { value: new Vector3(meta.sea.far[0], meta.sea.far[1], 1 / meta.sea.far[2]) },
    uEye: { value: eye },
    uSun: { value: new Vector3(...SUN).normalize() },
    uFog: { value: new Color().setStyle(SKY.fog, "srgb-linear") },
    uFogFar: { value: 30000 },
    uTime: { value: 0 },
    uRise: { value: 0 },
    uFlood: { value: 1 },
    uGrow: { value: 1 },
    uSelected: { value: -1 },
    uGauge: { value: new Vector3() },
    uTint: { value: new Color() },
    uClock: { value: 0 },
    uLift: { value: 0.35 },
    uWaterAlpha: { value: 1 },
    uDepth: { value: null as DataTexture | null },
    uBox: { value: new Vector4(x0, y1, 1 / (x1 - x0), water.width / water.height / (x1 - x0)) },
    uBeam: { value: 1 },
    uShallow: { value: new Color().setStyle(DEPTH_TONE.shallow, "srgb-linear") },
    uMid: { value: new Color().setStyle(DEPTH_TONE.mid, "srgb-linear") },
    uDeep: { value: new Color().setStyle(DEPTH_TONE.deep, "srgb-linear") },
  };

  const scene = new Scene();
  const roofs = createRoofImagery(hooks.imageryUrl ?? (() => ""), origin, unit, hooks.imageryUrl != null);
  const materials = createMaterials(() => map?.triggerRepaint());
  const [roofNear, roofWide] = roofs.levels;
  const roofUniforms = {
    uRoofNearMap: { value: roofNear.color },
    uRoofNearMask: { value: roofNear.mask },
    uRoofNear: { value: roofNear.place },
    uRoofNearAt: { value: roofNear.center },
    uRoofWideMap: { value: roofWide.color },
    uRoofWideMask: { value: roofWide.mask },
    uRoofWide: { value: roofWide.place },
    uRoofWideAt: { value: roofWide.center },
  };
  const step = water.width / ground.w;
  const px = (x1 - x0) / water.width;
  // Cao độ đúng trên mặt tam giác của lưới đất, để nhà, đường, cây không hụt hay lún.
  const groundAt = (x: number, y: number) => {
    const c = Math.min(Math.max(((x - x0) / px - 0.5) / step, 0), ground.w - 1.001);
    const r = Math.min(Math.max(((y1 - y) / px - 0.5) / step, 0), ground.h - 1.001);
    const k = Math.floor(r) * ground.w + Math.floor(c);
    const fx = c - Math.floor(c);
    const fy = r - Math.floor(r);
    const [a, b, d, e] = [ground.z[k], ground.z[k + 1], ground.z[k + ground.w], ground.z[k + ground.w + 1]];
    return fx + fy <= 1 ? a + (b - a) * fx + (d - a) * fy : e + (d - e) * (1 - fx) + (b - e) * (1 - fy);
  };
  const detail = createDetailLayer(world, u, roofs, roofUniforms, materials.uniforms, groundAt, () => map?.triggerRepaint());
  const near = detail.shared;
  scene.add(detail.scene);
  const mover = createMover(u, () => map?.triggerRepaint());
  scene.add(...mover.meshes);
  const gauge = createGauge(u);
  scene.add(gauge.mesh);
  const houseMat = new ShaderMaterial({ vertexShader: HOUSE_VERT, fragmentShader: HOUSE_FRAG, uniforms: { ...near, ...roofUniforms }, side: DoubleSide });
  const shadowMat = new ShaderMaterial({
    vertexShader: SHADOW_VERT,
    fragmentShader: SHADOW_FRAG,
    uniforms: near,
    transparent: true,
    side: DoubleSide,
    // Ghi độ sâu và chỉ nhận phần gần hơn hẳn: hai bóng chồng nhau không đậm gấp đôi.
    depthWrite: true,
    depthFunc: LessDepth,
  });

  // Gom nhà theo mảng.
  const buckets = new Map<string, number[]>();
  for (let i = 0; i < H.n; i++) {
    const k = `${Math.floor((H.x[i] - x0) / CHUNK_M)}:${Math.floor((H.y[i] - y0) / CHUNK_M)}`;
    const b = buckets.get(k);
    if (b) b.push(i);
    else buckets.set(k, [i]);
  }
  const tpl = houseTemplate();
  const chunks: { sphere: Sphere; house: Mesh; shadow: Mesh }[] = [];
  for (const ids of buckets.values()) {
    const g = new InstancedBufferGeometry();
    g.setAttribute("position", tpl.position);
    g.setAttribute("normal", tpl.normal);
    g.setAttribute("aPart", tpl.part);
    const pos = new Float32Array(ids.length * 3);
    const size = new Float32Array(ids.length * 4);
    const dep = new Float32Array(ids.length * 4);
    const spare = new Float32Array(ids.length * 3);
    const id = new Float32Array(ids.length);
    const ward = new Float32Array(ids.length);
    const c = new Vector3();
    ids.forEach((i, j) => {
      pos.set([H.x[i], H.y[i], H.ground[i]], j * 3);
      size.set([H.length[i], H.width[i], H.eave[i], H.angle[i]], j * 4);
      for (let d = 0; d < 3; d++) {
        dep[j * 4 + d] = CLASS_DEPTH_M[H.depth[d * H.n + i]];
        spare[j * 3 + d] = H.free[d * H.n + i];
      }
      dep[j * 4 + 3] = H.seed[i] / 255;
      id[j] = i;
      ward[j] = H.ward[i];
      c.add(new Vector3(H.x[i], H.y[i], H.ground[i]));
    });
    c.divideScalar(ids.length);
    g.setAttribute("aPos", new InstancedBufferAttribute(pos, 3));
    g.setAttribute("aSize", new InstancedBufferAttribute(size, 4));
    g.setAttribute("aDepth", new InstancedBufferAttribute(dep, 4));
    g.setAttribute("aFree", new InstancedBufferAttribute(spare, 3));
    g.setAttribute("aId", new InstancedBufferAttribute(id, 1));
    g.setAttribute("aWard", new InstancedBufferAttribute(ward, 1));
    g.instanceCount = ids.length;
    const house = new Mesh(g, houseMat);
    const shadow = new Mesh(g, shadowMat);
    house.frustumCulled = shadow.frustumCulled = false;
    house.renderOrder = 0;
    shadow.renderOrder = 2;
    chunks.push({ sphere: new Sphere(c, CHUNK_M), house, shadow });
    scene.add(house, shadow);
  }

  // Mặt nước: lưới theo nền đất, bỏ những ô khô cả ba ngày.
  const depthTex = new DataTexture(new Uint8Array(water.data.buffer), water.width, water.height, RGBAFormat);
  depthTex.magFilter = LinearFilter;
  depthTex.minFilter = LinearMipmapLinearFilter;
  depthTex.generateMipmaps = true;
  depthTex.needsUpdate = true;
  u.uDepth.value = depthTex;
  const vp = new Float32Array(ground.w * ground.h * 3);
  const vuv = new Float32Array(ground.w * ground.h * 2);
  const wetAt = new Uint8Array(ground.w * ground.h);
  for (let r = 0; r < ground.h; r++)
    for (let c = 0; c < ground.w; c++) {
      const k = r * ground.w + c;
      vp.set([x0 + (c * step + 0.5) * px, y1 - (r * step + 0.5) * px, ground.z[k]], k * 3);
      vuv.set([(c * step + 0.5) / water.width, (r * step + 0.5) / water.height], k * 2);
      for (let dr = 0; dr < step && !wetAt[k]; dr++)
        for (let dc = 0; dc < step; dc++) {
          const q = (Math.min(r * step + dr, water.height - 1) * water.width + Math.min(c * step + dc, water.width - 1)) * 4;
          if (water.data[q] | water.data[q + 1] | water.data[q + 2]) {
            wetAt[k] = 1;
            break;
          }
        }
    }
  // Vùng khô nhưng trũng có thể ngập khi giả định nước lên thêm, nên lưới nước phủ sẵn.
  for (let k = 0; k < wetAt.length; k++) if (world.free.some((f) => f[k] > -2.6)) wetAt[k] = 1;
  const freeHalf = new Uint16Array(ground.w * ground.h * 4);
  for (let k = 0; k < ground.w * ground.h; k++) for (let d = 0; d < 3; d++) freeHalf[k * 4 + d] = DataUtils.toHalfFloat(world.free[d][k]);
  const freeTex = new DataTexture(freeHalf, ground.w, ground.h, RGBAFormat, HalfFloatType);
  freeTex.magFilter = freeTex.minFilter = LinearFilter;
  freeTex.needsUpdate = true;
  const index: number[] = [];
  for (let r = 0; r < ground.h - 1; r++)
    for (let c = 0; c < ground.w - 1; c++) {
      const a = r * ground.w + c;
      const b = a + 1;
      const d = a + ground.w;
      if (wetAt[a] || wetAt[b] || wetAt[d] || wetAt[d + 1]) index.push(a, d, b, b, d, d + 1);
    }
  const waterGeo = new BufferGeometry();
  waterGeo.setAttribute("position", new BufferAttribute(vp, 3));
  waterGeo.setAttribute("uv", new BufferAttribute(vuv, 2));
  waterGeo.setIndex(index);
  const waterMat = new ShaderMaterial({
    vertexShader: WATER_VERT,
    fragmentShader: WATER_FRAG,
    uniforms: { ...near, uDepth: { value: depthTex }, uFree: { value: freeTex }, uFreeMap: { value: new Vector4(water.width, water.height, ground.w, ground.h) } },
    transparent: true,
    depthWrite: false,
    blending: NormalBlending,
    side: DoubleSide,
  });
  const waterMesh = new Mesh(waterGeo, waterMat);
  waterMesh.frustumCulled = false;
  waterMesh.renderOrder = 1;
  scene.add(waterMesh);

  // Chia lưới để phép kéo nhẹ về phía mắt đúng ở mọi chỗ, không bị nội suy qua cả tấm 40 km.
  const SEA_N = 160;
  const [farLeft, farTop, farSide] = meta.sea.far;
  const steps = (from: number, to: number, n: number) => Array.from({ length: n }, (_, i) => from + ((to - from) * i) / n);
  /** Khung gần chia mịn, phần ngoài tới mép khung xa chia thưa. */
  const lines = (a: number, b: number, c: number, d: number) => [...steps(a, b, 20), ...steps(b, c, SEA_N), ...steps(c, d, 20), d];
  const seaX = lines(farLeft, seaLeft, seaLeft + seaSide, farLeft + farSide);
  const seaY = lines(farTop, seaTop, seaTop - seaSide, farTop - farSide);
  const seaPos = new Float32Array(seaX.length * seaY.length * 3);
  const seaIndex: number[] = [];
  const w = seaX.length;
  for (let r = 0; r < seaY.length; r++)
    for (let c = 0; c < w; c++) {
      const k = r * w + c;
      seaPos.set([seaX[c], seaY[r], 0], k * 3);
      if (r < seaY.length - 1 && c < w - 1) seaIndex.push(k, k + w, k + 1, k + 1, k + w, k + w + 1);
    }
  const seaGeo = new BufferGeometry();
  seaGeo.setAttribute("position", new BufferAttribute(seaPos, 3));
  seaGeo.setIndex(seaIndex);
  const seaMat = new ShaderMaterial({
    vertexShader: SEA_VERT,
    fragmentShader: SEA_FRAG,
    uniforms: u,
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
  });
  const seaMesh = new Mesh(seaGeo, seaMat);
  seaMesh.frustumCulled = false;
  seaMesh.renderOrder = 0.5;
  scene.add(seaMesh);

  const beamGeo = new InstancedBufferGeometry();
  beamGeo.setAttribute("position", new BufferAttribute(new Float32Array([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0]), 3));
  beamGeo.instanceCount = 0;
  const beamMat = new ShaderMaterial({
    vertexShader: BEAM_VERT,
    fragmentShader: BEAM_FRAG,
    uniforms: u,
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    side: DoubleSide,
  });
  const beams = new Mesh(beamGeo, beamMat);
  beams.frustumCulled = false;
  beams.visible = false;
  beams.renderOrder = 3;
  scene.add(beams);

  const toLocal = ([lng, lat]: [number, number]): [number, number] => {
    const m = mercator.fromLngLat([lng, lat], 0);
    return [(m.x - origin.x) / unit, (origin.y - m.y) / unit];
  };
  const toLngLat = (x: number, y: number): [number, number] => {
    const l = new mercator(origin.x + x * unit, origin.y - y * unit, 0).toLngLat();
    return [l.lng, l.lat];
  };
  const waterAt = (x: number, y: number, day = 0) => {
    const c = Math.round((x - x0) / px - 0.5);
    const r = Math.round((y1 - y) / px - 0.5);
    if (c < 0 || r < 0 || c >= water.width || r >= water.height) return 0;
    return water.data[(r * water.width + c) * 4 + day] * 0.02;
  };
  /** Chia đoạn 30 m để dải bám địa hình và mặt nước. */
  const densify = (raw: [number, number][]) => {
    const pts: [number, number][] = [raw[0]];
    for (let i = 1; i < raw.length; i++) {
      const [ax, ay] = raw[i - 1];
      const [bx, by] = raw[i];
      const k = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 30));
      for (let j = 1; j <= k; j++) pts.push([ax + ((bx - ax) * j) / k, ay + ((by - ay) * j) / k]);
    }
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    return { pts, cum };
  };
  /** Dải nổi theo một hay nhiều đường gấp khúc; `along` chia cho `unitM` mét. */
  const ribbon = (lines: ReturnType<typeof densify>[], unitM: number) => {
    const count = lines.reduce((n, l) => n + l.pts.length, 0);
    const pos = new Float32Array(count * 6);
    const side = new Float32Array(count * 4);
    const along = new Float32Array(count * 2);
    const idx: number[] = [];
    let k = 0;
    for (const { pts, cum } of lines)
      pts.forEach(([x, y], i) => {
        const a = pts[Math.max(i - 1, 0)];
        const b = pts[Math.min(i + 1, pts.length - 1)];
        const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        const nx = -(b[1] - a[1]) / l;
        const ny = (b[0] - a[0]) / l;
        const z = groundAt(x, y) + waterAt(x, y);
        pos.set([x, y, z, x, y, z], k * 6);
        side.set([-nx, -ny, nx, ny], k * 4);
        along.set([cum[i] / unitM, cum[i] / unitM], k * 2);
        if (i) idx.push(k * 2 - 2, k * 2 - 1, k * 2, k * 2 - 1, k * 2 + 1, k * 2);
        k++;
      });
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(pos, 3));
    g.setAttribute("aSide", new BufferAttribute(side, 2));
    g.setAttribute("aAlong", new BufferAttribute(along, 1));
    g.setIndex(idx);
    return g;
  };
  const makeRoute = (key: RouteKey, raw: [number, number][]) => {
    const { pts, cum } = densify(raw);
    const total = cum[cum.length - 1];
    const g = ribbon([{ pts, cum }], total);
    const own = {
      uTone: { value: new Color().setStyle(ROUTE_TONE[key], "srgb-linear") },
      uDraw: { value: 0 },
      uLength: { value: total },
      uDashed: { value: key === "short" ? 1 : 0 },
    };
    const m = new ShaderMaterial({ vertexShader: ROUTE_VERT, fragmentShader: ROUTE_FRAG, uniforms: { ...u, ...own }, transparent: true, depthWrite: false, side: DoubleSide });
    const mesh = new Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.visible = false;
    mesh.renderOrder = 4;
    scene.add(mesh);
    const at = (v: number): [number, number] => {
      const s = Math.min(Math.max(v, 0), 1) * total;
      let i = 1;
      while (i < cum.length - 1 && cum[i] < s) i++;
      const f = (s - cum[i - 1]) / Math.max(cum[i] - cum[i - 1], 1e-6);
      return toLngLat(pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f);
    };
    /** Vị trí và hướng đi tại phần `v`. */
    const pose = (v: number) => {
      const s = Math.min(Math.max(v, 0), 1) * total;
      let i = 1;
      while (i < cum.length - 1 && cum[i] < s) i++;
      const [a, b] = [pts[i - 1], pts[i]];
      const f = (s - cum[i - 1]) / Math.max(cum[i] - cum[i - 1], 1e-6);
      return { x: a[0] + (b[0] - a[0]) * f, y: a[1] + (b[1] - a[1]) * f, angle: Math.atan2(b[1] - a[1], b[0] - a[0]) };
    };
    return { mesh, g, m, draw: own.uDraw, at, pose };
  };
  let riding: { key: RouteKey; v: number } | null = null;
  /** Đặt xe hoặc xuồng theo độ sâu đang vẽ: đúng ngày đang xem, cộng mức nước lên thêm ở chỗ vốn đã ngập, bằng 0 khi không vẽ trận lũ. */
  const placeMover = () => {
    if (!riding) return;
    const r = routes[riding.key];
    if (!r) return mover.hide();
    const p = r.pose(riding.v);
    const t = u.uTime.value;
    const day = Math.min(Math.floor(t), 1);
    let d = waterAt(p.x, p.y, day) * (1 - (t - day)) + waterAt(p.x, p.y, day + 1) * (t - day);
    if (d > 0.04) d += u.uRise.value;
    d *= u.uFlood.value;
    mover.place(p.x, p.y, groundAt(p.x, p.y) + d, p.angle, d > 0.5);
  };

  const set = <T,>(slot: { value: T }, v: T) => {
    if (slot.value === v) return;
    slot.value = v;
    map?.triggerRepaint();
  };

  type Route = ReturnType<typeof makeRoute>;
  const routes: Record<RouteKey, Route | null> = {
    safe: makeRoute("safe", meta.routes.safe.line.map(toLocal)),
    short: makeRoute("short", meta.routes.short.line.map(toLocal)),
    house: null,
    area: null,
  };
  let blocked: { mesh: Mesh; g: BufferGeometry; m: ShaderMaterial } | null = null;
  let planned: { mesh: Mesh; g: BufferGeometry; m: ShaderMaterial }[] = [];
  let split: { a: number; b: number; x: number } | null = null;
  const dropRoute = (r: { mesh: Mesh; g: BufferGeometry; m: ShaderMaterial } | null) => {
    if (!r) return;
    scene.remove(r.mesh);
    r.g.dispose();
    r.m.dispose();
  };
  let canvasSize = "";
  const slice = new Matrix4();
  /** Chỉ vẽ mảng nhà lọt vào dải màn hình từ `l` tới `r` (−1 mép trái, 1 mép phải). */
  const cull = (l: number, r: number) => {
    const k = 2 / (r - l);
    slice.set(k, 0, 0, (-k * (l + r)) / 2, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1).multiply(camera.projectionMatrix);
    frustum.setFromProjectionMatrix(slice);
    for (const c of chunks) {
      const seen = u.uGrow.value > 0.01 && frustum.intersectsSphere(c.sphere);
      c.house.visible = seen;
      c.shadow.visible = seen && shadowsOn && u.uGrow.value > 0.6 && eye.distanceTo(c.sphere.center) < SHADOW_FAR_M + CHUNK_M;
    }
    detail.cull(frustum, eye);
  };
  /** Mặt tiền của căn: hướng, khoảng cách từ tâm ra tới tường trước, và nửa bề ngang (m). */
  const front = (i: number) => {
    const angle = detail.facing(i);
    const long = Math.abs(Math.cos(angle - H.angle[i])) > 0.7;
    return { angle, reach: (long ? H.length[i] : H.width[i]) / 2, side: Math.min((long ? H.width[i] : H.length[i]) / 2, 6) + 0.6 };
  };

  return {
    id: WORLD_LAYER_ID,
    type: "custom",
    renderingMode: "3d",
    onAdd(m, gl) {
      map = m;
      try {
        renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl, antialias: true });
        renderer.autoClear = false;
        if (hooks.lite) {
          shadowsOn = false;
          detail.setShadows(false);
          detail.setClose(false);
        }
        depthTex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      } catch (e) {
        renderer = null;
        hooks.onError?.(e);
      }
    },
    render(_gl, o: CustomRenderMethodInput) {
      if (!renderer) return;
      mvp.fromArray(o.defaultProjectionData.mainMatrix as unknown as number[]);
      camera.projectionMatrix.multiplyMatrices(mvp, local);
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      // Vị trí mắt là điểm mà phép chiếu đưa về (0, 0, 1, 0).
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      eye.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      cull(-1, 1);
      // Nhìn từ trên cao thì không khí trong hơn, không để sương nhuộm mất màu nước.
      u.uFogFar.value = Math.max(30000, eye.z * 7);
      u.uLift.value = 0.3 + Math.max(eye.z, 0) * 0.0012;
      if (motion) u.uClock.value = ((performance.now() - startedAt) / 1000) % 3600;
      renderer.resetState();
      // Đổi cỡ màn hoặc hạ độ phân giải thì khung vẽ phải theo.
      const canvas = renderer.domElement;
      const size = `${canvas.width}x${canvas.height}`;
      if (canvasSize !== size) {
        canvasSize = size;
        renderer.setViewport(0, 0, canvas.width, canvas.height);
      }
      let busy = false;
      if (map) {
        const c = map.getCenter();
        if (hooks.imageryUrl) busy = roofs.update(renderer, mercator.fromLngLat(c, 0), map.getZoom());
        const [x, y] = toLocal([c.lng, c.lat]);
        const far = Math.hypot(eye.x - x, eye.y - y, eye.z - groundAt(x, y));
        busy = detail.update(renderer, { x, y }, u.uGrow.value < 0.99 ? Infinity : far, eye) || busy;
      }
      const sel = u.uSelected.value;
      gauge.mesh.visible = sel >= 0 && u.uGauge.value.z > 0.01;
      if (gauge.mesh.visible) {
        // Đứng trước mặt tiền, lệch sang một bên để không che cửa.
        const { angle, reach, side } = front(sel);
        const [c, s] = [Math.cos(angle), Math.sin(angle)];
        const [x, y] = [H.x[sel] + c * (reach + 1.6) + s * side, H.y[sel] + s * (reach + 1.6) - c * side];
        gauge.place(x, y, H.ground[sel] + u.uLift.value);
      }
      if (split) {
        // Hai nửa màn cùng một góc nhìn, khác ngày: vẽ hai lượt, mỗi lượt chỉ tô nửa của mình.
        const at = Math.round(canvas.width * split.x);
        const day = u.uTime.value;
        drawn = { calls: 0, triangles: 0 };
        renderer.setScissorTest(true);
        for (const [time, x, w] of [[split.a, 0, at], [split.b, at, canvas.width - at]]) {
          if (w < 1) continue;
          u.uTime.value = time;
          cull((x / canvas.width) * 2 - 1, ((x + w) / canvas.width) * 2 - 1);
          renderer.setScissor(x, 0, w, canvas.height);
          renderer.render(scene, camera);
          drawn.calls += renderer.info.render.calls;
          drawn.triangles += renderer.info.render.triangles;
        }
        renderer.setScissorTest(false);
        u.uTime.value = day;
      } else {
        renderer.render(scene, camera);
        drawn = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
      }
      if (motion || busy) map?.triggerRepaint();
    },
    onRemove() {
      roofs.dispose();
      detail.dispose();
      materials.dispose();
      mover.dispose();
      gauge.dispose();
      freeTex.dispose();
      for (const c of chunks) c.house.geometry.dispose();
      waterGeo.dispose();
      beamGeo.dispose();
      depthTex.dispose();
      seaTex.dispose();
      seaFarTex.dispose();
      seaGeo.dispose();
      for (const r of Object.values(routes)) dropRoute(r);
      dropRoute(blocked);
      planned.forEach(dropRoute);
      for (const m of [houseMat, shadowMat, waterMat, seaMat, beamMat]) m.dispose();
      renderer?.dispose();
      renderer = null;
      map = null;
    },
    setTime(t) {
      set(u.uTime, Math.min(Math.max(t, 0), 2));
      placeMover();
    },
    setRise(m) {
      set(u.uRise, m);
      placeMover();
    },
    setHouseRoute(pts) {
      dropRoute(routes.house);
      routes.house = pts && pts.length > 1 ? makeRoute("house", pts) : null;
      map?.triggerRepaint();
    },
    setArea(pts) {
      dropRoute(routes.area);
      routes.area = pts && pts.length > 2 ? makeRoute("area", [...pts, pts[0]]) : null;
      if (routes.area) {
        routes.area.mesh.visible = true;
        // Viền vùng khoanh là lớp chú thích: luôn nổi trên nhà, cây và mặt nước để không đứt đoạn.
        routes.area.m.depthTest = false;
        routes.area.draw.value = 1;
      }
      map?.triggerRepaint();
    },
    setBlocked(lines) {
      dropRoute(blocked);
      blocked = null;
      if (lines?.length) {
        const g = ribbon(lines.map(densify), 1);
        const own = { uTone: { value: new Color().setStyle(ROUTE_TONE.short, "srgb-linear") }, uDraw: { value: 1e9 }, uLength: { value: 1 }, uDashed: { value: 1 } };
        const m = new ShaderMaterial({ vertexShader: ROUTE_VERT, fragmentShader: ROUTE_FRAG, uniforms: { ...u, ...own }, transparent: true, depthWrite: false, side: DoubleSide });
        const mesh = new Mesh(g, m);
        mesh.frustumCulled = false;
        mesh.renderOrder = 3;
        scene.add(mesh);
        blocked = { mesh, g, m };
      }
      map?.triggerRepaint();
    },
    setPlanLines(lines) {
      planned.forEach(dropRoute);
      planned = lines.flatMap(({ points, color, stroke }) => {
        const line = densify(points);
        const total = line.cum[line.cum.length - 1];
        if (!(total > 0)) return [];
        const g = ribbon([line], total);
        const own = { uTone: { value: new Color().setStyle(color, "srgb-linear") }, uDraw: { value: 1 }, uLength: { value: total }, uDashed: { value: { solid: 0, short: 1, long: 2 }[stroke] }, uWide: { value: 0.7 } };
        const m = new ShaderMaterial({ vertexShader: ROUTE_VERT, fragmentShader: ROUTE_FRAG, uniforms: { ...u, ...own }, transparent: true, depthWrite: false, depthTest: false, side: DoubleSide });
        const mesh = new Mesh(g, m);
        mesh.frustumCulled = false;
        mesh.renderOrder = 5;
        scene.add(mesh);
        return [{ mesh, g, m }];
      });
      map?.triggerRepaint();
    },
    setSplit(s) {
      split = s;
      map?.triggerRepaint();
    },
    setMover(key, v) {
      riding = v == null || !routes[key] ? null : { key, v };
      if (riding) placeMover();
      else mover.hide();
      map?.triggerRepaint();
    },
    setGrow: (v) => set(u.uGrow, v),
    setWaterAlpha: (v) => set(u.uWaterAlpha, v),
    setFlood(on) {
      set(u.uFlood, on ? 1 : 0);
      set(u.uWaterAlpha, on ? 1 : 0);
      placeMover();
    },
    setSelected: (i) => set(u.uSelected, i),
    setGauge(lo, hi, strength) {
      u.uGauge.value.set(lo, hi, strength);
      u.uTint.value.setStyle(hi <= 1 ? DEPTH_TONE.shallow : hi <= 2 ? DEPTH_TONE.mid : DEPTH_TONE.deep, "srgb-linear");
      map?.triggerRepaint();
    },
    bearingTo(i) {
      const { angle } = front(i);
      return (Math.atan2(-Math.cos(angle), -Math.sin(angle)) * 180) / Math.PI;
    },
    setBeams(list, height = 1) {
      const pos = new Float32Array(list.length * 3);
      const tone = new Float32Array(list.length * 4);
      const c = new Color();
      list.forEach((b, i) => {
        const [x, y] = toLocal(b.lngLat);
        pos.set([x, y, groundAt(x, y)], i * 3);
        c.setStyle(b.color, "srgb-linear");
        tone.set([c.r, c.g, c.b, b.strength], i * 4);
      });
      beamGeo.setAttribute("aPos", new InstancedBufferAttribute(pos, 3));
      beamGeo.setAttribute("aTone", new InstancedBufferAttribute(tone, 4));
      beamGeo.instanceCount = list.length;
      beams.visible = list.length > 0;
      u.uBeam.value = height;
      map?.triggerRepaint();
    },
    setRoute(key, v) {
      const r = routes[key];
      if (!r) return;
      r.mesh.visible = v > 0;
      set(r.draw, v);
    },
    routePoint: (key, v) => routes[key]?.at(v) ?? meta.origin,
    setMotion(on) {
      motion = on;
      map?.triggerRepaint();
    },
    setClose(on) {
      detail.setClose(on);
      map?.triggerRepaint();
    },
    setShadows(on) {
      shadowsOn = on;
      detail.setShadows(on);
      map?.triggerRepaint();
    },
    toLocal,
    toLngLat,
    groundAt,
    stats: () => ({ ...drawn, ...detail.stats() }),
  };
}
