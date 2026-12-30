import { ApiError, api, describeError, type Identity } from "./client";
import { fetchFile } from "./file";
import type { Role } from "./types";

/** Xuất nhật ký và đối chiếu đầu chuỗi (F02 T035, T037; `specs/002-decision-ledger/contracts/ledger-api.md` mục 3). */

/** Khớp dòng `ledger.export` của ma trận quyền: người chỉ huy và quản trị. Backend vẫn là nơi chặn. */
export const LEDGER_EXPORT_ROLES: readonly Role[] = ["chi_huy", "quan_tri"];

/** Dòng đầu của tệp: chốt phạm vi và băm cuối của những bản ghi theo sau. */
export interface ExportSummary {
  entries: number;
  head: string;
  to_seq: number | null;
}

export interface LedgerExport extends ExportSummary {
  text: string;
  filename: string;
}

/** Dòng tóm tắt đọc từ chính tệp vừa nhận, để đầu chuỗi hiện trên màn là đầu chuỗi trong tệp. Tệp lạ thì ném lỗi. */
export function readExportSummary(text: string): ExportSummary {
  const first = text.slice(0, text.indexOf("\n") + 1 || undefined);
  let row: unknown = null;
  try {
    row = JSON.parse(first);
  } catch {
    /* báo lỗi ở dưới */
  }
  const s = (row ?? {}) as { kind?: string; entries?: unknown; head?: unknown; to_seq?: unknown };
  if (s.kind !== "summary" || typeof s.entries !== "number" || typeof s.head !== "string") {
    throw new Error("Tệp nhật ký nhận về không có dòng tóm tắt nên chưa lưu. Hãy xuất lại.");
  }
  return { entries: s.entries, head: s.head, to_seq: typeof s.to_seq === "number" ? s.to_seq : null };
}

export async function exportLedger(identity: Identity): Promise<LedgerExport> {
  const file = await fetchFile("/api/ledger/export?audience=noi_bo", identity);
  const summary = readExportSummary(file.text);
  // Trình duyệt chỉ cho trang đọc tên tệp khi máy chủ khai lộ header này; không có thì đặt đúng tên máy chủ dùng.
  return { ...summary, text: file.text, filename: file.filename ?? `nhat-ky-${summary.head.slice(0, 12)}.jsonl` };
}

export interface AnchorCheck {
  seq: number;
  hash: string;
  status: "ok" | "missing" | "mismatch";
  message_vi: string;
}

/** Đầu chuỗi trong tệp còn nằm trong nhật ký hiện tại không. */
export function checkAnchor(seq: number, hash: string): Promise<AnchorCheck> {
  return api<AnchorCheck>(`/api/ledger/anchor?${new URLSearchParams({ seq: String(seq), hash })}`);
}

/** 409: chuỗi đứt nên không xuất. Nói rõ chưa có tệp nào, để không ai đi tìm tệp trong thư mục tải về. */
export function describeExportError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    return { title: "Chuỗi nhật ký bị đứt nên chưa xuất tệp nào", lines: [err.detail] };
  }
  if (err instanceof Error && !(err instanceof ApiError) && /tóm tắt/.test(err.message)) {
    return { title: "Chưa xuất được nhật ký", lines: [err.message] };
  }
  return describeError(err);
}
