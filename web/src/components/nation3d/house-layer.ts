/**
 * Lớp nhà cả nước. Chỉ tải và vẽ các ô quanh chỗ đang nhìn; chân nhà đặt theo đúng mô hình độ cao của địa hình; màu mái
 * lấy từ ảnh vệ tinh ở tâm nhà (không có ảnh thì dùng màu minh họa).
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import type { PMTiles } from "pmtiles";
import { BufferAttribute, Camera, Color, DoubleSide, Frustum, InstancedBufferAttribute, InstancedBufferGeometry, LessDepth, Matrix4, Mesh, Scene, ShaderMaterial, Sphere, Vector3, Vector4, WebGLRenderer } from "three";
import { SKY, SUN } from "@/components/province3d/palette";
import { DEM_Z, EARTH_M, HOUSE_Z, demAt, parseHouseTile, tilesAround, withoutSlopeSlabs, type HouseTile } from "./tiles";
import type { FloodShape } from "./flood-mask";
import { createLandmarkLayer } from "./landmark-layer";
import { withoutLandmarks, type Landmark } from "./landmarks";
import { createNearLayer } from "./near-layer";
import { HOUSE_FRAG, HOUSE_VERT, SHADOW_FRAG, SHADOW_VERT } from "./shaders";

export const NATION_LAYER_ID = "nha-ca-nuoc";
/** Từ mức này mới dựng nhà; xa hơn thì ảnh vệ tinh đã đủ. */
export const HOUSE_MIN_ZOOM = 13;
const MAX_TILES = 48;
const MAX_HOUSES = 320_000;
const KEEP_TILES = 90;
const LOADING = 5;
const N = 2 ** HOUSE_Z;
const TINT_Z = 16;
/** Chỉ lấy màu mái cho những ô gần tâm nhất, để không tốn lượt tải ảnh. */
const TINT_TILES = 14;

type Tile = { key: string; x: number; y: number; n: number; house: Mesh | null; shadow: Mesh | null; data: HouseTile | null; tint: "none" | "loading" | "done"; seen: number; top: number };

export type NationLayer = CustomLayerInterface & {
  stats: () => { tiles: number; houses: number; loading: number; calls: number; triangles: number; near: ReturnType<ReturnType<typeof createNearLayer>["stats"]> | null };
  /** Vùng ngập để lớp nhìn gần vẽ thành mặt nước. */
  setFlood: (shapes: FloodShape[]) => void;
  /** Nhà gần một điểm nhất, trong vòng `reach` mét. */
  houseAt: (lngLat: [number, number], reach: number) => { length: number; width: number; height: number; measured: boolean; at: [number, number] } | null;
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

/** Màu mái minh họa khi chưa có ảnh: ngói, tôn xanh xám, tôn sáng, tôn đỏ, xi măng. */
const ROOFS = [[150, 88, 66], [118, 132, 146], [184, 184, 178], [142, 74, 62], [150, 144, 134]];

export function createNationLayer(
  ml: typeof import("maplibre-gl"),
  src: { houses: PMTiles; terrain: PMTiles; roads: PMTiles; water: PMTiles; surface: PMTiles },
  opt: { lite?: boolean; landmarks?: Landmark[]; imageryUrl?: (z: number, x: number, y: number) => string; onError?: (e: unknown) => void } = {},
): NationLayer {
  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  let loading = 0;
  let tick = 0;
  let canvasSize = "";
  let drawn = { calls: 0, triangles: 0, houses: 0 };
  const abort = new AbortController();
  const tiles = new Map<string, Tile>();
  const dem = new Map<string, Promise<Uint8ClampedArray | null>>();
  const camera = new Camera();
  camera.matrixAutoUpdate = false;
  const scene = new Scene();
  const tpl = template();
  const eye4 = new Vector4();
  const m = new Matrix4();
  const frustum = new Frustum();
  const u = {
    uEye: { value: new Vector3() },
    uSun: { value: new Vector3(...SUN).normalize() },
    uFog: { value: new Color().setStyle(SKY.fog, "srgb-linear") },
    uFogFar: { value: 30000 },
    uGrow: { value: 1 },
    uNear: { value: new Vector3() },
  };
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
  const houseMat = new ShaderMaterial({ vertexShader: HOUSE_VERT, fragmentShader: HOUSE_FRAG, uniforms: u, side: DoubleSide });
  // Ghi độ sâu và chỉ nhận phần gần hơn hẳn: hai bóng chồng nhau không đậm gấp đôi.
  const shadowMat = new ShaderMaterial({ vertexShader: SHADOW_VERT, fragmentShader: SHADOW_FRAG, uniforms: u, side: DoubleSide, transparent: true, depthWrite: true, depthFunc: LessDepth });

  const pixels = async (blob: Blob) => {
    const bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const g = new OffscreenCanvas(256, 256).getContext("2d", { willReadFrequently: true })!;
    g.drawImage(bmp, 0, 0, 256, 256);
    bmp.close();
    return g.getImageData(0, 0, 256, 256).data;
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
    if (!res || abort.signal.aborted) return;
    const h = housesOf(res.data as ArrayBuffer, t.x, t.y, ground);
    const lat = Math.atan(Math.sinh(Math.PI * (1 - (2 * (t.y + 0.5)) / N)));
    const side = (2 * Math.PI * EARTH_M * Math.cos(lat)) / N;
    const pos = new Float32Array(h.n * 3);
    const size = new Float32Array(h.n * 4);
    const tint = new Uint8Array(h.n * 4);
    for (let i = 0; i < h.n; i++) {
      const z = ground ? demAt(ground, ((t.x % k) + h.x[i]) / k, ((t.y % k) + h.y[i]) / k) : 0;
      t.top = Math.max(t.top, z + h.height[i]);
      pos.set([(h.x[i] - 0.5) * side, (0.5 - h.y[i]) * side, z], i * 3);
      size.set([h.length[i], h.width[i], h.height[i], h.angle[i]], i * 4);
      tint.set([...ROOFS[h.seed[i] % ROOFS.length], h.seed[i]], i * 4);
    }
    const g = new InstancedBufferGeometry();
    g.setAttribute("position", tpl.position);
    g.setAttribute("normal", tpl.normal);
    g.setAttribute("aPart", tpl.part);
    g.setAttribute("aPos", new InstancedBufferAttribute(pos, 3));
    g.setAttribute("aSize", new InstancedBufferAttribute(size, 4));
    g.setAttribute("aTint", new InstancedBufferAttribute(tint, 4, true));
    g.instanceCount = h.n;
    t.data = h;
    t.n = h.n;
    t.house = new Mesh(g, houseMat);
    t.shadow = new Mesh(g, shadowMat);
    t.shadow.renderOrder = 1;
    for (const x of [t.house, t.shadow]) {
      x.frustumCulled = false;
      x.matrixAutoUpdate = false;
      x.visible = false;
      scene.add(x);
    }
  };

  /** Màu mái thật: đọc ảnh vệ tinh ở tâm nhà. Chỗ lá cây che (xanh lục) thì giữ màu minh họa. */
  const paint = async (t: Tile) => {
    const { house, data: h } = t;
    if (!opt.imageryUrl || !house || !h) return;
    t.tint = "loading";
    const k = 2 ** (TINT_Z - HOUSE_Z);
    const url = opt.imageryUrl;
    const imgs = await Promise.all(
      Array.from({ length: k * k }, (_, i) =>
        fetch(url(TINT_Z, t.x * k + (i % k), t.y * k + Math.floor(i / k)), { signal: abort.signal })
          .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
          .then(pixels)
          .catch(() => null),
      ),
    );
    if (abort.signal.aborted || !tiles.has(t.key)) return;
    const a = house.geometry.getAttribute("aTint") as InstancedBufferAttribute;
    const out = a.array as Uint8Array;
    for (let i = 0; i < h.n; i++) {
      const [fx, fy] = [h.x[i] * k, h.y[i] * k];
      const img = imgs[Math.floor(fy) * k + Math.floor(fx)];
      if (!img) continue;
      const q = (Math.floor((fy % 1) * 256) * 256 + Math.floor((fx % 1) * 256)) * 4;
      const [r, gr, b] = [img[q], img[q + 1], img[q + 2]];
      const lum = r * 0.3 + gr * 0.59 + b * 0.11;
      if ((gr > r * 1.06 && gr > b * 1.06) || lum < 42) continue;
      // Ảnh chụp đã có nắng và khí quyển: tăng nhẹ độ tươi để mái còn đúng sắc sau khi tô sáng lại.
      for (const [j, v] of [r, gr, b].entries()) out[i * 4 + j] = Math.min(Math.max(lum + (v - lum) * 1.25, 0) * 0.98, 235);
    }
    a.needsUpdate = true;
    t.tint = "done";
    map?.triggerRepaint();
  };

  const drop = (t: Tile) => {
    if (t.house && t.shadow) scene.remove(t.house, t.shadow);
    t.house?.geometry.dispose();
    tiles.delete(t.key);
  };

  const wanted = (): Tile[] => {
    if (!map || map.getZoom() < HOUSE_MIN_ZOOM) return [];
    const b = map.getBounds();
    const [nw, se, c] = [b.getNorthWest(), b.getSouthEast(), map.getCenter()].map((p) => ml.MercatorCoordinate.fromLngLat(p));
    const list = tilesAround({ x0: nw.x, y0: nw.y, x1: se.x, y1: se.y }, c, opt.lite ? 9 : MAX_TILES);
    let houses = 0;
    const out: Tile[] = [];
    for (const { x, y } of list) {
      const key = `${x}/${y}`;
      let t = tiles.get(key);
      if (!t) {
        if (loading >= LOADING) continue;
        t = { key, x, y, n: 0, house: null, shadow: null, data: null, tint: "none", seen: 0, top: 0 };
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
      if (houses > MAX_HOUSES && out.length) break;
      if (t.house) out.push(t);
    }
    if (map.getZoom() > 14.1 && opt.imageryUrl && !out.some((t) => t.tint === "loading")) {
      const next = out.slice(0, TINT_TILES).find((t) => t.tint === "none");
      if (next) void paint(next);
    }
    if (tiles.size > KEEP_TILES)
      for (const t of [...tiles.values()].filter((x) => x.house && x.seen !== tick).sort((p, q) => p.seen - q.seen).slice(0, tiles.size - KEEP_TILES)) drop(t);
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
        if (opt.landmarks?.length) marks = createLandmarkLayer(opt.landmarks, u, demTile, () => map?.triggerRepaint());
        if (!opt.lite) {
          const houses = async (x: number, y: number) => {
            const have = tiles.get(`${x}/${y}`)?.data;
            if (have) return have;
            const s = HOUSE_Z - DEM_Z;
            const [res, ground] = await Promise.all([src.houses.getZxy(HOUSE_Z, x, y, abort.signal), demTile(x >> s, y >> s)]);
            return res ? housesOf(res.data as ArrayBuffer, x, y, ground) : null;
          };
          near = createNearLayer({ roads: src.roads, water: src.water, surface: src.surface, houses, dem: demTile, pixels }, opt.imageryUrl, () => map?.triggerRepaint());
          near.setFlood(flood);
        }
      } catch (e) {
        renderer = null;
        opt.onError?.(e);
      }
    },
    render(_gl, o: CustomRenderMethodInput) {
      if (!renderer || !map) return;
      tick++;
      const list = wanted();
      for (const t of tiles.values()) if (t.house && t.shadow) t.house.visible = t.shadow.visible = false;
      drawn = { calls: 0, triangles: 0, houses: 0 };
      // Gốc tọa độ chạy theo tâm nhìn, nên số thực 32 bit của card đủ chính xác ở mọi nơi trên cả nước.
      const c = ml.MercatorCoordinate.fromLngLat(map.getCenter(), 0);
      const lat = (map.getCenter().lat * Math.PI) / 180;
      const flat = 1 / (2 * Math.PI * EARTH_M * Math.cos(lat));
      const up = c.meterInMercatorCoordinateUnits();
      camera.projectionMatrix.fromArray(o.defaultProjectionData.mainMatrix as unknown as number[]).multiply(m.makeTranslation(c.x, c.y, 0)).multiply(m.makeScale(flat, -flat, up));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      u.uEye.value.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      u.uFogFar.value = Math.max(26000, u.uEye.value.z * 7);
      const z = map.getZoom();
      u.uGrow.value = Math.min(Math.max((z - HOUSE_MIN_ZOOM) / 0.5, 0.02), 1);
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
        for (const mesh of [t.house!, t.shadow!]) {
          mesh.matrix.makeScale(k, k, 1).setPosition(x, y, 0);
          mesh.matrixWorldNeedsUpdate = true;
        }
        t.house!.visible = true;
        t.shadow!.visible = !opt.lite && z > 14 && Math.hypot(x - u.uEye.value.x, y - u.uEye.value.y) < 7000;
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
      if (busy) map.triggerRepaint();
      if (loading < LOADING && tiles.size < MAX_TILES && loading > 0) map.triggerRepaint();
    },
    onRemove() {
      abort.abort();
      for (const t of [...tiles.values()]) drop(t);
      near?.dispose();
      near = null;
      marks?.dispose();
      marks = null;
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
    houseAt([lng, lat], reach) {
      const p = ml.MercatorCoordinate.fromLngLat([lng, lat]);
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
      const at = new ml.MercatorCoordinate((t.x + h.x[best]) / N, (t.y + h.y[best]) / N).toLngLat();
      return { length: h.length[best], width: h.width[best], height: h.height[best], measured: h.measured[best] === 1, at: [at.lng, at.lat] };
    },
  };
}
