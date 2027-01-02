import type { Map as MLMap, StyleSpecification } from "maplibre-gl";
import { ARCGIS_KEY } from "@/lib/config";
import { TOKENS } from "@/design/tokens";
import { CREDIT, imagerySources, imageryUrl, ROUGH_SOURCE } from "@/components/province3d/map-style";
import { DEPTH_TONE, GROUND_TONE, SKY } from "@/components/province3d/palette";
import { centre, shortName, type Commune, type Province } from "./communes";
import type { Landmark } from "./landmarks";

export const VN_DATA = "/vn3d";
const FONT = ["Be Vietnam Pro"];
/** Esri đổi bộ ảnh ở đây: từ ô mức 12 là ảnh nét, mức 11 trở xuống là bộ khác, tươi và tối hơn. Mỗi bộ một nguồn để chỉnh màu riêng. */
const SHARP_Z = 12;
/** Bộ nét hiện dần trong khoảng mức phóng này. */
const SHARP_FADE = [10.4, 11];
/** Bộ nét phủ tới chừng này lần khoảng cách từ mắt tới tâm nhìn, để ranh hai bộ nằm tít phía xa. */
const SHARP_REACH = 5;
const TONE = { "raster-saturation": 0.02, "raster-contrast": 0.04, "raster-brightness-min": 0.05 };
/** Kéo bộ thô về màu bộ nét: khớp trung bình, độ tương phản và độ đậm màu ở 170 cặp điểm hai bên ranh (24/12/2026). */
const FAR_TONE = { "raster-saturation": 0.047, "raster-contrast": -0.118, "raster-brightness-min": 0.077, "raster-brightness-max": 0.947 };

const points = (list: { name: string; at: [number, number]; rank: number }[]): GeoJSON.FeatureCollection => ({
  type: "FeatureCollection",
  features: list.map((p) => ({ type: "Feature", properties: { name: p.name, rank: p.rank }, geometry: { type: "Point", coordinates: p.at } })),
});

/** Ảnh vệ tinh trên địa hình thật 1:1, ranh giới và tên. Không có ảnh thì vẽ sông, biển, đường để vẫn đọc được. */
export function nationStyle(communes: Commune[], provinces: Province[], base: string, landmarks: Landmark[] = []): StyleSpecification {
  const t = TOKENS.dark;
  const pm = (f: string) => `pmtiles://${base}${VN_DATA}/${f}.pmtiles`;
  const dem = { type: "raster-dem" as const, url: pm("terrain"), encoding: "terrarium" as const, tileSize: 256 };
  const text = { "text-color": t["map-label"], "text-halo-color": t["map-ink"], "text-halo-width": 1.4 };
  return {
    version: 8,
    sources: {
      ...(imageryUrl && { "anh-xa": { type: "raster" as const, tiles: [imageryUrl("{z}", "{x}", "{y}")], tileSize: 256, maxzoom: SHARP_Z - 1, attribution: CREDIT } }),
      ...imagerySources("anh", SHARP_Z),
      // Chỗ ảnh Esri có mây hoặc bóng mây: ảnh Sentinel-2 không mây, mép tan dần (data/tools/vn3d/va_may.py).
      ...(imageryUrl && { "anh-va": { type: "raster" as const, url: pm("anh-va-3"), tileSize: 256 } }),
      dem,
      "dem-bong": dem,
      xa: { type: "vector", url: pm("communes-2") },
      duong: { type: "vector", url: pm("roads-2") },
      nuoc: { type: "vector", url: pm("water") },
      "ten-tinh": { type: "geojson", data: points(provinces.map((p) => ({ name: shortName(p.name), at: p.at, rank: -p.houses }))) },
      "ten-danh-thang": { type: "geojson", data: points(landmarks.map((l) => ({ name: l.ten, at: [l.lon, l.lat], rank: 0 }))) },
      "ten-xa": { type: "geojson", data: points(communes.map((c) => ({ name: shortName(c.name), at: centre(c.bbox), rank: -c.houses }))) },
    },
    terrain: { source: "dem", exaggeration: 1 },
    sky: { "sky-color": SKY.top, "horizon-color": SKY.horizon, "fog-color": SKY.fog, "sky-horizon-blend": 0.75, "horizon-fog-blend": 0.7, "fog-ground-blend": 0.78, "atmosphere-blend": 0 },
    layers: [
      // Lót bằng dữ liệu có sẵn: mạng chậm thì thấy đất và sông hồ, không thấy mảng đen.
      { id: "dat", type: "background", paint: { "background-color": ARCGIS_KEY ? ["interpolate", ["linear"], ["zoom"], 9, t["map-paper"], 11, GROUND_TONE.land] : t["map-paper"] } },
      { id: "nuoc", type: "fill", source: "nuoc", "source-layer": "water", paint: ARCGIS_KEY ? { "fill-color": GROUND_TONE.water, "fill-opacity": 1 } : { "fill-color": DEPTH_TONE.deep, "fill-opacity": 0.35 } },
      { id: "song", type: "line", source: "nuoc", "source-layer": "waterway", paint: ARCGIS_KEY ? { "line-color": GROUND_TONE.water, "line-width": 1.5 } : { "line-color": DEPTH_TONE.deep, "line-opacity": 0.5, "line-width": 1 } },
      ...(ARCGIS_KEY
        ? [
            { id: "anh-xa", type: "raster" as const, source: "anh-xa", paint: FAR_TONE },
            ...[ROUGH_SOURCE, "anh", "anh-va"].map((id) => ({ id, type: "raster" as const, source: id, minzoom: SHARP_FADE[0], paint: { ...TONE, "raster-opacity": ["interpolate", ["linear"], ["zoom"], SHARP_FADE[0], 0, SHARP_FADE[1], 1] as ["interpolate", ["linear"], ["zoom"], number, number, number, number] } })),
          ]
        : []),
      { id: "bong-nui", type: "hillshade", source: "dem-bong", paint: { "hillshade-illumination-direction": 235, "hillshade-exaggeration": ["interpolate", ["linear"], ["zoom"], 6.5, 0, 8, 0.4, 12, 0.24], "hillshade-shadow-color": t["map-ink"], "hillshade-highlight-color": SKY.horizon } },
      {
        id: "duong",
        type: "line",
        source: "duong",
        "source-layer": "roads",
        minzoom: 7,
        filter: ["any", ["in", ["get", "class"], ["literal", ["motorway", "trunk"]]], [">=", ["zoom"], 10]],
        paint: {
          "line-color": t["map-label"],
          // Đường lớn giữ rõ tới lúc lớp nhìn gần vẽ đường thật; đường nhỏ nhường cho ảnh vệ tinh sớm hơn.
          "line-opacity": ["interpolate", ["linear"], ["zoom"], 7, 0.25, 11, 0.4, 13.8, ARCGIS_KEY ? ["match", ["get", "class"], ["motorway", "trunk", "primary", "secondary"], 0.42, 0.08] : 0.5, 15, ARCGIS_KEY ? 0 : 0.5],
          "line-width": ["interpolate", ["exponential", 1.6], ["zoom"], 7, 0.5, 14, ["match", ["get", "class"], ["motorway", "trunk", "primary"], 3, 1], 17, ["match", ["get", "class"], ["motorway", "trunk", "primary"], 9, 4]],
        },
      },
      { id: "xa-cham", type: "fill", source: "xa", "source-layer": "communes", paint: { "fill-opacity": 0 } },
      { id: "xa-vien", type: "line", source: "xa", "source-layer": "communes", minzoom: 9, paint: { "line-color": t["map-label"], "line-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.12, 11, 0.38], "line-width": 1 } },
      { id: "tinh-vien", type: "line", source: "xa", "source-layer": "provinces", paint: { "line-color": t["map-label"], "line-opacity": 0.6, "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.7, 10, 1.8] } },
      { id: "xa-chon", type: "line", source: "xa", "source-layer": "communes", filter: ["==", ["get", "code"], ""], paint: { "line-color": t["map-primary"], "line-width": 3 } },
      { id: "ten-tinh", type: "symbol", source: "ten-tinh", minzoom: 5.6, maxzoom: 9.6, layout: { "text-field": ["get", "name"], "text-font": FONT, "text-size": 13, "symbol-sort-key": ["get", "rank"], "text-padding": 6 }, paint: text },
      { id: "ten-xa", type: "symbol", source: "ten-xa", minzoom: 9.6, maxzoom: 14.5, layout: { "text-field": ["get", "name"], "text-font": FONT, "text-size": 13, "symbol-sort-key": ["get", "rank"], "text-padding": 10 }, paint: text },
      { id: "ten-danh-thang", type: "symbol", source: "ten-danh-thang", minzoom: 11, layout: { "text-field": ["get", "name"], "text-font": FONT, "text-size": 13, "text-anchor": "top", "text-offset": [0, 1.2], "text-max-width": 12, "text-padding": 8 }, paint: text },
    ],
  };
}

/** MapLibre lấy ô thưa dần về phía xa, nên giữa màn hình lộ ranh hai bộ ảnh. Trong tầm SHARP_REACH thì luôn lấy từ mức 12. */
export function keepSharpFar(map: MLMap) {
  for (const id of [ROUGH_SOURCE, "anh"]) {
    const source = map.getSource(id);
    if (!source) continue;
    // Đặt đúng hai số mặc định của MapLibre, chỉ để lấy được hàm chọn mức của nó.
    map.setSourceTileLodParams(9.314, 3, id);
    const usual = source.calculateTileZoom!;
    source.calculateTileZoom = (zoom, away, height, centre, fov) => Math.max(usual(zoom, away, height, centre, fov), away < centre * SHARP_REACH ? SHARP_Z : 0);
  }
}
