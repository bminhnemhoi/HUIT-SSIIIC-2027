import type { StyleSpecification } from "maplibre-gl";
import { ARCGIS_KEY } from "@/lib/config";
import { TOKENS } from "@/design/tokens";
import { DATA_URL, type Meta3D } from "./data";
import { SKY } from "./palette";

export const SHARP_SOURCE = "anh-net";
const sharpUrl = (z: number | string, x: number | string, y: number | string) =>
  `https://ibasemaps-api.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/${z}/${y}/${x}?token=${encodeURIComponent(ARCGIS_KEY)}`;
/** Ô ảnh vệ tinh nét để phủ mái nhà; không có khóa thì không có. */
export const imageryUrl = ARCGIS_KEY ? sharpUrl : undefined;

export const ROUGH_SOURCE = "anh-tho";
export const CREDIT = "Powered by Esri | Esri, Vantor, Earthstar Geographics";
/** Cỡ ô ảnh theo độ phóng màn hình: màn 150% cần ảnh dày hơn 1,5 lần, nếu không thì ảnh bị kéo giãn thành mờ. */
export const imageryTileSize = (dpr: number) => Math.round(256 / Math.min(Math.max(dpr, 1), 2));
/** Hai nguồn ảnh vệ tinh: bản thô rất ít ô nên hiện trước, bản nét tải xong thì phủ lên. Esri chỉ có mức 19 ở vài thành phố nên dừng ở 18. */
export function imagerySources(sharpId: string, minzoom = 0): StyleSpecification["sources"] {
  if (!imageryUrl) return {};
  const tiles = [sharpUrl("{z}", "{x}", "{y}")];
  const dpr = typeof window === "undefined" ? 1 : window.devicePixelRatio;
  return {
    [ROUGH_SOURCE]: { type: "raster", tiles, tileSize: 512, minzoom, maxzoom: 13 },
    [sharpId]: { type: "raster", tiles, tileSize: imageryTileSize(dpr), minzoom, maxzoom: 18, attribution: CREDIT },
  };
}

/** Địa hình, ảnh nền và ranh phường. Ảnh lưu sẵn luôn nằm dưới ảnh nét, nên mất mạng vẫn còn nền. */
export function sceneStyle(meta: Meta3D, ward: GeoJSON.FeatureCollection, base: string): StyleSpecification {
  const [w, s, e, n] = meta.baseBounds;
  const [pw, ps, pe, pn] = meta.patch;
  const rings = ward.features.flatMap((f) => (f.geometry.type === "MultiPolygon" ? f.geometry.coordinates.map((p) => p[0]) : f.geometry.type === "Polygon" ? [f.geometry.coordinates[0]] : []));
  const outside: GeoJSON.Feature = {
    type: "Feature",
    properties: {},
    geometry: { type: "Polygon", coordinates: [[[w - 1, s - 1], [e + 1, s - 1], [e + 1, n + 1], [w - 1, n + 1], [w - 1, s - 1]], ...rings] },
  };
  // Ngoài rìa dữ liệu độ cao, bóng núi bị kéo thành sọc: phủ kín bằng màu nền (ảnh lưu sẵn đã mờ hẳn ở đó).
  const [ix, iy] = [(e - w) * 0.015, (n - s) * 0.015];
  const rim: GeoJSON.Feature = {
    type: "Feature",
    properties: {},
    geometry: {
      type: "Polygon",
      coordinates: [
        [[w - 1, s - 1], [e + 1, s - 1], [e + 1, n + 1], [w - 1, n + 1], [w - 1, s - 1]],
        [[w + ix, s + iy], [e - ix, s + iy], [e - ix, n - iy], [w + ix, n - iy], [w + ix, s + iy]],
      ],
    },
  };
  const t = TOKENS.dark;
  const tone = { "raster-saturation": 0.1, "raster-contrast": 0.14, "raster-brightness-max": 1 } as const;
  const dem = { type: "raster-dem" as const, tiles: [`${base}${DATA_URL}/dem/{z}/{x}/{y}.png`], encoding: "terrarium" as const, tileSize: 256, minzoom: 8, maxzoom: 13, bounds: meta.demBounds };
  return {
    version: 8,
    sources: {
      nen: { type: "image", url: `${base}${DATA_URL}/base.webp`, coordinates: [[w, n], [e, n], [e, s], [w, s]] },
      ...imagerySources(SHARP_SOURCE),
      ...(ARCGIS_KEY && { "va-may": { type: "image" as const, url: `${base}${DATA_URL}/va-may.webp`, coordinates: [[pw, pn], [pe, pn], [pe, ps], [pw, ps]] as [[number, number], [number, number], [number, number], [number, number]] } }),
      dem,
      "dem-bong": dem,
      duong: { type: "geojson", data: `${base}${DATA_URL}/roads.geojson` },
      ngoai: { type: "geojson", data: outside },
      ria: { type: "geojson", data: rim },
      phuong: { type: "geojson", data: ward },
    },
    terrain: { source: "dem", exaggeration: meta.exaggeration },
    sky: {
      "sky-color": SKY.top,
      "horizon-color": SKY.horizon,
      "fog-color": SKY.fog,
      "sky-horizon-blend": 0.75,
      "horizon-fog-blend": 0.7,
      "fog-ground-blend": 0.72,
      "atmosphere-blend": 0,
    },
    layers: [
      { id: "dat", type: "background", paint: { "background-color": t["map-paper"] } },
      { id: "nen", type: "raster", source: "nen", paint: tone },
      ...(ARCGIS_KEY ? [ROUGH_SOURCE, SHARP_SOURCE, "va-may"].map((id) => ({ id, type: "raster" as const, source: id, paint: tone })) : []),
      {
        id: "bong-nui",
        type: "hillshade",
        source: "dem-bong",
        paint: { "hillshade-illumination-direction": 235, "hillshade-exaggeration": 0.26, "hillshade-shadow-color": t["map-ink"], "hillshade-highlight-color": SKY.horizon },
      },
      {
        id: "duong",
        type: "line",
        source: "duong",
        paint: { "line-color": t["map-label"], "line-opacity": ["interpolate", ["linear"], ["zoom"], 14, 0.4, 16, ARCGIS_KEY ? 0 : 0.42], "line-width": ["interpolate", ["exponential", 1.6], ["zoom"], 11, 0.6, 17, 7] },
      },
      ...(ARCGIS_KEY ? [] : [{ id: "ria", type: "fill" as const, source: "ria", paint: { "fill-color": t["map-paper"], "fill-antialias": false } }]),
      { id: "ngoai", type: "fill", source: "ngoai", paint: { "fill-color": t["map-ink"], "fill-opacity": 0.3 } },
      { id: "phuong", type: "line", source: "phuong", paint: { "line-color": t["map-primary"], "line-width": 2, "line-opacity": 0.85 } },
    ],
  };
}
