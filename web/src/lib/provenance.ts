import type { EvidenceItem, FieldOrigin, FieldProvenance, LedgerEntry } from "@/lib/api/types";

/** Phần chi tiết sự vụ cần để biết quyết định xếp mức dựa trên bằng chứng nào, bộ luật và mô hình nào (F12 T027). */
export interface ProvenanceInput {
  evidence: Pick<EvidenceItem, "evidence_id">[];
  ledger: Pick<LedgerEntry, "seq" | "action" | "ruleset_version" | "model_version">[];
  evidence_ids?: unknown;
  ruleset_version?: unknown;
  model_version?: unknown;
}

export interface Provenance {
  /** Mã bằng chứng được trích trong lý do VÀ có thật trong danh sách bằng chứng; mã như "ev-none" bị bỏ. */
  cited: ReadonlySet<string>;
  /** Backend đã gửi `evidence_ids` (F12 T026) hay chưa; chưa thì giao diện không hiện dấu nào. */
  citedKnown: boolean;
  rulesetVersion: string | null;
  modelVersion: string | null;
}

const text = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);

/**
 * Đọc `evidence_ids`, `ruleset_version`, `model_version` của quyết định theo hợp đồng F12 (contracts mục 2.2).
 * Backend cũ chưa gửi phiên bản thì lấy từ bản ghi `TRIAGE` mới nhất trong nhật ký; không có thì null.
 */
export function decisionProvenance(d: ProvenanceInput): Provenance {
  const known = new Set(d.evidence.map((e) => e.evidence_id));
  const ids = Array.isArray(d.evidence_ids) ? d.evidence_ids.filter((x): x is string => typeof x === "string") : null;
  const lastTriage = d.ledger
    .filter((e) => e.action === "TRIAGE")
    .reduce<ProvenanceInput["ledger"][number] | null>((best, e) => (best == null || e.seq > best.seq ? e : best), null);
  return {
    cited: new Set((ids ?? []).filter((id) => known.has(id))),
    citedKnown: ids != null,
    rulesetVersion: text(d.ruleset_version) ?? text(lastTriage?.ruleset_version),
    modelVersion: text(d.model_version) ?? text(lastTriage?.model_version),
  };
}

/** Nguyên văn tin đã che số (F12 T026); backend cũ không gửi hoặc rỗng thì null. */
export function requestTextVi(r: { text?: unknown }): string | null {
  return text(r.text);
}

/**
 * Các cụm từ khóa máy đọc ra từ tin, đã khôi phục dấu và viết tắt (F06 AC-F06-17). Tin gõ không dấu dễ đọc nhầm, nên người
 * trực cần thấy máy hiểu cụm nào thành gì, cạnh nguyên văn.
 */
export function readAsVi(r: { normalised?: { key_phrases: { restored: string }[] } | null }): string[] {
  return [...new Set((r.normalised?.key_phrases ?? []).map((k) => k.restored.trim()).filter(Boolean))];
}

/** Tên trường đọc từ tin (`extraction/service.py:_TRACED`). */
const FIELD_VI: Record<string, string> = {
  reporter_is_victim: "người báo là nạn nhân",
  people_count: "số người",
  vulnerable: "nhóm dễ tổn thương",
  hazards: "nguy hiểm",
  water_trend: "mực nước",
  says_already_safe: "báo đã an toàn",
  contact_lost: "mất liên lạc",
  is_reshare: "tin chia sẻ lại",
  location: "vị trí",
};

const ORIGIN_VI: Record<FieldOrigin, string> = {
  mo_hinh: "Chỉ do mô hình",
  ca_hai: "Quy tắc và mô hình",
  quy_tac: "Quy tắc",
  so_ho: "Sổ hộ",
};
const ORIGIN_ORDER = Object.keys(ORIGIN_VI) as FieldOrigin[];

/**
 * F07 T045: các trường của một tin gom theo nơi ra giá trị, phần chỉ do mô hình đứng đầu. Trường mà cả hai cùng đọc nhưng
 * mô hình thêm giá trị quy tắc không thấy (`model_only`) cũng xếp vào phần mô hình. Tên trường lạ thì bỏ, không hiện mã.
 */
export function fieldOrigins(rows: readonly FieldProvenance[] | undefined): { label: string; fields: string }[] {
  const by = new Map<FieldOrigin, string[]>();
  for (const r of rows ?? []) {
    const name = Object.hasOwn(FIELD_VI, r.field) ? FIELD_VI[r.field] : null;
    if (!name || !Object.hasOwn(ORIGIN_VI, r.origin)) continue;
    const origin = r.model_only ? "mo_hinh" : r.origin;
    by.set(origin, [...(by.get(origin) ?? []), name]);
  }
  return ORIGIN_ORDER.flatMap((o) => (by.has(o) ? [{ label: ORIGIN_VI[o], fields: by.get(o)!.join(", ") }] : []));
}

/** Giá trị của `field` mà chỉ mô hình nêu, quy tắc không thấy trong tin (AC-F07-21): người trực gọi lại kiểm. */
export function modelOnlyValues(d: { model_only?: string[] }, field: "vulnerable" | "hazards" | "water_trend"): ReadonlySet<string> {
  const prefix = `${field}:`;
  return new Set((d.model_only ?? []).filter((c) => c.startsWith(prefix)).map((c) => c.slice(prefix.length)));
}
