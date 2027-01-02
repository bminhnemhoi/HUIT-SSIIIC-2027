/** Công trình đội cứu hộ hay cần: y tế, cứu hỏa, bến thuyền, trụ sở, xăng dầu, trường, chợ, cầu. Dựng bằng data/tools/vn3d/diem.py. */
import type { Map as MLMap, MapGeoJSONFeature } from "maplibre-gl";
import { TOKENS } from "@/design/tokens";
import { VN_DATA } from "./nation-style";

export const POINT_LAYER_ID = "diem";
/** Hình nét trên lưới 24, theo bộ lucide (ISC). Loại đứng trước được giữ khi các điểm chen nhau. */
const KINDS = {
  benh_vien: { label: "Bệnh viện", near: 0, d: "M4 9a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h4a1 1 0 0 1 1 1v4a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-4a1 1 0 0 1 1-1h4a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2h-4a1 1 0 0 1-1-1V4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4a1 1 0 0 1-1 1z" },
  cuu_hoa: { label: "Cứu hỏa", near: 0, d: "M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4" },
  ben_thuyen: { label: "Bến thuyền", near: 0, d: "M12 2v2M12 9.189V13M19 12V6a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v6M19.38 19A11.6 11.6 0 0 0 21 13l-8.188-3.639a2 2 0 0 0-1.624 0L3 13.001a11.6 11.6 0 0 0 2.81 7.76M2 20c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1s1.2 1 2.5 1c2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1" },
  tram_y_te: { label: "Trạm y tế", near: 0, d: "M11 2v2M5 2v2M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1M8 15a6 6 0 0 0 12 0v-3M18 10a2 2 0 1 0 4 0a2 2 0 1 0-4 0" },
  ubnd: { label: "Ủy ban nhân dân", near: 0, d: "M10 18v-7M11.119 2.205a2 2 0 0 1 1.762 0l7.84 3.846A.5.5 0 0 1 20.5 7h-17a.5.5 0 0 1-.22-.949zM14 18v-7M18 18v-7M3 22h18M6 18v-7" },
  cong_an: { label: "Công an", near: 0, d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" },
  chuyen_khoa: { label: "Bệnh viện chuyên khoa, chưa chắc có cấp cứu", near: 15, d: "M4 9a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h4a1 1 0 0 1 1 1v4a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-4a1 1 0 0 1 1-1h4a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2h-4a1 1 0 0 1-1-1V4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4a1 1 0 0 1-1 1z" },
  tram_xang: { label: "Trạm xăng", near: 14.5, d: "M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0v-6.998a2 2 0 0 0-.59-1.42L18 5M14 21V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v16M2 21h13M3 9h11" },
  truong_hoc: { label: "Trường học", near: 16, d: "M14 21v-3a2 2 0 0 0-4 0v3M18 4.933V21M4 6l7.106-3.79a2 2 0 0 1 1.788 0L20 6M6 11l-3.52 2.147a1 1 0 0 0-.48.854V19a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a1 1 0 0 0-.48-.853L18 11M6 4.933V21M10 9a2 2 0 1 0 4 0a2 2 0 1 0-4 0" },
  cho: { label: "Chợ", near: 16, d: "M15 21v-5a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v5M17.774 10.31a1.12 1.12 0 0 0-1.549 0 2.5 2.5 0 0 1-3.451 0 1.12 1.12 0 0 0-1.548 0 2.5 2.5 0 0 1-3.452 0 1.12 1.12 0 0 0-1.549 0 2.5 2.5 0 0 1-3.77-3.248l2.889-4.184A2 2 0 0 1 7 2h10a2 2 0 0 1 1.653.873l2.895 4.192a2.5 2.5 0 0 1-3.774 3.244M4 10.95V19a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8.05" },
  cau: { label: "Cầu", near: 16, d: "M10 9.728V16M14 9.728V16M18 20V4M22 11l-4-4A7.5 7.5 0 0 1 6 7l-4 4M22 16H2M6 20V4" },
} as const;
type Kind = keyof typeof KINDS;
const ORDER = Object.keys(KINDS) as Kind[];

export type RescuePoint = { name: string; kind: string; source: string; at: [number, number] };

/** Tên và loại để đọc; điểm không tên thì lấy tên loại. */
export function readPoint(p: Record<string, unknown>, at: [number, number]): RescuePoint | null {
  const kind = KINDS[p.loai as Kind]?.label;
  if (!kind) return null;
  const name = typeof p.ten === "string" && p.ten.trim() ? p.ten.trim() : kind;
  return { name, kind, source: p.nguon === "OSM" ? "OpenStreetMap" : p.nguon === "Overture" ? "Overture, chưa đối chiếu vị trí" : "OpenStreetMap và Overture", at };
}

/** Độ phóng thấp nhất để hiện một loại; loại ít gấp thì chờ lại gần cho bản đồ khỏi rối. */
export const shownFrom = (kind: string) => KINDS[kind as Kind]?.near ?? Infinity;

function chip(d: string): ImageData {
  const c = new OffscreenCanvas(52, 52);
  const g = c.getContext("2d")!;
  const t = TOKENS.dark;
  g.beginPath();
  g.arc(26, 26, 23, 0, Math.PI * 2);
  g.fillStyle = t["map-ink"];
  g.fill();
  g.lineWidth = 2.5;
  g.strokeStyle = t["map-label"];
  g.stroke();
  g.translate(12, 12);
  g.scale(28 / 24, 28 / 24);
  g.lineWidth = 2.2;
  g.lineCap = g.lineJoin = "round";
  g.stroke(new Path2D(d));
  return g.getImageData(0, 0, 52, 52);
}

/** Có tệp điểm trên máy chủ này không. */
export const hasPoints = (signal: AbortSignal) => fetch(`${VN_DATA}/diem-2.pmtiles`, { headers: { Range: "bytes=0-6" }, signal }).then((r) => r.ok, () => false);

export function addPoints(map: MLMap) {
  const t = TOKENS.dark;
  for (const k of ORDER) if (!map.hasImage(`diem:${k}`)) map.addImage(`diem:${k}`, chip(KINDS[k].d), { pixelRatio: 2 });
  map.addSource(POINT_LAYER_ID, { type: "vector", url: `pmtiles://${window.location.origin}${VN_DATA}/diem-2.pmtiles` });
  const later = ORDER.filter((k) => KINDS[k].near > 0);
  map.addLayer({
    id: POINT_LAYER_ID,
    type: "symbol",
    source: POINT_LAYER_ID,
    "source-layer": "diem",
    minzoom: 9.5,
    filter: ["any", ["!", ["in", ["get", "loai"], ["literal", later]]], ...later.map((k) => ["all", ["==", ["get", "loai"], k], [">=", ["zoom"], KINDS[k].near]])] as never,
    layout: {
      "icon-image": ["concat", "diem:", ["get", "loai"]],
      "icon-size": ["interpolate", ["linear"], ["zoom"], 9.5, 0.62, 14, 0.85, 17, 1],
      // Nhìn xa thì giãn ra, chỉ giữ điểm gấp nhất mỗi khu.
      "icon-padding": ["interpolate", ["linear"], ["zoom"], 9.5, 34, 12.5, 40, 14.5, 34, 16.5, 12],
      "symbol-sort-key": ["match", ["get", "loai"], ...ORDER.flatMap((k, i) => [k, i]), ORDER.length] as never,
      "text-field": ["step", ["zoom"], "", 15.5, ["coalesce", ["get", "ten"], ""]],
      "text-font": ["Be Vietnam Pro"],
      "text-size": 12,
      "text-anchor": "top",
      "text-offset": [0, 1.2],
      "text-max-width": 9,
      "text-optional": true,
    },
    paint: { "text-color": t["map-label"], "text-halo-color": t["map-ink"], "text-halo-width": 1.4 },
  });
  return () => {
    if (!map.style) return;
    if (map.getLayer(POINT_LAYER_ID)) map.removeLayer(POINT_LAYER_ID);
    if (map.getSource(POINT_LAYER_ID)) map.removeSource(POINT_LAYER_ID);
  };
}

/** Điểm ở chỗ vừa bấm, nới 6 px cho dễ trúng. */
export function pointAt(map: MLMap, { x, y }: { x: number; y: number }): RescuePoint | null {
  if (!map.getLayer(POINT_LAYER_ID)) return null;
  const f: MapGeoJSONFeature | undefined = map.queryRenderedFeatures([[x - 6, y - 6], [x + 6, y + 6]], { layers: [POINT_LAYER_ID] })[0];
  return f?.geometry.type === "Point" ? readPoint(f.properties, f.geometry.coordinates as [number, number]) : null;
}
