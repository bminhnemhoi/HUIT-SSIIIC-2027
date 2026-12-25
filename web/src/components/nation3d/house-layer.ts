/**
 * Lớp nhà cả nước. Chỉ tải và vẽ các ô quanh chỗ đang nhìn; chân nhà đặt theo đúng mô hình độ cao của địa hình; màu mái
 * lấy từ ảnh vệ tinh ở tâm nhà (không có ảnh thì dùng màu minh họa).
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import type { PMTiles } from "pmtiles";
import { BufferAttribute, BufferGeometry, Camera, Color, DoubleSide, Frustum, InstancedBufferAttribute, InstancedBufferGeometry, LessDepth, Matrix4, Mesh, Scene, ShaderMaterial, Sphere, Vector3, Vector4, WebGLRenderer, type IUniform } from "three";
import { SKY, SUN } from "@/components/province3d/palette";
import { isPatch } from "./cloud-patch";
import { primer } from "./primer";
import { DEM_Z, EARTH_M, HOUSE_Z, demAt, parseHouseTile, tilesAround, withoutSlopeSlabs, type HouseTile } from "./tiles";
import type { FloodShape } from "./flood-mask";
import { createLandmarkLayer } from "./landmark-layer";
import { withoutLandmarks, type Landmark } from "./landmarks";
import { markBelt } from "./near-tiles";
import type { SeaTiles } from "./sea-tiles";
import { farTreeMaterial, plantTile, treesToDraw, type Grove } from "./far-trees";
import { createGroundMap } from "./ground-map";
import { createNearLayer } from "./near-layer";
import { HOUSE_FRAG, HOUSE_LEAN_FRAG, HOUSE_LEAN_VERT, HOUSE_VERT, SHADOW_FRAG, SHADOW_VERT } from "./shaders";
import { houseOnRay } from "./pick";
import { calmRoof } from "./roof-tone";
import { farTowerMaterial, farTowers } from "./towers";
import { drawnSign } from "./terrain-pairs";

export const NATION_LAYER_ID = "nha-ca-nuoc";
/** Từ mức này mới dựng nhà; xa hơn thì một căn nhà nhỏ hơn nửa điểm ảnh, ảnh vệ tinh đã đủ. */
export const HOUSE_MIN_ZOOM = 12.4;
/** Tải sẵn sớm hơn chừng này mức phóng, để lúc lại gần là có ngay. */
const AHEAD = 0.9;
const MAX_TILES = 64;
const MAX_HOUSES = 320_000;
/** Ô cách mắt quá mức này (m) thì vẽ nhà bằng khối gọn. */
const LEAN_M = 1500;
const KEEP_TILES = 100;
const LOADING = 8;
/** Một ô mới hiện dần trong chừng này giây. */
const BORN_S = 1.1;
/** Xa hơn mức này (m) thì bớt dần những căn nhỏ nhất. */
const ALL_HOUSES_M = 5000;
const N = 2 ** HOUSE_Z;
const TINT_Z = 16;
/** Chỗ đọc màu trên mái, theo phần dài và phần rộng của nhà tính từ tâm. */
const ROOF_SPOTS = [[0, 0], [0.28, 0.2], [-0.28, -0.2], [0.28, -0.2], [-0.28, 0.2]] as const;
/** Chỉ lấy màu mái cho những ô gần tâm nhất, để không tốn lượt tải ảnh. */
const TINT_TILES = 14;

type Tile = { key: string; x: number; y: number; n: number; order: Uint32Array | null; house: Mesh | null; lean: Mesh | null; shadow: Mesh | null; data: HouseTile | null; towers: Mesh | null; paintTowers: (() => void) | null; tint: "none" | "loading" | "done"; seen: number; top: number; ready: boolean; born: number; trees: Mesh | null; grove: Grove | "none" | "loading" | "empty" };

export type NationLayer = CustomLayerInterface & {
  stats: () => { tiles: number; houses: number; loading: number; calls: number; triangles: number; trees: number; near: ReturnType<ReturnType<typeof createNearLayer>["stats"]> | null };
  /** Vùng ngập để lớp nhìn gần vẽ thành mặt nước. */
  setFlood: (shapes: FloodShape[]) => void;
  /** Nhà gần một điểm nhất, trong vòng `reach` mét. */
  /** `point`: chỗ bấm trên màn (điểm ảnh CSS), để chọn đúng tòa nhà đang thấy ở đó. */
  houseAt: (lngLat: [number, number], reach: number, point?: { x: number; y: number }) => { length: number; width: number; height: number; measured: boolean; at: [number, number] } | null;
};

function template() {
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

/** Khối gọn cho ô xa và cho bóng đổ: tám góc tường, hai đầu nóc, mọi mặt dùng chung đỉnh. */
function leanTemplate() {
  const h = 0.5;
  const at = [-h, -h, 0, h, -h, 0, h, h, 0, -h, h, 0, -h, -h, 1, h, -h, 1, h, h, 1, -h, h, 1, -h, 0, 2, h, 0, 2];
  const index = [0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7, 5, 6, 9, 7, 4, 8, 4, 5, 9, 4, 9, 8, 6, 7, 8, 6, 8, 9];
  return { position: new BufferAttribute(new Float32Array(at), 3), index: new BufferAttribute(new Uint16Array(index), 1) };
}

/** Màu mái minh họa khi chưa có ảnh: ngói, tôn xanh xám, tôn sáng, tôn đỏ, xi măng. */
const ROOFS = [[150, 88, 66], [118, 132, 146], [184, 184, 178], [142, 74, 62], [150, 144, 134]];

export function createNationLayer(
  ml: typeof import("maplibre-gl"),
  src: { houses: PMTiles; terrain: PMTiles; roads: PMTiles; water: PMTiles; surface: PMTiles; /** Số liệu sát bờ của một ô, xem sea-tiles.ts. */ coast?: SeaTiles["raw"] },
  opt: { lite?: boolean; landmarks?: Landmark[]; imageryUrl?: (z: number, x: number, y: number) => string; onError?: (e: unknown) => void } = {},
): NationLayer {
  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  let loading = 0;
  let tick = 0;
  let reachTiles = 0;
  let lastTick = performance.now();
  let canvasSize = "";
  let drawn = { calls: 0, triangles: 0, houses: 0, trees: 0 };
  const abort = new AbortController();
  const tiles = new Map<string, Tile>();
  const dem = new Map<string, Promise<Uint8ClampedArray | null>>();
  const camera = new Camera();
  camera.matrixAutoUpdate = false;
  const scene = new Scene();
  const tpl = template();
  const lean = leanTemplate();
  const eye4 = new Vector4();
  const m = new Matrix4();
  const frustum = new Frustum();
  const ground = createGroundMap();
  const u = {
    ...ground.maps,
    ...ground.at(),
    uEye: { value: new Vector3() },
    uSun: { value: new Vector3(...SUN).normalize() },
    uFog: { value: new Color().setStyle(SKY.fog, "srgb-linear") },
    uFogFar: { value: 30000 },
    uGrow: { value: 1 },
    uNear: { value: new Vector3() },
    uBorn: { value: 1 },
    uReach: { value: 0 },
  };
  /** Cây xa dùng ảnh cây của lớp nhìn gần, nên máy nhẹ (không có lớp đó) thì không có. */
  const treeU: Record<string, IUniform> = { ...u, uLift: { value: 0.35 }, uClock: { value: 0 }, uTime: { value: 0 }, uRise: { value: 0 }, uFlood: { value: 0 } };
  let treeMat: ShaderMaterial | null = null;
  let planting = 0;
  /** Lần cuối tâm nhìn đổi chỗ. */
  let movedAt = 0;
  let centre = "";
  const started = performance.now();
  let near: ReturnType<typeof createNearLayer> | null = null;
  let flood: FloodShape[] = [];
  let marks: ReturnType<typeof createLandmarkLayer> | null = null;
  const taken = (opt.landmarks ?? []).flatMap((l) => l.thay_nha);
  const housesOf = (buf: ArrayBuffer, x: number, y: number, ground: Uint8ClampedArray | null) => {
    const h = withoutLandmarks(parseHouseTile(buf), { x, y, n: N }, taken);
    if (!ground) return h;
    const k = 2 ** (HOUSE_Z - DEM_Z);
    // Nhà sát mép có góc lấn sang ô bên: kẹp vào mép ô độ cao.
    const edge = (v: number) => Math.min(Math.max(v, 0), 0.9999);
    const side = (2 * Math.PI * EARTH_M) / Math.cosh(Math.PI * (1 - (2 * (y + 0.5)) / N)) / N;
    return withoutSlopeSlabs(h, side, (hx, hy) => demAt(ground, edge(((x % k) + hx) / k), edge(((y % k) + hy) / k)));
  };
  const towerMat = farTowerMaterial(u);
  const houseMat = new ShaderMaterial({ vertexShader: HOUSE_VERT, fragmentShader: HOUSE_FRAG, uniforms: u, side: DoubleSide });
  // Ghi độ sâu và chỉ nhận phần gần hơn hẳn: hai bóng chồng nhau không đậm gấp đôi.
  const leanMat = new ShaderMaterial({ vertexShader: HOUSE_LEAN_VERT, fragmentShader: HOUSE_LEAN_FRAG, uniforms: u, side: DoubleSide, defines: { LEAN: 1 } });
  const shadowMat = new ShaderMaterial({ defines: { LEAN: 1 }, vertexShader: SHADOW_VERT, fragmentShader: SHADOW_FRAG, uniforms: u, side: DoubleSide, transparent: true, depthWrite: true, depthFunc: LessDepth });

  const pixels = async (blob: Blob) => {
    const bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const g = new OffscreenCanvas(256, 256).getContext("2d", { willReadFrequently: true })!;
    g.drawImage(bmp, 0, 0, 256, 256);
    bmp.close();
    return g.getImageData(0, 0, 256, 256).data;
  };
  /** Ô mặt đất z14, đã đánh dấu dải cây sau bãi cát. */
  const groundTile = async (x: number, y: number) => {
    const [r, sea] = await Promise.all([src.surface.getZxy(HOUSE_Z, x, y, abort.signal), src.coast?.(HOUSE_Z, x, y).catch(() => null)]);
    if (!r) return null;
    const px = await pixels(new Blob([r.data], { type: "image/png" }));
    if (sea) markBelt(px, sea.px, sea.at);
    return px;
  };
  const demTile = (x: number, y: number) => {
    const key = `${x}/${y}`;
    let p = dem.get(key);
    if (!p) {
      p = src.terrain.getZxy(DEM_Z, x, y, abort.signal).then((r) => (r ? pixels(new Blob([r.data], { type: "image/png" })) : null));
      p.catch(() => dem.delete(key));
      dem.set(key, p);
      if (dem.size > 40) dem.delete(dem.keys().next().value!);
    }
    return p;
  };

  const build = async (t: Tile) => {
    const s = HOUSE_Z - DEM_Z;
    const k = 2 ** s;
    const [res, ground] = await Promise.all([src.houses.getZxy(HOUSE_Z, t.x, t.y, abort.signal), demTile(t.x >> s, t.y >> s)]);
    if (abort.signal.aborted) return;
    t.ready = true;
    t.born = performance.now();
    // Ô không có nhà (rừng, đồng trống) vẫn có cây.
    if (!res) return;
    const h = housesOf(res.data as ArrayBuffer, t.x, t.y, ground);
    const lat = Math.atan(Math.sinh(Math.PI * (1 - (2 * (t.y + 0.5)) / N)));
    const side = (2 * Math.PI * EARTH_M * Math.cos(lat)) / N;
    const pos = new Float32Array(h.n * 3);
    const size = new Float32Array(h.n * 4);
    const tint = new Uint8Array(h.n * 4);
    // Nhà to đứng trước: ô ở xa chỉ cần vẽ phần đầu của danh sách. `order[j]`: căn thứ mấy trong nguồn.
    const order = Uint32Array.from({ length: h.n }, (_, i) => i).sort((a, b) => h.length[b] * h.width[b] - h.length[a] * h.width[a]);
    for (let j = 0; j < h.n; j++) {
      const i = order[j];
      const z = ground ? demAt(ground, ((t.x % k) + h.x[i]) / k, ((t.y % k) + h.y[i]) / k) : 0;
      t.top = Math.max(t.top, z + h.height[i]);
      pos.set([(h.x[i] - 0.5) * side, (0.5 - h.y[i]) * side, z], j * 3);
      size.set([h.length[i], h.width[i], h.height[i], h.angle[i]], j * 4);
      tint.set([...ROOFS[h.seed[i] % ROOFS.length], h.seed[i]], j * 4);
    }
    const g = new InstancedBufferGeometry();
    g.setAttribute("position", tpl.position);
    g.setAttribute("normal", tpl.normal);
    g.setAttribute("aPart", tpl.part);
    g.setAttribute("aPos", new InstancedBufferAttribute(pos, 3));
    g.setAttribute("aSize", new InstancedBufferAttribute(size, 4));
    g.setAttribute("aTint", new InstancedBufferAttribute(tint, 4, true));
    g.instanceCount = h.n;
    const slim = new InstancedBufferGeometry();
    slim.setAttribute("position", lean.position);
    slim.setIndex(lean.index);
    for (const k of ["aPos", "aSize", "aTint"]) slim.setAttribute(k, g.getAttribute(k));
    slim.instanceCount = h.n;
    t.data = h;
    t.order = order;
    t.n = h.n;
    t.house = new Mesh(g, houseMat);
    t.lean = new Mesh(slim, leanMat);
    t.shadow = new Mesh(slim, shadowMat);
    t.shadow.renderOrder = 1;
    const high = farTowers(pos, size, tint);
    if (high) {
      t.towers = new Mesh(high.geometry, towerMat);
      t.paintTowers = high.paint;
    }
    for (const x of [t.house, t.lean, t.shadow, ...(t.towers ? [t.towers] : [])]) {
      x.frustumCulled = false;
      x.matrixAutoUpdate = false;
      x.visible = false;
      x.onBeforeRender = () => bornNow(t, x.material as ShaderMaterial);
      scene.add(x);
    }
  };
  /** Mỗi ô có tuổi riêng nhưng dùng chung vật liệu: đổi biến ngay trước khi vẽ ô đó. */
  const bornNow = (t: Tile, mat: ShaderMaterial) => {
    u.uBorn.value = Math.min((performance.now() - t.born) / 1000 / BORN_S, 1);
    mat.uniformsNeedUpdate = true;
  };

  const plant = async (t: Tile) => {
    t.grove = "loading";
    planting++;
    try {
      const s = HOUSE_Z - DEM_Z;
      const k = 2 ** s;
      const [surf, ground] = await Promise.all([groundTile(t.x, t.y), demTile(t.x >> s, t.y >> s)]);
      if (!surf) return void (t.grove = "empty");
      const phi = Math.atan(Math.sinh(Math.PI * (1 - (2 * (t.y + 0.5)) / N)));
      const side = (2 * Math.PI * EARTH_M * Math.cos(phi)) / N;
      const g = await plantTile(t.x, t.y, surf, side, (phi * 180) / Math.PI, (fx, fy) => (ground ? demAt(ground, ((t.x % k) + fx) / k, ((t.y % k) + fy) / k) : 0), () => !abort.signal.aborted && tiles.get(t.key) === t, () => performance.now() - movedAt < 250);
      if (!g) return void (t.grove = "empty");
      t.grove = g;
      treeMat ??= farTreeMaterial(treeU);
      const born = performance.now();
      const mesh = new Mesh(g.geometry, treeMat);
      mesh.frustumCulled = mesh.matrixAutoUpdate = mesh.visible = false;
      mesh.onBeforeRender = () => bornNow({ ...t, born }, treeMat!);
      t.trees = mesh;
      scene.add(mesh);
    } finally {
      planting--;
      map?.triggerRepaint();
    }
  };

  /** Màu mái thật: trung bình năm điểm ảnh vệ tinh trên mái; một điểm thì trúng mép hay bóng, cả phố lốm đốm. Chỗ lá cây che (xanh lục) thì bỏ. */
  const paint = async (t: Tile) => {
    const { house, data: h } = t;
    if (!opt.imageryUrl || !house || !h) return;
    t.tint = "loading";
    const k = 2 ** (TINT_Z - HOUSE_Z);
    const url = opt.imageryUrl;
    const imgs = await Promise.all(
      Array.from({ length: k * k }, (_, i) => {
        const from = url(TINT_Z, t.x * k + (i % k), t.y * k + Math.floor(i / k));
        if (isPatch(from)) return null;
        return fetch(from, { signal: abort.signal })
          .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
          .then(pixels)
          .catch(() => null);
      }),
    );
    if (abort.signal.aborted || !tiles.has(t.key)) return;
    const a = house.geometry.getAttribute("aTint") as InstancedBufferAttribute;
    const out = a.array as Uint8Array;
    const metre = (N * Math.cosh(Math.PI * (1 - (2 * (t.y + 0.5)) / N))) / (2 * Math.PI * EARTH_M);
    for (let o = 0; o < h.n; o++) {
      const i = t.order![o];
      const [c, s] = [Math.cos(h.angle[i]), Math.sin(h.angle[i])];
      const sum = [0, 0, 0];
      let seen = 0;
      for (const [u, v] of ROOF_SPOTS) {
        const [along, across] = [u * h.length[i] * metre, v * h.width[i] * metre];
        const [fx, fy] = [(h.x[i] + along * c - across * s) * k, (h.y[i] - along * s - across * c) * k];
        const img = fx >= 0 && fy >= 0 && fx < k && fy < k ? imgs[Math.floor(fy) * k + Math.floor(fx)] : null;
        if (!img) continue;
        const q = (Math.floor((fy % 1) * 256) * 256 + Math.floor((fx % 1) * 256)) * 4;
        const [r, gr, b] = [img[q], img[q + 1], img[q + 2]];
        if ((gr > r * 1.06 && gr > b * 1.06) || r * 0.3 + gr * 0.59 + b * 0.11 < 42) continue;
        for (const [j, w] of [r, gr, b].entries()) sum[j] += w;
        seen++;
      }
      if (!seen) continue;
      const mean = sum.map((w) => w / seen);
      const lum = mean[0] * 0.3 + mean[1] * 0.59 + mean[2] * 0.11;
      // Ảnh chụp đã có nắng và khí quyển: tăng nhẹ độ tươi để mái còn đúng sắc sau khi tô sáng lại.
      for (const [j, v] of calmRoof(mean.map((w) => Math.max(lum + (w - lum) * 1.25, 0))).entries()) out[o * 4 + j] = Math.min(v * 0.98, 235);
    }
    a.needsUpdate = true;
    t.paintTowers?.();
    t.tint = "done";
    map?.triggerRepaint();
  };

  const drop = (t: Tile) => {
    if (t.house && t.lean && t.shadow) scene.remove(t.house, t.lean, t.shadow);
    t.house?.geometry.dispose();
    t.lean?.geometry.dispose();
    if (t.towers) scene.remove(t.towers);
    t.towers?.geometry.dispose();
    if (t.trees) scene.remove(t.trees);
    t.trees?.geometry.dispose();
    tiles.delete(t.key);
  };

  const wanted = (): Tile[] => {
    if (!map || map.getZoom() < HOUSE_MIN_ZOOM - AHEAD) return [];
    const b = map.getBounds();
    const [nw, se, c] = [b.getNorthWest(), b.getSouthEast(), map.getCenter()].map((p) => ml.MercatorCoordinate.fromLngLat(p));
    const list = tilesAround({ x0: nw.x, y0: nw.y, x1: se.x, y1: se.y }, c, opt.lite ? 9 : MAX_TILES);
    let houses = 0;
    const out: Tile[] = [];
    const gap = ({ x, y }: { x: number; y: number }) => Math.max(Math.hypot(Math.max(Math.abs(x + 0.5 - c.x * N) - 0.5, 0), Math.max(Math.abs(y + 0.5 - c.y * N) - 0.5, 0)), 0.3);
    // Vùng có cảnh 3D dừng trước ô đầu tiên chưa xong; ngoài khung nhìn thì không tính.
    const full = Math.sqrt(opt.lite ? 9 : MAX_TILES) / 1.9;
    reachTiles = full;
    const stop = (at: { x: number; y: number }) => void (reachTiles = Math.min(reachTiles, gap(at)));
    for (const { x, y } of list) {
      const key = `${x}/${y}`;
      let t = tiles.get(key);
      if (!t) {
        stop({ x, y });
        if (loading >= LOADING) continue;
        t = { key, x, y, n: 0, order: null, house: null, lean: null, shadow: null, data: null, towers: null, paintTowers: null, tint: "none", seen: 0, top: 0, ready: false, born: 0, trees: null, grove: "none" };
        tiles.set(key, t);
        loading++;
        const me = t;
        build(t)
          .catch(() => {
            // Hỏng đường truyền: bỏ ra để lần vẽ sau xin lại, nhưng chờ một nhịp cho khỏi xin dồn dập.
            setTimeout(() => tiles.delete(me.key), 4000);
          })
          .finally(() => {
            loading--;
            map?.triggerRepaint();
          });
      }
      t.seen = tick;
      houses += t.n;
      if (houses > MAX_HOUSES && out.length) {
        stop(t);
        break;
      }
      if (t.ready) out.push(t);
      else stop(t);
    }
    if (near && planting < 2) {
      const next = out.find((t) => t.grove === "none");
      if (next) void plant(next).catch(() => void setTimeout(() => (next.grove = "none"), 4000));
    }
    if (map.getZoom() > 13.2 && opt.imageryUrl && !out.some((t) => t.tint === "loading")) {
      const next = out.slice(0, TINT_TILES).find((t) => t.house && t.tint === "none");
      if (next) void paint(next);
    }
    if (tiles.size > KEEP_TILES)
      for (const t of [...tiles.values()].filter((x) => x.ready && x.seen !== tick).sort((p, q) => p.seen - q.seen).slice(0, tiles.size - KEEP_TILES)) drop(t);
    return out;
  };

  return {
    id: NATION_LAYER_ID,
    type: "custom",
    renderingMode: "3d",
    onAdd(mm, gl) {
      map = mm;
      try {
        renderer = new WebGLRenderer({ canvas: mm.getCanvas(), context: gl, antialias: true });
        renderer.autoClear = false;
        // Hỏi lỗi shader bắt card dừng lại chờ, khựng vài trăm mili giây. Muốn tìm lỗi shader thì bật lại dòng này.
        renderer.debug.checkShaderErrors = false;
        if (opt.landmarks?.length) marks = createLandmarkLayer(opt.landmarks, u, demTile, () => map?.triggerRepaint());
        if (!opt.lite) {
          const houses = async (x: number, y: number) => {
            const have = tiles.get(`${x}/${y}`)?.data;
            if (have) return have;
            const s = HOUSE_Z - DEM_Z;
            const [res, ground] = await Promise.all([src.houses.getZxy(HOUSE_Z, x, y, abort.signal), demTile(x >> s, y >> s)]);
            return res ? housesOf(res.data as ArrayBuffer, x, y, ground) : null;
          };
          near = createNearLayer({ roads: src.roads, water: src.water, surface: src.surface, houses, dem: demTile, ground: groundTile, pixels }, opt.imageryUrl, ground, () => map?.triggerRepaint());
          near.setFlood(flood);
          Object.assign(treeU, near.foliage);
          treeMat ??= farTreeMaterial(treeU);
        }
        // Biên dịch ở nền ngay lúc mở trang, để lần đầu nhà và cây hiện ra không khựng hình.
        const warm = new Scene();
        for (const mat of [houseMat, leanMat, shadowMat, towerMat, treeMat]) if (mat) warm.add(new Mesh(primer(new BufferGeometry(), mat === houseMat || mat === towerMat), mat));
        void renderer.compileAsync(warm, new Camera());
      } catch (e) {
        renderer = null;
        opt.onError?.(e);
      }
    },
    prerender(gl, o: CustomRenderMethodInput) {
      if (!renderer || !map || map.getZoom() < HOUSE_MIN_ZOOM - AHEAD) return;
      const c = ml.MercatorCoordinate.fromLngLat(map.getCenter(), 0);
      ground.draw(gl as WebGL2RenderingContext, o, { x: c.x, y: c.y, unit: c.meterInMercatorCoordinateUnits() }, drawnSign(map.terrain));
    },
    render(_gl, o: CustomRenderMethodInput) {
      if (!renderer || !map) return;
      tick++;
      const list = wanted();
      for (const t of tiles.values()) {
        if (t.house && t.lean && t.shadow) t.house.visible = t.lean.visible = t.shadow.visible = false;
        if (t.towers) t.towers.visible = false;
        if (t.trees) t.trees.visible = false;
      }
      drawn = { calls: 0, triangles: 0, houses: 0, trees: 0 };
      // Gốc tọa độ chạy theo tâm nhìn, nên số thực 32 bit của card đủ chính xác ở mọi nơi trên cả nước.
      const c = ml.MercatorCoordinate.fromLngLat(map.getCenter(), 0);
      const spot = `${c.x},${c.y}`;
      if (spot !== centre) [centre, movedAt] = [spot, performance.now()];
      const lat = (map.getCenter().lat * Math.PI) / 180;
      const flat = 1 / (2 * Math.PI * EARTH_M * Math.cos(lat));
      const up = c.meterInMercatorCoordinateUnits();
      camera.projectionMatrix.fromArray(o.defaultProjectionData.mainMatrix as unknown as number[]).multiply(m.makeTranslation(c.x, c.y, 0)).multiply(m.makeScale(flat, -flat, up));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      u.uEye.value.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      u.uFogFar.value = Math.max(26000, u.uEye.value.z * 7);
      const z = map.getZoom();
      u.uGrow.value = Math.min(Math.max((z - HOUSE_MIN_ZOOM) / 0.8, 0), 1);
      // Viền ngoài nới ra từ từ, để ô mới tới không bật lên thành mảng vuông.
      const now = performance.now();
      const reach = reachTiles / N / flat;
      const was = u.uReach.value;
      u.uReach.value = was > reach * 1.6 || was === 0 ? reach : was + (reach - was) * Math.min(((now - lastTick) / 1000) * 2.5, 1);
      lastTick = now;
      let growing = Math.abs(reach - u.uReach.value) > reach * 0.01;
      treeU.uClock.value = ((now - started) / 1000) % 3600;
      ground.place(u, { x: c.x, y: c.y, unit: flat });
      frustum.setFromProjectionMatrix(camera.projectionMatrix);
      renderer.resetState();
      const busy = near?.update(renderer, o.defaultProjectionData.mainMatrix as unknown as number[], c, up, z) ?? false;
      near?.region(c, flat, u.uNear.value);
      const ball = new Sphere();
      for (const t of list) {
        const k = Math.cos(Math.atan(Math.sinh(Math.PI * (1 - (2 * (t.y + 0.5)) / N)))) ** -1 * Math.cos(lat);
        const [x, y] = [((t.x + 0.5) / N - c.x) / flat, (c.y - (t.y + 0.5) / N) / flat];
        ball.center.set(x, y, t.top / 2);
        ball.radius = 1900 + t.top / 2;
        if (!frustum.intersectsSphere(ball)) continue;
        for (const mesh of [t.house, t.lean, t.shadow, t.towers, t.trees]) {
          if (!mesh) continue;
          mesh.matrix.makeScale(k, k, 1).setPosition(x, y, 0);
          mesh.matrixWorldNeedsUpdate = true;
        }
        const apart = Math.max(Math.hypot(x - u.uEye.value.x, y - u.uEye.value.y, u.uEye.value.z - t.top) - 1700, 1);
        const shown = u.uGrow.value > 0;
        if (now - t.born < BORN_S * 1000) growing = true;
        if (t.house && t.lean && t.shadow) {
          const far = apart > LEAN_M;
          (t.house.geometry as InstancedBufferGeometry).instanceCount = (t.lean.geometry as InstancedBufferGeometry).instanceCount = Math.ceil(t.n * Math.min(Math.max(ALL_HOUSES_M / apart, 0.3), 1));
          t.house.visible = shown && !far;
          t.lean.visible = shown && far;
          if (t.towers) t.towers.visible = shown;
          t.shadow.visible = shown && !opt.lite && z > 13.4 && Math.hypot(x - u.uEye.value.x, y - u.uEye.value.y) < 7000;
        }
        if (t.trees && typeof t.grove === "object") {
          t.grove.geometry.instanceCount = treesToDraw(t.grove, apart);
          t.trees.visible = shown;
          drawn.trees += t.grove.geometry.instanceCount;
        }
        drawn.houses += t.n;
      }
      renderer.resetState();
      const canvas = renderer.domElement;
      const size = `${canvas.width}x${canvas.height}`;
      if (canvasSize !== size) {
        canvasSize = size;
        renderer.setViewport(0, 0, canvas.width, canvas.height);
      }
      renderer.render(scene, camera);
      drawn.calls = renderer.info.render.calls;
      drawn.triangles = renderer.info.render.triangles;
      near?.render(renderer);
      drawn.calls += renderer.info.render.calls;
      drawn.triangles += renderer.info.render.triangles;
      if (z > 10.5 && marks?.render(renderer, camera, c, flat, Math.cos(lat))) {
        drawn.calls += renderer.info.render.calls;
        drawn.triangles += renderer.info.render.triangles;
      }
      if (busy || growing || (planting === 0 && near && list.some((t) => t.grove === "none"))) map.triggerRepaint();
      if (loading < LOADING && tiles.size < MAX_TILES && loading > 0) map.triggerRepaint();
    },
    onRemove() {
      abort.abort();
      for (const t of [...tiles.values()]) drop(t);
      near?.dispose();
      near = null;
      marks?.dispose();
      marks = null;
      treeMat?.dispose();
      towerMat.dispose();
      leanMat.dispose();
      ground.dispose();
      houseMat.dispose();
      shadowMat.dispose();
      renderer?.dispose();
      renderer = null;
      map = null;
    },
    stats: () => ({ tiles: tiles.size, loading, ...drawn, near: near?.stats() ?? null }),
    setFlood(shapes) {
      flood = shapes;
      near?.setFlood(shapes);
    },
    houseAt([lng, lat], reach, point) {
      const p = ml.MercatorCoordinate.fromLngLat([lng, lat]);
      const told = (t: Tile, h: HouseTile, i: number) => {
        const at = new ml.MercatorCoordinate((t.x + h.x[i]) / N, (t.y + h.y[i]) / N).toLngLat();
        return { length: h.length[i], width: h.width[i], height: h.height[i], measured: h.measured[i] === 1, at: [at.lng, at.lat] as [number, number] };
      };
      if (point && map) {
        // Hệ mét của khung hình vừa vẽ: gốc ở tâm nhìn.
        const { clientWidth: w, clientHeight: tall } = map.getCanvas();
        const eye = u.uEye.value;
        const dir = new Vector3((point.x / w) * 2 - 1, 1 - (point.y / tall) * 2, 0).applyMatrix4(camera.projectionMatrixInverse).sub(eye).normalize();
        const mid = map.getCenter();
        const c = ml.MercatorCoordinate.fromLngLat(mid, 0);
        const flat = 1 / (2 * Math.PI * EARTH_M * Math.cos((mid.lat * Math.PI) / 180));
        let limit = (Math.hypot((p.x - c.x) / flat - eye.x, (c.y - p.y) / flat - eye.y) + reach) / Math.max(Math.hypot(dir.x, dir.y), 1e-6);
        let hit: { t: Tile; h: HouseTile; i: number } | null = null;
        for (const t of tiles.values()) {
          if (!t.data || !t.order || !t.house || !(t.house.visible || t.lean?.visible)) continue;
          const e = t.house.matrix.elements;
          const [k, x, y] = [e[0], e[12], e[13]];
          const { aPos, aSize } = t.house.geometry.attributes;
          const first = houseOnRay(aPos.array, aSize.array, t.n, [(eye.x - x) / k, (eye.y - y) / k, eye.z], [dir.x / k, dir.y / k, dir.z], limit);
          if (first) [hit, limit] = [{ t, h: t.data, i: t.order[first.index] }, first.t];
        }
        if (hit) return told(hit.t, hit.h, hit.i);
      }
      const t = tiles.get(`${Math.floor(p.x * N)}/${Math.floor(p.y * N)}`);
      if (!t?.data) return null;
      const h = t.data;
      const side = (2 * Math.PI * EARTH_M * Math.cos((lat * Math.PI) / 180)) / N;
      const [fx, fy] = [(p.x * N) % 1, (p.y * N) % 1];
      let best = -1;
      let gap = reach;
      for (let i = 0; i < h.n; i++) {
        const [dx, dy] = [(fx - h.x[i]) * side, (h.y[i] - fy) * side];
        const [c, s] = [Math.cos(h.angle[i]), Math.sin(h.angle[i])];
        const d = Math.hypot(Math.max(Math.abs(dx * c + dy * s) - h.length[i] / 2, 0), Math.max(Math.abs(dy * c - dx * s) - h.width[i] / 2, 0));
        if (d < gap) [best, gap] = [i, d];
      }
      if (best < 0) return null;
      return told(t, h, best);
    },
  };
}
