import type * as Protomaps from "@protomaps/basemaps";
import type { LayerSpecification, StyleSpecification } from "maplibre-gl";
import { TOKENS } from "@/design/tokens";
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
 * Lớp của nền không được vẽ (F12 T032): ranh giới, tên biển, tên đảo và tên nước theo dữ liệu nước ngoài. Ranh tỉnh, hình
 * và nhãn Hoàng Sa, Trường Sa do chính ta vẽ từ dữ liệu OCHA (incident-map.tsx).
 */
const FOREIGN_LAYER = /^boundaries|ocean|island|^places_country$/;

/**
 * Kiểu bản đồ dựng hoàn toàn trong mã, mọi tài nguyên lấy từ cùng máy chủ web (không gọi Internet).
 * - Có tệp nền: kiểu Protomaps "dark" chỉnh sang than ấm của Kairos; có thêm phông glyph và sprite thì hiện nhãn tiếng Việt.
 * - Không có tệp nền: chỉ nền giấy; bản đồ vẽ thêm lưới kinh vĩ khi tải xong.
 */
/** Nền "sa bàn đêm": lấy flavor dark của Protomaps, đổi đất, nước, ranh giới sang bảng màu Kairos. */
function kairosFlavor(basemaps: typeof Protomaps) {
  return {
    ...basemaps.namedFlavor("dark"),
    background: MAP_COLORS.paper,
    earth: TOKENS.dark["map-base-earth"],
    water: TOKENS.dark["map-base-water"],
    buildings: TOKENS.dark["map-base-buildings"],
    boundaries: TOKENS.dark["map-base-boundaries"],
    park_a: TOKENS.dark["map-base-park"],
    park_b: TOKENS.dark["map-base-park-alt"],
    wood_a: TOKENS.dark["map-base-wood"],
    wood_b: TOKENS.dark["map-base-wood"],
    minor_a: TOKENS.dark["map-base-minor"],
    minor_b: TOKENS.dark["map-base-minor-alt"],
    major: TOKENS.dark["map-base-major"],
    highway: TOKENS.dark["map-base-highway"],
    city_label: TOKENS.dark["map-base-city-label"],
    city_label_halo: MAP_COLORS.ink,
    subplace_label: TOKENS.dark["map-base-subplace-label"],
    ocean_label: TOKENS.dark["map-base-ocean-label"],
  };
}

/** Nền "sổ sách" ban ngày: flavor light của Protomaps đổi sang giấy và mực nâu. */
function kairosLightFlavor(basemaps: typeof Protomaps) {
  return {
    ...basemaps.namedFlavor("light"),
    background: MAP_PAPER_LIGHT,
    earth: TOKENS.light["map-base-earth"],
    water: TOKENS.light["map-base-water"],
    buildings: TOKENS.light["map-base-buildings"],
    boundaries: TOKENS.light["map-base-boundaries"],
    park_a: TOKENS.light["map-base-park"],
    park_b: TOKENS.light["map-base-park-alt"],
    wood_a: TOKENS.light["map-base-wood"],
    wood_b: TOKENS.light["map-base-wood"],
    minor_a: TOKENS.light["map-base-minor"],
    minor_b: TOKENS.light["map-base-minor-alt"],
    major: TOKENS.light["map-base-major"],
    highway: TOKENS.light["map-base-highway"],
    city_label: TOKENS.light["map-base-city-label"],
    city_label_halo: TOKENS.light["background"],
    subplace_label: TOKENS.light["map-base-subplace-label"],
    ocean_label: TOKENS.light["map-base-ocean-label"],
  };
}

/** Nền giấy của sa bàn ở chế độ sáng (token `map-paper-light`). */
export const MAP_PAPER_LIGHT = TOKENS.light["map-paper-light"];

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
    layers: (
      basemaps.layers(
        "protomaps",
        light ? kairosLightFlavor(basemaps) : kairosFlavor(basemaps),
        files.labels ? { lang: LABEL_LANG } : undefined,
      ) as LayerSpecification[]
    ).filter((l) => !FOREIGN_LAYER.test(l.id)),
  };
  if (files.labels) {
    style.glyphs = `${origin}${BASEMAP_ASSETS}/fonts/{fontstack}/{range}.pbf`;
    style.sprite = `${origin}${BASEMAP_ASSETS}/sprites/v4/${light ? "light" : "dark"}`;
  }
  return style;
}
