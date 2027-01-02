"use client";

import type { GeoJSONSource, Map as MLMap } from "maplibre-gl";
import { useEffect, useRef } from "react";
import { TOKENS } from "@/design/tokens";
import type { ClosureCollection } from "@/lib/api/queries-ban-do";
import { hatchImage } from "./hatch";
import { LayerSwitch } from "./layer-switch";
import { beneath, mapAlive, removeOverlay } from "./map-overlay";

export const CLOSURE_SOURCE = "closures";
export const CLOSURE_FILL_LAYER = "closures-fill";
export const CLOSURE_LINE_LAYER = "closures-line";
const LAYERS = [CLOSURE_FILL_LAYER, CLOSURE_LINE_LAYER] as const;
const HATCH = "closure-hatch";

/** Chỗ cần nhìn khi mở công cụ vẽ vùng chặn. `reported`: điểm đội hay người dân báo, đánh dấu trên bản đồ. */
export interface MapFocus {
  at: [number, number];
  reported: boolean;
  /** Đổi mỗi lần yêu cầu, để bấm lại cùng một chỗ vẫn đưa bản đồ về đó. */
  key: number;
}
const FOCUS_ZOOM = 14;

/** Vùng chặn đường do người vẽ: gạch chéo hai chiều, viền liền. Vùng ngập lưu sẵn đã có lớp riêng nên không vẽ lại. */
export function ClosureOverlay({
  map,
  lib,
  data,
  on,
  light,
  focus,
}: {
  map: MLMap | null;
  lib: typeof import("maplibre-gl") | null;
  data: ClosureCollection | undefined;
  on: boolean;
  light: boolean;
  focus: MapFocus | null;
}) {
  const lightRef = useRef(light);
  useEffect(() => {
    lightRef.current = light;
  });

  // Đổi sáng/tối dựng lại bản đồ, nên chỉ đọc màu lúc gắn lớp.
  useEffect(() => {
    if (!mapAlive(map)) return;
    const color = lightRef.current ? TOKENS.light["map-ink"] : TOKENS.dark["map-label"];
    if (!map.hasImage(HATCH)) map.addImage(HATCH, hatchImage({ color, size: 9, width: 1.1, cross: true }), { pixelRatio: 2 });
    map.addSource(CLOSURE_SOURCE, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
    const above = beneath(map, "areas-fill");
    map.addLayer({ id: CLOSURE_FILL_LAYER, type: "fill", source: CLOSURE_SOURCE, paint: { "fill-pattern": HATCH, "fill-opacity": 0.6 } }, above);
    map.addLayer({ id: CLOSURE_LINE_LAYER, type: "line", source: CLOSURE_SOURCE, paint: { "line-color": color, "line-width": 2 } }, above);
    return () => removeOverlay(map, LAYERS, [CLOSURE_SOURCE]);
  }, [map]);

  useEffect(() => {
    if (!mapAlive(map) || !map.getSource(CLOSURE_SOURCE)) return;
    (map.getSource(CLOSURE_SOURCE) as GeoJSONSource).setData({ type: "FeatureCollection", features: on ? drawnClosures(data) : [] });
  }, [map, data, on]);

  const moved = useRef(0);
  useEffect(() => {
    if (!mapAlive(map) || !lib || !focus) return;
    // Bản đồ dựng lại thì chỉ đặt lại dấu, không kéo màn hình của người trực về chỗ cũ. `jumpTo`: bay sẽ bị
    // `setPadding` của `IncidentMap` cắt giữa chừng.
    if (moved.current !== focus.key) {
      moved.current = focus.key;
      map.jumpTo({ center: focus.at, zoom: Math.max(map.getZoom(), FOCUS_ZOOM) });
    }
    if (!focus.reported) return;
    const el = document.createElement("div");
    el.className = "pointer-events-none flex flex-col items-center gap-1";
    const label = document.createElement("span");
    label.className = "rounded-control border border-rule bg-panel px-2 py-1 text-xs font-semibold text-ink";
    label.textContent = "Điểm được báo";
    const dot = document.createElement("span");
    dot.className = "size-3 rounded-full border-2 border-background bg-ink";
    el.append(label, dot);
    const marker = new lib.Marker({ element: el, anchor: "bottom", offset: [0, 6] }).setLngLat(focus.at).addTo(map);
    return () => {
      marker.remove();
    };
  }, [map, lib, focus]);

  return null;
}

export function drawnClosures(data: ClosureCollection | undefined): ClosureCollection["features"] {
  return (data?.features ?? []).filter((f) => f.properties.kind === "nguoi_ve");
}

export function ClosureLegend({ count, on, onToggle }: { count: number; on: boolean; onToggle: (on: boolean) => void }) {
  return (
    <LayerSwitch label="Vùng chặn đường" on={on} note={`${count} vùng do người vẽ`} onChange={onToggle}>
      <ClosureSwatch />
    </LayerSwitch>
  );
}

function ClosureSwatch() {
  return (
    <svg viewBox="0 0 16 16" className="size-4 shrink-0 text-ink" aria-hidden>
      <path d="M0 8 8 0M0 16 16 0M8 16l8-8M0 8l8 8M0 0l16 16M8 0l8 8" stroke="currentColor" strokeWidth="1" />
      <rect x="1" y="1" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}
