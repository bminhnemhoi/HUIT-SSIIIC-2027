import type { Assignment, DispatchPlan, IncidentView, Priority, Team, TeamMode } from "@/lib/api/types";
import { fmtMetres } from "@/lib/format";
import { ALERT_TITLE_VI, UNASSIGNED_REASON_VI } from "@/lib/vocab";

/**
 * Lý do một sự vụ chưa có đội (F14 T014), đọc từ `unassigned_reasons` của phương án (F14 T013). Lý do là của lúc lập
 * phương án, nên web không suy từ trạng thái hiện tại của sự vụ (ví dụ `in_area`): thiếu trường thì không hiện lý do.
 * Mã lạ thì hiện nguyên mã thay vì bỏ trống.
 */
export function unassignedReasonVi(plan: Pick<DispatchPlan, "unassigned_reasons">, incidentId: string): string | null {
  const code = plan.unassigned_reasons?.[incidentId];
  if (typeof code === "string" && code) return (UNASSIGNED_REASON_VI as Record<string, string>)[code] ?? code;
  return null;
}

/** Cảnh báo vượt sức chứa của một lệnh (F14 T014); rỗng, toàn khoảng trắng hay sai kiểu thì không có. */
export function capacityWarningVi(a: Pick<Assignment, "capacity_warning">): string | null {
  const w = a.capacity_warning;
  return typeof w === "string" && w.trim() ? w.trim() : null;
}

/** Câu nguồn tuyến của một lệnh (F23 T031). `warn`: thời gian có thể sai, cần hỏi đội. */
export interface RouteNote {
  text: string;
  warn: boolean;
}

const NOT_APPLIED = "chưa áp dụng vùng ngập";
/** Phương án lấy thời gian đường bộ từ bảng lưu sẵn (`travel_time/travel_times.json`). */
const ROAD_TABLE = "bang-theo-duong:";
/** Dưới mức này thì xe dừng gần như tại chỗ, báo thêm chỉ làm rối dòng lệnh. */
const FAR_FROM_ROAD_M = 500;

/**
 * Phương án có xét lớp chặn đường (F23): có tuyến tránh ngập, có cặp phải ước lượng, hoặc ghi chú lớp chặn là
 * phiên bản lớp (`lop@băm`) hay "chưa áp dụng vùng ngập: <lý do>". Phương án GĐ0 thì không.
 */
export function floodAware(
  plan: Pick<DispatchPlan, "assignments" | "closures_snapshot" | "fallback_pairs">,
): boolean {
  const snap = plan.closures_snapshot ?? "";
  return (
    snap.startsWith(NOT_APPLIED) ||
    /@[0-9a-f]{12}$/.test(snap) ||
    (plan.fallback_pairs ?? 0) > 0 ||
    plan.assignments.some((a) => a.route_source === "tranh_ngap")
  );
}

export function usesRoadTable(plan: Pick<DispatchPlan, "closures_snapshot">): boolean {
  return (plan.closures_snapshot ?? "").startsWith(ROAD_TABLE);
}

/**
 * Nguồn tuyến của một lệnh. Phương án GĐ0 (mọi lệnh là ước lượng, câu chung đã nói) thì chỉ có câu khi đường thẳng
 * cắt vùng ngập hay vùng chặn; phương án có xét lớp chặn thì lệnh ước lượng ghi rõ "ước lượng, chưa tránh vùng ngập".
 * `table`: phương án dùng bảng đường, câu chung nói "theo đường thật", nên lệnh xe không có trong bảng phải tự nói khác.
 */
export function routeNoteVi(
  a: Pick<Assignment, "route_source" | "access_point_only" | "crosses_closure" | "crosses_drawn" | "off_road_m" | "mode">,
  aware: boolean,
  table = false,
): RouteNote | null {
  const note = sourceNoteVi(a, aware, table);
  const far = a.off_road_m ?? 0;
  if (far < FAR_FROM_ROAD_M) return note;
  const walk = `xe không vào tới nơi: đường gần nhất còn cách ${fmtMetres(far)}, quãng đó tính như đi bộ`;
  return { text: note ? `${note.text}; ${walk}` : walk, warn: true };
}

function sourceNoteVi(
  a: Pick<Assignment, "route_source" | "access_point_only" | "crosses_closure" | "crosses_drawn" | "mode">,
  aware: boolean,
  table: boolean,
): RouteNote | null {
  if (a.crosses_drawn) {
    // Người trực vừa vẽ vùng này nên dòng lệnh phải trả lời đúng việc đó, trước cả nguồn thời gian.
    return { text: "Đường thẳng cắt vùng chặn người trực vẽ, máy chưa tìm đường tránh. Hỏi đội trước khi duyệt", warn: true };
  }
  const cross = a.crosses_closure === true;
  const note = (text: string) => ({ text: cross ? `${text}: đường thẳng cắt vùng ngập, kiểm với đội` : text, warn: cross });
  switch (a.route_source) {
    case "tranh_ngap":
      return a.access_point_only
        ? { text: "Tuyến tránh ngập, dừng ở mép vùng ngập; chặng cuối phải đi đường thủy", warn: true }
        : { text: "Tuyến tránh ngập", warn: false };
    case "mat_nuoc":
      return { text: "Ca nô theo mặt nước, ước lượng đường chim bay", warn: false };
    case "bang_luu_san":
      return note("Thời gian theo bảng đường lưu sẵn, chưa tránh vùng ngập");
    default:
      if (table && a.mode !== "ca_no") return note("Ước lượng đường chim bay × 1,4, chưa tránh vùng ngập");
      // câu cờ theo AC-F23-13
      return cross || aware ? note("Ước lượng, chưa tránh vùng ngập") : null;
  }
}

/** Đội vừa đổi trên màn, chưa duyệt: máy chỉ tính cờ cắt vùng cho đội mới lúc duyệt, nên trước đó phải nói là chưa xét. */
export function swapNoteVi(mode: TeamMode | undefined): RouteNote | null {
  if (mode === undefined || mode === "ca_no") return null;
  return { text: "Máy chưa xét vùng ngập, vùng chặn cho đội vừa đổi, hỏi đội đường đi", warn: true };
}

/**
 * Câu chung khi không lệnh đường bộ nào có tuyến tránh (F23). Máy chỉ so đường thẳng với các vùng, nên con đường thật có
 * thể đi qua vùng chặn mà không có cờ: phải nói ra, nếu không dòng không có cờ sẽ bị đọc thành "đường thông".
 */
export function noDetourVi(plan: Pick<DispatchPlan, "assignments" | "support_assignments">): string | null {
  const byRoad = [...plan.assignments, ...(plan.support_assignments ?? [])].filter((a) => a.mode !== "ca_no");
  if (byRoad.length === 0 || byRoad.some((a) => a.route_source === "tranh_ngap")) return null;
  return "Máy chưa tìm đường tránh vùng ngập hay vùng chặn, chỉ báo khi đường thẳng cắt qua; đường đi thật có thể khác.";
}

/**
 * Câu chung về lớp chặn của phương án (F23 T031, T024): vì sao chưa áp dụng vùng ngập, bao nhiêu cặp phải ước lượng,
 * và lớp chặn đã đổi sau khi lập phương án.
 */
export function floodNotesVi(
  plan: Pick<DispatchPlan, "closures_snapshot" | "fallback_pairs" | "closures_changed">,
): string[] {
  const out: string[] = [];
  const snap = (plan.closures_snapshot ?? "").trim();
  if (snap.startsWith(NOT_APPLIED + ": ")) {
    out.push(`Chưa áp dụng vùng ngập: ${snap.slice(NOT_APPLIED.length + 2)}.`);
  }
  const n = plan.fallback_pairs ?? 0;
  if (n > 0) out.push(`${n} cặp đội–sự vụ đường bộ phải ước lượng.`);
  if (plan.closures_changed) out.push("Lớp chặn đường đã đổi sau khi lập phương án, nên đề xuất lại.");
  return out;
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
 * Các đội chỉ huy chọn được cho một lệnh khi đổi đội trước lúc duyệt (F14 T022): đội đang đề xuất cho lệnh luôn có;
 * thêm đội đang sẵn sàng, không bị phương án khác còn chờ duyệt giữ (cả lệnh chính lẫn đội hỗ trợ), không phải đội hỗ
 * trợ trong phương án này. Đội đề xuất đứng đầu, các đội còn lại theo thứ tự danh sách đội.
 */
export function swapOptions(
  plan: Pick<DispatchPlan, "plan_id" | "assignments" | "support_assignments">,
  incidentId: string,
  teams: readonly Team[],
  otherPlans: readonly Pick<DispatchPlan, "plan_id" | "status" | "assignments" | "support_assignments">[] = [],
): Team[] {
  const order = plan.assignments.find((a) => a.incident_id === incidentId);
  if (!order) return [];
  const helpers = new Set((Array.isArray(plan.support_assignments) ? plan.support_assignments : []).map((s) => s.team_id));
  const reserved = new Set<string>();
  for (const p of otherPlans) {
    if (p.plan_id === plan.plan_id || p.status !== "DE_XUAT") continue;
    for (const a of p.assignments) reserved.add(a.team_id);
    for (const s of Array.isArray(p.support_assignments) ? p.support_assignments : []) reserved.add(s.team_id);
  }
  const proposed = teams.find((t) => t.team_id === order.team_id);
  const out: Team[] = proposed ? [proposed] : [];
  for (const t of teams) {
    if (t.team_id === order.team_id) continue;
    if (t.status !== "san_sang") continue;
    if (reserved.has(t.team_id) || helpers.has(t.team_id)) continue;
    out.push(t);
  }
  return out;
}

/**
 * Phần `swaps` gửi kèm quyết định: chỉ lệnh có trong `approve` và chỉ khi khác đội máy đề xuất. Từ chối hết
 * (`approve` rỗng) thì rỗng; chọn lại đúng đội đề xuất cũng không gửi.
 */
export function swapsFor(
  plan: Pick<DispatchPlan, "assignments">,
  picked: Iterable<string>,
  chosen: Readonly<Record<string, string>>,
): Record<string, string> {
  const approved = new Set(picked);
  const out: Record<string, string> = {};
  for (const a of plan.assignments) {
    if (!approved.has(a.incident_id)) continue;
    const teamId = chosen[a.incident_id];
    if (teamId && teamId !== a.team_id) out[a.incident_id] = teamId;
  }
  return out;
}

/**
 * Các lệnh được duyệt trùng đội vì đổi đội, theo thứ tự phương án. Chỉ tính nhóm có ít nhất một lệnh đã đổi, như
 * `_check_swaps` của máy chủ: máy xếp một đội đi nhiều điểm là hợp lệ. Đổi chéo hai đội cũng hợp lệ; lệnh bỏ tick
 * không được xét.
 */
export function swapConflicts(
  plan: Pick<DispatchPlan, "assignments">,
  picked: Iterable<string>,
  chosen: Readonly<Record<string, string>>,
): string[] {
  const approved = new Set(picked);
  const byTeam = new Map<string, string[]>();
  const swappedInto = new Set<string>();
  for (const a of plan.assignments) {
    if (!approved.has(a.incident_id)) continue;
    const teamId = chosen[a.incident_id] ?? a.team_id;
    if (teamId !== a.team_id) swappedInto.add(teamId);
    const list = byTeam.get(teamId);
    if (list) list.push(a.incident_id);
    else byTeam.set(teamId, [a.incident_id]);
  }
  const clash = new Set<string>();
  for (const [teamId, ids] of byTeam) {
    if (ids.length > 1 && swappedInto.has(teamId)) ids.forEach((id) => clash.add(id));
  }
  return plan.assignments.filter((a) => clash.has(a.incident_id)).map((a) => a.incident_id);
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
