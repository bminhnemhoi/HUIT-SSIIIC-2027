import { MODE_VI, type OperatingMode } from "@/lib/api/mode";
import { fmtDateTime } from "@/lib/format";

/**
 * Trạng thái hiển thị của một bản báo cáo nhanh (F17 T016): trạng thái duyệt, chế độ vận hành lúc tạo, quyền duyệt
 * và xuất, neo nhật ký cho bản in (F41 T047). Hàm thuần, không phụ thuộc React để kiểm thử node được.
 */

export type ReportStatus = "nhap" | "da_duyet";

/** Phần trường của `SitRep` mà màn báo cáo đọc; bản xem từ kho (`/api/reports/sitrep`) không có các trường duyệt. */
export interface ReportLike {
  status?: ReportStatus | null;
  mode?: string | null;
  created_at?: string | null;
  created_by?: string | null;
  status_reason?: string | null;
  approval?: { approver_id: string; approved_at: string } | null;
  ledger_anchor?: { seq: number; hash: string } | null;
  anchor_taken_at?: string | null;
}

export interface ReportStatusView {
  /** "Nháp nội bộ" hoặc "Đã duyệt". */
  text: string;
  tone: "warn" | "ok";
  /** Ai duyệt, lúc nào; hoặc bản nháp lưu lúc nào / chưa lưu. */
  detail: string;
}

const SAVED_NOTE = "Bản xem từ kho, chưa lưu thành báo cáo.";

/** Nhãn trạng thái báo cáo. `report` null nghĩa là đang xem bản xem nhanh chưa lưu (vẫn là bản nháp nội bộ). */
export function reportStatusView(report: ReportLike | null): ReportStatusView {
  if (!report) return { text: "Nháp nội bộ", tone: "warn", detail: SAVED_NOTE };
  if (report.status === "da_duyet") {
    const a = report.approval;
    const who = a?.approver_id || "người chỉ huy";
    const when = a?.approved_at ? ` lúc ${fmtDateTime(a.approved_at)}` : "";
    return { text: "Đã duyệt", tone: "ok", detail: `Người duyệt: ${who}${when}.` };
  }
  const when = report.created_at ? ` lúc ${fmtDateTime(report.created_at)}` : "";
  const who = report.created_by ? ` bởi ${report.created_by}` : "";
  return { text: "Nháp nội bộ", tone: "warn", detail: `Lưu nháp${when}${who}; chưa được duyệt.` };
}

/** Chế độ vận hành lúc tạo báo cáo (F19). */
export function reportModeText(mode: string | null | undefined): string {
  if (mode === "ONLINE" || mode === "DEGRADED" || mode === "OFFLINE") {
    return `Chế độ vận hành lúc tạo: ${MODE_VI[mode as OperatingMode]}`;
  }
  return "Chế độ vận hành lúc tạo: chưa rõ";
}

/**
 * Chế độ vận hành ghi trong văn báo cáo (`sitrep_text` thêm dòng "Chế độ vận hành: OFFLINE"). Dùng cho bản xem
 * nhanh từ kho khi chưa lưu thành báo cáo; văn không có dòng đó thì `null`, không đoán.
 */
export function modeFromText(text: string | null | undefined): OperatingMode | null {
  const m = /^Chế độ vận hành:\s*(ONLINE|DEGRADED|OFFLINE)\s*$/m.exec(text ?? "");
  return m ? (m[1] as OperatingMode) : null;
}

/** `report.draft` (backend/src/cuunan/auth/permissions.py): cán bộ trực xã, người chỉ huy, quản trị. */
export const REPORT_DRAFT_ROLES: readonly string[] = ["truc_xa", "chi_huy", "quan_tri"];

export function canDraftReport(role: string | null | undefined): boolean {
  return role != null && REPORT_DRAFT_ROLES.includes(role);
}

/** Chỉ người chỉ huy thấy nút "Duyệt báo cáo"; chỉ bật khi bản đang xem là nháp đã lưu. */
export function canApproveReport(role: string | null | undefined, status: ReportStatus | null | undefined): boolean {
  return role === "chi_huy" && status === "nhap";
}

/** Nút "Xuất bản đã duyệt" chỉ bật khi báo cáo đã duyệt và không đang chạy lệnh nào. */
export function canExportApproved(status: ReportStatus | null | undefined, busy = false): boolean {
  return status === "da_duyet" && !busy;
}

/** Neo nhật ký in trên báo cáo (F17 FR-015, F41 T047), lấy từ dữ liệu báo cáo lúc TẠO, không đọc lại lúc in. */
export interface ReportPrintAnchor {
  seq: number;
  headHash: string;
  anchoredAt: string;
}

/** Neo của một bản báo cáo đã tạo (`/api/reports/drafts` hoặc `/api/reports/{id}`). */
export function printAnchorOf(report: ReportLike | null): ReportPrintAnchor | null {
  const anchor = report?.ledger_anchor;
  if (!anchor || typeof anchor.seq !== "number" || !anchor.hash) return null;
  return { seq: anchor.seq, headHash: anchor.hash, anchoredAt: report?.anchor_taken_at ?? report?.created_at ?? "" };
}

/** Neo của bản xem nhanh từ kho (`/api/reports/sitrep` trả `anchor` và thời điểm `numbers.at`); thiếu thì không bịa. */
export function previewPrintAnchor(
  anchor: { seq: number; hash: string } | null | undefined,
  at: string | null | undefined,
): ReportPrintAnchor | null {
  if (!anchor || typeof anchor.seq !== "number" || !anchor.hash) return null;
  return { seq: anchor.seq, headHash: anchor.hash, anchoredAt: at ?? "" };
}
