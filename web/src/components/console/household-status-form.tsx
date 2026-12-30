"use client";

import { Loader2Icon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useBulkHouseholdStatus, useWriteHouseholdStatus } from "@/lib/api/queries-households";
import {
  BULK_LIMIT,
  bulkResultText,
  MANUAL_STATE_OPTIONS,
  parseHouseholdIds,
  type ManualHouseholdState,
} from "@/lib/household-state";
import { REASON_PII_HINT } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./error-notice";

/** Nút phụ trong thẻ rà soát hộ (F38 T049): nền dịu, cao 40 px. Hai biểu mẫu dùng nút phụ để khối chỉ có một nút chính. */
const QUIET_BUTTON =
  "inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-select focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-default disabled:text-ink-faint";

/** Ô nhập và nhãn dùng chung với các biểu mẫu khác của bàn trực. */
const FIELD =
  "w-full rounded-control border border-rule-strong bg-panel px-3 text-ui-base text-ink outline-none placeholder:text-ink-faint focus-visible:border-primary";
const LABEL = "mb-2 block text-ui-sm font-medium text-ink-soft";

/**
 * Biểu mẫu ghi tình trạng một hộ (F38 T049, AC-F38-23): bốn lựa chọn ghi tay được của máy chủ, chọn một; ghi chú không
 * bắt buộc. Ghi xong hộ rời hàng rà soát theo dữ liệu máy chủ; lỗi 409 hiện nguyên câu của máy chủ.
 */
export function HouseholdStatusForm({ householdId, onDone }: { householdId: string; onDone: () => void }) {
  const m = useWriteHouseholdStatus();
  const [state, setState] = useState<ManualHouseholdState | "">("");
  const [note, setNote] = useState("");
  const id = `hs-${householdId}`;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!state) return;
    // Không dùng onSuccess của mutate: hộ ghi xong rời hàng, biểu mẫu bị gỡ trước khi tải lại xong thì lời gọi đó không chạy.
    m.mutateAsync({ householdId, state, note: note.trim() }).then(
      () => {
        toast.success("Đã ghi tình trạng hộ");
        onDone();
      },
      () => undefined, // lỗi hiện qua m.error
    );
  };

  return (
    <form onSubmit={submit} className="mt-2 space-y-3">
      <fieldset>
        <legend className={LABEL}>Tình trạng</legend>
        <div className="grid gap-1">
          {MANUAL_STATE_OPTIONS.map((o) => (
            <label
              key={o.value}
              className="flex min-h-10 cursor-pointer items-center gap-2 rounded-control px-2 text-ui-sm text-ink transition-colors hover:bg-secondary has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
            >
              <input
                type="radio"
                name={`${id}-state`}
                value={o.value}
                checked={state === o.value}
                onChange={() => setState(o.value)}
                className="size-4 accent-primary"
              />
              {o.label}
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <label htmlFor={`${id}-note`} className={LABEL}>
          Ghi chú (không bắt buộc)
        </label>
        <textarea
          id={`${id}-note`}
          rows={2}
          maxLength={200}
          value={note}
          aria-describedby={`${id}-note-hint`}
          onChange={(e) => setNote(e.target.value)}
          className={cn(FIELD, "min-h-16 py-2")}
        />
        <p id={`${id}-note-hint`} className="mt-1 text-xs text-ink-soft">
          {REASON_PII_HINT}
        </p>
      </div>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onDone} className={QUIET_BUTTON}>
          Thôi
        </button>
        <button type="submit" disabled={m.isPending || !state} className={QUIET_BUTTON}>
          {m.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
          Ghi tình trạng
        </button>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}

/**
 * Ô dán nhiều mã hộ của điểm sơ tán (F38 T049, AC-F38-24): ghi "đã sơ tán" cho cả danh sách, báo rõ mã nào vào sổ và
 * mã nào không có trong sổ. Chỉ gửi khi người trực bấm.
 */
export function BulkStatusForm({ onDone }: { onDone: () => void }) {
  const m = useBulkHouseholdStatus();
  const [raw, setRaw] = useState("");
  const ids = parseHouseholdIds(raw);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (ids.length === 0) return;
    m.mutate(
      { ids },
      {
        onSuccess: (r) => {
          if (r.updated.length > 0) toast.success(`${r.updated.length} hộ đã ghi "đã sơ tán"`);
          setRaw("");
          if (r.unknown_ids.length === 0) onDone();
        },
      },
    );
  };

  return (
    <form onSubmit={submit} className="shrink-0 space-y-3 border-b border-rule px-5 py-3">
      <div>
        <label htmlFor="bulk-ids" className={LABEL}>
          Mã hộ đã có mặt (mỗi dòng một mã)
        </label>
        <textarea
          id="bulk-ids"
          rows={3}
          value={raw}
          autoFocus
          aria-describedby="bulk-ids-hint"
          placeholder="H-0001, H-0002…"
          onChange={(e) => setRaw(e.target.value)}
          className={cn(FIELD, "min-h-20 py-2 font-mono")}
        />
        <p id="bulk-ids-hint" className="mt-1 text-xs text-ink-soft">
          {ids.length > 0 ? `Đã đọc ${ids.length} mã` : "Dán mã, cách nhau dấu phẩy hoặc xuống dòng"}
          {ids.length >= BULK_LIMIT ? ` · chỉ gửi ${BULK_LIMIT} mã đầu` : ""}
        </p>
      </div>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onDone} className={QUIET_BUTTON}>
          Thôi
        </button>
        <button type="submit" disabled={m.isPending || ids.length === 0} className={QUIET_BUTTON}>
          {m.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
          {ids.length > 0 ? `Ghi ${ids.length} hộ đã sơ tán` : "Ghi đã sơ tán"}
        </button>
      </div>
      {m.data && (
        <p role="status" className="text-ui-sm text-ink">
          {bulkResultText(m.data.updated, m.data.unknown_ids)}
        </p>
      )}
      <ErrorNotice error={m.error} />
    </form>
  );
}
