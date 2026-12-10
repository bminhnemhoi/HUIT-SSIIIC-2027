import type { IncidentState, IncidentView } from "@/lib/api/types";

/**
 * Cờ "P1 quá hạn chưa có đội". Backend gửi cảnh báo `P1_QUA_HAN` đúng một lần cho mỗi sự vụ (I4), nên web giữ
 * danh sách cảnh báo đã nhận rồi lọc theo dữ liệu hiện tại: cờ tắt khi sự vụ đã có đội hoặc đã đóng, và hiện lại
 * nếu đội báo không tiếp cận được (sự vụ về TRIAGED, bỏ đội). Khớp `p1_overdue` trong
 * backend/src/cuunan/domain/state_machine.py; REJECTED cũng loại vì sự vụ đã đóng.
 */
const TEAM_OR_CLOSED: readonly IncidentState[] = ["ASSIGNED", "EN_ROUTE", "RESOLVED", "REJECTED"];

export function stillOverdue(inc: Pick<IncidentView, "priority" | "state" | "assigned_team_id">): boolean {
  return inc.priority === "P1" && !inc.assigned_team_id && !TEAM_OR_CLOSED.includes(inc.state);
}

/** Mã các sự vụ đang mang cờ: đã nhận cảnh báo, đang có trong hàng đợi và vẫn chưa có đội. */
export function activeOverdueIds(
  alerts: readonly { incidentId: string }[],
  incidents: readonly Pick<IncidentView, "incident_id" | "priority" | "state" | "assigned_team_id">[],
): Set<string> {
  const alerted = new Set(alerts.map((a) => a.incidentId));
  return new Set(incidents.filter((i) => alerted.has(i.incident_id) && stillOverdue(i)).map((i) => i.incident_id));
}
