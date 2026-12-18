import type { Assignment, DispatchPlan, IncidentView, Priority } from "@/lib/api/types";
import { ALERT_TITLE_VI, UNASSIGNED_REASON_VI } from "@/lib/vocab";

/**
 * Lý do một sự vụ chưa có đội (F14 T014), đọc từ `unassigned_reasons` của phương án (F14 T013). Lý do là của lúc lập
 * phương án, nên web không suy từ trạng thái hiện tại của sự vụ (ví dụ `in_area`): thiếu trường thì không hiện lý do.
 * Mã lạ thì hiện nguyên mã thay vì bỏ trống.
 */
export function unassignedReasonVi(plan: Pick<DispatchPlan, "unassigned_reasons">, incidentId: string): string | null {
  const code = plan.unassigned_reasons?.[incidentId];
  if (typeof code === "string" && code) return UNASSIGNED_REASON_VI[code] ?? code;
  return null;
}

/** Cảnh báo vượt sức chứa của một lệnh (F14 T014); rỗng, toàn khoảng trắng hay sai kiểu thì không có. */
export function capacityWarningVi(a: Pick<Assignment, "capacity_warning">): string | null {
  const w = a.capacity_warning;
  return typeof w === "string" && w.trim() ? w.trim() : null;
}

/** Một đội hỗ trợ của một sự vụ đã tách (F14 T027): tên đội như thanh đội hiển thị, số người đội đó chở. */
export interface SupportLine {
  teamId: string;
  carried: number | null;
}

/** Các đội hỗ trợ của một sự vụ trong phương án, theo thứ tự backend gửi (đội tới sớm hơn trước). */
export function supportOf(plan: Pick<DispatchPlan, "support_assignments">, incidentId: string): SupportLine[] {
  const list = Array.isArray(plan.support_assignments) ? plan.support_assignments : [];
  return list
    .filter((s) => s && s.incident_id === incidentId && typeof s.team_id === "string" && s.team_id)
    .map((s) => ({
      teamId: s.team_id,
      carried: typeof s.people_carried === "number" && s.people_carried > 0 ? s.people_carried : null,
    }));
}

/**
 * Câu tóm tắt việc tách trên dòng lệnh chính, ví dụ "Tách cho 3 đội: đội này chở 20, đội hỗ trợ chở 20 (60 người)".
 * Không có đội hỗ trợ thì null.
 */
export function splitSummaryVi(
  main: Pick<Assignment, "people_carried" | "people_total">,
  support: SupportLine[],
): string | null {
  if (support.length === 0) return null;
  const own = typeof main.people_carried === "number" ? main.people_carried : null;
  const helped = support.every((s) => s.carried !== null)
    ? support.reduce((n, s) => n + (s.carried ?? 0), 0)
    : null;
  const total = typeof main.people_total === "number" ? ` (${main.people_total} người)` : "";
  const parts = [
    own !== null ? `đội này chở ${own}` : null,
    helped !== null ? `đội hỗ trợ chở ${helped}` : null,
  ].filter(Boolean);
  return `Tách cho ${support.length + 1} đội${parts.length ? `: ${parts.join(", ")}` : ""}${total}`;
}

/**
 * Phương án điều động trên màn Điều động (hợp đồng C7).
 *
 * Solver không giao được lệnh nào (hết đội sẵn sàng phù hợp, hoặc không có sự vụ nào đủ điều kiện) thì backend lưu
 * phương án thẳng ở `KHONG_CO_LENH`: trạng thái cuối, không cần người duyệt và không duyệt được (409). Nhật ký vẫn
 * ghi `PLAN:DE_XUAT` như mọi lần đề xuất, kèm danh sách chưa có đội và cảnh báo P1. Web xếp phương án này vào lịch
 * sử, không bao giờ vào danh sách chờ duyệt, nên nó không đẩy phương án mới xuống và không có nút quyết.
 */
export type PlanStatus = DispatchPlan["status"];

export const PLAN_STATUS_VI: Record<PlanStatus, { text: string; tone: "warn" | "ok" | "quiet" }> = {
  DE_XUAT: { text: "Đề xuất, chờ chỉ huy duyệt", tone: "warn" },
  DA_DUYET: { text: "Đã duyệt", tone: "ok" },
  TU_CHOI: { text: "Đã từ chối", tone: "quiet" },
  KHONG_CO_LENH: { text: "Không có lệnh", tone: "quiet" },
};

/**
 * Nhãn trạng thái kèm lý do khi phương án không có lệnh. Chỉ nói thiếu đội khi thật sự có sự vụ chờ đội mà không giao
 * được; nếu không có sự vụ nào đủ điều kiện thì nói đúng như vậy (cùng ý với `noOrderSummaryVi`).
 */
export function planStatusVi(
  plan: Pick<DispatchPlan, "status" | "assignments" | "unassigned" | "held_for_review">,
): { text: string; tone: "warn" | "ok" | "quiet" } {
  const status = planStatus(plan);
  const label = PLAN_STATUS_VI[status];
  if (status !== "KHONG_CO_LENH") return label;
  const reason = plan.unassigned.length
    ? "không còn đội sẵn sàng phù hợp"
    : plan.held_for_review?.length
      ? "P1 còn chờ người trực xem lại"
      : "không có sự vụ nào đang chờ đội";
  return { ...label, text: `${label.text}: ${reason}` };
}

/**
 * Trạng thái để hiển thị. Backend chưa có C7 để phương án 0 lệnh ở `DE_XUAT` mãi mà không duyệt được (409), nên web
 * coi nó là `KHONG_CO_LENH`.
 */
export function planStatus(plan: Pick<DispatchPlan, "status" | "assignments">): PlanStatus {
  return plan.status === "DE_XUAT" && plan.assignments.length === 0 ? "KHONG_CO_LENH" : plan.status;
}

/** Chỉ phương án còn lệnh chờ duyệt mới có nút phê duyệt và từ chối. */
export function canDecide(plan: Pick<DispatchPlan, "status" | "assignments">): boolean {
  return planStatus(plan) === "DE_XUAT";
}

/** Giờ lập mới hơn trước; so theo thời điểm nên chuỗi ghi khác dạng (múi giờ, phần lẻ giây) vẫn xếp đúng. */
function newerFirst(a: string, b: string): number {
  const diff = Date.parse(b) - Date.parse(a);
  return Number.isNaN(diff) ? b.localeCompare(a) : diff;
}

/**
 * Tách danh sách chờ duyệt và lịch sử, mỗi bên xếp mới nhất trước, và chỉ ra phương án gần nhất của cả hai (`null` khi
 * chưa có phương án nào). Không đổi mảng gốc.
 *
 * Phát lại xong thì đồng hồ kịch bản dừng ở tin cuối, nên mọi phương án lập sau đó trùng `created_at`. Khi trùng giờ,
 * phương án lập sau đứng trước: backend trả `/api/dispatch/plans` theo thứ tự lập (cũ trước), nên đi ngược thứ tự đó.
 */
export function splitPlans<T extends Pick<DispatchPlan, "status" | "assignments" | "created_at">>(
  plans: readonly T[],
): { pending: T[]; history: T[]; latest: T | null } {
  const sorted = plans
    .map((plan, order) => ({ plan, order }))
    .sort((a, b) => newerFirst(a.plan.created_at, b.plan.created_at) || b.order - a.order)
    .map((x) => x.plan);
  return {
    pending: sorted.filter(canDecide),
    history: sorted.filter((p) => !canDecide(p)),
    latest: sorted[0] ?? null,
  };
}

/** Lời báo sau khi chỉ huy quyết một phương án; `approved` là số lệnh đã chọn duyệt. */
export function decisionToastVi(
  plan: Pick<DispatchPlan, "status">,
  approved: number,
): { title: string; description: string } {
  return plan.status === "DA_DUYET"
    ? {
        title: `Đã phê duyệt ${approved} lệnh`,
        description: "Sự vụ chuyển sang Đã giao đội; tin tự động cho người báo đã vào hộp thư đi.",
      }
    : { title: "Đã từ chối phương án", description: "Các sự vụ quay về hàng chờ điều động." };
}

/**
 * Gửi quyết định rồi báo kết quả theo lời hứa của chính lần gửi (`mutateAsync`), không theo `onSuccess` truyền vào
 * `mutate`. Sự kiện `plan.decided` có thể tới trước phản hồi HTTP: phương án sang lịch sử và thẻ phương án bị gỡ, mà
 * TanStack Query bỏ qua callback riêng của lần gọi khi thành phần đã gỡ, nên lời báo mất. Lỗi không báo ở đây: phương
 * án chưa được quyết nên thẻ vẫn hiện và nêu lỗi qua `error` của mutation.
 */
export function sendDecision<V, R>(
  mutateAsync: (vars: V) => Promise<R>,
  vars: V,
  onDone: (result: R) => void,
): Promise<void> {
  return mutateAsync(vars).then(onDone, () => undefined);
}

export interface PlanAlert {
  kind: keyof typeof ALERT_TITLE_VI;
  title: string;
  text: string;
  incidentIds: string[];
}

/** Cùng ý với lời backend gửi kèm cảnh báo `P1_KHONG_DU_DOI` (service/center.py, `P1_NO_TEAM_VI`). */
const P1_NO_TEAM_TEXT =
  "Sự vụ vẫn ở hàng chờ và được xét lại ở lần đề xuất sau. Chỉ huy cân nhắc đề nghị cấp trên hỗ trợ qua kênh chỉ " +
  "huy (điện thoại, văn bản), ngoài hệ thống: bản này chưa ghi bước đó.";

/** Cùng ý với lời backend gửi kèm cảnh báo `P1_CHO_DUYET` (`P1_WAITING_REVIEW_VI`); phương án không ghi tên đội giữ. */
const P1_WAITING_REVIEW_TEXT =
  "P1 đang chờ người trực xem lại nên chưa được đề xuất. Đội phù hợp được giữ cho sự vụ này, không giao cho sự vụ " +
  "khác trong phương án. Xem lại sự vụ (giữ hoặc đổi mức) rồi đề xuất lại.";

/** Sự vụ ở các trạng thái này đã có đội (hoặc đang được đề xuất đội) hay đã đóng: cảnh báo thiếu đội cũ hết đúng. */
const PAST_NO_TEAM: ReadonlySet<IncidentView["state"]> = new Set([
  "PROPOSED",
  "ASSIGNED",
  "EN_ROUTE",
  "RESOLVED",
  "REJECTED",
]);

/**
 * Cảnh báo P1 của một phương án, gom theo loại, theo mức và trạng thái HIỆN TẠI của sự vụ (phương án chỉ lưu mã):
 * - P1 chưa có đội: từ `unassigned`, bỏ sự vụ không rõ mức, không còn là P1, hoặc từ đó đã có đội hay đã đóng;
 * - P1 chờ người trực xem lại: từ `held_for_review` (backend cũ không có trường này), bỏ sự vụ đã rời hàng chờ duyệt.
 *   Chưa rõ trạng thái (danh sách sự vụ chưa tải) thì vẫn nêu theo phương án.
 */
export function planP1Alerts(
  plan: Pick<DispatchPlan, "unassigned" | "held_for_review">,
  incidentOf: (incidentId: string) => Pick<IncidentView, "priority" | "state"> | undefined,
): PlanAlert[] {
  const out: PlanAlert[] = [];
  const noTeam = plan.unassigned.filter((id) => {
    const inc = incidentOf(id);
    return inc?.priority === "P1" && !PAST_NO_TEAM.has(inc.state);
  });
  if (noTeam.length) {
    out.push({ kind: "P1_KHONG_DU_DOI", title: ALERT_TITLE_VI.P1_KHONG_DU_DOI, text: P1_NO_TEAM_TEXT, incidentIds: noTeam });
  }
  const held = (plan.held_for_review ?? []).filter((id) => {
    const state = incidentOf(id)?.state;
    return state === undefined || state === "REVIEW";
  });
  if (held.length) {
    out.push({ kind: "P1_CHO_DUYET", title: ALERT_TITLE_VI.P1_CHO_DUYET, text: P1_WAITING_REVIEW_TEXT, incidentIds: held });
  }
  return out;
}

/** Một dòng tóm tắt cho phương án không có lệnh trong lịch sử. */
export function noOrderSummaryVi(
  plan: Pick<DispatchPlan, "unassigned" | "held_for_review">,
  priorityOf: (incidentId: string) => Priority | null | undefined,
): string {
  const parts: string[] = [];
  const n = plan.unassigned.length;
  if (n) {
    const p1 = plan.unassigned.filter((id) => priorityOf(id) === "P1").length;
    parts.push(`${n} sự vụ chưa có đội phù hợp${p1 ? `, trong đó ${p1} P1` : ""}`);
  }
  const held = plan.held_for_review?.length ?? 0;
  if (held) parts.push(`${held} P1 chờ người trực xem lại`);
  return parts.length ? parts.join(" · ") : "Lúc đề xuất không có sự vụ P1, P2 nào có vị trí dùng được đang chờ đội";
}
