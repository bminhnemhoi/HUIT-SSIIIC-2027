"use client";

import { Loader2Icon, PhoneIcon } from "lucide-react";
import { useId, useState } from "react";
import { DataState } from "@/components/design/data-state";
import { useHealth } from "@/lib/api/queries";
import {
  DATA_REQUEST_ROLES,
  useAnswerDataRequest,
  useDataRequestPhone,
  useDataRequests,
  type DataRequest,
  type DataRequestKind,
  type DataRequestOutcome,
} from "@/lib/api/queries-admin";
import { kindOf, OUTCOME_VI, REQUEST_KINDS, timeLeft } from "@/lib/data-requests";
import { fmtDateTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, QUIET, SOLID, Submit } from "./incident-actions";
import { Chip } from "./marks";

const CHANNEL_VI: Record<string, string> = { web: "trang người dân", zalo: "Zalo", sms: "tin nhắn", telegram: "Telegram" };
const MIN_NOTE = 10;

/** Hạn của bước tiếp theo: chưa trả lời thì hạn trả lời, trả lời rồi thì hạn làm xong. */
const dueOf = (r: DataRequest) => (r.state === "MOI" ? r.reply_due_at : (r.done_due_at ?? r.reply_due_at));

/** Hàng phản ánh về dữ liệu cá nhân (F28 T073): việc gần hạn nhất lên đầu, mỗi lúc mở một phản ánh. */
export function DataRequestsView() {
  const allowed = DATA_REQUEST_ROLES.includes(useIdentity().role);
  const requests = useDataRequests(allowed);
  const now = useHealth().data?.now ?? new Date(requests.dataUpdatedAt).toISOString();
  const all = requests.data ?? [];
  const waiting = all.filter((r) => r.state !== "DA_DONG").sort((a, b) => dueOf(a).localeCompare(dueOf(b)));
  const closed = all.filter((r) => r.state === "DA_DONG");
  // Mở sẵn việc gần hạn nhất, một lần: phản ánh mới tới hay hạn đổi thì không đóng thẻ đang làm dở.
  const [first, setFirst] = useState<string>();
  if (first === undefined && waiting.length > 0) setFirst(waiting[0].request_id);

  return (
    <div className="mx-auto w-full max-w-2xl px-5 pt-6 pb-16">
      <h1 className="font-display text-ui-2xl leading-tight">
        Phản ánh về <em className="text-primary">dữ liệu cá nhân</em>
      </h1>
      {!allowed ? (
        <p className="mt-3 text-ui-md text-ink-soft">Người chỉ huy và quản trị viên mới xem được các phản ánh này.</p>
      ) : (
        <>
          <p className="mt-1 text-ui-md text-ink-soft [text-wrap:pretty]">
            Trả lời trong 2 ngày làm việc. Phần lớn yêu cầu phải làm xong trong 10 ngày.
          </p>
          <DataState
            status={requests.isPending ? "loading" : requests.isError && !requests.data ? "error" : all.length ? "ready" : "empty"}
            skeleton={<div className="h-56 animate-pulse rounded-frame bg-secondary" />}
            empty={{
              text: "Chưa có phản ánh nào. Người dân gửi từ trang tra mã phiếu, hoặc nhắn tin bắt đầu bằng chữ PHẢN ÁNH.",
            }}
            error={requests.error}
            onRetry={() => void requests.refetch()}
            staleAt={requests.isError && requests.data ? new Date(requests.dataUpdatedAt).toISOString() : null}
            className="mt-6"
          >
            {waiting.length === 0 && <p className="text-ui-md">Không còn phản ánh nào đang chờ.</p>}
            <ul aria-label="Đang chờ" className="space-y-3">
              {waiting.map((r) => (
                <li key={r.request_id}>
                  <Card request={r} now={now} open={r.request_id === first} />
                </li>
              ))}
            </ul>
            {closed.length > 0 && (
              <details className="mt-8">
                <summary className="min-h-8 cursor-pointer text-ui-md text-ink-soft">{closed.length} phản ánh đã đóng</summary>
                <ul aria-label="Đã đóng" className="mt-2 divide-y divide-rule border-t border-rule">
                  {closed.map((r) => (
                    <li key={r.request_id} className="space-y-1 py-3 text-ui-sm">
                      <p className="line-clamp-2">{r.text}</p>
                      <p className="text-ink-soft">
                        {OUTCOME_VI[r.outcome ?? ""] ?? "Đã đóng"}, {fmtDateTime(r.closed_at)}
                      </p>
                      {r.outcome_note && <p className="text-ink-soft">{r.outcome_note}</p>}
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </DataState>
        </>
      )}
    </div>
  );
}

function Card({ request: r, now, open }: { request: DataRequest; now: string; open: boolean }) {
  const [again, setAgain] = useState(false);
  const left = timeLeft(dueOf(r), now);
  const answered = r.state === "DA_PHAN_HOI";
  const kind = kindOf(r.kind);
  return (
    <details open={open} name="phan-anh" className="group rounded-frame border border-rule bg-panel">
      <summary className="flex cursor-pointer items-start justify-between gap-4 rounded-frame px-5 py-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring">
        <span className="line-clamp-2 min-w-0 text-ui-md font-medium group-open:line-clamp-none group-open:whitespace-pre-line">{r.text}</span>
        <Chip tone={left.late ? "danger" : "neutral"} className="shrink-0" title={`${answered ? "Hạn làm xong" : "Hạn trả lời"}: ${fmtDateTime(dueOf(r))}`}>
          {left.text}
        </Chip>
      </summary>
      <div className="space-y-5 border-t border-rule px-5 py-4">
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-ui-sm">
          <dt className="text-ink-soft">{answered ? "Làm xong trước" : "Trả lời trước"}</dt>
          <dd className="font-semibold">{fmtDateTime(dueOf(r))}</dd>
          <dt className="text-ink-soft">Nhận lúc</dt>
          <dd>
            {fmtDateTime(r.received_at)}, qua {CHANNEL_VI[r.channel] ?? r.channel}
          </dd>
          <dt className="text-ink-soft">Mã phản ánh</dt>
          <dd className="font-mono tracking-wider">{r.ticket_code}</dd>
          {r.related_ticket && (
            <>
              <dt className="text-ink-soft">Nói về phiếu</dt>
              <dd className="font-mono tracking-wider">{r.related_ticket}</dd>
            </>
          )}
          {kind && (
            <>
              <dt className="text-ink-soft">Yêu cầu</dt>
              <dd>{kind.label}</dd>
            </>
          )}
        </dl>
        <Phone request={r} />
        {!answered || again ? (
          <Respond request={r} onDone={() => setAgain(false)} onCancel={again ? () => setAgain(false) : undefined} />
        ) : (
          <Close request={r} limited={kind?.limited ?? false} onReclassify={() => setAgain(true)} />
        )}
      </div>
    </details>
  );
}

function Phone({ request: r }: { request: DataRequest }) {
  const isChief = useIdentity().role === "chi_huy";
  const phone = useDataRequestPhone(r.request_id);
  if (!r.has_contact) {
    return <p className="text-ui-sm text-ink-soft">Người này không để lại số. Khi họ liên hệ lại, hỏi mã {r.ticket_code}.</p>;
  }
  if (!isChief) return <p className="text-ui-sm text-ink-soft">Chỉ người chỉ huy xem được số để gọi lại.</p>;
  if (phone.data) {
    return (
      <p className="text-ui-sm">
        <a href={`tel:${phone.data.phone}`} className="inline-flex min-h-8 items-center gap-2 text-ui-lg font-semibold underline underline-offset-4">
          <PhoneIcon className="size-4" aria-hidden />
          {phone.data.phone}
        </a>
        <span className="block text-ink-soft">Lần xem số này đã ghi vào nhật ký.</span>
      </p>
    );
  }
  return (
    <div>
      <button type="button" className={QUIET} disabled={phone.isPending} onClick={() => phone.mutate()}>
        {phone.isPending ? <Loader2Icon className="size-4 animate-spin" aria-hidden /> : <PhoneIcon className="size-4" aria-hidden />}
        Xem số để gọi lại
      </button>
      <ErrorNotice error={phone.error} />
    </div>
  );
}

/** Bước 1: đã nói chuyện với người này, ghi họ yêu cầu gì. Loại yêu cầu quyết định hạn làm xong. */
function Respond({ request: r, onDone, onCancel }: { request: DataRequest; onDone: () => void; onCancel?: () => void }) {
  const answer = useAnswerDataRequest(r.request_id);
  const [kind, setKind] = useState<DataRequestKind | "">(r.kind ?? "");
  const id = useId();
  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (kind && !answer.isPending) answer.mutate({ step: "respond", body: { kind } }, { onSuccess: onDone });
      }}
    >
      <div>
        <label htmlFor={id} className={LABEL}>
          Người này yêu cầu gì
        </label>
        <select id={id} required value={kind} onChange={(e) => setKind(e.target.value as DataRequestKind)} className={cn(FIELD, "h-10")}>
          <option value="">Chọn sau khi đã trả lời họ</option>
          {REQUEST_KINDS.map((k) => (
            <option key={k.value} value={k.value}>
              {k.label} (hạn {k.days} ngày)
            </option>
          ))}
        </select>
      </div>
      <div className="flex flex-wrap gap-2">
        <Submit pending={answer.isPending} disabled={!kind}>
          Ghi là đã trả lời
        </Submit>
        {onCancel && (
          <button type="button" className={QUIET} onClick={onCancel}>
            Giữ như cũ
          </button>
        )}
      </div>
      <ErrorNotice error={answer.error} />
    </form>
  );
}

/** Bước 2: đóng. Không làm theo yêu cầu thì phải ghi đã báo người đó thế nào (Luật 91/2025/QH15 Điều 13, 14). */
function Close({ request: r, limited, onReclassify }: { request: DataRequest; limited: boolean; onReclassify: () => void }) {
  const answer = useAnswerDataRequest(r.request_id);
  const [outcome, setOutcome] = useState<DataRequestOutcome>("da_thuc_hien");
  const [note, setNote] = useState("");
  const [asking, setAsking] = useState(false);
  const id = useId();
  const needsNote = outcome !== "da_thuc_hien";
  const outcomes = Object.entries(OUTCOME_VI).filter(([value]) => limited || value !== "khong_ap_dung_dieu_19");
  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault();
        setAsking(true);
      }}
    >
      <fieldset>
        <legend className={LABEL}>Kết quả</legend>
        {outcomes.map(([value, label]) => (
          <label key={value} className="flex min-h-9 cursor-pointer items-center gap-3 text-ui-base">
            <input
              type="radio"
              name={`${id}-kq`}
              value={value}
              checked={outcome === value}
              onChange={() => setOutcome(value as DataRequestOutcome)}
              className="size-4 accent-primary"
            />
            {label}
          </label>
        ))}
      </fieldset>
      {needsNote && (
        <div>
          <label htmlFor={`${id}-note`} className={LABEL}>
            Đã báo người đó thế nào
          </label>
          <textarea
            id={`${id}-note`}
            required
            minLength={MIN_NOTE}
            maxLength={500}
            rows={3}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            className={FIELD}
          />
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="submit" className={SOLID} disabled={needsNote && note.trim().length < MIN_NOTE}>
          Đóng phản ánh
        </button>
        <button type="button" className={QUIET} onClick={onReclassify}>
          Chọn lại yêu cầu
        </button>
      </div>
      <ConfirmDialog
        open={asking}
        onOpenChange={setAsking}
        title={`Đóng phản ánh ${r.ticket_code}?`}
        entered={[
          { label: "Kết quả", value: OUTCOME_VI[outcome] },
          { label: "Đã báo người đó", value: needsNote ? note : "" },
        ]}
        confirmLabel="Đóng phản ánh"
        onConfirm={() => answer.mutateAsync({ step: "close", body: { outcome, note: needsNote ? note.trim() : null } })}
      >
        Đóng rồi thì không mở lại được. Người dân muốn hỏi thêm phải gửi phản ánh mới.
      </ConfirmDialog>
    </form>
  );
}
