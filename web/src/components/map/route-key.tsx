import { TriangleAlertIcon } from "lucide-react";
import type { MapRoute, RouteKind } from "./route-layers";

const KIND_VI: Record<RouteKind, string> = {
  duong_bo: "Đường bộ, tránh vùng chặn",
  ca_no: "Ca nô, đường thẳng trên mặt nước",
  uoc_luong: "Ước lượng đường chim bay",
};
const KINDS: RouteKind[] = ["duong_bo", "ca_no", "uoc_luong"];

/** Nét của tuyến như trên bản đồ (`routeLayers`): liền, đứt, chấm. */
function Stroke({ kind }: { kind: RouteKind }) {
  const dash = kind === "duong_bo" ? undefined : kind === "ca_no" ? "7 5" : "1 5";
  return (
    <svg viewBox="0 0 28 8" className="h-2 w-7 shrink-0 text-primary" aria-hidden>
      <line x1="2" y1="4" x2="26" y2="4" stroke="currentColor" strokeWidth="3" strokeLinecap={kind === "ca_no" ? "butt" : "round"} strokeDasharray={dash} />
    </svg>
  );
}

/** Chú giải nét của các tuyến đang vẽ: chỉ kê loại nét thật sự có trên bản đồ. */
export function RouteKeyItems({ routes }: { routes: readonly MapRoute[] }) {
  const kinds = new Set(routes.map((r) => r.kind ?? "uoc_luong"));
  const last = routes.some((r) => r.edge);
  const outdated = routes.some((r) => r.outdated);
  const crossing = routes.filter((r) => r.crosses).length;
  return (
    <>
      {KINDS.filter((k) => kinds.has(k)).map((k) => (
        <li key={k} className="flex items-center gap-2">
          <Stroke kind={k} />
          {k === "duong_bo" && outdated ? "Đường bộ, tính trước khi lớp chặn đổi" : KIND_VI[k]}
        </li>
      ))}
      {last && (
        <li className="flex items-center gap-2">
          <Stroke kind="uoc_luong" />
          Chặng cuối từ mép vùng ngập, đi đường thủy
        </li>
      )}
      {crossing > 0 && (
        <li className="flex items-center gap-2">
          <TriangleAlertIcon className="mx-1.5 size-4 shrink-0 text-review-ink" aria-hidden />
          Đường thẳng cắt vùng ngập hoặc vùng chặn, kiểm với đội
        </li>
      )}
    </>
  );
}
