import type * as Protomaps from "@protomaps/basemaps";
import type { LayerSpecification, StyleSpecification } from "maplibre-gl";
import { BASEMAP_ASSETS, TILES_URL } from "@/lib/config";
import { MAP_COLORS } from "./geo";

/** Tệp nền ngoại tuyến đang có trong web/public (route `/basemap-status`). */
export type BasemapFiles = { tiles: boolean; labels: boolean };

/** Ghi công dữ liệu nền (bắt buộc theo ODbL của OpenStreetMap), hiện ở góc bản đồ khi có tệp nền. */
export const BASEMAP_ATTRIBUTION =
  '<a href="https://protomaps.com">Protomaps</a> · © <a href="https://openstreetmap.org/copyright">OpenStreetMap contributors</a>';

/** Nhãn địa danh tiếng Việt: Protomaps chọn `name:vi`, thiếu thì dùng tên gốc. */
const LABEL_LANG = "vi";

/**
 * Kiểu bản đồ dựng hoàn toàn trong mã, mọi tài nguyên lấy từ cùng máy chủ web (không gọi Internet).
 * - Có tệp nền: kiểu Protomaps "light"; có thêm phông glyph và sprite thì hiện nhãn tiếng Việt.
 * - Không có tệp nền: chỉ nền giấy; bản đồ vẽ thêm lưới kinh vĩ khi tải xong.
 */
export function basemapStyle(files: BasemapFiles, origin: string, basemaps: typeof Protomaps): StyleSpecification {
  const paper: LayerSpecification = { id: "paper", type: "background", paint: { "background-color": MAP_COLORS.paper } };
  if (!files.tiles) return { version: 8, sources: {}, layers: [paper] };
  const style: StyleSpecification = {
    version: 8,
    sources: {
      protomaps: { type: "vector", url: `pmtiles://${origin}${TILES_URL}`, attribution: BASEMAP_ATTRIBUTION },
    },
    layers: basemaps.layers(
      "protomaps",
      basemaps.namedFlavor("light"),
      files.labels ? { lang: LABEL_LANG } : undefined,
    ) as LayerSpecification[],
  };
  if (files.labels) {
    style.glyphs = `${origin}${BASEMAP_ASSETS}/fonts/{fontstack}/{range}.pbf`;
    style.sprite = `${origin}${BASEMAP_ASSETS}/sprites/v4/light`;
  }
  return style;
}
