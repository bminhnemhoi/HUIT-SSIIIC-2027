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
 * - Có tệp nền: kiểu Protomaps "dark" chỉnh sang than ấm của Kairos; có thêm phông glyph và sprite thì hiện nhãn tiếng Việt.
 * - Không có tệp nền: chỉ nền giấy; bản đồ vẽ thêm lưới kinh vĩ khi tải xong.
 */
/** Nền "sa bàn đêm": lấy flavor dark của Protomaps, đổi đất, nước, ranh giới sang bảng màu Kairos. */
function kairosFlavor(basemaps: typeof Protomaps) {
  return {
    ...basemaps.namedFlavor("dark"),
    background: "#1d1b17",
    earth: "#211e1a",
    water: "#1d2a33",
    buildings: "#2b2721",
    boundaries: "#6b655a",
    park_a: "#1f231d",
    park_b: "#20261f",
    wood_a: "#20241e",
    wood_b: "#20241e",
    minor_a: "#36322b",
    minor_b: "#2f2b25",
    major: "#4a443a",
    highway: "#5a5347",
    city_label: "#b9b1a2",
    city_label_halo: "#1a1814",
    subplace_label: "#8f887c",
    ocean_label: "#6f8ea3",
  };
}

/** Nền "sổ sách" ban ngày: flavor light của Protomaps đổi sang giấy và mực nâu của Folio. */
function kairosLightFlavor(basemaps: typeof Protomaps) {
  return {
    ...basemaps.namedFlavor("light"),
    background: "#ece6d9",
    earth: "#efe9dc",
    water: "#cfdbe0",
    buildings: "#e2dbcc",
    boundaries: "#9a9182",
    park_a: "#e6e6d6",
    park_b: "#e3e5d3",
    wood_a: "#e4e5d4",
    wood_b: "#e4e5d4",
    minor_a: "#ddd5c5",
    minor_b: "#e4ddcf",
    major: "#d2c8b5",
    highway: "#c6b9a1",
    city_label: "#4a443a",
    city_label_halo: "#f6f2e9",
    subplace_label: "#6b655a",
    ocean_label: "#4f6f84",
  };
}

export const MAP_PAPER_LIGHT = "#ece6d9";

export function basemapStyle(
  files: BasemapFiles,
  origin: string,
  basemaps: typeof Protomaps,
  light = false,
): StyleSpecification {
  const paper: LayerSpecification = {
    id: "paper",
    type: "background",
    paint: { "background-color": light ? MAP_PAPER_LIGHT : MAP_COLORS.paper },
  };
  if (!files.tiles) return { version: 8, sources: {}, layers: [paper] };
  const style: StyleSpecification = {
    version: 8,
    sources: {
      protomaps: { type: "vector", url: `pmtiles://${origin}${TILES_URL}`, attribution: BASEMAP_ATTRIBUTION },
    },
    layers: basemaps.layers(
      "protomaps",
      light ? kairosLightFlavor(basemaps) : kairosFlavor(basemaps),
      files.labels ? { lang: LABEL_LANG } : undefined,
    ) as LayerSpecification[],
  };
  if (files.labels) {
    style.glyphs = `${origin}${BASEMAP_ASSETS}/fonts/{fontstack}/{range}.pbf`;
    style.sprite = `${origin}${BASEMAP_ASSETS}/sprites/v4/${light ? "light" : "dark"}`;
  }
  return style;
}
