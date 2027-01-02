/** Số liệu biển theo ô và ô nước vẽ sẵn cho lớp phủ địa hình. Ô nước vẽ bằng card đồ họa nên không chiếm luồng chính. */
import { VectorTile } from "@mapbox/vector-tile";
import type { AddProtocolAction, StyleSpecification } from "maplibre-gl";
import { PbfReader } from "pbf";
import type { PMTiles } from "pmtiles";
import { BufferAttribute, BufferGeometry, Camera, LinearFilter, Mesh, NoBlending, NoColorSpace, Scene, ShaderMaterial, Texture, Vector3, Vector4, WebGLRenderer } from "three";
import { fillFresh, freshPath, toneSheet, toneSpot } from "./fresh-water";
import { roadRank } from "./near-tiles";
import { SEA_TILE_FRAG, SEA_TILE_VERT } from "./sea-shaders";
import { EARTH_M } from "./tiles";

export const SEA_PROTOCOL = "bien";
/** Mức mịn nhất của ô số liệu, và mức có đa giác bờ đầy đủ. */
const DATA_Z = 13;
const SHORE_Z = 14;
const KEEP = 120;
/** Từ mức này sông hồ được tô; xa hơn thì sông chỉ còn vài điểm ảnh. */
const RIVER_Z = 8;
/** Bề rộng chừa lại trên nước cho cầu trong ảnh chụp, theo hạng đường (m). */
const BRIDGE_M = [30, 24, 16, 12, 10, 8];
/** Xa hơn mức này cầu mảnh hơn nửa điểm ảnh. */
const BRIDGE_Z = 12;
/** Ô nền: đủ thô để một, hai ô phủ kín nơi vừa bay tới, đủ mịn để chừa bờ không quá 120 m. */
const BASE_Z = 10;

/** Thêm mặt nước vào kiểu bản đồ, ngay trên ảnh vệ tinh: ảnh mặt biển ghép từ nhiều ngày nên lệch màu, có chỗ gần như đen.
 * Ô nền đứng đầu danh sách để được tải trước ảnh vệ tinh, giữ màu biển trong lúc chờ; ô mịn tải sau ảnh. */
export function withSea(style: StyleSpecification): StyleSpecification {
  const at = style.layers.findIndex((l) => l.id === "bong-nui");
  const tiles = (tail: string) => [`${SEA_PROTOCOL}://{z}/{x}/{y}${tail}`];
  return {
    ...style,
    sources: { "bien-nen": { type: "raster", tiles: tiles("/nen"), tileSize: 256, maxzoom: BASE_Z }, ...style.sources, bien: { type: "raster", tiles: tiles(""), tileSize: 256, maxzoom: 17 } },
    layers: [
      ...style.layers.slice(0, at),
      { id: "bien-nen", type: "raster", source: "bien-nen", minzoom: BASE_Z, paint: { "raster-fade-duration": 0 } },
      { id: "bien", type: "raster", source: "bien", paint: { "raster-fade-duration": 200 } },
      ...style.layers.slice(at),
    ],
  };
}

export type SeaPart = { key: string; img: ImageBitmap; at: [number, number, number] };
/** Ô `z/x/y` nằm ở đâu trong ô cha mức `to`: góc và cạnh, 0–1. */
export const within = (z: number, x: number, y: number, to: number): [number, number, number] => {
  const k = 2 ** (z - to);
  return [(x % k) / k, (y % k) / k, 1 / k];
};
/** Góc và cạnh của ô theo lưới vân đáy (cạnh lưới khoảng 38 m), cuộn vòng để số thực 32 bit còn chính xác. */
export const seaGrid = (z: number, x: number, y: number): [number, number, number] => {
  const k = 2 ** (20 - z);
  return [(x * k) % 4096, (y * k) % 4096, k];
};
export const parentOf = (z: number, x: number, y: number, to: number): [number, number, number] => [to, x >> (z - to), y >> (z - to)];

/** Giữ `max` mục dùng gần nhất; hỏng thì bỏ ra để lần sau xin lại. */
function remember<T>(max: number, make: (key: string) => Promise<T>, gone: (v: T) => void = () => {}) {
  const all = new Map<string, Promise<T>>();
  return (key: string) => {
    let p = all.get(key);
    if (p) all.delete(key);
    else {
      p = make(key);
      p.catch(() => all.delete(key));
    }
    all.set(key, p);
    if (all.size > max) {
      const [old, v] = all.entries().next().value!;
      all.delete(old);
      v.then(gone, () => {});
    }
    return p;
  };
}
const split = (key: string) => key.split("/").map(Number) as [number, number, number];

export function createSeaTiles(sea: PMTiles, water: PMTiles, roads: PMTiles) {
  const data = remember(KEEP, async (key) => {
    const r = await sea.getZxy(...split(key));
    return r ? createImageBitmap(new Blob([r.data], { type: "image/webp" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" }) : null;
  });
  const layerOf = async (src: PMTiles, key: string, name: string) => {
    const r = await src.getZxy(...split(key));
    return r && new VectorTile(new PbfReader(new Uint8Array(r.data))).layers[name];
  };
  const inland = remember(KEEP, async (key) => {
    const layer = await layerOf(water, key, "water");
    const path = layer && freshPath(layer, split(key)[0]);
    if (!path) return null;
    const lines = split(key)[0] < BRIDGE_Z ? null : await layerOf(roads, key, "roads");
    const bridges: { path: Path2D; m: number }[] = [];
    for (let i = 0; i < (lines?.length ?? 0); i++) {
      const f = lines!.feature(i);
      const rank = roadRank(f.properties.class);
      if (f.properties.bridge !== true || rank < 0) continue;
      const b = new Path2D();
      for (const line of f.loadGeometry()) line.forEach((p, j) => b[j ? "lineTo" : "moveTo"](p.x / lines!.extent, p.y / lines!.extent));
      bridges.push({ path: b, m: BRIDGE_M[rank] });
    }
    return { path, bridges };
  });
  const pixels = remember(24, async (key) => {
    const img = await data(key);
    if (!img) return null;
    const g = new OffscreenCanvas(img.width, img.height).getContext("2d", { willReadFrequently: true })!;
    g.drawImage(img, 0, 0);
    return g.getImageData(0, 0, img.width, img.height).data;
  });
  const shape = remember(KEEP, async (key) => {
    const layer = await layerOf(water, key, "water");
    if (!layer) return null;
    // Mọi mảnh biển chung một nét vẽ: hai mảnh kề nhau không hở đường mảnh ở giữa.
    const path = new Path2D();
    const k = 1 / layer.extent;
    let any = false;
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i);
      if (f.type !== 3 || (f.properties.class !== "ocean" && f.properties.class !== "lagoon")) continue;
      any = true;
      for (const ring of f.loadGeometry()) {
        ring.forEach((p, j) => (j ? path.lineTo(p.x * k, p.y * k) : path.moveTo(p.x * k, p.y * k)));
        path.closePath();
      }
    }
    return any ? path : null;
  });

  return {
    /** Ô số liệu mịn nhất chứa ô này; xa bờ chỉ có ô cha. */
    async data(z: number, x: number, y: number): Promise<SeaPart | null> {
      for (let to = Math.min(z, DATA_Z); to >= 0; to--) {
        const key = parentOf(z, x, y, to).join("/");
        const img = await data(key);
        if (img) return { key, img, at: within(z, x, y, to) };
      }
      return null;
    },
    /** Đường bờ thật, `px` điểm mỗi cạnh; null khi ở mức xa hoặc ngoài vùng có đa giác. */
    async shore(z: number, x: number, y: number, px: number): Promise<OffscreenCanvas | null> {
      if (z < SHORE_Z) return null;
      const path = await shape(parentOf(z, x, y, SHORE_Z).join("/"));
      if (!path) return null;
      const [u, v, size] = within(z, x, y, SHORE_Z);
      const g = new OffscreenCanvas(px, px).getContext("2d")!;
      const k = px / size;
      g.setTransform(k, 0, 0, k, -u * k, -v * k);
      g.fill(path, "nonzero");
      return g.canvas;
    },
    /** Sông và hồ lớn, chừa chỗ cầu bắc qua; null khi ô không có. */
    async river(z: number, x: number, y: number, px: number): Promise<OffscreenCanvas | null> {
      if (z < RIVER_Z) return null;
      const to = Math.min(z, SHORE_Z);
      const all = await inland(parentOf(z, x, y, to).join("/"));
      if (!all) return null;
      const [u, v, size] = within(z, x, y, to);
      const g = new OffscreenCanvas(px, px).getContext("2d")!;
      const k = px / size;
      g.setTransform(k, 0, 0, k, -u * k, -v * k);
      fillFresh(g, all.path);
      g.globalCompositeOperation = "destination-out";
      const side = (2 * Math.PI * EARTH_M) / 2 ** to;
      for (const b of all.bridges) {
        g.lineWidth = Math.max(b.m / side, 0.7 / k);
        g.stroke(b.path);
      }
      return g.canvas;
    },
    /** Số liệu thô của ô chi tiết sát bờ chứa ô này, để biết dải đất sau bãi cát; xa bờ thì null. */
    async raw(z: number, x: number, y: number): Promise<{ px: Uint8ClampedArray; at: [number, number, number] } | null> {
      const px = await pixels(parentOf(z, x, y, DATA_Z).join("/"));
      return px && { px, at: within(z, x, y, DATA_Z) };
    },
  };
}
export type SeaTiles = ReturnType<typeof createSeaTiles>;

export function seaTexture(img: ImageBitmap | OffscreenCanvas) {
  const t = new Texture(img);
  Object.assign(t, { flipY: false, colorSpace: NoColorSpace, generateMipmaps: false, minFilter: LinearFilter, magFilter: LinearFilter, needsUpdate: true });
  return t;
}

/** Vẽ một ô nước thành ảnh cho MapLibre phủ lên địa hình. Ô toàn đất trả ảnh trống. */
export function seaProtocol(tiles: SeaTiles): { load: AddProtocolAction; dispose: () => void } {
  let kit: { renderer: WebGLRenderer; canvas: OffscreenCanvas; mat: ShaderMaterial; scene: Scene; camera: Camera; blank: Texture } | null = null;
  const tools = () => {
    if (kit) return kit;
    const canvas = new OffscreenCanvas(256, 256);
    const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: false, depth: false, powerPreference: "high-performance" });
    const blank = seaTexture(new OffscreenCanvas(1, 1));
    const mat = new ShaderMaterial({
      vertexShader: SEA_TILE_VERT,
      fragmentShader: SEA_TILE_FRAG,
      blending: NoBlending,
      depthTest: false,
      depthWrite: false,
      uniforms: { uSea: { value: null }, uSeaAt: { value: new Vector3() }, uShore: { value: blank }, uShoreAt: { value: new Vector3() }, uGrid: { value: new Vector3() }, uPx: { value: 1 }, uBase: { value: 0 }, uRiver: { value: blank }, uRiverOn: { value: 0 }, uFreshMap: { value: null }, uFreshAt: { value: new Vector4() } },
    });
    const g = new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    const mesh = new Mesh(g, mat);
    mesh.frustumCulled = false;
    const scene = new Scene().add(mesh);
    return (kit = { renderer, canvas, mat, scene, camera: new Camera(), blank });
  };
  let tone: Texture | null = null;
  const held = new Map<string, Texture>();
  const textureOf = (p: SeaPart) => {
    const have = held.get(p.key);
    const t = have ?? seaTexture(p.img);
    held.delete(p.key);
    held.set(p.key, t);
    if (held.size > 32) {
      const [old, x] = held.entries().next().value!;
      held.delete(old);
      x.dispose();
    }
    return t;
  };
  return {
    load: async (req, abort) => {
      const [z, x, y] = split(req.url.replace(/^.*:\/\//, ""));
      const px = z < SHORE_Z && z !== BASE_Z ? 256 : 512;
      const base = req.url.endsWith("/nen");
      const [part, shore, river, sheet] = await Promise.all([tiles.data(z, x, y), base ? null : tiles.shore(z, x, y, px), base ? null : tiles.river(z, x, y, px), base ? null : toneSheet()]);
      if (abort.signal.aborted) throw new DOMException("aborted", "AbortError");
      if (!part && !river) return { data: await createImageBitmap(new ImageData(1, 1)) };
      const { renderer, canvas, mat, scene, camera, blank } = tools();
      const line = shore && seaTexture(shore);
      const u = mat.uniforms;
      // Ô toàn đất: tấm trống đọc ra là cách biển rất xa, không phủ.
      u.uSea.value = part ? textureOf(part) : blank;
      (u.uSeaAt.value as Vector3).set(...(part?.at ?? [0, 0, 0]));
      (u.uGrid.value as Vector3).set(...seaGrid(z, x, y));
      u.uShore.value = line ?? blank;
      (u.uShoreAt.value as Vector3).set(0, 0, line ? 1 : 0);
      u.uPx.value = ((2 * Math.PI * EARTH_M) / 2 ** z / px) * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + 0.5)) / 2 ** z))));
      u.uBase.value = base ? 1 : 0;
      const fresh = river && sheet && seaTexture(river);
      if (sheet) u.uFreshMap.value = tone ??= seaTexture(sheet);
      u.uRiver.value = fresh ?? blank;
      u.uRiverOn.value = fresh ? (z === RIVER_Z ? 0.6 : 1) : 0;
      (u.uFreshAt.value as Vector4).set(...toneSpot(x / 2 ** z, y / 2 ** z, 1 / 2 ** z));
      renderer.setSize(px, px, false);
      renderer.render(scene, camera);
      line?.dispose();
      fresh?.dispose();
      return { data: canvas.transferToImageBitmap() };
    },
    dispose() {
      for (const t of held.values()) t.dispose();
      held.clear();
      tone?.dispose();
      kit?.mat.dispose();
      kit?.renderer.dispose();
      kit?.renderer.forceContextLoss();
      kit = null;
    },
  };
}
