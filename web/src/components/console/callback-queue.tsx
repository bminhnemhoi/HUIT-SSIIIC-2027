"use client";

import { useMemo } from "react";
import {
  CALLBACK_QUEUE_ROLES,
  SOURCE_FLAG_VI,
  joinCallbackQueue,
  useCallbackQueue,
  type CallbackQueueRow,
} from "@/lib/api/queries-callback-queue";
import type { IncidentView } from "@/lib/api/types";
import { verificationMark } from "@/lib/callback";
import { CREDIBILITY_BAND_VI, credibilityBand } from "@/lib/credibility";
import { fmtDurationLong, fmtTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { PRIORITY_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { PanelHeader } from "./household-review";
import { PriorityGlyph } from "./marks";
import { WaitText } from "./queue";
import { VerificationText } from "./verification-mark";

/** Gọi từ trên xuống nên chỉ vẽ phần đầu; gọi xong thì phần sau tự dồn lên. */
const MAX_ROWS = 100;

/**
 * Lối vào danh sách cần gọi lại (F10 T045): một dòng cuối khối hàng đợi, cùng cách với dòng "tin cần người xem" và dòng
 * hộ. Ẩn với vai không được xem, khi chưa đọc được lần nào và khi không còn ai cần gọi.
 */
export function CallbackQueueFooter({ onOpen }: { onOpen: () => void }) {
  const identity = useIdentity();
  const rows = useCallbackQueue().data;
  if (!CALLBACK_QUEUE_ROLES.includes(identity.role) || !rows || rows.length === 0) return null;
  return (
    <button
      type="button"
      onClick={onOpen}
      className="min-h-10 shrink-0 border-t border-rule px-5 py-1 text-left text-xs text-ink-soft outline-offset-[-2px] transition-colors hover:bg-secondary hover:text-ink"
    >
      <b className="font-semibold text-ink tabular">{rows.length}</b> nơi cần gọi lại
    </button>
  );
}

/**
 * Thẻ "Cần gọi lại" (AC-F10-20): các sự vụ mở chưa xác minh, đúng thứ tự máy chủ trả. Bấm một dòng thì mở phiếu với ô ghi
 * gọi lại bung sẵn; danh sách vẫn đứng đó để gọi ca kế tiếp. Hàng đợi sự vụ chính không đổi thứ tự.
 */
export function CallbackQueue({
  incidents,
  selectedId,
  onClose,
  onOpen,
}: {
  incidents: IncidentView[];
  selectedId: string | null;
  onClose: () => void;
  onOpen: (id: string) => void;
}) {
  const identity = useIdentity();
  const q = useCallbackQueue();
  const rows = useMemo(() => joinCallbackQueue(q.data ?? [], incidents), [q.data, incidents]);
  const allowed = CALLBACK_QUEUE_ROLES.includes(identity.role);

  return (
    <section aria-label="Cần gọi lại" className="flex min-h-0 flex-auto flex-col">
      <PanelHeader title="Cần gọi lại" onClose={onClose} />
      {!allowed ? (
        <p className="px-5 pb-5 text-ui-sm text-ink-soft">Danh sách này dành cho cán bộ trực xã và người chỉ huy.</p>
      ) : (
        <>
          <p className="px-5 pb-2 text-ui-sm text-ink-soft [text-wrap:pretty]">
            Gọi từ trên xuống: mức cao trước, cùng mức thì tin chưa chắc trước.
          </p>
          {q.data == null && q.isError && (
            <div className="px-5 pb-5">
              <ErrorNotice error={q.error} />
            </div>
          )}
          {q.data != null && rows.length === 0 && (
            <p className="px-5 pb-5 text-ui-sm text-ink-soft">Không còn nơi nào cần gọi lại.</p>
          )}
          <ul
            aria-label="Danh sách cần gọi lại"
            aria-busy={q.isPending}
            className="min-h-0 flex-auto overflow-y-auto overscroll-contain p-2 pt-0"
          >
            {q.isPending &&
              [0, 1, 2].map((n) => (
                <li key={n} aria-hidden className="m-1 h-14 animate-pulse rounded-control bg-secondary motion-reduce:animate-none" />
              ))}
            {rows.slice(0, MAX_ROWS).map(({ row, incident }) => (
              <li key={row.incident_id}>
                <Row row={row} incident={incident} selected={row.incident_id === selectedId} onOpen={onOpen} />
              </li>
            ))}
          </ul>
          {rows.length > MAX_ROWS && (
            <p className="shrink-0 border-t border-rule px-5 py-2.5 text-xs text-ink-soft">
              Hiện {MAX_ROWS} nơi đầu trong {rows.length} nơi cần gọi.
            </p>
          )}
        </>
      )}
    </section>
  );
}

function Row({
  row,
  incident,
  selected,
  onOpen,
}: {
  row: CallbackQueueRow;
  incident: IncidentView | null;
  selected: boolean;
  onOpen: (id: string) => void;
}) {
  const mark = verificationMark({ verification: row.verification, priority: row.priority, closed: false });
  const band = credibilityBand(row.credibility);
  const notes = [
    row.citizen_reported_safe_at && `dân báo đã an toàn lúc ${fmtTime(row.citizen_reported_safe_at)}`,
    ...row.flags.map((f) => SOURCE_FLAG_VI[f]),
  ].filter(Boolean);
  return (
    <button
      type="button"
      data-callback-id={row.incident_id}
      aria-current={selected || undefined}
      onClick={() => onOpen(row.incident_id)}
      className={cn(
        "grid w-full grid-cols-[12px_minmax(0,1fr)_auto] items-center gap-x-3 rounded-control px-3 py-2.5 text-left outline-offset-[-2px] transition-colors",
        selected ? "bg-select" : "hover:bg-secondary",
      )}
    >
      {row.priority ? <PriorityGlyph priority={row.priority} size={11} /> : <span aria-hidden />}
      <span className="min-w-0">
        <span className="flex min-w-0 items-center gap-2">
          <span className="truncate text-ui-md font-semibold">
            {incident?.location.commune ?? "Chưa rõ xã"}
            <span className="sr-only">, mã {incident?.ticket_code ?? row.incident_id}</span>
          </span>
          {mark && <VerificationText mark={mark} />}
        </span>
        <span className="mt-0.5 block text-ui-sm text-ink-soft">
          {row.priority && band
            ? `${PRIORITY_VI[row.priority]}, độ tin cậy ${CREDIBILITY_BAND_VI[band].toLowerCase()}`
            : "Chờ bạn đánh giá"}
        </span>
        {notes.length > 0 && <span className="block text-ui-sm text-review-ink [text-wrap:pretty]">{notes.join(", ")}</span>}
      </span>
      <span className="text-right">
        <WaitText min={row.waiting_minutes} late={row.priority === "P1" && row.waiting_minutes >= 60} />
        <span className="sr-only">Chờ {fmtDurationLong(row.waiting_minutes)}</span>
      </span>
    </button>
  );
}
