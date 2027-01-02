"use client";

import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useCallbackAction } from "@/lib/api/queries";
import type { CallbackResult, IncidentDetail } from "@/lib/api/types";
import {
  ANSWER_QUESTIONS,
  EMPTY_ANSWERS,
  NOTE_MAX,
  callbackBody,
  callbackOutcome,
  failedCalls,
  missingAnswers,
  type AnswerDraft,
} from "@/lib/callback";
import { fmtTime } from "@/lib/format";
import { send } from "@/lib/late-reply";
import { cn } from "@/lib/utils";
import { CALLBACK_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, Segmented, Submit } from "./incident-actions";

const CALLBACKS: CallbackResult[] = ["xac_nhan", "da_an_toan", "chua_lien_lac_duoc", "sai_thong_tin"];
/** Chữ ngắn trên nút kết quả gọi lại; nhật ký vẫn ghi câu đầy đủ của `CALLBACK_VI`. */
const CALLBACK_SHORT: Record<CallbackResult, string> = {
  xac_nhan: "Còn nguy hiểm",
  da_an_toan: "Đã an toàn",
  chua_lien_lac_duoc: "Chưa gọi được",
  sai_thong_tin: "Tin sai",
};

/**
 * Ghi kết quả gọi lại (F10 T018, T041, AC-F10-17): bốn câu cố định để hỏi theo, rồi kết quả và ghi chú. Bốn câu hiện
 * ngay khi mở form vì người trực đọc chúng trong lúc nói chuyện; chọn "Chưa gọi được" thì ẩn, chữ đã gõ vẫn giữ nếu
 * đổi lại lựa chọn. Thiếu câu nào cũng ghi được: ca nguy hiểm không được phải chờ đủ câu trả lời.
 */
export function CallbackForm({ detail, done }: { detail: IncidentDetail; done: () => void }) {
  const m = useCallbackAction();
  const [result, setResult] = useState<CallbackResult | "">("");
  const [note, setNote] = useState("");
  const [answers, setAnswers] = useState<AnswerDraft>(EMPTY_ANSWERS);
  const missed = failedCalls(detail.evidence);
  const talked = result !== "chua_lien_lac_duoc";
  const missing = talked ? missingAnswers(answers) : [];
  const body = result ? callbackBody(result, answers, note) : null;
  const tooLong = body != null && body.note.length > NOTE_MAX;
  const outcome = result ? callbackOutcome(result, detail.state) : null;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!result || !body || tooLong) return;
    send(
      m,
      { id: detail.incident_id, body },
      {
        confirm: (saved) => {
          const outcome = callbackOutcome(result, saved.state);
          toast.success("Đã ghi kết quả gọi lại", {
            description: outcome ? `${CALLBACK_VI[result]}. ${outcome}` : CALLBACK_VI[result],
          });
        },
        close: () => {
          setNote("");
          setAnswers(EMPTY_ANSWERS);
          setResult("");
          done();
        },
      },
    );
  };

  const field = (k: keyof AnswerDraft) => (
    <div key={k}>
      <label htmlFor={`cb-${k}`} className={cn(LABEL, "mb-1")}>
        {ANSWER_QUESTIONS[k]}
      </label>
      <input
        id={`cb-${k}`}
        value={answers[k]}
        maxLength={k === "people" ? 3 : 200}
        inputMode={k === "people" ? "numeric" : undefined}
        autoComplete="off"
        onChange={(e) => setAnswers((a) => ({ ...a, [k]: e.target.value }))}
        className={cn(FIELD, "h-10")}
      />
    </div>
  );

  return (
    <form onSubmit={submit} className="space-y-3">
      {missed.count > 0 && (
        <p className="text-ui-sm font-medium text-review-ink">
          Đã gọi {missed.count} lần chưa được, lần gần nhất lúc {fmtTime(missed.lastAt)}.
        </p>
      )}
      {talked && (
        <fieldset className="space-y-2">
          <legend className="sr-only">Bốn câu hỏi khi gọi lại</legend>
          {field("who")}
          {field("where")}
          <div className="grid grid-cols-[6rem_minmax(0,1fr)] gap-3">
            {field("people")}
            {field("danger")}
          </div>
        </fieldset>
      )}
      <Segmented
        name="cb-result"
        legend="Kết quả gọi lại"
        cols={2}
        value={result}
        onChange={setResult}
        options={CALLBACKS.map((c) => ({ value: c, label: CALLBACK_SHORT[c] }))}
      />
      <div>
        <label htmlFor="cb-note" className={LABEL}>
          Ghi chú (không ghi số điện thoại)
        </label>
        <div className="flex">
          <input
            id="cb-note"
            value={note}
            maxLength={NOTE_MAX}
            autoComplete="off"
            onChange={(e) => setNote(e.target.value)}
            className={cn(FIELD, "h-10 min-w-0 flex-1 rounded-r-none border-r-0")}
          />
          <Submit pending={m.isPending} disabled={!result || tooLong} joined>
            Ghi kết quả
          </Submit>
        </div>
      </div>
      <div aria-live="polite" className="space-y-1 text-ui-sm text-ink-soft">
        {missing.length > 0 && <p>Còn thiếu {missing.join(", ")}. Vẫn ghi được, phần đã nghe chuyển vào ghi chú.</p>}
        {tooLong && <p className="font-medium text-p1-ink">Rút ngắn câu trả lời hoặc ghi chú: tối đa {NOTE_MAX} ký tự.</p>}
        {outcome && <p className="text-ink">{outcome}</p>}
      </div>
      <p className="text-ui-sm text-ink-soft">Chỉ kết quả còn nguy hiểm mới đánh dấu sự vụ là đã xác minh bằng gọi lại.</p>
      <ErrorNotice error={m.error} />
    </form>
  );
}
