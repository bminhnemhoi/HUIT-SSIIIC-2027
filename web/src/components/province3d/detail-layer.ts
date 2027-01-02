/**
 * Lớp nhìn gần: quanh chỗ đang xem thì thay khối nhà bằng nhà dựng theo khuôn, đất bằng mặt đất có hạt, thêm cây và
 * cột điện. Dữ liệu chia ô 150 m: ô quanh chỗ đang xem dựng trước, cả phường dựng nốt ở nền ngay sau khi mở màn, nên lại
 * gần chỗ nào cũng có sẵn. Bóng đổ chỉ tính lại khi khung nhìn đi xa.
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
  ZeroFactor,
  OneFactor,
  type Frustum,
  type IUniform,
  type WebGLRenderer,
} from "three";
import { CLASS_DEPTH_M, onWater, type World3D } from "./data";
import { FLORA_FRAG, FLORA_VERT, GROUND_FRAG, GROUND_VERT, KIT_FRAG, KIT_VERT, ROAD_FRAG, ROAD_VERT, SHADOW_PASS_FRAG, SOLID_FRAG, SOLID_VERT } from "./detail-shaders";
import { POLE, poleTemplate } from "./flora";
import { drawsOnCpu } from "./gpu";
import { createFarWood, grow, rankOf, thin } from "./far-wood";
import { createGround, WARD_GROUND_FRAG } from "./ground";
import { createGroundProps } from "./ground-props";
import { KIT, KIT_COUNT, MODEL_COUNT, applyKit, chooseKit, eaveOf, kitTemplates, modelFor, parseModels, riseOf, type KitId } from "./kit";
import { parseSolids } from "./mover";
import { HALF_WIDTH, buildRoads, resample, roomBeside } from "./roads";
import type { createRoofImagery } from "./roof-imagery";
import { TREE_CAST_FRAG, TREE_FRAG, TREE_VERT } from "./trees-shader";

const CELL = 150;
const MAX_HOUSES = 9000;
const MAX_TREES = 170000;
const MAX_POLES = 4000;
/** Thời gian dựng ô trong một khung hình (ms): quanh chỗ đang xem và ở nền. */
const NEAR_MS = 5;
const IDLE_MS = 2.5;
const SHADOW_PX = 4096;
const TOP_PX = 2048;
/** Xa hơn mức này (m, từ mắt tới giữa màn) thì chỉ vẽ khối gọn. */
const FAR_M = 8200;
/** Vùng dựng chi tiết quanh giữa màn (m). Ảnh nền mức 16 phủ tới khoảng 3,4 km nên không nới quá mức này. */
const NEAR_MAX_M = 3300;
/** Bóng đổ rộng nhất (m): xa hơn thì bóng một căn nhà chỉ còn chừng một điểm ảnh. */
const SHADOW_MAX_M = 1900;
/** Nhà cách mắt trong khoảng này (m) dùng mẫu Blender đầy đủ; xa hơn thì bản rút gọn của đúng mẫu đó. */
const MODEL_M = 240;
const MAX_MODELS = 420;
/** Xa hơn nữa (m) thì khuôn gọn, ít tam giác hơn mà nhìn không khác. */
const BLOCK_M = 1100;
/** Cây ở xa gom theo mảng chừng này ô một cạnh. */
const WOOD_CELLS = 8;
const MAX_NEAR_POLES = 300;
/** Cột điện nhô khỏi đất (m), bằng mẫu Blender. */
const POLE_M = 7.1;
/** Thứ tự mẫu trong cau.bin. */
const SOLID = { rails: 1, piers: 2, poles: 4 } as const;

type Cell = { houses: number[]; roads: number[] };
/** Cây và cột điện xếp phẳng, 8 số mỗi cái: x, y, z, loài + hạt, bán kính, cao, góc, đậm nhạt. */
type Built = { trees: Float32Array; poles: Float32Array; version: number; complete: boolean };

const rand = (a: number, b: number) => {
  const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

/** Nhiễu mượt cỡ `size` mét, để bụi cây mọc thành cụm theo bờ thửa thay vì rải đều. */
const clump = (x: number, y: number, size: number) => {
  const [i, j] = [Math.floor(x / size), Math.floor(y / size)];
  const f = (t: number) => t * t * (3 - 2 * t);
  const [u, v] = [f(x / size - i), f(y / size - j)];
  return (rand(i, j) * (1 - u) + rand(i + 1, j) * u) * (1 - v) + (rand(i, j + 1) * (1 - u) + rand(i + 1, j + 1) * u) * v;
};

export function createDetailLayer(
  world: World3D,
  u: Record<string, IUniform>,
  roofs: ReturnType<typeof createRoofImagery>,
  roofUniforms: Record<string, IUniform>,
  matUniforms: Record<string, IUniform>,
  zAt: (x: number, y: number) => number,
  onReady: () => void,
) {
  const { houses: H, ground, meta, net } = world;
  const [x0, y0, x1, y1] = meta.extent;
  const cols = Math.ceil((x1 - x0) / CELL);
  const rowsN = Math.ceil((y1 - y0) / CELL);
  const wet = (x: number, y: number) => onWater(world.sea, meta.sea.box, x, y);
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

    const trees: number[] = [];
    const poleRows: number[] = [];
    const plant = (kind: number, x: number, y: number, seed: number, r: number, h: number, a: number, tone: number) =>
      (kind === POLE ? poleRows : trees).push(x, y, zAt(x, y), kind + Math.min(seed, 0.98), r, h, a, tone);
    const broad = (seed: number) => Math.floor(((seed * 7.77) % 1) * 3);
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
      if (!wet(x, y) && isFree(x, y, 0.8)) plant(broad(s), x, y, s, r, h, s * 6.28, 0.35);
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
        // Biển và sông trong ảnh cũng xanh lục như rừng, nên phải hỏi bản đồ trước.
        if (wet(x, y)) continue;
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
        if (keep > (dense ? 0.86 : clump(x, y, 38) > 0.68 ? 0.5 : 0.015)) continue;
        const size = rand(s * 91, a + b);
        if (!isFree(x, y, dense ? 1.1 : 0.7)) continue;
        const palm = dense && rand(size, s) < 0.13;
        const r = palm ? 2.6 : dense ? 1.7 + size * 1.5 : 0.8 + size * 0.7;
        const h = palm ? 7 + size * 4 : dense ? 4.2 + size * 4.2 : 1.1 + size * 1.2;
        plant(palm ? 3 : dense ? broad(s) : 1, x, y, s, r, h, size * 6.28, Math.min(lum * 2.2, 1));
      }
    for (const i of poleAt.get(k) ?? []) {
      const p = poles[i];
      if (isFree(p.x, p.y, 0.1)) plant(POLE, p.x, p.y, 0.5, POLE_M, POLE_M, p.a, 0);
    }
    return { trees: new Float32Array(trees), poles: new Float32Array(poleRows), version: roofs.version(), complete };
  };

  const shadowTarget = (size: number) => {
    const t = new WebGLRenderTarget(size, size, { depthBuffer: true });
    t.depthTexture = new DepthTexture(size, size, UnsignedIntType);
    t.depthTexture.minFilter = t.depthTexture.magFilter = NearestFilter;
    return t;
  };
  // Ba lượt dựng độ sâu: nắng quanh mắt (nét), nắng cả vùng (rộng), và nhìn thẳng từ trên xuống cho góc khuất.
  const passes = [
    { target: shadowTarget(SHADOW_PX), mat: new Matrix4(), key: "Near" },
    { target: shadowTarget(SHADOW_PX), mat: new Matrix4(), key: "" },
    { target: shadowTarget(TOP_PX), mat: new Matrix4(), key: "Top" },
  ];
  const [tight, wide, top] = passes;
  const shadowU = {
    uShadowNear: { value: tight.target.depthTexture },
    uShadowNearMat: { value: tight.mat },
    uShadowMap: { value: wide.target.depthTexture },
    uShadowMat: { value: wide.mat },
    uTopMap: { value: top.target.depthTexture },
    uTopMat: { value: top.mat },
    uShadowOn: { value: 0 },
  };
  const near = { value: new Vector3(0, 0, 0) };
  const shared: Record<string, IUniform> = { ...u, ...shadowU, uNear: near };
  // Lượt dựng bóng không được đọc chính tấm bóng đang ghi.
  const castUniforms: Record<string, IUniform> = { ...u, ...matUniforms, uShadowMat: { value: new Matrix4() }, uCastDir: { value: new Vector3() } };

  const scene = new Scene();
  const castScene = new Scene();
  const mat = (v: string, f: string, extra: Record<string, IUniform> = {}) => new ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: { ...shared, ...matUniforms, ...extra }, side: DoubleSide });
  const castMat = (v: string, f: string = SHADOW_PASS_FRAG) => new ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: castUniforms, side: DoubleSide, defines: { SHADOW_PASS: 1 } });
  const kitMat = mat(KIT_VERT, KIT_FRAG);
  const kitCast = castMat(KIT_VERT);
  const floraMat = mat(FLORA_VERT, FLORA_FRAG);
  const floraCast = castMat(FLORA_VERT);
  const solidMat = mat(SOLID_VERT, SOLID_FRAG);
  const solidCast = castMat(SOLID_VERT);
  const treeMat = mat(TREE_VERT, TREE_FRAG);
  const treeCast = castMat(TREE_VERT, TREE_CAST_FRAG);
  // Mép lá mịn nhờ độ phủ điểm mẫu; giữ nguyên kênh trong suốt của khung vẽ để nền trang không lộ qua lá.
  treeMat.alphaToCoverage = true;
  treeMat.blending = CustomBlending;
  treeMat.blendSrc = OneFactor;
  treeMat.blendDst = ZeroFactor;
  treeMat.blendSrcAlpha = ZeroFactor;
  treeMat.blendDstAlpha = OneFactor;
  // Đất có chương trình riêng ở ground.ts. Máy không có card đồ họa thì nó quá nặng: giữ mặt đất gọn của GROUND_FRAG, không
  // tải ảnh chất liệu, không tính lối mòn.
  const land = drawsOnCpu() ? null : createGround(world, onReady);
  const groundMat = mat(GROUND_VERT, land ? WARD_GROUND_FRAG : GROUND_FRAG, { ...roofUniforms, ...land?.uniforms });
  // Trộn mép vào ảnh nền, nhưng vẫn vẽ trước nhà như vật đặc.
  groundMat.blending = CustomBlending;
  groundMat.blendSrc = SrcAlphaFactor;
  groundMat.blendDst = OneMinusSrcAlphaFactor;
  const deckMat = mat(ROAD_VERT, ROAD_FRAG, { uSolid: { value: 1 } });
  const deckCast = castMat(ROAD_VERT);
  const roadMat = mat(ROAD_VERT, ROAD_FRAG, { uSolid: { value: 0 } });
  roadMat.transparent = true;
  roadMat.depthWrite = false;
  const mats = [kitMat, kitCast, floraMat, floraCast, solidMat, solidCast, treeMat, treeCast, groundMat, deckMat, deckCast, roadMat];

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
  const slot = (max: number) => {
    const g = new InstancedBufferGeometry();
    g.instanceCount = 0;
    const a = {
      pos: dyn(g, "aPos", max, 3),
      size: dyn(g, "aSize", max, 4),
      depth: dyn(g, "aDepth", max, 4),
      free: dyn(g, "aFree", max, 3),
      tone: dyn(g, "aTone", max, 4),
      meta: dyn(g, "aMeta", max, 3),
    };
    return { g, a, max };
  };
  const kits = [
    ...kitTemplates().map((t) => {
      const s = slot(MAX_HOUSES);
      applyKit(s.g, t);
      return { ...s, mesh: add(s.g, kitMat, kitCast, 0) };
    }),
    // Mẫu Blender xếp sau các khuôn gọn: bản đầy đủ rồi bản xa. Chưa tải xong thì để trống và khuôn gọn vẽ thay.
    ...Array.from({ length: MODEL_COUNT * 2 }, (_, i) => {
      const s = slot(i < MODEL_COUNT ? MAX_MODELS : MAX_HOUSES);
      return { ...s, mesh: add(s.g, kitMat, kitCast, 0) };
    }),
  ];
  let modelsReady = false;
  const abort = new AbortController();
  const load = (name: string) => fetch(`/geo3d/vat-lieu/${name}.bin`, { signal: abort.signal }).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))));
  if (land) createGroundProps(world, shared, scene, zAt, land, abort.signal, onReady);
  Promise.all([load("nha"), load("nha-xa")])
    .then((files) => {
      if (abort.signal.aborted) return;
      files.flatMap(parseModels).forEach((t, i) => applyKit(kits[KIT_COUNT + i].g, t));
      modelsReady = true;
      dirty = true;
      onReady();
    })
    .catch((e: unknown) => {
      if (!abort.signal.aborted) console.warn("Không nạp được mẫu nhà 3D, dùng khuôn gọn:", e);
    });
  const rows = (g: InstancedBufferGeometry, max: number, m: ShaderMaterial, cast: ShaderMaterial) => ({ g, max, at: dyn(g, "aAt", max, 4), shape: dyn(g, "aShape", max, 4), mesh: add(g, m, cast, 0) });
  const poleGeo = new InstancedBufferGeometry();
  const pole = poleTemplate();
  poleGeo.setAttribute("position", pole.position);
  poleGeo.setAttribute("normal", pole.normal);
  poleGeo.setAttribute("aPart", pole.part);
  const card = new InstancedBufferGeometry();
  card.setAttribute("position", new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  const plants = { trees: rows(card, MAX_TREES, treeMat, treeCast), poles: rows(poleGeo, MAX_POLES, floraMat, floraCast) };
  const boxes = new Float32Array(H.n * 6);
  for (let i = 0; i < H.n; i++) boxes.set([H.x[i], H.y[i], Math.cos(H.angle[i]), Math.sin(H.angle[i]), H.length[i] / 2, H.width[i] / 2], i * 6);
  const roads = buildRoads(net, zAt, roomBeside(boxes));
  const spans = { rails: new Float32Array(roads.rails), piers: new Float32Array(roads.piers) };
  const solids = {
    rails: rows(new InstancedBufferGeometry(), spans.rails.length / 8, solidMat, solidCast),
    piers: rows(new InstancedBufferGeometry(), spans.piers.length / 8, solidMat, solidCast),
    poles: rows(new InstancedBufferGeometry(), MAX_NEAR_POLES, solidMat, solidCast),
  };
  let solidsReady = false;
  load("cau")
    .then((buf) => {
      if (abort.signal.aborted) return;
      const parsed = parseSolids(buf, []);
      for (const name of ["rails", "piers", "poles"] as const) {
        const from = parsed[SOLID[name]];
        const { g } = solids[name];
        for (const key of ["position", "normal", "aColor"]) g.setAttribute(key, from.getAttribute(key));
        g.setIndex(from.getIndex());
      }
      solidsReady = true;
      dirty = true;
      onReady();
    })
    .catch((e: unknown) => {
      if (!abort.signal.aborted) console.warn("Không nạp được mẫu cầu, cột điện 3D:", e);
    });
  const plantSets = [...Object.values(plants), ...Object.values(solids)];
  for (const t of plantSets) t.g.instanceCount = 0;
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
  // Ô đất nằm trọn trong biển, sông thì không phủ cỏ.
  const wetCell = new Uint8Array(ground.w * ground.h);
  for (let r = 0; r < ground.h; r++)
    for (let c = 0; c < ground.w; c++) {
      const x = x0 + (c + half) * gCell;
      const y = y1 - (r + half) * gCell;
      wetCell[r * ground.w + c] = wet(x, y) && wet(x + gCell, y) && wet(x, y - gCell) && wet(x + gCell, y - gCell) ? 1 : 0;
    }
  const GROUND_N = Math.ceil(NEAR_MAX_M / gCell) + 2;
  const groundIndex = new BufferAttribute(new Uint32Array((GROUND_N * 2) ** 2 * 6), 1);
  groundIndex.setUsage(DynamicDrawUsage);
  groundGeo.setIndex(groundIndex);
  groundGeo.setDrawRange(0, 0);
  const groundMesh = add(groundGeo, groundMat, null, -1);
  // Chương trình mặt đất dài, card mất gần một giây mới liên kết xong. Để nó biên dịch ở nền, đất hiện sau, trang không đứng hình.
  let groundBuilt: "not" | "building" | "done" = "not";
  const buildGround = (renderer: WebGLRenderer) => {
    groundBuilt = "building";
    groundMesh.visible = true;
    const done = () => {
      groundBuilt = "done";
      onReady();
    };
    renderer.compileAsync(groundMesh, new Camera(), scene).then(done, done);
  };

  const sunCam = new OrthographicCamera();
  const castCam = new Camera();
  let shadowsOn = true;
  let close = true;
  const filled = { x: Infinity, y: Infinity, r: 0, eye: new Vector3(Infinity, 0, 0) };
  let dirty = true;
  let shadowDirty = false;
  let sharpNow = 0;
  let lastFill = 0;
  let shown = { houses: 0, flora: 0, models: 0 };

  const fill = (cx: number, cy: number, r: number, eye: Vector3) => {
    const nk = new Array<number>(kits.length).fill(0);
    const np = { trees: 0, poles: 0 };
    const ns = { rails: 0, piers: 0, poles: 0 };
    const reach = (r + CELL) ** 2;
    for (const [k, b] of built) {
      const mx = x0 + ((k % cols) + 0.5) * CELL - cx;
      const my = y0 + (Math.floor(k / cols) + 0.5) * CELL - cy;
      if (mx * mx + my * my > reach) continue;
      for (const i of cells.get(k)?.houses ?? []) {
        if ((H.x[i] - cx) ** 2 + (H.y[i] - cy) ** 2 > r * r) continue;
        const kit = kitOf[i] as KitId;
        let use: number = kit;
        if (modelsReady) {
          const m = modelFor(kit, H.length[i], H.width[i], { r: tone[i * 3], g: tone[i * 3 + 1], b: tone[i * 3 + 2] });
          const d = Math.hypot(H.x[i] - eye.x, H.y[i] - eye.y, H.ground[i] - eye.z);
          const full = nk[KIT_COUNT + m] < MAX_MODELS && d < MODEL_M;
          if (m >= 0 && d < BLOCK_M) use = KIT_COUNT + m + (full ? 0 : MODEL_COUNT);
        }
        const j = nk[use];
        if (j >= kits[use].max) continue;
        nk[use]++;
        const { a } = kits[use];
        const seed = H.seed[i] / 255;
        a.pos.setXYZ(j, H.x[i], H.y[i], H.ground[i]);
        a.size.setXYZW(j, H.length[i], H.width[i], eaveOf(kit, H.eave[i], seed), H.angle[i] + turn[i]);
        a.depth.setXYZW(j, CLASS_DEPTH_M[H.depth[i]], CLASS_DEPTH_M[H.depth[H.n + i]], CLASS_DEPTH_M[H.depth[2 * H.n + i]], seed);
        a.free.setXYZ(j, H.free[i], H.free[H.n + i], H.free[2 * H.n + i]);
        a.tone.setXYZW(j, tone[i * 3], tone[i * 3 + 1], tone[i * 3 + 2], kit);
        a.meta.setXYZ(j, i, kit === KIT.tube3 ? 3 : kit === KIT.tube2 || kit === KIT.school ? 2 : 1, riseOf(kit, H.width[i], seed));
      }
      for (const name of ["trees", "poles"] as const) {
        const src = b[name];
        const t = plants[name];
        const n = src.length / 8;
        // Mỗi ô 150 m chung một mức thưa, tính từ mắt.
        const far = Math.hypot(mx + cx - eye.x, my + cy - eye.y, eye.z);
        const keep = name === "trees" ? thin(far) : 1;
        const wide = grow(keep);
        let j = np[name] * 4;
        let kept = 0;
        for (let q = 0; q < n * 8 && np[name] + kept < t.max; q += 8) {
          if (keep < 1 && rankOf(src[q + 3]) > keep) continue;
          // Cột điện gần mắt dùng mẫu đầy đủ, quay cần đèn ra phía đường.
          if (name === "poles" && solidsReady && ns.poles < MAX_NEAR_POLES && Math.hypot(src[q] - eye.x, src[q + 1] - eye.y, src[q + 2] - eye.z) < MODEL_M) {
            solids.poles.at.setXYZW(ns.poles, src[q], src[q + 1], src[q + 2], src[q + 6] - Math.PI / 2);
            solids.poles.shape.setXYZW(ns.poles++, 1, 1, 1, 0);
            continue;
          }
          t.at.array.set(src.subarray(q, q + 4), j);
          t.shape.array.set(src.subarray(q + 4, q + 8), j);
          if (keep < 1) {
            t.shape.array[j] *= wide;
            t.shape.array[j + 1] *= 1 + (wide - 1) * 0.35;
          }
          j += 4;
          kept++;
        }
        np[name] += kept;
      }
    }
    kits.forEach((t, i) => {
      t.g.instanceCount = nk[i];
      t.mesh.visible = nk[i] > 0;
      for (const a of Object.values(t.a)) commit(a, nk[i]);
    });
    for (const name of ["trees", "poles"] as const) {
      const t = plants[name];
      t.g.instanceCount = np[name];
      t.mesh.visible = np[name] > 0;
      commit(t.at, np[name]);
      commit(t.shape, np[name]);
    }
    for (const name of ["rails", "piers"] as const) {
      const src = spans[name];
      for (let q = 0; solidsReady && q < src.length; q += 8) {
        if ((src[q] - cx) ** 2 + (src[q + 1] - cy) ** 2 > r * r) continue;
        solids[name].at.array.set(src.subarray(q, q + 4), ns[name] * 4);
        solids[name].shape.array.set(src.subarray(q + 4, q + 8), ns[name]++ * 4);
      }
    }
    for (const name of ["rails", "piers", "poles"] as const) {
      const t = solids[name];
      t.g.instanceCount = ns[name];
      t.mesh.visible = ns[name] > 0;
      commit(t.at, ns[name]);
      commit(t.shape, ns[name]);
    }
    const ci = Math.floor((cx - x0) / gCell);
    const ri = Math.floor((y1 - cy) / gCell);
    const n = Math.min(Math.ceil(r / gCell) + 1, GROUND_N);
    let q = 0;
    for (let rr = Math.max(ri - n, 0); rr < Math.min(ri + n, ground.h - 1); rr++)
      for (let cc = Math.max(ci - n, 0); cc < Math.min(ci + n, ground.w - 1); cc++) {
        const a = rr * ground.w + cc;
        if (wetCell[a]) continue;
        const d = a + ground.w;
        for (const v of [a, d, a + 1, a + 1, d, d + 1]) groundIndex.array[q++] = v;
      }
    groundIndex.needsUpdate = true;
    groundGeo.setDrawRange(0, q);
    shown = { houses: nk.reduce((a, b) => a + b, 0), flora: np.trees + np.poles, models: nk.slice(KIT_COUNT, KIT_COUNT + MODEL_COUNT).reduce((a, b) => a + b, 0) };
    Object.assign(filled, { x: cx, y: cy, r });
    filled.eye.copy(eye);
    near.value.set(cx, cy, r);
    shadowDirty = true;
  };

  const castShadows = (renderer: WebGLRenderer, sharp: number) => {
    const c = new Vector3(filled.x, filled.y, zAt(filled.x, filled.y));
    // MapLibre ép dải độ sâu hẹp lại cho lớp 3D; tấm bóng cần trọn dải 0–1, nếu không mọi thứ tự đổ bóng lên mình.
    const gl = renderer.getContext();
    const range = gl.getParameter(gl.DEPTH_RANGE) as Float32Array;
    gl.depthRange(0, 1);
    for (const pass of passes) {
      const down = pass === top;
      const dir = down ? new Vector3(0, 0, 1) : (u.uSun.value as Vector3);
      const reach = pass === wide ? Math.min(filled.r * 1.02, SHADOW_MAX_M) : sharp;
      Object.assign(sunCam, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: down ? 401 : 3601 });
      sunCam.up.set(0, down ? 1 : 0, down ? 0 : 1);
      sunCam.position.copy(c).addScaledVector(dir, down ? 200 : 1800);
      sunCam.lookAt(c);
      sunCam.updateMatrixWorld();
      sunCam.updateProjectionMatrix();
      pass.mat.multiplyMatrices(sunCam.projectionMatrix, sunCam.matrixWorldInverse);
      (castUniforms.uShadowMat.value as Matrix4).copy(pass.mat);
      (castUniforms.uCastDir.value as Vector3).copy(dir);
      renderer.setRenderTarget(pass.target);
      renderer.clear(true, true, false);
      renderer.render(castScene, castCam);
    }
    renderer.setRenderTarget(null);
    gl.depthRange(range[0], range[1]);
    shadowU.uShadowOn.value = 1;
    shadowDirty = false;
    sharpNow = sharp;
  };

  // Cả khung bản đồ xếp hàng dựng ở nền, từng mảng một, từ giữa ra. Ngoài phường chỉ lấy cây cho lớp xa, không giữ lại.
  const wood = drawsOnCpu() ? null : createFarWood(scene, { ...shared, ...matUniforms }, card.getAttribute("position") as BufferAttribute, treeMat);
  const inWard = new Set([...cells].filter(([, c]) => c.houses.some((i) => H.ward[i])).map(([k]) => k));
  const waiting: { k: number; x: number; y: number; chunk: string; d: number }[] = [];
  for (let k = 0; k < cols * rowsN; k++) {
    const [cx, cy] = [k % cols, Math.floor(k / cols)];
    const [x, y] = [x0 + (cx + 0.5) * CELL, y0 + (cy + 0.5) * CELL];
    const e = CELL / 2;
    const sea = [[0, 0], [-e, -e], [e, -e], [-e, e], [e, e]].every(([a, b]) => wet(x + a, y + b));
    if (!inWard.has(k) && (!wood || sea)) continue;
    const [i, j] = [Math.floor(cx / WOOD_CELLS), Math.floor(cy / WOOD_CELLS)];
    const mid = (n: number) => (n + 0.5) * WOOD_CELLS * CELL;
    const chunk = `${i}:${j}`;
    wood?.expect(chunk);
    waiting.push({ k, x, y, chunk, d: Math.hypot(x0 + mid(i), y0 + mid(j)) + i * 1e-3 + j * 1e-6 });
  }
  waiting.sort((a, b) => b.d - a.d);
  const total = waiting.length;
  for (let i = waiting.length - 1; i >= 0; i--) roofs.survey(waiting[i].x, waiting[i].y, CELL / 2);

  return {
    scene,
    /** Biến dùng chung, gồm vùng nhìn gần và tấm bóng đổ. */
    shared,
    /** Gọi mỗi khung hình trước khi vẽ. `focus`: điểm giữa màn; `far`: khoảng cách từ mắt tới đó. Trả về true khi còn việc. */
    update(renderer: WebGLRenderer, focus: { x: number; y: number }, far: number, eye: Vector3): boolean {
      scene.visible = close;
      if (!close) {
        near.value.z = 0;
        return false;
      }
      flat.visible = deck.visible = eye.z < 2600;
      const on = far < FAR_M;
      if (on && groundBuilt === "not") buildGround(renderer);
      groundMesh.visible = on && groundBuilt === "done";
      const started = performance.now();
      const idle = () => {
        while (waiting.length && performance.now() - started < IDLE_MS) {
          const w = waiting[waiting.length - 1];
          if (!roofs.survey(w.x, w.y, CELL / 2 + 4)) break;
          waiting.pop();
          let b = built.get(w.k);
          if (!b?.complete) b = buildCell(w.k);
          if (inWard.has(w.k)) built.set(w.k, b);
          wood?.put(w.chunk, b.trees);
        }
        return waiting.length > 0 || (wood?.growing() ?? false);
      };
      if (!on) {
        near.value.z = 0;
        shadowU.uShadowOn.value = 0;
        filled.x = Infinity;
        for (const t of [...kits, ...plantSets]) t.mesh.visible = false;
        return idle();
      }
      const radius = Math.min(Math.max(far * 1.15, 620), NEAR_MAX_M) * Math.min((FAR_M - far) / 1600, 1);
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
      let made = 0;
      for (const [, k] of want) {
        if (performance.now() - started > NEAR_MS) break;
        // Có ảnh khảo sát rồi hẵng dựng, để nhà không đổi màu, đổi kiểu sau khi đã hiện.
        const x = x0 + ((k % cols) + 0.5) * CELL;
        const y = y0 + (Math.floor(k / cols) + 0.5) * CELL;
        if (!roofs.survey(x, y, CELL / 2 + 4, true)) continue;
        built.set(k, buildCell(k));
        made++;
        dirty = true;
      }
      const behind = made ? true : idle();
      const now = performance.now();
      const changed = Math.hypot(focus.x - filled.x, focus.y - filled.y) > Math.max(radius * 0.07, 30) || Math.abs(radius - filled.r) > radius * 0.08 || (far < 700 && eye.distanceTo(filled.eye) > 25);
      if ((changed && now - lastFill > 60) || (dirty && now - lastFill > 350)) {
        fill(focus.x, focus.y, radius, eye);
        dirty = false;
        lastFill = now;
      }
      const sharp = Math.min(Math.max(far * 0.9, 190), 620);
      if ((shadowDirty || Math.abs(sharp - sharpNow) > sharpNow * 0.25) && shadowsOn) castShadows(renderer, sharp);
      return want.length > 0 || dirty || changed || behind;
    },
    /** Chọn cây xa lọt vào khung nhìn; gọi mỗi lượt vẽ. */
    cull: (frustum: Frustum, eye: Vector3) => wood?.cull(frustum, eye, near.value),
    /** Hướng mặt tiền của căn (radian, từ trục đông). Nhà ống quay đầu hồi ra đường, còn lại quay cạnh dài. */
    facing: (i: number) => H.angle[i] + turn[i] + (kitOf[i] === KIT.tube2 || kitOf[i] === KIT.tube3 ? 0 : -Math.PI / 2),
    /** Tắt phần nhìn gần cho máy không kham nổi: còn khối nhà gọn, nước và đường cứu. */
    setClose(on: boolean) {
      close = on;
    },
    setShadows(on: boolean) {
      shadowsOn = on;
      shadowDirty = on;
      if (!on) shadowU.uShadowOn.value = 0;
    },
    stats: () => ({ ...shown, wood: wood?.drawn() ?? 0, prepared: total ? 1 - waiting.length / total : 1 }),
    dispose() {
      abort.abort();
      for (const m of mats) m.dispose();
      for (const t of [...kits, ...plantSets]) t.g.dispose();
      roads.flat.dispose();
      roads.deck.dispose();
      groundGeo.dispose();
      wood?.dispose();
      land?.dispose();
      for (const p of passes) p.target.dispose();
    },
  };
}
