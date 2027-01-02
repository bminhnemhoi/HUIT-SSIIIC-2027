import { useQueries, useQuery, type UseQueryResult } from "@tanstack/react-query";
import type { Marker, Map as MLMap } from "maplibre-gl";
import { useEffect } from "react";
import { TOKENS } from "@/design/tokens";
import { api } from "@/lib/api/client";
import { qk } from "@/lib/api/keys";
import { layerOf, rivers, unseen, type HazardKind, type Hazards } from "./hazard-data";
import { DEPTH_TONE, SILT_TONE } from "./palette";
import { WORLD_LAYER_ID } from "./world-layer";

export type BBox = [number, number, number, number];

/** Máy chủ trả ngay bản đang có rồi tự làm mới ở nền, nên hỏi lại mỗi phút. */
const ask = (key: string) => ({
  queryKey: qk.hazards(key),
  queryFn: ({ signal }: { signal: AbortSignal }) => api<Hazards>(`/api/hazards?bbox=${key}`, { signal }),
  refetchInterval: 60_000,
});
export function useHazards(bbox: BBox | null) {
  return useQuery({ ...ask(bbox?.join(",") ?? ""), enabled: bbox != null });
}
const answers = (all: UseQueryResult<Hazards>[]) => all.map((q) => q.data);
/** Như trên cho nhiều ô cùng lúc, trả theo đúng thứ tự `cells`; ô chưa có trả lời là `undefined`. */
export const useHazardCells = (cells: BBox[]) => useQueries({ queries: cells.map((c) => ask(c.join(","))), combine: answers });

/** Khung nửa độ quanh một điểm, khớp lưới 0,25 độ của máy chủ để dùng chung bản lưu. */
export const boxAround = ([lon, lat]: [number, number]): BBox => {
  const w = Math.round((lon - 0.25) * 4) / 4;
  const s = Math.round((lat - 0.25) * 4) / 4;
  return [w, s, w + 0.5, s + 0.5];
};

/** Bốn ô 0,25 độ phủ khung trên. Ô cố định, nên kéo bản đồ một chút vẫn trúng bản đã lưu. */
export const cellsOf = ([w, s]: BBox): BBox[] => [0, 0.25].flatMap((dy) => [0, 0.25].map((dx): BBox => [w + dx, s + dy, w + dx + 0.25, s + dy + 0.25]));

const num = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });
const MAX_RIVERS = 6;

function pill(text: string, label: string, dot: string) {
  const el = document.createElement("div");
  el.className = "flex items-center gap-1.5 rounded-full border border-rule bg-panel px-3 py-1 text-ui-sm font-semibold text-ink shadow-float tabular pointer-events-none whitespace-nowrap";
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", label);
  const d = document.createElement("span");
  d.className = "size-2 rounded-full";
  d.style.background = dot;
  el.append(d, text);
  return el;
}

/** Vẽ các lớp đang bật lên bản đồ; tắt hoặc đóng thì gỡ sạch. `mask` false: màn gọi tự vẽ phần vệ tinh chưa thấy. */
export function useHazardLayers(map: MLMap | null, Ctor: typeof Marker | null, data: Hazards | undefined, on: Record<HazardKind, boolean> | null, day: number, below: string = WORLD_LAYER_ID, mask = true) {
  const { flood, rain, river, storm } = on ?? {};
  useEffect(() => {
    if (!map || !Ctor || !data) return;
    const ids: string[] = [];
    const marks: Marker[] = [];
    const t = TOKENS.dark;
    const before = map.getLayer(below) ? below : undefined;
    const add = (id: string, geo: GeoJSON.GeoJSON, layers: { type: "fill" | "line"; paint: Record<string, unknown>; filter?: unknown }[]) => {
      map.addSource(id, { type: "geojson", data: geo, tolerance: 0.2 });
      layers.forEach((l, i) => {
        map.addLayer({ id: `${id}-${i}`, source: id, ...l } as Parameters<MLMap["addLayer"]>[0], before);
        ids.push(`${id}-${i}`);
      });
    };
    const sources: string[] = [];
    const put = (id: string, geo: GeoJSON.GeoJSON, layers: Parameters<typeof add>[2]) => {
      sources.push(id);
      add(id, geo, layers);
    };
    const wet = layerOf(data, "flood");
    if (flood && wet?.data) {
      if (mask) put("tt-chua-thay", unseen(wet, [100, 4, 120, 25]), [{ type: "fill", paint: { "fill-color": t["map-label"], "fill-opacity": 0.35, "fill-antialias": false } }]);
      put("tt-ngap", wet.data as GeoJSON.FeatureCollection, [
        { type: "fill", paint: { "fill-color": mask ? DEPTH_TONE.mid : ["interpolate", ["linear"], ["zoom"], 12.5, DEPTH_TONE.mid, 14.5, SILT_TONE], "fill-opacity": mask ? 0.6 : ["interpolate", ["linear"], ["zoom"], 12.5, 0.6, 14.5, 0.82] } },
        { type: "line", paint: { "line-color": DEPTH_TONE.shallow, "line-width": 1, ...(!mask && { "line-opacity": ["interpolate", ["linear"], ["zoom"], 13.5, 1, 15, 0] }) } },
      ]);
    }
    const eye = layerOf(data, "storm");
    if (storm && eye?.data?.features.length)
      put("tt-bao", eye.data as GeoJSON.FeatureCollection, [
        { type: "fill", filter: ["==", ["get", "part"], "cone"], paint: { "fill-color": t["map-label"], "fill-opacity": 0.22 } },
        { type: "line", filter: ["==", ["get", "part"], "track"], paint: { "line-color": t["map-label"], "line-width": 3 } },
      ]);
    if (storm)
      for (const f of eye?.data?.features ?? [])
        if (f.geometry.type === "Point" && !f.properties.forecast)
          marks.push(new Ctor({ element: pill(`Bão ${f.properties.name}`, `Vị trí bão ${f.properties.name}`, t["map-label"]) }).setLngLat(f.geometry.coordinates as [number, number]).addTo(map));
    if (rain)
      for (const f of layerOf(data, "rain")?.data?.features ?? []) {
        const mm = f.properties.next_24h_mm;
        if (mm != null) marks.push(new Ctor({ element: pill(`${num.format(mm)} mm`, `Mưa dự báo 24 giờ: ${num.format(mm)} mm`, DEPTH_TONE.shallow) }).setLngLat(f.geometry.coordinates as [number, number]).addTo(map));
      }
    if (river)
      for (const p of rivers(layerOf(data, "river"), day).points.slice(0, MAX_RIVERS))
        marks.push(new Ctor({ element: pill(`${num.format(p.flow)} m³/s`, `${p.name ?? "Đoạn sông"}: ${num.format(p.flow)} mét khối mỗi giây, ước tính`, DEPTH_TONE.deep) }).setLngLat(p.at as [number, number]).addTo(map));
    return () => {
      marks.forEach((m) => m.remove());
      // Bản đồ có thể đã bị gỡ trước (đổi màn): khi đó không còn gì để dọn.
      if (!map.style) return;
      ids.forEach((id) => map.getLayer(id) && map.removeLayer(id));
      sources.forEach((id) => map.getSource(id) && map.removeSource(id));
    };
  }, [map, Ctor, data, flood, rain, river, storm, day, below, mask]);
}
