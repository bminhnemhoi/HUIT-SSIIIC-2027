import type { EvidenceItem, LedgerEntry } from "@/lib/api/types";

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
