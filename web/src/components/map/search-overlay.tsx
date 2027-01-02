"use client";

import type { GeoJSONSource, Map as MLMap } from "maplibre-gl";
import { useEffect, useRef } from "react";
import type { SearchArea } from "@/lib/api/queries-ban-do";
import { LayerSwitch } from "./layer-switch";
import { beneath, mapAlive, removeOverlay } from "./map-overlay";
import {
  SEARCH_ATTRIBUTION,
  SEARCH_LAYERS,
  SEARCH_MAX_PLACES,
  SEARCH_OPACITY,
  SEARCH_PLACE_SOURCE,
  SEARCH_SOURCE,
  placeIcon,
  placeImage,
  searchFeatures,
  searchLayers,
} from "./search-layer";

/** Vẽ vùng nên tìm trước của sự vụ đang mở (F08 T048, AC-F08-34). Tắt được trong bảng Chú giải. */
export function SearchOverlay({
  map,
  area,
  on,
  light,
}: {
  map: MLMap | null;
  area: SearchArea | undefined;
  on: boolean;
  light: boolean;
}) {
  // Đổi sáng/tối dựng lại bản đồ, nên chỉ đọc màu lúc gắn lớp.
  const lightRef = useRef(light);
  useEffect(() => {
    lightRef.current = light;
  });
  const available = area?.available === true;

  useEffect(() => {
    if (!mapAlive(map) || !available) return;
    const empty: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };
    for (let n = 1; n <= SEARCH_MAX_PLACES; n++) {
      if (!map.hasImage(placeImage(n))) map.addImage(placeImage(n), placeIcon(n), { pixelRatio: 2 });
    }
    map.addSource(SEARCH_SOURCE, { type: "geojson", data: empty, attribution: SEARCH_ATTRIBUTION });
    map.addSource(SEARCH_PLACE_SOURCE, { type: "geojson", data: empty });
    const { fills, places } = searchLayers(lightRef.current);
    for (const layer of fills) map.addLayer(layer, beneath(map, "areas-fill"));
    map.addLayer(places, beneath(map, "teams"));
    return () => removeOverlay(map, SEARCH_LAYERS, [SEARCH_SOURCE, SEARCH_PLACE_SOURCE]);
  }, [map, available]);

  useEffect(() => {
    if (!mapAlive(map) || !available || !map.getSource(SEARCH_SOURCE)) return;
    const { parts, places } = searchFeatures(on ? area : undefined);
    (map.getSource(SEARCH_SOURCE) as GeoJSONSource).setData(parts);
    (map.getSource(SEARCH_PLACE_SOURCE) as GeoJSONSource).setData(places);
    for (const id of SEARCH_LAYERS) map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
  }, [map, available, area, on]);

  return null;
}

/** Mục của lớp trong bảng Chú giải: chỉ có khi sự vụ đang mở có vùng nên tìm trước. */
export function SearchLegend({ on, onToggle }: { on: boolean; onToggle: (on: boolean) => void }) {
  return (
    <LayerSwitch label="Vùng nên tìm trước" on={on} note="Đậm: tìm trước. Nhạt: tìm tiếp." onChange={onToggle}>
      <SearchSwatch part="tim_truoc" />
    </LayerSwitch>
  );
}

/** Ô màu của một phần, dùng chung cho chú giải và phiếu sự vụ. */
export function SearchSwatch({ part }: { part: keyof typeof SEARCH_OPACITY }) {
  return (
    <span className="relative size-4 shrink-0 overflow-hidden border border-rule-strong" aria-hidden>
      <span className="absolute inset-0 bg-ink" style={{ opacity: SEARCH_OPACITY[part] }} />
    </span>
  );
}
