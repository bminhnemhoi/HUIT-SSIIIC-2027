"use client";

import { useState } from "react";
import { useIncidents } from "@/lib/api/queries";
import { FIELD_EDIT_ROLES } from "@/lib/api/gd1";
import type { IncidentDetail, PossibleDuplicate } from "@/lib/api/types";
import { fmtNum } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { CLOSED_STATES, STATE_VI } from "@/lib/vocab";
import { ABSORBABLE } from "./merge-form";

/** Số cờ hiện sẵn; nhiều hơn thì nằm sau một nút để phiếu không dài ra. */
const SHOWN = 2;

/**
 * Mục cờ "có thể trùng" của phiếu chi tiết (F09 T018, T031, AC-F09-14, AC-F09-18): sự vụ kia (bấm để mở), điểm gộp, lý
 * do. Máy chỉ gắn cờ; gộp hay không do người trực bấm và ghi lý do ở form "Gộp sự vụ khác vào đây" có sẵn.
 */
export function DuplicateFlags({
  detail,
  onOpenIncident,
  onMerge,
}: {
  detail: IncidentDetail;
  onOpenIncident: (id: string) => void;
  onMerge: (id: string) => void;
}) {
  const identity = useIdentity();
  const all = useIncidents().data;
  const [more, setMore] = useState(false);
  const flags = [...(detail.possible_duplicates ?? [])].sort((a, b) => b.score - a.score);
  if (flags.length === 0) return null;
  const mayMerge = FIELD_EDIT_ROLES.includes(identity.role) && !CLOSED_STATES.includes(detail.state);
  const shown = more ? flags : flags.slice(0, SHOWN);

  const row = (f: PossibleDuplicate) => {
    const other = all?.find((i) => i.incident_id === f.incident_id);
    const code = f.ticket_code ?? f.incident_id;
    const free = other != null && ABSORBABLE.includes(other.state);
    return (
      <li key={f.incident_id} className="border-t border-review/40 py-2.5 first:border-t-0 first:pt-0 last:pb-0">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onOpenIncident(f.incident_id)}
            className="min-h-6 rounded-control font-semibold text-primary tabular underline underline-offset-4 hover:no-underline"
          >
            <span className="sr-only">Mở sự vụ </span>
            {code}
          </button>
          <span className="truncate">{other?.location.commune ?? ""}</span>
          {mayMerge && free && (
            <button
              type="button"
              onClick={() => onMerge(f.incident_id)}
              className="ml-auto inline-flex h-9 shrink-0 items-center justify-center rounded-control bg-panel px-3 font-semibold text-ink transition-colors hover:bg-select"
            >
              Gộp vào sự vụ này<span className="sr-only">, mã {code}</span>
            </button>
          )}
        </div>
        <p className="mt-0.5 text-ink-soft [text-wrap:pretty]">
          Điểm gộp {fmtNum(f.score)}: {f.reasons.join("; ")}
        </p>
        {other && !free && <p className="mt-0.5 text-ink-soft">Không gộp được nữa: {STATE_VI[other.state].toLowerCase()}.</p>}
      </li>
    );
  };

  return (
    <section
      aria-labelledby="dup-title"
      className="mx-5 mb-4 rounded-control border border-review bg-review-soft px-3 py-2.5 text-ui-sm"
    >
      <h3 id="dup-title" className="mb-1.5 font-semibold text-review-ink">
        Có thể trùng
      </h3>
      <ul>{shown.map(row)}</ul>
      {flags.length > SHOWN && (
        <button
          type="button"
          aria-expanded={more}
          onClick={() => setMore((v) => !v)}
          className="mt-1 min-h-6 text-review-ink underline-offset-4 hover:underline"
        >
          {more ? "Thu gọn" : `Xem thêm ${flags.length - SHOWN} sự vụ`}
        </button>
      )}
    </section>
  );
}
