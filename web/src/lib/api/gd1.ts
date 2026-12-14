/**
 * Hàm gọi API GĐ1 của F12 (rà soát hộ) và F13 (dừng tự động hóa, đánh giá độc lập, sửa trường).
 *
 * Thuần TypeScript, không phụ thuộc React (kiểm thử node gọi được). Lệnh ghi gửi kèm danh tính demo; backend vẫn là
 * nơi quyết quyền, các bảng vai dưới đây chỉ để giao diện nói trước lý do và khóa nút.
 * Máy chủ nguồn: PR #109 (`feat/f12-f13-gd1-backend`), đối chiếu phản hồi thật ngày 14/12/2026.
 */
import { api, type Identity } from "./client";
import type {
  AutomationReasonIn,
  AutomationState,
  BlindAssessmentIn,
  BlindFinalIn,
  BlindModeIn,
  BlindModeState,
  CheckRequestIn,
  CommuneEntry,
  DisagreementStats,
  EditFieldsIn,
  HandoverCard,
  HandoverIn,
  HouseholdCheckRequest,
  HouseholdCoverage,
  HouseholdReviewPage,
  IncidentReasonIn,
} from "./gd1-types";
import type { BlindLevel, IncidentDetail, Role } from "./types";

/* ------------------------------------------------------------------ bảng vai (theo `auth/permissions.py`) */

/** `automation.stop` (F13 US6): cán bộ trực xã và người chỉ huy. Dừng là hướng an toàn nên trực xã cũng được. */
export const AUTOMATION_STOP_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];
/** Luật `POL-024` (không nằm trong bảng quyền): chỉ người chỉ huy được bật lại, phải ghi lý do. */
export const AUTOMATION_RESUME_ROLES: readonly Role[] = ["chi_huy"];
/** `household.view` và `household.check_request` (F12): cán bộ trực xã và người chỉ huy. */
export const HOUSEHOLD_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];
/** `incident.handover` (F14): cán bộ trực xã và người chỉ huy. */
export const HANDOVER_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];
/** `incident.edit_fields` (F13): cán bộ trực xã và người chỉ huy. */
export const FIELD_EDIT_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];
/** `blind.assess` (F13): cán bộ trực xã và người chỉ huy. */
export const BLIND_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];
/** `blind.mode` (F13): chỉ người chỉ huy được bật/tắt chế độ đánh giá độc lập. */
export const BLIND_MODE_ROLES: readonly Role[] = ["chi_huy"];
/** `stats.disagreement` (F13): người chỉ huy và quản trị; chỉ trả số tổng hợp. */
export const DISAGREEMENT_ROLES: readonly Role[] = ["chi_huy", "quan_tri"];
/** `incident.escalate` và `incident.return_to_queue` (F01): chỉ người chỉ huy. */
export const ESCALATION_ROLES: readonly Role[] = ["chi_huy"];
/** `incident.resolve` (F01) rộng hơn hai lệnh trên: cả bốn vai được đóng sự vụ đã leo thang. */
export const RESOLVE_ROLES: readonly Role[] = ["truc_xa", "chi_huy", "doi_truong", "quan_tri"];

/* ------------------------------------------------------------------ danh mục xã (không cần danh tính) */

/** `GET /api/reference/communes`. `q` rỗng thì bỏ hẳn tham số, backend trả cả danh mục. */
export function fetchCommunes(q: string, signal?: AbortSignal): Promise<CommuneEntry[]> {
  const term = q.trim();
  const path = term ? `/api/reference/communes?q=${encodeURIComponent(term)}` : "/api/reference/communes";
  return api<CommuneEntry[]>(path, { signal });
}

/* ------------------------------------------------------------------ hàng rà soát hộ (cần danh tính) */

/** `GET /api/households/review?page&size`. */
export function fetchHouseholdReview(
  identity: Identity,
  page: number,
  size: number,
  signal?: AbortSignal,
): Promise<HouseholdReviewPage> {
  return api<HouseholdReviewPage>(`/api/households/review?page=${page}&size=${size}`, { identity, signal });
}

/** `GET /api/households/coverage`. */
export function fetchHouseholdCoverage(identity: Identity, signal?: AbortSignal): Promise<HouseholdCoverage> {
  return api<HouseholdCoverage>("/api/households/coverage", { identity, signal });
}

/** `POST /api/households/{id}/check-request`: đề nghị chờ người chỉ huy, không tạo sự vụ. */
export function requestHouseholdCheck(
  identity: Identity,
  householdId: string,
  note = "",
): Promise<HouseholdCheckRequest> {
  const body: CheckRequestIn = { note };
  return api<HouseholdCheckRequest>(`/api/households/${encodeURIComponent(householdId)}/check-request`, {
    method: "POST",
    body,
    identity,
  });
}

/* ------------------------------------------------------------------ tự động hóa */

/** `GET /api/automation`. Chỉ đọc, không cần danh tính. */
export function fetchAutomation(signal?: AbortSignal): Promise<AutomationState> {
  return api<AutomationState>("/api/automation", { signal });
}

/** `POST /api/automation/stop`: luôn phải có lý do (backend trả 409 khi lý do trống). */
export function stopAutomation(identity: Identity, reason: string): Promise<AutomationState> {
  const body: AutomationReasonIn = { reason };
  return api<AutomationState>("/api/automation/stop", { method: "POST", body, identity });
}

/** `POST /api/automation/resume`: chỉ người chỉ huy (POL-024); thiếu lý do bị chặn. */
export function resumeAutomation(identity: Identity, reason: string): Promise<AutomationState> {
  const body: AutomationReasonIn = { reason };
  return api<AutomationState>("/api/automation/resume", { method: "POST", body, identity });
}

/* ------------------------------------------------------------------ chế độ đánh giá độc lập */

/** `GET /api/blind-assessment/mode`. Chỉ đọc, không cần danh tính. */
export function fetchBlindMode(signal?: AbortSignal): Promise<BlindModeState> {
  return api<BlindModeState>("/api/blind-assessment/mode", { signal });
}

/** `POST /api/blind-assessment/mode`: bật/tắt lúc đang chạy, phải ghi lý do (chỉ người chỉ huy). */
export function setBlindMode(identity: Identity, on: boolean, reason: string): Promise<BlindModeState> {
  const body: BlindModeIn = { on, reason };
  return api<BlindModeState>("/api/blind-assessment/mode", { method: "POST", body, identity });
}

/* ------------------------------------------------------------------ sửa trường và đánh giá độc lập */

/**
 * `PATCH /api/incidents/{id}/fields`. `vulnerable` và `hazards` THAY cả danh sách; `undefined` là không đụng tới.
 * Trả chi tiết sau khi xếp lại, nhưng KHÔNG kèm `ledger`/`pending_review` — đọc lại `GET /api/incidents/{id}` nếu cần.
 */
export function editIncidentFields(
  identity: Identity,
  id: string,
  body: EditFieldsIn,
): Promise<Omit<IncidentDetail, "ledger" | "pending_review">> {
  return api<Omit<IncidentDetail, "ledger" | "pending_review">>(`/api/incidents/${encodeURIComponent(id)}/fields`, {
    method: "PATCH",
    body,
    identity,
  });
}

/** `POST /api/incidents/{id}/blind-assessment`: ghi mức độc lập TRƯỚC khi thấy đề xuất của máy. */
export function assessBlind(identity: Identity, id: string, priority: BlindLevel): Promise<IncidentDetail> {
  const body: BlindAssessmentIn = { priority };
  return api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id)}/blind-assessment`, {
    method: "POST",
    body,
    identity,
  });
}

/** `POST /api/incidents/{id}/blind-assessment/final`: chốt giữ mức của mình (`own`) hay theo máy (`system`). */
export function finalizeBlind(identity: Identity, id: string, body: BlindFinalIn): Promise<IncidentDetail> {
  return api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id)}/blind-assessment/final`, {
    method: "POST",
    body,
    identity,
  });
}

/** `GET /api/stats/disagreement`: bất đồng người–máy ở dạng tổng hợp, kèm cỡ mẫu `n`. */
export function fetchDisagreement(identity: Identity, signal?: AbortSignal): Promise<DisagreementStats> {
  return api<DisagreementStats>("/api/stats/disagreement", { identity, signal });
}

/* ------------------------------------------------------------------ chuyển giao */

/** `GET /api/incidents/{id}/handover`: thẻ gợi ý nơi tiếp nhận. Bảng chưa duyệt thì backend trả 409. */
export function fetchHandoverCard(identity: Identity, id: string, signal?: AbortSignal): Promise<HandoverCard> {
  return api<HandoverCard>(`/api/incidents/${encodeURIComponent(id)}/handover`, { identity, signal });
}

/** `POST /api/incidents/{id}/handover`: ghi lần cán bộ đã gọi nơi nhận; hệ thống không tự gửi gì. */
export function recordHandover(identity: Identity, id: string, body: HandoverIn): Promise<HandoverCard> {
  return api<HandoverCard>(`/api/incidents/${encodeURIComponent(id)}/handover`, {
    method: "POST",
    body,
    identity,
  });
}

/* ------------------------------------------------------------------ leo thang */

type IncidentDetailView = Omit<IncidentDetail, "ledger" | "pending_review">;

/** `POST /api/incidents/{id}/escalate` (TRIAGED → ESCALATED): chỉ người chỉ huy. */
export function escalateIncident(identity: Identity, id: string, reason: string): Promise<IncidentDetailView> {
  const body: IncidentReasonIn = { reason };
  return api<IncidentDetailView>(`/api/incidents/${encodeURIComponent(id)}/escalate`, {
    method: "POST",
    body,
    identity,
  });
}

/** `POST /api/incidents/{id}/return-to-queue` (ESCALATED → TRIAGED): chỉ người chỉ huy. */
export function returnIncidentToQueue(identity: Identity, id: string, reason: string): Promise<IncidentDetailView> {
  const body: IncidentReasonIn = { reason };
  return api<IncidentDetailView>(`/api/incidents/${encodeURIComponent(id)}/return-to-queue`, {
    method: "POST",
    body,
    identity,
  });
}

/** `POST /api/incidents/{id}/resolve` (ESCALATED → RESOLVED): cả bốn vai. */
export function resolveEscalated(identity: Identity, id: string, reason: string): Promise<IncidentDetailView> {
  const body: IncidentReasonIn = { reason };
  return api<IncidentDetailView>(`/api/incidents/${encodeURIComponent(id)}/resolve`, {
    method: "POST",
    body,
    identity,
  });
}
