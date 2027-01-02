"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { communeKey, foldChars } from "@/lib/address";
import { useMergeIncidents } from "@/lib/api/f09-queries";
import { useIncidents } from "@/lib/api/queries";
import type { IncidentDetail, IncidentState, IncidentView } from "@/lib/api/types";
import { fmtTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, ReasonField, Submit } from "./incident-actions";

const MAX_ROWS = 20;
/** Máy chủ chỉ cho gộp sự vụ đang chờ điều động (`service/center.py:merge_incidents`). */
export const ABSORBABLE: readonly IncidentState[] = ["TRIAGED", "REVIEW"];

/** Khoảng cách gần đúng (bậc hai) tới sự vụ đang mở; `Infinity` khi thiếu tọa độ. */
function distanceSq(a: IncidentDetail, b: IncidentView): number {
  const lat1 = a.location.lat;
  const lon1 = a.location.lon;
  const lat2 = b.location.lat;
  const lon2 = b.location.lon;
  if (lat1 == null || lon1 == null || lat2 == null || lon2 == null) return Infinity;
  const dLat = lat2 - lat1;
  const dLon = (lon2 - lon1) * Math.cos((lat1 * Math.PI) / 180);
  return dLat * dLat + dLon * dLon;
}

/**
 * Gộp sự vụ khác vào sự vụ đang mở (F13 T048, F09). Danh sách lấy từ `useIncidents()` nên tự cập nhật; lựa chọn
 * giữ nguyên qua các lần cập nhật, chỉ bỏ chọn khi sự vụ đã chọn không còn chờ điều động.
 * `initial` (F09 T031): mở từ cờ "có thể trùng" thì sự vụ kia đã chọn sẵn, danh sách thu lại còn dòng "Đã chọn" và con
 * trỏ vào thẳng ô lý do; muốn gộp sự vụ khác thì mở lại danh sách.
 */
export function MergeForm({ detail, done, initial = null }: { detail: IncidentDetail; done: () => void; initial?: string | null }) {
  const m = useMergeIncidents();
  const q = useIncidents();
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState(initial ?? "");
  const [listOpen, setListOpen] = useState(initial == null);
  // Sự vụ đã chọn biến mất sau một lần cập nhật: bỏ chọn và giữ dòng báo tới khi người trực chọn lại.
  const [lost, setLost] = useState(false);
  const [reason, setReason] = useState("");

  // Bỏ chính sự vụ đang mở và sự vụ không còn chờ điều động; cùng xã lên trước, rồi gần nhất theo tọa độ.
  const open = useMemo(() => {
    const myCommune = communeKey(detail.location.commune);
    const rows = (q.data ?? []).filter((i) => i.incident_id !== detail.incident_id && ABSORBABLE.includes(i.state));
    return rows.sort((a, b) => {
      const ac = myCommune && communeKey(a.location.commune) === myCommune ? 0 : 1;
      const bc = myCommune && communeKey(b.location.commune) === myCommune ? 0 : 1;
      if (ac !== bc) return ac - bc;
      const da = distanceSq(detail, a);
      const db = distanceSq(detail, b);
      return da === db ? 0 : da < db ? -1 : 1;
    });
  }, [q.data, detail]);

  // Sự vụ đã chọn không còn gộp được (đã điều đội, đã đóng hoặc biến mất sau khi danh sách tự cập nhật) thì bỏ chọn và báo một dòng.
  // Chỉ xét khi danh sách đã tải xong, để lúc đang tải không báo nhầm.
  const vanished = selected !== "" && q.data != null && !open.some((i) => i.incident_id === selected);
  if (vanished) {
    setSelected("");
    setLost(true);
    setListOpen(true);
  }
  useEffect(() => {
    if (initial != null) document.getElementById("mg-reason")?.focus();
  }, [initial]);
  const choice = selected;
  const chosen = open.find((i) => i.incident_id === choice);
  const pick = (id: string) => {
    setSelected(id);
    setLost(false);
  };

  const shown = useMemo(() => {
    const term = foldChars(filter.trim()).replace(/\s+/g, " ");
    const list = term
      ? open.filter((i) => foldChars(`${i.ticket_code ?? ""} ${i.location.commune ?? ""}`).includes(term))
      : open;
    return { rows: list.slice(0, MAX_ROWS), total: list.length };
  }, [open, filter]);

  const valid = choice !== "" && reason.trim().length >= 3;
  const keptLabel = detail.ticket_code ?? detail.incident_id;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    send(
      m,
      { id: detail.incident_id, body: { absorb_incident_id: choice, reason: reason.trim() } },
      {
        confirm: (res) =>
          toast.success("Đã gộp sự vụ", {
            description: res.absorbed.ticket_code
              ? `Sự vụ ${res.absorbed.ticket_code} đã gộp vào ${res.kept.ticket_code ?? keptLabel}.`
              : undefined,
          }),
        close: () => {
          setReason("");
          setSelected("");
          setLost(false);
          done();
        },
      },
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      {listOpen && (
        <>
          <div>
            <label htmlFor="mg-filter" className={LABEL}>
              Lọc theo mã phiếu hoặc tên xã
            </label>
            <input
              id="mg-filter"
              value={filter}
              autoComplete="off"
              onChange={(e) => setFilter(e.target.value)}
              className={cn(FIELD, "h-10")}
            />
          </div>
          <fieldset>
            <legend className={LABEL}>Chọn sự vụ cần gộp vào đây</legend>
            {q.isPending ? (
              <div className="space-y-2" aria-busy>
                {[0, 1, 2].map((n) => (
                  <div key={n} className="h-12 animate-pulse rounded-control bg-secondary motion-reduce:animate-none" />
                ))}
              </div>
            ) : q.isError && !q.data ? (
              <ErrorNotice error={q.error} />
            ) : shown.rows.length === 0 ? (
              <p className="text-ui-sm text-ink-soft">
                {filter.trim() ? "Không có sự vụ nào khớp." : "Không có sự vụ nào khác đang chờ điều động để gộp."}
              </p>
            ) : (
              <>
                <div className="space-y-2">
                  {shown.rows.map((inc) => {
                    const on = choice === inc.incident_id;
                    const ticket = inc.ticket_code ?? inc.incident_id;
                    const people = inc.people_count != null ? `${inc.people_count} người` : "chưa rõ số người";
                    return (
                      <label
                        key={inc.incident_id}
                        className={cn(
                          "relative flex cursor-pointer items-start gap-3 rounded-control border border-rule-strong px-3 py-2 transition-colors hover:bg-secondary",
                          "has-checked:border-primary has-checked:bg-select",
                          "has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring",
                        )}
                      >
                        <input
                          type="radio"
                          name="merge-target"
                          value={inc.incident_id}
                          checked={on}
                          onChange={() => pick(inc.incident_id)}
                          className="sr-only"
                        />
                        <span
                          aria-hidden
                          className={cn(
                            "mt-1 grid size-4 shrink-0 place-items-center rounded-full border",
                            on ? "border-primary" : "border-rule-strong bg-panel",
                          )}
                        >
                          {on && <span className="size-2 rounded-full bg-primary" />}
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="flex items-baseline gap-2 text-ui-sm">
                            <span className="font-medium text-ink tabular">{ticket}</span>
                            <span className="truncate text-ink-soft">{inc.location.commune ?? "Chưa rõ xã"}</span>
                            <span className="ml-auto shrink-0 text-xs text-ink-soft tabular">{fmtTime(inc.first_reported_at)}</span>
                          </span>
                          <span className="mt-0.5 block text-xs text-ink-soft tabular">{people}</span>
                        </span>
                      </label>
                    );
                  })}
                </div>
                {shown.total > MAX_ROWS && (
                  <p className="mt-2 text-xs text-ink-soft">
                    Hiện {MAX_ROWS} trên {shown.total} sự vụ, gõ để lọc thêm.
                  </p>
                )}
              </>
            )}
            {lost && (
              <p role="status" className="mt-2 text-ui-sm text-ink-soft">
                Sự vụ đã chọn không còn chờ điều động, hãy chọn lại.
              </p>
            )}
          </fieldset>
        </>
      )}
      {/* Nói rõ sự vụ sắp gộp, vì ô lọc có thể đang giấu dòng đã chọn. */}
      {chosen && (
        <p className="text-ui-sm text-ink">
          Đã chọn <span className="font-medium tabular">{chosen.ticket_code ?? chosen.incident_id}</span>,{" "}
          {chosen.location.commune ?? "chưa rõ xã"}
          {!listOpen && (
            <button type="button" onClick={() => setListOpen(true)} className="ml-3 min-h-6 text-primary underline underline-offset-4 hover:no-underline">
              Chọn sự vụ khác
            </button>
          )}
        </p>
      )}
      <ReasonField id="mg-reason" label="Lý do (bắt buộc)" value={reason} onChange={setReason} />
      <p className="text-ui-sm text-ink-soft">Mức ưu tiên cao hơn được giữ. Gộp nhầm thì tách lại được.</p>
      <div className="flex justify-end">
        <Submit pending={m.isPending} disabled={!valid}>
          Gộp vào {keptLabel}
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
