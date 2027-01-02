import type { IncidentView } from "@/lib/api/types";

/**
 * Một cờ quan trọng nhất của dòng hàng đợi (không xếp chồng nhiều nhãn). Dân báo còn nguy hiểm mà chưa ai liên lạc thì
 * không cờ nào che được, kể cả "Quá hạn": hai điều đó ghi chung một cờ. Thuần TypeScript, không phụ thuộc React.
 */
export function queueFlag(
  r: Pick<IncidentView, "priority" | "reports" | "citizen_danger_at" | "open_image_flags">,
  o: { pending: boolean; overdue: boolean; outOfArea: boolean; noLoc: boolean; duplicate: string | null },
): { text: string; tone: "danger" | "warn" | "info" } | null {
  if (o.overdue) return { text: r.citizen_danger_at ? "Quá hạn, dân còn nguy hiểm" : "Quá hạn", tone: "danger" };
  if (r.citizen_danger_at) return { text: "Dân báo còn nguy hiểm", tone: "warn" };
  const picture = { text: "Ảnh cần xem", tone: "warn" } as const;
  // AC-F21-07: lời kể chưa thành P1 thì ảnh có thể là thứ duy nhất cho thấy nguy hiểm, nên đứng trước các nhãn còn lại
  if (r.open_image_flags && r.priority !== "P1") return picture;
  if (o.outOfArea) return { text: "Ngoài địa bàn", tone: "warn" };
  if (o.noLoc) return { text: "Thiếu vị trí", tone: "warn" };
  if (o.pending) return { text: "Chờ duyệt", tone: "warn" };
  if (r.open_image_flags) return picture;
  if (o.duplicate) return { text: o.duplicate, tone: "warn" };
  if (r.reports > 1) return { text: `${r.reports} tin`, tone: "info" };
  return null;
}
