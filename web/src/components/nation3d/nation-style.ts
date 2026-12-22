import type { StyleSpecification } from "maplibre-gl";
import { ARCGIS_KEY } from "@/lib/config";
import { TOKENS } from "@/design/tokens";
import { imageryUrl } from "@/components/province3d/map-style";
import { DEPTH_TONE, SKY } from "@/components/province3d/palette";
import { centre, shortName, type Commune, type Province } from "./communes";
import type { Landmark } from "./landmarks";

export const VN_DATA = "/vn3d";
const FONT = ["Be Vietnam Pro"];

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
      ...(imageryUrl && { anh: { type: "raster" as const, tiles: [imageryUrl("{z}", "{x}", "{y}")], tileSize: 256, maxzoom: 18, attribution: "Powered by Esri | Esri, Vantor, Earthstar Geographics" } }),
      dem,
      "dem-bong": dem,
      xa: { type: "vector", url: pm("communes") },
      duong: { type: "vector", url: pm("roads") },
      ...(!ARCGIS_KEY && { nuoc: { type: "vector" as const, url: pm("water") } }),
      "ten-tinh": { type: "geojson", data: points(provinces.map((p) => ({ name: shortName(p.name), at: p.at, rank: -p.houses }))) },
      "ten-danh-thang": { type: "geojson", data: points(landmarks.map((l) => ({ name: l.ten, at: [l.lon, l.lat], rank: 0 }))) },
      "ten-xa": { type: "geojson", data: points(communes.map((c) => ({ name: shortName(c.name), at: centre(c.bbox), rank: -c.houses }))) },
    },
    terrain: { source: "dem", exaggeration: 1 },
    sky: { "sky-color": SKY.top, "horizon-color": SKY.horizon, "fog-color": SKY.fog, "sky-horizon-blend": 0.75, "horizon-fog-blend": 0.7, "fog-ground-blend": 0.78, "atmosphere-blend": 0 },
    layers: [
      { id: "dat", type: "background", paint: { "background-color": t["map-paper"] } },
      ...(imageryUrl ? [{ id: "anh", type: "raster" as const, source: "anh", paint: { "raster-saturation": 0.02, "raster-contrast": 0.04, "raster-brightness-min": 0.05 } }] : []),
      ...(ARCGIS_KEY
        ? []
        : [
            { id: "nuoc", type: "fill" as const, source: "nuoc", "source-layer": "water", paint: { "fill-color": DEPTH_TONE.deep, "fill-opacity": 0.35 } },
            { id: "song", type: "line" as const, source: "nuoc", "source-layer": "waterway", paint: { "line-color": DEPTH_TONE.deep, "line-opacity": 0.5, "line-width": 1 } },
          ]),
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
          "line-opacity": ["interpolate", ["linear"], ["zoom"], 7, 0.25, 11, 0.4, 14.5, ARCGIS_KEY ? 0 : 0.5],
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
