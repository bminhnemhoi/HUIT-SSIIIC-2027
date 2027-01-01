"use client";

import { PhoneIcon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api/client";
import { useHandoverCard, useRecordHandover } from "@/lib/api/gd1-queries";
import type { HandoverCard as Card, HandoverTargetCode } from "@/lib/api/gd1-types";
import { fmtTime } from "@/lib/format";
import { REASON_PII_HINT } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { plainSummaryVi } from "@/lib/vocab";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { Handoff113 } from "./handoff-113";
import { FIELD, LABEL, QUIET, Submit } from "./incident-actions";

/**
 * Thẻ chuyển giao cho đúng nơi tiếp nhận (F12 T052, F14): gợi ý nơi nhận thật lớn kèm số gọi, tóm tắt dựng từ
 * trường có cấu trúc và nút ghi nhận. Hệ thống không tự gọi, không tự gửi: người trực gọi rồi bấm "Đã chuyển".
 */
export function HandoffCard({ id, done }: { id: string; done: () => void }) {
  const q = useHandoverCard(id);
  if (q.isPending) {
    return (
      <div className="space-y-3 pb-1" aria-busy>
        <div className="h-7 w-2/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
        <div className="h-4 w-full animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
        <div className="h-10 w-28 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
      </div>
    );
  }
  // Đã có thẻ thì giữ form (và chữ đang gõ) kể cả khi lần đọc lại bị lỗi mạng.
  if (!q.data) {
    // 409: bảng chuyển đúng nơi chưa được duyệt hoặc chưa có: chỉ báo, không có nút gọi hay nút ghi nhận.
    const unapproved = q.error instanceof ApiError && q.error.status === 409;
    return unapproved ? (
      <ErrorNotice error={q.error} describe={() => ({ title: "Danh sách nơi nhận chưa được duyệt.", lines: [] })} />
    ) : (
      <ErrorNotice error={q.error} />
    );
  }
  return <HandoffForm id={id} card={q.data} done={done} />;
}

function HandoffForm({ id, card, done }: { id: string; card: Card; done: () => void }) {
  const m = useRecordHandover();
  const [target, setTarget] = useState<HandoverTargetCode | "">(card.target ?? "");
  const [note, setNote] = useState("");
  // Số gọi theo nơi đang chọn, không theo gợi ý: chọn nơi khác thì nút gọi phải đổi theo.
  const chosen = card.targets.find((t) => t.target === target);
  const call = chosen?.call ?? card.call;
  // Lời dặn đã duyệt của nơi được gợi ý, ví dụ ca nhẹ thì báo trạm y tế xã (AC-F12-20).
  const advice = card.targets.find((t) => t.target === card.target)?.note_vi;
  // Nơi đang chọn đã được chuyển rồi thì không bấm lại; chuyển thêm sang nơi khác vẫn được.
  const already = card.handed_over.some((h) => h.target === target);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!target || m.isPending) return;
    send(
      m,
      { id, body: { target, note: note.trim() } },
      {
        confirm: (res) =>
          toast.success("Đã ghi nhận chuyển giao", {
            description: res.target_name_vi ? `Đã chuyển cho ${res.target_name_vi}.` : undefined,
          }),
        close: () => {
          setNote("");
          done();
        },
      },
    );
  };

  return (
    <div className="space-y-3 pb-1">
      {card.target_name_vi && card.call ? (
        <div>
          <p className="text-xs text-ink-soft">Nơi nhận gợi ý</p>
          <p className="font-display text-ui-xl leading-tight [text-wrap:balance]">{card.target_name_vi}</p>
          <p className="num text-ui-xl tabular">{card.call}</p>
          {advice && <p className="text-ui-sm leading-snug text-ink-soft [text-wrap:pretty]">{advice}</p>}
        </div>
      ) : (
        <p className="text-ui-md text-ink-soft">Chưa gợi ý nơi nhận. Chọn nơi nhận bên dưới.</p>
      )}
      {card.summary_vi && <p className="text-ui-sm leading-snug text-ink-soft [text-wrap:pretty]">{plainSummaryVi(card.summary_vi)}</p>}
      {card.handed_over.length > 0 && (
        <ul aria-label="Đã chuyển giao" className="space-y-1 text-ui-sm font-medium text-ok-ink">
          {card.handed_over.map((h) => (
            <li key={h.target}>
              Đã chuyển {h.target_name_vi} lúc {fmtTime(h.at)}
            </li>
          ))}
        </ul>
      )}
      {call && (
        <a href={`tel:${call}`} className={cn(QUIET, "w-full")}>
          <PhoneIcon className="size-4" aria-hidden /> Gọi {chosen?.name_vi ?? card.target_name_vi}, số {call}
        </a>
      )}
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label htmlFor="ho-target" className={LABEL}>
            Nơi nhận
          </label>
          <select
            id="ho-target"
            autoFocus
            value={target}
            onChange={(e) => setTarget(e.target.value as HandoverTargetCode | "")}
            className={cn(FIELD, "h-10")}
          >
            {!target && <option value="">Chọn nơi nhận</option>}
            {card.targets.map((t) => (
              <option key={t.target} value={t.target}>
                {t.name_vi} ({t.call})
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="ho-note" className={LABEL}>
            Ghi chú (không bắt buộc)
          </label>
          <textarea
            id="ho-note"
            rows={2}
            maxLength={500}
            value={note}
            aria-describedby="ho-note-hint"
            onChange={(e) => setNote(e.target.value)}
            className={cn(FIELD, "min-h-16 py-2")}
          />
          <p id="ho-note-hint" className="mt-1 text-xs text-ink-soft">
            {REASON_PII_HINT}
          </p>
        </div>
        <p className="text-ui-sm text-ink-soft">Hệ thống không tự gọi. Gọi xong thì bấm Đã chuyển.</p>
        <div className="flex justify-end">
          <Submit pending={m.isPending} disabled={!target || already}>
            {already ? "Đã ghi nhận" : "Đã chuyển"}
          </Submit>
        </div>
        <ErrorNotice error={m.error} />
      </form>
      {target === "113" && <Handoff113 incidentId={id} />}
    </div>
  );
}
