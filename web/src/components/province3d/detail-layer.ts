/**
 * Lớp nhìn gần: quanh chỗ đang xem thì thay khối nhà bằng nhà dựng theo khuôn, đất bằng mặt đất có hạt, thêm cây và
 * cột điện. Dữ liệu chia ô 150 m, dựng dần mỗi khung hình vài ô và giữ lại; bóng đổ chỉ tính lại khi khung nhìn đi xa.
 */
import {
  BufferAttribute,
  BufferGeometry,
  Camera,
  CustomBlending,
  DepthTexture,
  DoubleSide,
  DynamicDrawUsage,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Matrix4,
  Mesh,
  NearestFilter,
  OneMinusSrcAlphaFactor,
  OrthographicCamera,
  Scene,
  ShaderMaterial,
  SrcAlphaFactor,
  UnsignedIntType,
  Vector3,
  WebGLRenderTarget,
  type IUniform,
  type WebGLRenderer,
} from "three";
import { CLASS_DEPTH_M, type World3D } from "./data";
import { FLORA_FRAG, FLORA_VERT, GROUND_FRAG, GROUND_VERT, KIT_FRAG, KIT_VERT, ROAD_FRAG, ROAD_VERT, SHADOW_PASS_FRAG } from "./detail-shaders";
import { FLORA, floraTemplates } from "./flora";
import { KIT, KIT_COUNT, applyKit, chooseKit, eaveOf, kitTemplates, riseOf, type KitId } from "./kit";
import { HALF_WIDTH, buildRoads, resample } from "./roads";
import type { createRoofImagery } from "./roof-imagery";

const CELL = 150;
const MAX_HOUSES = 5000;
const MAX_FLORA = 26000;
const CELLS_PER_FRAME = 3;
const SHADOW_PX = 4096;
/** Xa hơn mức này (m, từ mắt tới giữa màn) thì chỉ vẽ khối gọn. */
const FAR_M = 2300;

type Cell = { houses: number[]; roads: number[] };
/** Mỗi cây: loại, x, y, z, hạt, bán kính, cao, góc, đậm nhạt. */
type Built = { flora: number[][]; version: number; complete: boolean };

const rand = (a: number, b: number) => {
  const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

export function createDetailLayer(
  world: World3D,
  u: Record<string, IUniform>,
  roofs: ReturnType<typeof createRoofImagery>,
  roofUniforms: Record<string, IUniform>,
  zAt: (x: number, y: number) => number,
) {
  const { houses: H, ground, meta, net } = world;
  const [x0, y0, x1, y1] = meta.extent;
  const cols = Math.ceil((x1 - x0) / CELL);
  const key = (x: number, y: number) => Math.floor((y - y0) / CELL) * cols + Math.floor((x - x0) / CELL);
  const cells = new Map<number, Cell>();
  const cellAt = (k: number) => {
    let c = cells.get(k);
    if (!c) {
      c = { houses: [], roads: [] };
      cells.set(k, c);
    }
    return c;
  };
  const group = (m: Map<number, number[]>, k: number, v: number) => {
    const l = m.get(k);
    if (l) l.push(v);
    else m.set(k, [v]);
  };
  for (let i = 0; i < H.n; i++) cellAt(key(H.x[i], H.y[i])).houses.push(i);

  // Điểm trên đường mỗi 10 m: x, y, nửa bề rộng, hướng.
  const road: number[] = [];
  const poles: { x: number; y: number; a: number }[] = [];
  const poleAt = new Map<number, number[]>();
  for (const e of net.edges) {
    const p = resample(e.pts, 10);
    p.forEach(([x, y], i) => {
      const q = p[Math.min(i + 1, p.length - 1)];
      const o = p[Math.max(i - 1, 0)];
      const a = Math.atan2(q[1] - o[1], q[0] - o[0]);
      cellAt(key(x, y)).roads.push(road.length);
      road.push(x, y, HALF_WIDTH[e.rank], a);
      if (!e.bridge && e.rank > 0 && e.rank < 4 && i % 4 === 2) {
        const off = HALF_WIDTH[e.rank] + 0.9;
        const at = { x: x - Math.sin(a) * off, y: y + Math.cos(a) * off, a };
        group(poleAt, key(at.x, at.y), poles.length);
        poles.push(at);
      }
    });
  }
  const treeAt = new Map<number, number[]>();
  for (let i = 0; i < world.trees.n; i++) group(treeAt, key(world.trees.v[i * 5], world.trees.v[i * 5 + 1]), i);
  const around = (k: number) => [0, -1, 1, -cols, cols, -cols - 1, -cols + 1, cols - 1, cols + 1].map((d) => cells.get(k + d)).filter((c): c is Cell => c != null);

  const built = new Map<number, Built>();
  const kitOf = new Uint8Array(H.n);
  const tone = new Float32Array(H.n * 3);
  const turn = new Float32Array(H.n);

  const styleHouse = (i: number, nearRoads: number[]): boolean => {
    const t = roofs.colorAt(H.x[i], H.y[i], H.width[i] > 9 ? 1 : 0);
    const seed = H.seed[i] / 255;
    let best = Infinity;
    let side = 0;
    for (const r of nearRoads) {
      const dx = road[r] - H.x[i];
      const dy = road[r + 1] - H.y[i];
      const d = dx * dx + dy * dy;
      if (d < best) {
        best = d;
        side = Math.atan2(dy, dx);
      }
    }
    const kit = chooseKit(H.length[i], H.width[i], t, Math.max(Math.sqrt(best) - H.length[i] / 2, 0), seed);
    kitOf[i] = kit;
    const c = t ?? (seed < 0.5 ? { r: 0.62, g: 0.4, b: 0.32 } : { r: 0.6, g: 0.64, b: 0.67 });
    tone.set([c.r, c.g, c.b], i * 3);
    // Quay mặt tiền về phía đường gần nhất: chỉ lật 180 độ nên hướng nhà vẫn đúng.
    const rel = side - H.angle[i];
    const facing = kit === KIT.tube2 || kit === KIT.tube3 ? Math.cos(rel) > 0 : Math.sin(rel) < 0;
    turn[i] = best < Infinity && !facing ? Math.PI : 0;
    return t != null;
  };

  const buildCell = (k: number): Built => {
    const near = around(k);
    const nearRoads = near.flatMap((c) => c.roads);
    const nearHouses = near.flatMap((c) => c.houses);
    let complete = true;
    for (const i of cells.get(k)?.houses ?? []) if (!styleHouse(i, nearRoads)) complete = false;

    const flora: number[][] = [];
    const isFree = (x: number, y: number, r: number) => {
      for (const i of nearHouses) {
        const dx = x - H.x[i];
        const dy = y - H.y[i];
        if (dx * dx + dy * dy > 1600 && H.length[i] < 70) continue;
        const c = Math.cos(H.angle[i]);
        const s = Math.sin(H.angle[i]);
        if (Math.abs(dx * c + dy * s) < H.length[i] / 2 + r && Math.abs(-dx * s + dy * c) < H.width[i] / 2 + r) return false;
      }
      for (const j of nearRoads) {
        const dx = x - road[j];
        const dy = y - road[j + 1];
        if (dx * dx + dy * dy > (road[j + 2] + r + 6) ** 2) continue;
        if (Math.abs(-dx * Math.sin(road[j + 3]) + dy * Math.cos(road[j + 3])) < road[j + 2] + r * 0.8) return false;
      }
      return true;
    };
    for (const i of treeAt.get(k) ?? []) {
      const [x, y, h, r, s] = world.trees.v.subarray(i * 5, i * 5 + 5);
      if (isFree(x, y, 0.8)) flora.push([FLORA.tree, x, y, zAt(x, y), s, r, h, s * 6.28, 0.35]);
    }
    // Chỗ ảnh vệ tinh cho thấy tán xanh thẫm thì trồng thêm cây: vị trí theo ảnh, dáng cây là minh họa.
    const cx = k % cols;
    const cy = Math.floor(k / cols);
    const gap = 6;
    for (let a = 0; a < CELL / gap; a++)
      for (let b = 0; b < CELL / gap; b++) {
        const s = rand(cx * 31 + a, cy * 17 + b);
        const x = x0 + cx * CELL + (a + 0.15 + 0.7 * s) * gap;
        const y = y0 + cy * CELL + (b + 0.15 + 0.7 * rand(b + s, a)) * gap;
        const c = roofs.colorAt(x, y, 0);
        if (!c) {
          complete = false;
          continue;
        }
        const lum = c.r * 0.3 + c.g * 0.59 + c.b * 0.11;
        const green = c.g - Math.max(c.r, c.b);
        if (green < 0.012 || lum > 0.36) continue;
        const dense = green > 0.03 && lum < 0.25;
        const keep = rand(s * 77, a * 3 + b);
        if (keep > (dense ? 0.86 : 0.3)) continue;
        const size = rand(s * 91, a + b);
        if (!isFree(x, y, dense ? 1.1 : 0.7)) continue;
        const palm = dense && rand(size, s) < 0.13;
        const r = palm ? 2.6 : dense ? 1.7 + size * 1.5 : 0.8 + size * 0.7;
        const h = palm ? 7 + size * 4 : dense ? 4.2 + size * 4.2 : 1.1 + size * 1.2;
        flora.push([palm ? FLORA.palm : dense ? FLORA.tree : FLORA.bush, x, y, zAt(x, y), s, r, h, size * 6.28, Math.min(lum * 2.2, 1)]);
      }
    for (const i of poleAt.get(k) ?? []) {
      const p = poles[i];
      if (isFree(p.x, p.y, 0.1)) flora.push([FLORA.pole, p.x, p.y, zAt(p.x, p.y), 0.5, 8.4, 8.4, p.a, 0]);
    }
    return { flora, version: roofs.version(), complete };
  };

  const target = new WebGLRenderTarget(SHADOW_PX, SHADOW_PX, { depthBuffer: true });
  const depth = new DepthTexture(SHADOW_PX, SHADOW_PX, UnsignedIntType);
  depth.minFilter = depth.magFilter = NearestFilter;
  target.depthTexture = depth;
  const shadowMatrix = new Matrix4();
  const shadowU = { uShadowMap: { value: depth }, uShadowMat: { value: shadowMatrix }, uShadowOn: { value: 0 } };
  const near = { value: new Vector3(0, 0, 0) };
  const shared: Record<string, IUniform> = { ...u, ...shadowU, uNear: near };
  // Lượt dựng bóng không được đọc chính tấm bóng đang ghi.
  const castUniforms: Record<string, IUniform> = { ...u, uShadowMat: shadowU.uShadowMat };

  const scene = new Scene();
  const castScene = new Scene();
  const mat = (v: string, f: string, extra: Record<string, IUniform> = {}) => new ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: { ...shared, ...extra }, side: DoubleSide });
  const castMat = (v: string) => new ShaderMaterial({ vertexShader: v, fragmentShader: SHADOW_PASS_FRAG, uniforms: castUniforms, side: DoubleSide, defines: { SHADOW_PASS: 1 } });
  const kitMat = mat(KIT_VERT, KIT_FRAG);
  const kitCast = castMat(KIT_VERT);
  const floraMat = mat(FLORA_VERT, FLORA_FRAG);
  const floraCast = castMat(FLORA_VERT);
  const groundMat = mat(GROUND_VERT, GROUND_FRAG, roofUniforms);
  // Trộn mép vào ảnh nền, nhưng vẫn vẽ trước nhà như vật đặc.
  groundMat.blending = CustomBlending;
  groundMat.blendSrc = SrcAlphaFactor;
  groundMat.blendDst = OneMinusSrcAlphaFactor;
  const deckMat = mat(ROAD_VERT, ROAD_FRAG, { uSolid: { value: 1 } });
  const deckCast = castMat(ROAD_VERT);
  const roadMat = mat(ROAD_VERT, ROAD_FRAG, { uSolid: { value: 0 } });
  roadMat.transparent = true;
  roadMat.depthWrite = false;
  const mats = [kitMat, kitCast, floraMat, floraCast, groundMat, deckMat, deckCast, roadMat];

  const add = (g: BufferGeometry, m: ShaderMaterial, cast: ShaderMaterial | null, order: number) => {
    const mesh = new Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    scene.add(mesh);
    if (cast) {
      const s = new Mesh(g, cast);
      s.frustumCulled = false;
      castScene.add(s);
    }
    return mesh;
  };
  const dyn = (g: InstancedBufferGeometry, name: string, n: number, size: number) => {
    const a = new InstancedBufferAttribute(new Float32Array(n * size), size);
    a.setUsage(DynamicDrawUsage);
    g.setAttribute(name, a);
    return a;
  };
  const commit = (a: InstancedBufferAttribute, n: number) => {
    a.clearUpdateRanges();
    a.addUpdateRange(0, n * a.itemSize);
    a.needsUpdate = true;
  };
  const kits = kitTemplates().map((t) => {
    const g = new InstancedBufferGeometry();
    applyKit(g, t);
    g.instanceCount = 0;
    const a = {
      pos: dyn(g, "aPos", MAX_HOUSES, 3),
      size: dyn(g, "aSize", MAX_HOUSES, 4),
      depth: dyn(g, "aDepth", MAX_HOUSES, 4),
      free: dyn(g, "aFree", MAX_HOUSES, 3),
      tone: dyn(g, "aTone", MAX_HOUSES, 4),
      meta: dyn(g, "aMeta", MAX_HOUSES, 3),
    };
    return { g, a, mesh: add(g, kitMat, kitCast, 0) };
  });
  const flora = floraTemplates().map((t) => {
    const g = new InstancedBufferGeometry();
    g.setAttribute("position", t.position);
    g.setAttribute("normal", t.normal);
    g.setAttribute("aPart", t.part);
    g.instanceCount = 0;
    return { g, at: dyn(g, "aAt", MAX_FLORA, 4), shape: dyn(g, "aShape", MAX_FLORA, 4), mesh: add(g, floraMat, floraCast, 0) };
  });
  const roads = buildRoads(net, zAt);
  const flat = add(roads.flat, roadMat, null, 0.5);
  const deck = add(roads.deck, deckMat, deckCast, 0);

  // Mặt đất gần dùng đúng các đỉnh của lưới địa hình, nên khớp với mặt nước.
  const gCell = (x1 - x0) / ground.w;
  const half = 0.5 / (world.water.width / ground.w);
  const groundPos = new Float32Array(ground.w * ground.h * 3);
  for (let r = 0; r < ground.h; r++)
    for (let c = 0; c < ground.w; c++) {
      const k = r * ground.w + c;
      groundPos.set([x0 + (c + half) * gCell, y1 - (r + half) * gCell, ground.z[k]], k * 3);
    }
  const groundGeo = new BufferGeometry();
  groundGeo.setAttribute("position", new BufferAttribute(groundPos, 3));
  const GROUND_N = 39;
  const groundIndex = new BufferAttribute(new Uint32Array((GROUND_N * 2) ** 2 * 6), 1);
  groundIndex.setUsage(DynamicDrawUsage);
  groundGeo.setIndex(groundIndex);
  groundGeo.setDrawRange(0, 0);
  const groundMesh = add(groundGeo, groundMat, null, -1);

  const sunCam = new OrthographicCamera();
  const castCam = new Camera();
  let shadowsOn = true;
  const filled = { x: Infinity, y: Infinity, r: 0 };
  let dirty = true;
  let shadowDirty = false;
  let lastFill = 0;
  let shown = { houses: 0, flora: 0 };

  const fill = (cx: number, cy: number, r: number) => {
    const nk = new Array<number>(KIT_COUNT).fill(0);
    const nf = flora.map(() => 0);
    const treeR = Math.min(r, 620) ** 2;
    const reach = (r + CELL) ** 2;
    for (const [k, b] of built) {
      const mx = x0 + ((k % cols) + 0.5) * CELL - cx;
      const my = y0 + (Math.floor(k / cols) + 0.5) * CELL - cy;
      if (mx * mx + my * my > reach) continue;
      for (const i of cells.get(k)?.houses ?? []) {
        if ((H.x[i] - cx) ** 2 + (H.y[i] - cy) ** 2 > r * r) continue;
        const kit = kitOf[i] as KitId;
        const j = nk[kit];
        if (j >= MAX_HOUSES) continue;
        nk[kit]++;
        const { a } = kits[kit];
        const seed = H.seed[i] / 255;
        a.pos.setXYZ(j, H.x[i], H.y[i], H.ground[i]);
        a.size.setXYZW(j, H.length[i], H.width[i], eaveOf(kit, H.eave[i], seed), H.angle[i] + turn[i]);
        a.depth.setXYZW(j, CLASS_DEPTH_M[H.depth[i]], CLASS_DEPTH_M[H.depth[H.n + i]], CLASS_DEPTH_M[H.depth[2 * H.n + i]], seed);
        a.free.setXYZ(j, H.free[i], H.free[H.n + i], H.free[2 * H.n + i]);
        a.tone.setXYZW(j, tone[i * 3], tone[i * 3 + 1], tone[i * 3 + 2], kit);
        a.meta.setXYZ(j, i, kit === KIT.tube3 ? 3 : kit === KIT.tube2 || kit === KIT.school ? 2 : 1, riseOf(kit, H.width[i]));
      }
      for (const f of b.flora) {
        if ((f[1] - cx) ** 2 + (f[2] - cy) ** 2 > treeR) continue;
        const j = nf[f[0]];
        if (j >= MAX_FLORA) continue;
        nf[f[0]]++;
        flora[f[0]].at.setXYZW(j, f[1], f[2], f[3], f[4]);
        flora[f[0]].shape.setXYZW(j, f[5], f[6], f[7], f[8]);
      }
    }
    kits.forEach((t, i) => {
      t.g.instanceCount = nk[i];
      t.mesh.visible = nk[i] > 0;
      for (const a of Object.values(t.a)) commit(a, nk[i]);
    });
    flora.forEach((t, i) => {
      t.g.instanceCount = nf[i];
      t.mesh.visible = nf[i] > 0;
      commit(t.at, nf[i]);
      commit(t.shape, nf[i]);
    });
    const ci = Math.floor((cx - x0) / gCell);
    const ri = Math.floor((y1 - cy) / gCell);
    const n = Math.min(Math.ceil(r / gCell) + 1, GROUND_N);
    let q = 0;
    for (let rr = Math.max(ri - n, 0); rr < Math.min(ri + n, ground.h - 1); rr++)
      for (let cc = Math.max(ci - n, 0); cc < Math.min(ci + n, ground.w - 1); cc++) {
        const a = rr * ground.w + cc;
        const d = a + ground.w;
        for (const v of [a, d, a + 1, a + 1, d, d + 1]) groundIndex.array[q++] = v;
      }
    groundIndex.needsUpdate = true;
    groundGeo.setDrawRange(0, q);
    shown = { houses: nk.reduce((a, b) => a + b, 0), flora: nf.reduce((a, b) => a + b, 0) };
    Object.assign(filled, { x: cx, y: cy, r });
    near.value.set(cx, cy, r);
    shadowDirty = true;
  };

  const castShadows = (renderer: WebGLRenderer) => {
    const c = new Vector3(filled.x, filled.y, zAt(filled.x, filled.y));
    const reach = filled.r * 1.02;
    Object.assign(sunCam, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 2600 });
    sunCam.up.set(0, 0, 1);
    sunCam.position.copy(c).addScaledVector(u.uSun.value as Vector3, 1300);
    sunCam.lookAt(c);
    sunCam.updateMatrixWorld();
    sunCam.updateProjectionMatrix();
    shadowMatrix.multiplyMatrices(sunCam.projectionMatrix, sunCam.matrixWorldInverse);
    // MapLibre ép dải độ sâu hẹp lại cho lớp 3D; tấm bóng cần trọn dải 0–1, nếu không mọi thứ tự đổ bóng lên mình.
    const gl = renderer.getContext();
    const range = gl.getParameter(gl.DEPTH_RANGE) as Float32Array;
    gl.depthRange(0, 1);
    renderer.setRenderTarget(target);
    renderer.clear(true, true, false);
    renderer.render(castScene, castCam);
    renderer.setRenderTarget(null);
    gl.depthRange(range[0], range[1]);
    shadowU.uShadowOn.value = 1;
    shadowDirty = false;
  };

  return {
    scene,
    /** Biến dùng chung, gồm vùng nhìn gần và tấm bóng đổ. */
    shared,
    /** Gọi mỗi khung hình trước khi vẽ. `focus`: điểm giữa màn; `far`: khoảng cách từ mắt tới đó. Trả về true khi còn việc. */
    update(renderer: WebGLRenderer, focus: { x: number; y: number }, far: number, eyeZ: number): boolean {
      flat.visible = deck.visible = eyeZ < 2600;
      const on = far < FAR_M;
      groundMesh.visible = on;
      if (!on) {
        near.value.z = 0;
        shadowU.uShadowOn.value = 0;
        filled.x = Infinity;
        for (const t of [...kits, ...flora]) t.mesh.visible = false;
        return false;
      }
      const radius = Math.min(Math.max(far, 560), 900) * Math.min((FAR_M - far) / 500, 1);
      const version = roofs.version();
      const want: [number, number][] = [];
      const n = Math.ceil(radius / CELL);
      const fx = Math.floor((focus.x - x0) / CELL);
      const fy = Math.floor((focus.y - y0) / CELL);
      for (let j = -n; j <= n; j++)
        for (let i = -n; i <= n; i++) {
          const cx = fx + i;
          const cy = fy + j;
          if (cx < 0 || cy < 0 || cx >= cols) continue;
          const d = Math.hypot(x0 + (cx + 0.5) * CELL - focus.x, y0 + (cy + 0.5) * CELL - focus.y);
          if (d > radius + CELL * 0.7) continue;
          const b = built.get(cy * cols + cx);
          if (!b || (!b.complete && b.version !== version)) want.push([d + (b ? 400 : 0), cy * cols + cx]);
        }
      want.sort((a, b) => a[0] - b[0]);
      for (const [, k] of want.slice(0, CELLS_PER_FRAME)) {
        built.set(k, buildCell(k));
        dirty = true;
      }
      const now = performance.now();
      const changed = Math.hypot(focus.x - filled.x, focus.y - filled.y) > Math.max(radius * 0.07, 30) || Math.abs(radius - filled.r) > radius * 0.08;
      if ((changed && now - lastFill > 60) || (dirty && now - lastFill > 350)) {
        fill(focus.x, focus.y, radius);
        dirty = false;
        lastFill = now;
      }
      if (shadowDirty && shadowsOn) castShadows(renderer);
      return want.length > 0 || dirty || changed;
    },
    setShadows(on: boolean) {
      shadowsOn = on;
      shadowDirty = on;
      if (!on) shadowU.uShadowOn.value = 0;
    },
    stats: () => shown,
    dispose() {
      for (const m of mats) m.dispose();
      for (const t of [...kits, ...flora]) t.g.dispose();
      roads.flat.dispose();
      roads.deck.dispose();
      groundGeo.dispose();
      target.dispose();
    },
  };
}
