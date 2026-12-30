import type { Assignment, DispatchPlan, IncidentDetail, IncidentState, Priority, Role } from "@/lib/api/types";
import { roleLabel } from "@/lib/identity";
import { swapsFor } from "@/lib/plans";
import { pendingActionVi } from "@/lib/policy-queue";

/** Một dòng chữ người dùng đã nhập ở form, hiện lại trong thân hộp xác nhận. */
export interface EnteredLine {
  label: string;
  value: string;
}

/** Chữ của hộp xác nhận cho một việc có hậu quả (F41 T053): tiêu đề, câu hậu quả, nút xác nhận, người chịu trách nhiệm. */
export interface ConfirmCopy {
  /** Động từ + kết quả. */
  title: string;
  /** Một câu hậu quả, đúng với việc máy chủ làm. */
  consequence: string;
  /** Nút xác nhận: động từ + kết quả, không dùng "OK" hay "Có". */
  confirmLabel: string;
  /** Việc khó đảo ngược: nút xác nhận nền đỏ. */
  destructive: boolean;
  /** Tên vai người chịu trách nhiệm (`roleLabel`). */
  owner: string;
  /** Chữ đã nhập ở form (ví dụ lý do hạ P1), rỗng thì không hiện. */
  entered: EnteredLine[];
}

/* ------------------------------------------------------------------ duyệt điều động */

/** Phần quyết định gửi lên máy chủ, chốt đúng lúc mở hộp: hộp gửi đúng những gì nó đang hiển thị. */
export interface DispatchConfirmSnapshot {
  planId: string;
  approve: string[];
  note: string;
  swaps: Record<string, string>;
  /** Lệnh, đội đề xuất và đội hỗ trợ của phương án lúc mở hộp. */
  planKey: string;
}

function planKeyOf(plan: Pick<DispatchPlan, "assignments" | "support_assignments">): string {
  return JSON.stringify([
    plan.assignments.map((a) => [a.incident_id, a.team_id]),
    (plan.support_assignments ?? []).map((s) => [s.incident_id, s.team_id]),
  ]);
}

/**
 * Chốt quyết định duyệt từ các lệnh đang được chọn (theo thứ tự phương án), kèm đổi đội và ghi chú.
 * `chosen` là đội sẽ nhận mỗi lệnh sau khi chỉ huy đổi đội (incident_id → team_id).
 */
export function dispatchConfirmSnapshot(
  plan: Pick<DispatchPlan, "plan_id" | "assignments" | "support_assignments">,
  picked: Iterable<string>,
  chosen: Readonly<Record<string, string>>,
  note: string,
): DispatchConfirmSnapshot {
  const wanted = new Set(picked);
  const approve = plan.assignments.filter((a) => wanted.has(a.incident_id)).map((a) => a.incident_id);
  return {
    planId: plan.plan_id,
    approve,
    note: note.trim(),
    swaps: swapsFor(plan, approve, chosen),
    planKey: planKeyOf(plan),
  };
}

export interface DispatchLiveState {
  planId: string;
  status: DispatchPlan["status"];
  assignments: readonly Pick<Assignment, "incident_id" | "team_id">[];
  support?: readonly Pick<Assignment, "incident_id" | "team_id">[];
  /** Trạng thái hiện tại của sự vụ; chưa tải được danh sách thì trả null/undefined (chưa biết, không đóng hộp). */
  stateOf?: (incidentId: string) => IncidentState | null | undefined;
  /** Nút duyệt đang bị khóa (đội trùng sau khi đổi, đội đã chọn không còn sẵn sàng). */
  locked?: boolean;
}

/**
 * Nội dung hộp còn đúng không: cùng phương án, vẫn chờ duyệt, lệnh và đội không đổi, các sự vụ trong phương án
 * vẫn đang chờ điều đội (`PROPOSED`), nút duyệt không bị khóa. Sai một điều thì đóng hộp, không gửi.
 */
export function dispatchSnapshotValid(snap: DispatchConfirmSnapshot, live: DispatchLiveState): boolean {
  if (live.locked) return false;
  if (live.planId !== snap.planId || live.status !== "DE_XUAT") return false;
  const key = JSON.stringify([
    live.assignments.map((a) => [a.incident_id, a.team_id]),
    (live.support ?? []).map((s) => [s.incident_id, s.team_id]),
  ]);
  if (key !== snap.planKey) return false;
  for (const a of live.assignments) {
    const state = live.stateOf?.(a.incident_id);
    if (state != null && state !== "PROPOSED") return false;
  }
  return true;
}

/**
 * Chữ hộp duyệt điều động. Số nhiệm vụ đếm từ các lệnh đang được chọn; số đội là các đội sẽ nhận lệnh đó, tính cả
 * đội chỉ huy đã đổi và đội hỗ trợ của sự vụ được tách. Máy chủ giao các lệnh được chọn (chuyển sang Đã giao đội,
 * tạo thẻ nhiệm vụ, gửi tin tự động đã phân công) và trả các lệnh bỏ chọn về hàng chờ (Đã xếp mức).
 */
export function dispatchConfirmCopy(input: {
  assignments: readonly Pick<Assignment, "incident_id" | "team_id">[];
  support?: readonly Pick<Assignment, "incident_id" | "team_id">[];
  approve: Iterable<string>;
  chosen: Readonly<Record<string, string>>;
  note?: string;
  role: Role | string;
}): ConfirmCopy {
  const approved = new Set(input.approve);
  const selected = input.assignments.filter((a) => approved.has(a.incident_id));
  const n = selected.length;
  const rest = input.assignments.length - n;
  const teams = new Set<string>();
  for (const a of selected) {
    teams.add(input.chosen[a.incident_id] ?? a.team_id);
    for (const s of input.support ?? []) if (s.incident_id === a.incident_id) teams.add(s.team_id);
  }
  const m = teams.size;
  const note = (input.note ?? "").trim();
  const title = n === 0 ? `Trả ${rest} sự vụ về hàng chờ?` : `Giao ${n} nhiệm vụ cho ${m} đội?`;
  const consequence =
    n === 0
      ? `Không lệnh nào được giao: ${rest} sự vụ trong phương án quay về hàng chờ.`
      : rest === 0
        ? `${n} sự vụ chuyển sang Đã giao đội, đội nhận thẻ nhiệm vụ, tin tự động cho người báo vào hộp thư đi.`
        : `${n} sự vụ chuyển sang Đã giao đội, đội nhận thẻ nhiệm vụ, tin tự động cho người báo vào hộp thư đi; ${rest} lệnh bỏ chọn quay về hàng chờ.`;
  return {
    title,
    consequence,
    confirmLabel: n === 0 ? "Trả về hàng chờ" : `Giao ${n} nhiệm vụ`,
    destructive: false,
    owner: roleLabel(input.role),
    entered: note ? [{ label: "Ghi chú", value: note }] : [],
  };
}

/* ------------------------------------------------------------------ hạ mức P1 */

/** Chỉ hạ từ P1 xuống P2 hoặc P3 mới mở hộp; đổi mức khác (P2 sang P3, nâng lên P1) gửi ngay như trước. */
export function needsPriorityConfirm(
  from: Priority | null | undefined,
  to: Priority | "" | null | undefined,
): boolean {
  return from === "P1" && (to === "P2" || to === "P3");
}

export interface PriorityConfirmSnapshot {
  incidentId: string;
  to: "P2" | "P3";
  reason: string;
  /** Đi qua thẻ Duyệt (sự vụ đang chờ duyệt) hay qua thẻ Đổi mức. */
  viaReview: boolean;
}

export function priorityConfirmSnapshot(input: {
  incidentId: string;
  from: Priority | null | undefined;
  to: Priority | "" | null | undefined;
  reason: string;
  viaReview?: boolean;
}): PriorityConfirmSnapshot | null {
  if (!needsPriorityConfirm(input.from, input.to)) return null;
  return {
    incidentId: input.incidentId,
    to: input.to as "P2" | "P3",
    reason: input.reason.trim(),
    viaReview: input.viaReview === true,
  };
}

/** Sự vụ còn đúng là sự vụ đang P1 đó không; đi qua thẻ Duyệt thì phải còn chờ duyệt. */
export function prioritySnapshotValid(
  snap: PriorityConfirmSnapshot,
  detail: Pick<IncidentDetail, "incident_id" | "priority" | "state" | "pending_review">,
): boolean {
  if (detail.incident_id !== snap.incidentId || detail.priority !== "P1") return false;
  if (snap.viaReview) return detail.state === "REVIEW" && detail.pending_review;
  return true;
}

/**
 * Chữ hộp hạ mức P1. Máy chủ đặt mức mới, chuyển quyết định mức sang người và ghi nhật ký `PRIORITY_OVERRIDE` kèm
 * danh tính, lý do (POL-001). Qua thẻ Duyệt, sự vụ còn rời hàng chờ duyệt về Đã xếp mức.
 */
export function priorityConfirmCopy(input: {
  from: Priority | null | undefined;
  to: Priority | "" | null | undefined;
  reason: string;
  role: Role | string;
  viaReview?: boolean;
}): ConfirmCopy | null {
  if (!needsPriorityConfirm(input.from, input.to)) return null;
  const to = input.to as "P2" | "P3";
  const reason = input.reason.trim();
  return {
    title: `Hạ mức P1 xuống ${to}?`,
    consequence: input.viaReview
      ? `Sự vụ rời hàng chờ duyệt về trạng thái Đã xếp mức ở mức ${to} và không còn được xếp mức khẩn cấp P1; lần hạ mức ghi vào nhật ký với danh tính của bạn.`
      : `Sự vụ hạ từ P1 xuống ${to} và không còn được xếp mức khẩn cấp P1; lần hạ mức ghi vào nhật ký với danh tính của bạn.`,
    confirmLabel: `Hạ mức xuống ${to}`,
    destructive: true,
    owner: roleLabel(input.role),
    entered: reason ? [{ label: "Lý do", value: reason }] : [],
  };
}

/* ------------------------------------------------------------------ bác bỏ sự vụ */

export interface RejectConfirmSnapshot {
  incidentId: string;
  ticketCode: string;
  reason: string;
}

export function rejectConfirmSnapshot(input: {
  incidentId: string;
  ticketCode: string | null | undefined;
  reason: string;
}): RejectConfirmSnapshot {
  return {
    incidentId: input.incidentId,
    ticketCode: input.ticketCode || input.incidentId,
    reason: input.reason.trim(),
  };
}

/** Sự vụ còn đúng ở hàng chờ duyệt và mã phiếu không đổi; đổi rồi thì đóng hộp, không gửi. */
export function rejectSnapshotValid(
  snap: RejectConfirmSnapshot,
  detail: Pick<IncidentDetail, "incident_id" | "ticket_code" | "state" | "pending_review">,
): boolean {
  return (
    detail.incident_id === snap.incidentId &&
    detail.state === "REVIEW" &&
    detail.pending_review === true &&
    (detail.ticket_code || detail.incident_id) === snap.ticketCode
  );
}

/**
 * Chữ hộp bác bỏ sự vụ. Máy chủ chuyển sang Đã bác bỏ, ghi nhật ký kèm lý do (POL-005); tin mới mâu thuẫn mở lại
 * sự vụ (`_after_new_info`).
 */
export function rejectIncidentCopy(input: {
  ticketCode: string | null | undefined;
  incidentId?: string;
  reason: string;
  role: Role | string;
}): ConfirmCopy {
  const ticket = input.ticketCode || input.incidentId || "";
  const reason = input.reason.trim();
  return {
    title: ticket ? `Bác bỏ sự vụ ${ticket}?` : "Bác bỏ sự vụ này?",
    consequence: "Sự vụ chuyển sang Đã bác bỏ và ghi vào nhật ký kèm lý do; tin mới mâu thuẫn sẽ mở lại sự vụ.",
    confirmLabel: "Bác bỏ sự vụ",
    destructive: true,
    owner: roleLabel(input.role),
    entered: reason ? [{ label: "Lý do", value: reason }] : [],
  };
}

/* ------------------------------------------------------------------ tải bản tin CAP 1.2 */

/**
 * Chữ hộp tải CAP 1.2. Máy chủ chỉ xuất bản đã được chỉ huy duyệt gần nhất, qua POL-006, và ghi `REPORT:XUAT_CAP`
 * vào nhật ký (`_record_release`); chưa có bản duyệt thì trả 403, không có tệp nào. Tệp chỉ tải về máy, không gửi đi.
 */
export function capConfirmCopy(input: { role: Role | string }): ConfirmCopy {
  return {
    title: "Tải bản tin CAP 1.2?",
    consequence:
      "Máy tải bản tin CAP 1.2 của báo cáo đã duyệt gần nhất về máy này và ghi lần xuất vào nhật ký; chưa có báo cáo được duyệt thì không có tệp nào.",
    confirmLabel: "Tải bản tin CAP 1.2",
    destructive: false,
    owner: roleLabel(input.role),
    entered: [],
  };
}

/* ------------------------------------------------------------------ hàng "Chờ người có thẩm quyền" */

/** Việc máy chủ làm ngay khi duyệt (`service/center.py:_run_pending`). */
const APPROVE_EFFECT: Record<string, string> = {
  XUAT_BAO_CAO:
    "Máy lập báo cáo từ số liệu lúc này, ký duyệt bằng danh tính của bạn và phát hành một tệp CAP 1.2 cho người yêu cầu. Lần phát hành được ghi vào nhật ký.",
  GUI_TIN_DAN: "Tin được chuyển đi gửi cho người dân ngay, không thu hồi được. Quyết định được ghi vào nhật ký.",
  GUI_DOI_TAC: "Thẻ sự vụ được chuyển đi gửi cho đối tác ngay. Quyết định được ghi vào nhật ký.",
};

/** Chữ hộp duyệt hoặc từ chối một việc đang chờ (F18 T045). */
export function pendingConfirmCopy(input: { action: string; approve: boolean; role: Role | string }): ConfirmCopy {
  const what = pendingActionVi(input.action);
  const base = { destructive: false, owner: roleLabel(input.role), entered: [] };
  return input.approve
    ? {
        ...base,
        title: `Duyệt: ${what}?`,
        consequence: APPROVE_EFFECT[input.action] ?? "Hành động chạy ngay khi duyệt. Quyết định được ghi vào nhật ký.",
        confirmLabel: "Duyệt và thực hiện",
      }
    : {
        ...base,
        title: `Từ chối: ${what}?`,
        consequence: "Hành động bị hủy, không có gì được gửi hay phát hành. Quyết định được ghi vào nhật ký.",
        confirmLabel: "Từ chối yêu cầu",
      };
}
