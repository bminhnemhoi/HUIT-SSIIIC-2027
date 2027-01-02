import type { RouteKind } from "@/components/map/route-layers";
import { LINE_TONE } from "@/components/province3d/palette";
import { DRIVE_PACE } from "./drive";
import { planLines, type DeskRoute } from "./plan-lines";

const KIND_VI: Record<RouteKind, string> = { duong_bo: "Đường bộ, tránh vùng chặn", ca_no: "Ca nô, đường thẳng", uoc_luong: "Ước lượng chim bay" };

/** Cùng ba nét với `ROUTE_FRAG`. */
const STROKE_VI = [
  ["short", "3 3", "Đang đề xuất"],
  ["long", "10 3", "Đã duyệt, đường ước lượng"],
  ["solid", undefined, "Đã duyệt, đường bộ thật"],
] as const;

function Stroke({ color, dash }: { color: string; dash?: string }) {
  const line = { x1: 2, x2: 26, y1: 4, y2: 4, strokeDasharray: dash };
  return (
    <svg viewBox="0 0 28 8" className="h-2 w-7 shrink-0" aria-hidden>
      <line {...line} stroke="var(--ink)" strokeWidth="5" />
      <line {...line} stroke={color} strokeWidth="3" />
    </svg>
  );
}

/** Chú giải tuyến trên bản đồ 3D: chỉ kê thứ đang thật sự vẽ. */
export function LineKey({ routes }: { routes: readonly DeskRoute[] }) {
  const kinds = new Set(routes.map((r) => (r.path ? (r.kind ?? "uoc_luong") : "uoc_luong")));
  if (routes.some((r) => r.path && r.edge)) kinds.add("uoc_luong");
  const strokes = new Set(planLines(routes).map((l) => l.stroke));
  return (
    <ul aria-label="Chú giải tuyến" className="space-y-1 rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm text-ink shadow-float">
      {(["duong_bo", "ca_no", "uoc_luong"] as const)
        .filter((k) => kinds.has(k))
        .map((k) => (
          <li key={k} className="flex items-center gap-2">
            <Stroke color={LINE_TONE[k]} />
            {KIND_VI[k]}
          </li>
        ))}
      {STROKE_VI.filter(([s]) => strokes.has(s)).map(([s, dash, label]) => (
        <li key={s} className="flex items-center gap-2 text-ink-soft">
          <Stroke color="var(--panel)" dash={dash} />
          {label}
        </li>
      ))}
      {routes.some((r) => r.drive) && <li className="border-t border-rule pt-1 font-medium">Đội chạy mô phỏng, nhanh gấp {DRIVE_PACE} lần dự kiến</li>}
    </ul>
  );
}
