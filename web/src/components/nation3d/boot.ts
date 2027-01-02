/**
 * Mở bản đồ 3D cả nước trong một khung: nguồn dữ liệu, địa hình, biển, nhà và tên hai quần đảo. Dùng chung cho màn Toàn
 * cảnh và Bàn trực, để hai nơi không bao giờ vẽ hai đất nước khác nhau.
 */
import type { MapOptions, Map as MLMap, Marker } from "maplibre-gl";
import { drawsOnCpu, sharpRatio } from "@/components/province3d/gpu";
import { imageryUrl } from "@/components/province3d/map-style";
import { TOKENS } from "@/design/tokens";
import { VN_PROVINCES_URL } from "@/lib/config";
import { cloudPatched } from "./cloud-patch";
import { ARCHIPELAGOS, centre, provincesOf, shortName, type BBox4, type Commune } from "./communes";
import { createNationLayer, type NationLayer } from "./house-layer";
import { LANDMARK_DIR, type Landmark } from "./landmarks";
import { VN_DATA, keepSharpFar, nationStyle } from "./nation-style";
import { shapesOf, type Shape } from "./scope";
import { createSeaLayer } from "./sea-layer";
import { SEA_PROTOCOL, createSeaTiles, seaProtocol, withSea } from "./sea-tiles";
import { shareTiles } from "./shared-tiles";
import { DEM_SCHEME, sharpDem, withSharpDem } from "./sharp-dem";
import { steady } from "./steady-source";
import { skipIdlePairs } from "./terrain-pairs";

/** Khung mở đầu phải thấy trọn đất liền, Hoàng Sa và Trường Sa. */
export const VN: BBox4 = [102.1, 7.2, 116.4, 23.4];

export type NationMap = {
  map: MLMap;
  layer: NationLayer;
  waves: ReturnType<typeof createSeaLayer> | null;
  Ctor: typeof Marker;
  communes: Commune[];
  sights: Landmark[];
  shapes: Shape[];
  dispose: () => void;
};

const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** `missing`: máy chủ này không có dữ liệu cả nước. `null`: màn đã đóng trong lúc chờ. */
export async function openNation(
  box: () => HTMLElement | null,
  signal: AbortSignal,
  opts: { view: Partial<MapOptions>; credit: string; onLost: () => void; onReady: (n: NationMap) => void },
): Promise<NationMap | "missing" | null> {
  const base = window.location.origin;
  const [ml, pm, list, borders, sights] = await Promise.all([
    import("maplibre-gl"),
    import("pmtiles"),
    fetch(`${VN_DATA}/communes.json`, { signal }).then((r) => (r.ok ? (r.json() as Promise<{ communes: Commune[] }>) : null)),
    fetch(VN_PROVINCES_URL, { signal }).then((r) => {
      if (!r.ok) throw new Error("ranh giới tỉnh");
      return r.json() as Promise<GeoJSON.FeatureCollection>;
    }),
    // Thiếu bảng này thì bản đồ vẫn chạy, chỉ không có danh thắng.
    fetch(`${LANDMARK_DIR}/bang.json`, { signal }).then((r) => (r.ok ? (r.json() as Promise<Landmark[]>) : []), () => []),
    document.fonts.load('600 13px "Be Vietnam Pro"'),
  ]);
  const container = box();
  if (signal.aborted || !container) return null;
  if (!list) return "missing";
  ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
  // Ô nước chờ dữ liệu cũng giữ suất tải; mặc định 16 suất thì ảnh vệ tinh phải đứng đợi.
  ml.setMaxParallelImageRequests(48);
  const protocol = new pm.Protocol();
  ml.addProtocol("pmtiles", protocol.tile);
  const lite = drawsOnCpu();
  const open = (f: string) => new pm.PMTiles(steady(new pm.FetchSource(`${base}${VN_DATA}/${f}.pmtiles`)));
  const [water, roads, surface] = ["water", "roads-2", "be-mat"].map((f) => shareTiles(open(f)));
  protocol.add(water);
  protocol.add(roads);
  const seaTiles = createSeaTiles(open("bien"), water, roads);
  const sea = seaProtocol(seaTiles);
  ml.addProtocol(SEA_PROTOCOL, sea.load);
  const waves = lite ? null : createSeaLayer(ml, seaTiles, still);
  const terrain = open("terrain");
  ml.addProtocol(DEM_SCHEME, sharpDem(terrain, open("vach-3"), open("vien")));
  const style = withSea(nationStyle(list.communes, provincesOf(list.communes), base, sights));
  const map = new ml.Map({
    container,
    style: lite ? style : withSharpDem(style),
    ...opts.view,
    minZoom: 2.5,
    maxZoom: 19.5,
    maxPitch: 75,
    // Rộng hơn lãnh thổ nhiều để điện thoại lùi ra vẫn thấy trọn đất nước phía trên tấm thông tin.
    maxBounds: [[60, -35], [160, 55]],
    attributionControl: false,
    doubleClickZoom: false,
    canvasContextAttributes: { antialias: !lite, powerPreference: "high-performance" },
    pixelRatio: lite ? 0.5 : sharpRatio(),
  });
  map.addControl(new ml.AttributionControl({ compact: false, customAttribution: opts.credit }), "bottom-left");
  const layer = createNationLayer(
    ml,
    { houses: open("houses-3"), terrain, roads, water, surface, coast: seaTiles.raw },
    { lite, landmarks: sights, imageryUrl: lite || !imageryUrl ? undefined : cloudPatched(imageryUrl, open("anh-va-gan-3")), onError: opts.onLost },
  );
  const nation: NationMap = {
    map,
    layer,
    waves,
    Ctor: ml.Marker,
    communes: list.communes,
    sights,
    shapes: shapesOf(borders),
    dispose: () => {
      map.remove();
      sea.dispose();
    },
  };
  // Không chờ "load": sự kiện đó đợi đủ ảnh vệ tinh, mạng chậm thì cảnh 3D có sẵn cũng phải đứng chờ.
  map.once("style.load", () => {
    map.addLayer(layer, "ten-tinh");
    if (waves) map.addLayer(waves, "ten-tinh");
    skipIdlePairs(map.terrain);
    keepSharpFar(map);
    nameIsles(nation);
    opts.onReady(nation);
  });
  map.scrollZoom.setWheelZoomRate(1 / 320);
  map.on("error", () => undefined);
  return nation;
}

/** Hai quần đảo luôn có tên, ở mọi mức nhìn xa. */
function nameIsles({ map, Ctor, communes }: NationMap) {
  for (const c of communes.filter((x) => ARCHIPELAGOS.includes(x.name))) {
    const el = document.createElement("div");
    el.className = "pointer-events-none text-center text-ui-sm font-semibold whitespace-nowrap";
    el.style.color = TOKENS.dark["map-label"];
    el.style.textShadow = `0 0 3px ${TOKENS.dark["map-ink"]}, 0 0 6px ${TOKENS.dark["map-ink"]}`;
    el.textContent = `Quần đảo ${shortName(c.name)} (Việt Nam)`;
    new Ctor({ element: el }).setLngLat(centre(c.bbox)).addTo(map);
  }
}
