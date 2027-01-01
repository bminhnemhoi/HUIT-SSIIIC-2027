"use client";

import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useSplitReport } from "@/lib/api/f09-queries";
import type { IncidentDetail } from "@/lib/api/types";
import { fmtTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { CHANNEL_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { LABEL, ReasonField, Submit } from "./incident-actions";

/**
 * Tách một tin khỏi sự vụ đang gộp nhiều tin (F13 T048, F09): chọn tin trong danh sách, ghi lý do; tin được chọn
 * thành một sự vụ mới có mã phiếu riêng, sự vụ này dựng lại từ các tin còn lại.
 */
export function SplitForm({ detail, done }: { detail: IncidentDetail; done: () => void }) {
  const m = useSplitReport();
  const [reportId, setReportId] = useState("");
  const [reason, setReason] = useState("");
  const valid = reportId !== "" && reason.trim().length >= 3;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    // Còn một tin thì mục "Tách" rời màn hình trước khi `mutate` kịp gọi `onSuccess`: gắn câu báo vào lời hứa.
    void m.mutateAsync({ id: detail.incident_id, body: { report_id: reportId, reason: reason.trim() } }).then(
      (res) => {
        toast.success("Đã tách thành sự vụ mới", {
          description:
            [res.new.ticket_code && `Mã phiếu ${res.new.ticket_code}`, ...res.warnings].filter(Boolean).join(". ") || undefined,
        });
        setReason("");
        setReportId("");
        done();
      },
      () => undefined,
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <fieldset>
        <legend className={LABEL}>Chọn tin cần tách</legend>
        <div className="space-y-2">
          {detail.requests.map((r) => {
            const on = reportId === r.report_id;
            const people = r.people_count != null ? `${r.people_count} người` : "chưa rõ số người";
            return (
              <label
                key={r.report_id}
                className={cn(
                  "relative flex cursor-pointer items-start gap-3 rounded-control border border-rule-strong px-3 py-2 transition-colors hover:bg-secondary",
                  "has-checked:border-primary has-checked:bg-select",
                  "has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring",
                )}
              >
                <input
                  type="radio"
                  name="split-report"
                  value={r.report_id}
                  checked={on}
                  onChange={() => setReportId(r.report_id)}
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
                  <span className="flex flex-wrap items-baseline gap-x-2 text-ui-sm">
                    <span className="font-medium text-ink tabular">{fmtTime(r.received_at)}</span>
                    <span className="text-ink-soft">{CHANNEL_VI[r.channel] ?? r.channel}</span>
                    <span className="text-ink-soft tabular">{people}</span>
                  </span>
                  {r.text && <span className="mt-1 line-clamp-2 block text-ui-sm text-ink-soft [text-wrap:pretty]">{r.text}</span>}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
      <ReasonField id="sp-reason" label="Lý do (bắt buộc)" value={reason} onChange={setReason} />
      <p className="text-ui-sm text-ink-soft">Tin được tách sẽ thành một sự vụ mới có mã phiếu riêng.</p>
      <div className="flex justify-end">
        <Submit pending={m.isPending} disabled={!valid}>
          Tách tin này
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
