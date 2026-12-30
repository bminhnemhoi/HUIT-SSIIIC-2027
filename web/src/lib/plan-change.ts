import type { DispatchPlan, IncidentState, IncidentView } from "@/lib/api/types";
import { fmtMetres } from "@/lib/format";
import { STATE_VI } from "@/lib/vocab";

/**
 * Phương án đổi trong lúc người chỉ huy đang xem (F14, `version` và `seen_version` của máy chủ). Lệnh không được tính
 * lại, nhưng dữ kiện dưới lệnh thì đổi được: số người, vị trí, trạng thái sự vụ, lớp chặn đường. Màn hình giữ lại dữ
 * kiện lúc mở xem để nói đúng phần nào vừa đổi; máy chủ vẫn là nơi từ chối (409).
 */
interface OrderFacts {
  state: IncidentState;
  lat: number | null;
  lon: number | null;
  people: number | null;
}

export interface PlanFacts {
  version: string | null;
  closuresChanged: boolean;
  /** Sự vụ chưa tải được thì chưa có dữ kiện, không coi là đã đổi. */
  orders: Record<string, OrderFacts>;
}

export interface PlanChange {
  /** `null`: đổi chung cho cả phương án (lớp chặn đường). */
  incidentId: string | null;
  text: string;
}

export function planFacts(
  plan: Pick<DispatchPlan, "version" | "closures_changed" | "assignments">,
  incidentOf: (id: string) => Pick<IncidentView, "state" | "location" | "people_count"> | undefined,
): PlanFacts {
  const orders: PlanFacts["orders"] = {};
  for (const { incident_id } of plan.assignments) {
    const inc = incidentOf(incident_id);
    if (!inc) continue;
    // Máy chủ coi 0 người là chưa rõ số người (`plan_version.py`).
    orders[incident_id] = {
      state: inc.state,
      lat: inc.location.lat,
      lon: inc.location.lon,
      people: inc.people_count || null,
    };
  }
  return { version: plan.version ?? null, closuresChanged: plan.closures_changed === true, orders };
}

/**
 * Danh sách sự vụ có thể tới sau phương án: chưa có sự vụ, hoặc còn trạng thái trước lúc đề xuất. Lần đọc đầu tiên thấy sự
 * vụ đang được đề xuất mới là dữ kiện lúc mở xem. Không có gì phải bổ sung thì trả lại đúng `seen`.
 */
export function fillFacts(seen: PlanFacts, now: PlanFacts): PlanFacts {
  const missing = Object.keys(now.orders).filter(
    (id) => !seen.orders[id] || (now.orders[id].state === "PROPOSED" && seen.orders[id].state !== "PROPOSED"),
  );
  if (missing.length === 0) return seen;
  return { ...seen, orders: { ...seen.orders, ...Object.fromEntries(missing.map((id) => [id, now.orders[id]])) } };
}

const peopleVi = (n: number | null) => (n === null ? "chưa rõ" : String(n));

function metres(a: OrderFacts, b: OrderFacts): number {
  const k = Math.cos((a.lat! * Math.PI) / 180);
  return Math.hypot((a.lon! - b.lon!) * 111_320 * k, (a.lat! - b.lat!) * 110_574);
}

function moved(before: OrderFacts, after: OrderFacts): string | null {
  if (before.lat === after.lat && before.lon === after.lon) return null;
  if (after.lat === null || after.lon === null) return "không còn vị trí trên bản đồ";
  if (before.lat === null || before.lon === null) return "vừa có vị trí trên bản đồ";
  return `vị trí dời khoảng ${fmtMetres(Math.max(1, metres(before, after)))}`;
}

/** Những gì đã đổi so với lúc mở xem, mỗi thay đổi một câu ngắn. */
export function planChanges(seen: PlanFacts, now: PlanFacts): PlanChange[] {
  const out: PlanChange[] = [];
  if (now.closuresChanged && !seen.closuresChanged) {
    out.push({ incidentId: null, text: "Đường ngập hoặc đường bị chặn đã đổi, thời gian đi có thể sai. Nên đề xuất lại." });
  }
  for (const [incidentId, after] of Object.entries(now.orders)) {
    const before = seen.orders[incidentId];
    if (!before) continue;
    if (before.people !== after.people) {
      out.push({ incidentId, text: `số người ${peopleVi(before.people)} thành ${peopleVi(after.people)}` });
    }
    const place = moved(before, after);
    if (place) out.push({ incidentId, text: place });
    // Sang "đã giao" là phương án này vừa được duyệt ở máy khác: tờ lệnh tự rời hàng chờ duyệt, không có gì để xem lại.
    if (before.state !== after.state && after.state !== "ASSIGNED") {
      out.push({ incidentId, text: `sự vụ đã chuyển sang “${STATE_VI[after.state]}”` });
    }
  }
  return out;
}
