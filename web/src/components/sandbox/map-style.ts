/** Kiểu bản đồ của sa bàn nước dâng (F40 T022, T023, T050): địa hình, mặt nước theo HAND, nhà theo lớp độ sâu. */
import type * as Protomaps from "@protomaps/basemaps";
import type { ExpressionSpecification, LayerSpecification, StyleSpecification } from "maplibre-gl";
import { type BasemapFiles, basemapStyle } from "@/components/map/basemap";
import { MAP_COLORS } from "@/components/map/geo";
import { DEPTH_TONE, GROUND_TONE, SKY } from "@/components/province3d/palette";
import { TOKENS } from "@/design/tokens";
import type { SandboxHomes } from "@/lib/sandbox";

export const TERRAIN_SOURCE = "sb-dem";
export const HOMES_SOURCE = "sb-homes";
export const HOUSES_SOURCE = "sb-houses";
export const COMMUNES_SOURCE = "sb-communes";
export const NAMES_SOURCE = "sb-names";
export const WATER_LAYER = "sb-water";
export const DOT_LAYER = "sb-home-dots";
export const FLAT_LAYER = "sb-houses-2d";
export const SOLID_LAYER = "sb-houses-3d";
export const PICKED_LAYER = "sb-home-picked";

/** Bốn lớp độ sâu của chú giải, cạn tới sâu; mã trùng `DEPTH_VI`. */
export const DEPTH_STEPS = [
  { code: "duoi_0_5m", from: 0, color: DEPTH_TONE.shallow, alpha: 0.5 },
  { code: "0_5_1m", from: 50, color: DEPTH_TONE.shallow, alpha: 0.78 },
  { code: "1_2m", from: 100, color: DEPTH_TONE.mid, alpha: 0.82 },
  { code: "tren_2m", from: 200, color: DEPTH_TONE.deep, alpha: 0.86 },
] as const;

/** Thêm độ đục vào màu dạng #rrggbb. */
const withAlpha = (hex: string, alpha: number) => `${hex}${Math.round(alpha * 255).toString(16).padStart(2, "0")}`;

/**
 * Màu mặt nước ở mực `stageCm`: điểm ảnh có HAND ≤ mực thì có màu, đậm dần theo độ sâu; cao hơn mực thì trong suốt. Lớp
 * `color-relief` chỉ nhận biểu thức `interpolate`, nên mép nước là hai mốc sát nhau (0,5 cm và 2 cm trên mực).
 */
export function waterRamp(stageCm: number): ExpressionSpecification {
  const [edge, half, one, two] = DEPTH_STEPS;
  const at = (depthCm: number) => (stageCm - depthCm) / 100;
  return [
    "interpolate",
    ["linear"],
    ["elevation"],
    at(200),
    withAlpha(two.color, two.alpha),
    at(100),
    withAlpha(one.color, one.alpha),
    at(50),
    withAlpha(half.color, half.alpha),
    at(-0.5),
    withAlpha(edge.color, edge.alpha),
    at(-2),
    withAlpha(edge.color, 0),
  ] as unknown as ExpressionSpecification;
}

const HAND: ExpressionSpecification = ["get", "hand"];
const isWet = (stageCm: number) => ["<=", ["coalesce", HAND, 1e6], stageCm];

/** Hộ ngập phải nổi hơn hộ còn khô: chấm to và viền dày hơn, hộ khô chỉ là chấm nhỏ. */
export function dotSize(stageCm: number): { radius: ExpressionSpecification; ring: ExpressionSpecification } {
  const by = (stops: [zoom: number, wet: number, dry: number][]) =>
    ["interpolate", ["linear"], ["zoom"], ...stops.flatMap(([z, wet, dry]) => [z, ["case", isWet(stageCm), wet, dry]])] as unknown as ExpressionSpecification;
  return { radius: by([[8, 5, 2.5], [12, 8, 4.5], [16, 10, 7]]), ring: by([[8, 2, 0.75], [12, 3, 1.25], [16, 3, 2]]) };
}

/** Màu nhà theo lớp độ sâu ở mực này; chưa ngập thì màu trung tính, không biết HAND thì tối. */
export function homeColor(stageCm: number): ExpressionSpecification {
  const [edge, half, one, two] = DEPTH_STEPS;
  return [
    "case",
    ["!", ["has", "hand"]],
    MAP_COLORS.none,
    [">", HAND, stageCm],
    TOKENS.dark["map-base-city-label"],
    ["step", ["-", stageCm, HAND], edge.color, half.from, half.color, one.from, one.color, two.from, two.color],
  ] as unknown as ExpressionSpecification;
}

const roofRisk = (stageCm: number, roofDepthCm: number) =>
  ["all", ["has", "hand"], ["get", "single"], ["<=", ["coalesce", HAND, 1e6], stageCm - roofDepthCm]] as unknown as ExpressionSpecification;

/** Viền: đỏ là nhà một tầng có thể ngập tới mái, vàng là hộ chưa rõ tình trạng. */
export function ringColor(stageCm: number, roofDepthCm: number): ExpressionSpecification {
  return ["case", roofRisk(stageCm, roofDepthCm), MAP_COLORS.P1, ["get", "unknown"], MAP_COLORS.CHO_NGUOI_DUYET, isWet(stageCm), MAP_COLORS.cream, MAP_COLORS.ink] as unknown as ExpressionSpecification;
}

export function solidColor(stageCm: number, roofDepthCm: number): ExpressionSpecification {
  return ["case", roofRisk(stageCm, roofDepthCm), MAP_COLORS.P1, homeColor(stageCm)] as unknown as ExpressionSpecification;
}

/** Nhà vẽ bằng ô vuông 10 m quanh tọa độ hộ, cao 3,5 m (một tầng) hoặc 7 m; hộ chỉ biết tới thôn không có khối nhà. */
const HOUSE_M = 10;

export function homeFeatures(homes: SandboxHomes): { dots: GeoJSON.FeatureCollection; houses: GeoJSON.FeatureCollection } {
  const dots: GeoJSON.Feature[] = [];
  const houses: GeoJSON.Feature[] = [];
  for (const { geometry, properties: p } of homes.features) {
    if (!geometry) continue;
    const exact = p.location_resolution === "nha";
    const props = {
      exact,
      id: p.household_id,
      single: p.single_storey,
      unknown: p.state === "chua_ro" || p.state === "mat_lien_lac",
      height: p.single_storey ? 3.5 : 7,
      ...(p.hand_cm === null ? {} : { hand: p.hand_cm }),
    };
    dots.push({ type: "Feature", properties: props, geometry });
    if (!exact) continue;
    const [lon, lat] = geometry.coordinates;
    const dy = HOUSE_M / 2 / 111_320;
    const dx = dy / Math.cos((lat * Math.PI) / 180);
    const ring = [[-dx, -dy], [dx, -dy], [dx, dy], [-dx, dy], [-dx, -dy]].map(([x, y]) => [lon + x, lat + y]);
    houses.push({ type: "Feature", properties: props, geometry: { type: "Polygon", coordinates: [ring] } });
  }
  return { dots: { type: "FeatureCollection", features: dots }, houses: { type: "FeatureCollection", features: houses } };
}

/** Lại gần thì chấm của hộ có tọa độ nhà mờ đi, nhường chỗ cho khối nhà; hộ chỉ biết tới thôn vẫn là chấm. */
const DOT_FADE = ["interpolate", ["linear"], ["zoom"], 15, 1, 16, ["case", ["get", "exact"], 0, 1]] as unknown as ExpressionSpecification;

/** Tên xã đặt ở trọng tâm phần đất lớn nhất; bỏ chữ "Xã", "Phường" cho gọn. Mỗi xã một điểm để tên không lặp theo ô bản đồ. */
export function communeNames(communes: GeoJSON.FeatureCollection): GeoJSON.FeatureCollection {
  const features = communes.features.flatMap(({ geometry, properties }): GeoJSON.Feature[] => {
    const rings =
      geometry.type === "MultiPolygon" ? geometry.coordinates.map((p) => p[0]) : geometry.type === "Polygon" ? [geometry.coordinates[0]] : [];
    let best = { size: 0, at: [0, 0] };
    for (const ring of rings) {
      const [x0, y0] = ring[0];
      let [size, x, y] = [0, 0, 0];
      for (let i = 1; i < ring.length; i++) {
        const [ax, ay, bx, by] = [ring[i - 1][0] - x0, ring[i - 1][1] - y0, ring[i][0] - x0, ring[i][1] - y0];
        const cross = ax * by - bx * ay;
        size += cross;
        x += (ax + bx) * cross;
        y += (ay + by) * cross;
      }
      if (Math.abs(size) > best.size) best = { size: Math.abs(size), at: [x0 + x / (3 * size), y0 + y / (3 * size)] };
    }
    if (best.size === 0) return [];
    const name = String(properties?.name ?? "").replace(/^(Xã|Phường) /, "");
    return [{ type: "Feature", properties: { name }, geometry: { type: "Point", coordinates: best.at } }];
  });
  return { type: "FeatureCollection", features };
}

const NONE: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

/** Mọi tài nguyên lấy từ máy chủ web của máy này. Nhãn địa danh của nền nằm trên mặt nước, nhà nằm trên cùng. */
export function sandboxStyle(
  files: BasemapFiles,
  origin: string,
  basemaps: typeof Protomaps,
  /** Phông của trang, dùng vẽ tên xã khi máy không có bộ chữ của nền bản đồ. */
  font: string,
): StyleSpecification {
  const base = basemapStyle(files, origin, basemaps, false);
  // Ngoài khung dữ liệu tô cùng màu biển, để mép phía đông không thành một đường cắt
  const under = base.layers
    .filter((l) => l.type !== "symbol")
    .map((l) => (l.type === "background" ? { ...l, paint: { "background-color": TOKENS.dark["map-base-water"] } } : l));
  const dem = (name: string) => ({
    type: "raster-dem" as const,
    url: `pmtiles://${origin}/sandbox/${name}.pmtiles`,
    tileSize: 256,
    encoding: "terrarium" as const,
  });
  const ground: LayerSpecification[] = [
    {
      id: "sb-tint",
      type: "color-relief",
      source: "sb-relief",
      paint: {
        // Có nền đường sá thì chỉ nhuộm nhẹ để còn đọc được nền
        "color-relief-opacity": files.tiles ? 0.35 : 1,
        "color-relief-color": [
          "interpolate", ["linear"], ["elevation"],
          0, TOKENS.dark["map-base-water"],
          0.5, TOKENS.dark["map-base-minor"],
          15, TOKENS.dark["map-base-major"],
          120, GROUND_TONE.land,
          1200, GROUND_TONE.land,
        ],
      },
    },
    {
      id: "sb-shade",
      type: "hillshade",
      source: "sb-relief",
      paint: {
        "hillshade-exaggeration": 0.6,
        "hillshade-shadow-color": MAP_COLORS.ink,
        "hillshade-highlight-color": MAP_COLORS.cream,
        "hillshade-accent-color": MAP_COLORS.ink,
      },
    },
    {
      id: WATER_LAYER,
      type: "color-relief",
      source: "sb-hand",
      paint: { "color-relief-color": waterRamp(0) },
    },
  ];
  const line = TOKENS.dark["map-base-boundaries"];
  const homes: LayerSpecification[] = [
    { id: "sb-commune-lines", type: "line", source: COMMUNES_SOURCE, paint: { "line-color": line, "line-opacity": 0.55, "line-width": 1 } },
    { id: FLAT_LAYER, type: "fill", source: HOUSES_SOURCE, minzoom: 14, layout: { visibility: "none" }, paint: { "fill-color": homeColor(0) } },
    {
      id: SOLID_LAYER,
      type: "fill-extrusion",
      source: HOUSES_SOURCE,
      minzoom: 14,
      layout: { visibility: "none" },
      paint: { "fill-extrusion-color": homeColor(0), "fill-extrusion-height": ["get", "height"], "fill-extrusion-opacity": 1 },
    },
    {
      id: PICKED_LAYER,
      type: "circle",
      source: HOMES_SOURCE,
      filter: ["==", ["get", "id"], ""],
      paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 12, 14, 18, 26], "circle-color": MAP_COLORS.primary, "circle-opacity": 0.15, "circle-stroke-width": 2, "circle-stroke-color": MAP_COLORS.primary },
    },
    {
      id: DOT_LAYER,
      type: "circle",
      source: HOMES_SOURCE,
      layout: { "circle-sort-key": ["-", 0, ["coalesce", HAND, 1e6]] }, // hộ ngập trước vẽ lên trên
      paint: {
        "circle-color": homeColor(0),
        "circle-stroke-color": MAP_COLORS.ink,
        "circle-opacity": DOT_FADE,
        "circle-stroke-opacity": DOT_FADE,
      },
    },
    // Nền có nhãn địa danh thì thôi, tránh hai lớp tên chồng nhau
    ...(files.labels
      ? []
      : [
          {
            id: "sb-commune-names",
            type: "symbol" as const,
            source: NAMES_SOURCE,
            minzoom: 8.5,
            layout: { "text-field": ["get", "name"] as ExpressionSpecification, "text-font": [font], "text-size": 13, "text-padding": 8 },
            paint: { "text-color": TOKENS.dark["map-label"], "text-halo-color": MAP_COLORS.ink, "text-halo-width": 1.5 },
          },
        ]),
  ];
  return {
    ...base,
    sky: { "sky-color": SKY.top, "horizon-color": SKY.horizon, "fog-color": SKY.fog, "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.85 },
    sources: {
      ...base.sources,
      // Địa hình và lớp bóng đổ dùng hai nguồn riêng, theo khuyến nghị của MapLibre (mỗi nguồn giữ một mức chi tiết)
      [TERRAIN_SOURCE]: dem("terrain"),
      "sb-relief": dem("terrain"),
      "sb-hand": dem("hand"),
      [HOMES_SOURCE]: { type: "geojson", data: NONE },
      [HOUSES_SOURCE]: { type: "geojson", data: NONE },
      // Trùng một phần với câu của nền Protomaps thì MapLibre tự bỏ bớt
      [COMMUNES_SOURCE]: {
        type: "geojson",
        data: NONE,
        attribution: '© <a href="https://openstreetmap.org/copyright">OpenStreetMap contributors</a>',
      },
      [NAMES_SOURCE]: { type: "geojson", data: NONE },
    },
    layers: [...under, ...ground, ...base.layers.filter((l) => l.type === "symbol"), ...homes],
  };
}
