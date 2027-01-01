"use client";

import { Loader2Icon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import {
  NEEDS_REVIEW_READ_ROLES,
  NEEDS_REVIEW_RERUN_ROLES,
  useNeedsReview,
  useRerunNeedsReview,
  type NeedsReviewItem,
} from "@/lib/api/needs-review-queries";
import { fmtDateTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { filterByReason, reasonOptions } from "@/lib/needs-review";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { PanelHeader } from "./household-review";

/** Nội dung tin bị cắt ở bấy nhiêu dòng; dài hơn thì hiện nút "Xem hết". */
const TEXT_LINES = 4;
/** Số dòng ước lượng để biết tin có dài hơn phần đang hiện hay không (chữ trong 348 px khoảng 44 ký tự một dòng). */
const CHARS_PER_LINE = 44;

/** Nút phụ: nền dịu, cao 40 px, vòng tiêu điểm của toàn ứng dụng. */
const QUIET_BUTTON =
  "inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-select disabled:cursor-default disabled:text-ink-faint";

/**
 * Dòng cuối khối hàng đợi, ngay trên dòng "N hộ chưa rõ tình trạng": số tin mà máy đọc không ra kết quả dùng được.
 * Ẩn với vai không xem được hàng này, khi chưa đọc được lần nào và khi không còn tin nào. Lần đọc lại lỗi mạng thì
 * giữ số cũ (cùng cách với dòng hộ).
 */
export function NeedsReviewFooter({ onOpen }: { onOpen: () => void }) {
  const identity = useIdentity();
  if (!NEEDS_REVIEW_READ_ROLES.includes(identity.role)) return null;
  return <NeedsReviewFooterButton onOpen={onOpen} />;
}

function NeedsReviewFooterButton({ onOpen }: { onOpen: () => void }) {
  const q = useNeedsReview();
  const items = q.data;
  if (!items || items.length === 0) return null;
  return (
    <button
      type="button"
      onClick={onOpen}
      className="flex min-h-10 shrink-0 items-center gap-2 border-t border-rule px-5 py-1 text-left text-xs text-ink-soft outline-offset-[-2px] transition-colors hover:bg-secondary hover:text-ink"
    >
      <b className="font-semibold text-ink tabular">{items.length}</b> tin cần người xem
    </button>
  );
}

/**
 * Thẻ "Tin cần người xem" (F03 phần web): thay chỗ hàng đợi sự vụ trong cùng khung với thẻ "Rà soát hộ". Mỗi dòng
 * là một tin mô hình không đọc được: người trực đọc tin gốc đã che số, mở sự vụ (kể cả khi bộ lọc đang giấu nó)
 * hoặc cho máy đọc lại. Thành công hay còn lỗi đều báo bằng toast; lỗi chạy lại hiện ngay ở dòng đó.
 */
export function NeedsReview({ onClose, onOpenIncident }: { onClose: () => void; onOpenIncident: (id: string) => void }) {
  const identity = useIdentity();
  if (!NEEDS_REVIEW_READ_ROLES.includes(identity.role)) return null;
  return (
    <NeedsReviewPanel
      key={identity.actorId}
      canRerun={NEEDS_REVIEW_RERUN_ROLES.includes(identity.role)}
      onClose={onClose}
      onOpenIncident={onOpenIncident}
    />
  );
}

function NeedsReviewPanel({
  canRerun,
  onClose,
  onOpenIncident,
}: {
  canRerun: boolean;
  onClose: () => void;
  onOpenIncident: (id: string) => void;
}) {
  const q = useNeedsReview();
  const rerun = useRerunNeedsReview();
  const [reason, setReason] = useState("");
  const all = q.data ?? [];
  const options = reasonOptions(all);
  const picked = options.some((o) => o.reason === reason) ? reason : "";
  const rows = filterByReason(all, picked);
  const run = (itemId: string) => {
    send(
      rerun,
      { itemId },
      {
        confirm: (res) => {
          if (res.new_item_id) toast.warning("Máy vẫn chưa đọc được, tin còn trong hàng này");
          else toast.success("Đã đọc lại tin");
        },
      },
    );
  };

  return (
    <section aria-label="Tin cần người xem" className="flex min-h-0 flex-auto flex-col">
      <PanelHeader title="Tin cần người xem" onClose={onClose} />
      {all.length > 0 && (
        <div className="shrink-0 space-y-1 border-b border-rule px-5 py-3">
          <label htmlFor="needs-review-reason" className="block text-xs font-medium text-ink-soft">
            Lý do máy không đọc được
          </label>
          <select
            id="needs-review-reason"
            value={picked}
            onChange={(e) => setReason(e.target.value)}
            className="h-10 w-full rounded-control border border-rule-strong bg-panel px-3 text-ui-sm text-ink"
          >
            <option value="">Mọi lý do ({all.length})</option>
            {options.map((o) => (
              <option key={o.reason} value={o.reason}>
                {o.label} ({o.count})
              </option>
            ))}
          </select>
        </div>
      )}

      <ul
        aria-label="Danh sách tin cần người xem"
        aria-busy={q.isPending}
        className="min-h-0 flex-auto divide-y divide-rule overflow-y-auto overscroll-contain p-2"
      >
        {q.isPending &&
          Array.from({ length: 3 }).map((_, i) => (
            <li key={i} className="space-y-2 px-3 py-3" aria-hidden>
              <div className="h-3 w-1/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              <div className="h-4 w-3/4 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              <div className="h-10 w-40 animate-pulse rounded-control bg-secondary motion-reduce:animate-none" />
            </li>
          ))}
        {!q.data && q.isError && (
          <li className="px-3 py-3">
            <ErrorNotice error={q.error} />
          </li>
        )}
        {q.data && rows.length === 0 && (
          <li className="px-3 py-3 text-ui-sm text-ink-soft">Không còn tin nào cần người xem.</li>
        )}
        {q.data &&
          rows.map((r) => (
            <NeedsReviewRow
              key={r.item_id}
              row={r}
              canRerun={canRerun}
              busy={rerun.isPending && rerun.variables?.itemId === r.item_id}
              error={rerun.variables?.itemId === r.item_id ? rerun.error : null}
              onRerun={() => run(r.item_id)}
              onOpenIncident={() => r.incident_id && onOpenIncident(r.incident_id)}
            />
          ))}
      </ul>
    </section>
  );
}

function NeedsReviewRow({
  row: r,
  canRerun,
  busy,
  error,
  onRerun,
  onOpenIncident,
}: {
  row: NeedsReviewItem;
  canRerun: boolean;
  busy: boolean;
  error: unknown;
  onRerun: () => void;
  onOpenIncident: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const text = r.text_redacted.trim();
  const long = text.length > TEXT_LINES * CHARS_PER_LINE || text.split("\n").length > TEXT_LINES;
  return (
    <li className="px-3 py-3">
      <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
        <time className="shrink-0 text-xs text-ink-soft tabular" dateTime={r.created_at}>
          {fmtDateTime(r.created_at)}
        </time>
        {r.ticket_code && <span className="text-xs font-semibold text-ink tabular">{r.ticket_code}</span>}
      </div>
      <p className="mt-1 text-ui-sm text-ink">{r.reason_vi}</p>
      {text && (
        <div className="mt-1.5">
          <p
            className={
              expanded
                ? "text-ui-sm leading-snug break-words whitespace-pre-wrap text-ink-soft [text-wrap:pretty]"
                : "line-clamp-4 text-ui-sm leading-snug break-words whitespace-pre-wrap text-ink-soft [text-wrap:pretty]"
            }
          >
            {text}
          </p>
          {long && (
            <button
              type="button"
              aria-expanded={expanded}
              onClick={() => setExpanded((v) => !v)}
              className="mt-1 text-ui-sm text-primary underline-offset-4 hover:underline"
            >
              {expanded ? "Thu gọn" : "Xem hết"}
            </button>
          )}
        </div>
      )}
      <div className="mt-2 flex flex-wrap gap-2">
        {r.incident_id && (
          <button type="button" onClick={onOpenIncident} className={QUIET_BUTTON}>
            Mở sự vụ
          </button>
        )}
        {canRerun && (
          <button type="button" onClick={onRerun} disabled={busy} className={QUIET_BUTTON}>
            {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
            Đọc lại bằng máy
          </button>
        )}
      </div>
      {error ? <ErrorNotice error={error} /> : null}
    </li>
  );
}
