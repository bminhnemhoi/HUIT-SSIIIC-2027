import type { ExpressionSpecification, FilterSpecification, LayerSpecification } from "maplibre-gl";
import { TOKENS } from "@/design/tokens";
import type { SearchArea, SearchAreaCollection, SearchPlace } from "@/lib/api/queries-ban-do";
import { HOUSE_COUNT_SOURCE_VI } from "@/lib/vocab-ban-do";
import { MAP_COLORS, drawIcon } from "./geo";

/**
 * Vùng nên tìm trước của sự vụ mới chỉ biết xã (F08 T048). Hai phần cùng màu mực với vòng sai số vì cùng nói về sự vụ đang
 * chọn, khác nhau ở độ đậm; nơi nên tìm mang số, trùng số trong phiếu sự vụ. Không dùng màu mức hay màu ngập.
 */
export const SEARCH_SOURCE = "search-area";
export const SEARCH_PLACE_SOURCE = "search-places";
export const SEARCH_NEXT_LAYER = "search-next";
export const SEARCH_FIRST_LAYER = "search-first";
export const SEARCH_PLACE_LAYER = "search-places";
export const SEARCH_LAYERS = [SEARCH_NEXT_LAYER, SEARCH_FIRST_LAYER, SEARCH_PLACE_LAYER] as const;
export const SEARCH_ATTRIBUTION = HOUSE_COUNT_SOURCE_VI;
/** Máy chủ trả nhiều nhất năm nơi (AC-F08-31). */
export const SEARCH_MAX_PLACES = 5;
export const SEARCH_OPACITY = { tim_truoc: 0.42, tim_tiep: 0.14 } as const;

export const searchColor = (light: boolean) => (light ? TOKENS.light["map-ink"] : TOKENS.dark["map-label"]);
export const placeImage = (n: number) => `search-place:${n}`;

/** Vùng tô (chèn dưới vòng sai số) và số thứ tự nơi nên tìm (chèn dưới đội và sự vụ). */
export function searchLayers(light: boolean): { fills: LayerSpecification[]; places: LayerSpecification } {
  const fill = (id: string, name: keyof typeof SEARCH_OPACITY): LayerSpecification => ({
    id,
    type: "fill",
    source: SEARCH_SOURCE,
    filter: ["==", ["get", "part"], name] as unknown as FilterSpecification,
    // Mỗi phần là nhiều dải ô 200 m kề nhau: bật khử răng cưa thì lộ đường ghép giữa các dải.
    paint: { "fill-color": searchColor(light), "fill-opacity": SEARCH_OPACITY[name], "fill-antialias": false },
  });
  return {
    fills: [fill(SEARCH_NEXT_LAYER, "tim_tiep"), fill(SEARCH_FIRST_LAYER, "tim_truoc")],
    places: {
      id: SEARCH_PLACE_LAYER,
      type: "symbol",
      source: SEARCH_PLACE_SOURCE,
      layout: {
        "icon-image": ["concat", "search-place:", ["get", "n"]] as unknown as ExpressionSpecification,
        "icon-allow-overlap": true,
        "icon-ignore-placement": true,
        // Nơi số 1 nằm trên cùng khi hai số sát nhau.
        "symbol-sort-key": ["-", 0, ["get", "n"]] as unknown as ExpressionSpecification,
      },
    },
  };
}

/** Dữ liệu vẽ: rỗng khi không có vùng. `geojson` của máy chủ dùng nguyên, không tính lại. */
export function searchFeatures(area: SearchArea | undefined): {
  parts: SearchAreaCollection;
  places: GeoJSON.FeatureCollection<GeoJSON.Point, { n: number }>;
} {
  const shown = area?.available === true && area.geojson ? (area.geojson as unknown as SearchAreaCollection) : null;
  return {
    parts: shown ?? { type: "FeatureCollection", features: [] },
    places: {
      type: "FeatureCollection",
      features: (shown ? (area?.places ?? []) : []).slice(0, SEARCH_MAX_PLACES).map((p: SearchPlace, i) => ({
        type: "Feature",
        properties: { n: i + 1 },
        geometry: { type: "Point", coordinates: [p.lon, p.lat] },
      })),
    },
  };
}

/** Thẻ vuông mang số thứ tự: khác dấu nhóm (tròn) để không đọc nhầm thành số sự vụ. */
export function placeIcon(n: number) {
  const size = 20;
  return drawIcon(size, size, (ctx) => {
    ctx.beginPath();
    ctx.roundRect(1.5, 1.5, size - 3, size - 3, 4);
    ctx.fillStyle = MAP_COLORS.ink;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = MAP_COLORS.cream;
    ctx.stroke();
    ctx.fillStyle = MAP_COLORS.cream;
    ctx.font = '700 11px "Be Vietnam Pro", system-ui, sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(n), size / 2, size / 2 + 0.5);
  });
}
