"use client";

import { Loader2Icon, PlayIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ApiError, describeError } from "@/lib/api/client";
import { useEditIncidentFields } from "@/lib/api/gd1-queries";
import { useVoiceNote } from "@/lib/api/media";
import type { IncidentDetail } from "@/lib/api/types";
import { SimulatedLabel } from "@/components/design/labels";
import { fmtTime } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import {
  atSecond,
  callbackQuestionsOf,
  REREAD_FIELD_VI,
  rereadVi,
  sureVi,
  UNSURE_BELOW,
  type RereadFlag,
  type Transcript,
  type VoiceRequest,
} from "@/lib/media-evidence";
import { canDecidePriority } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { CLOSED_STATES, SPEAKER_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { QUIET } from "./incident-actions";
import { Chip, SourceLabel } from "./marks";

/** Lý do ghi vào nhật ký khi người trực xác nhận một trường (AC-F20-16). */
const REREAD_REASON = "đã đọc lại với người gọi";

/**
 * Khối tin thoại và lời gọi trong tab Bằng chứng (F20 T024, T033): trường nào phải đọc lại với người gọi, bốn câu hỏi khi
 * vị trí nghe không chắc, bản phiên âm theo đoạn và nút nghe âm thanh gốc.
 */
export function VoiceEvidence({ detail }: { detail: IncidentDetail }) {
  const identity = useIdentity();
  const requests = detail.requests as VoiceRequest[];
  const spoken = requests.filter((r) => r.has_voice || r.transcript);
  const questions = callbackQuestionsOf(detail);
  const flagged = requests.some((r) => r.reread?.length);
  return (
    <>
      {flagged && <Rereads detail={detail} requests={requests} />}
      {questions.length > 0 && (
        <section aria-labelledby="callback-questions">
          <h3 id="callback-questions" className="mb-2 text-ui-sm font-semibold text-ink-soft">
            Hỏi khi gọi lại
          </h3>
          <ol className="list-decimal space-y-1 pl-5 text-ui-base">
            {questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ol>
        </section>
      )}
      {spoken.length > 0 && (
        <section aria-labelledby="voice-evidence">
          <h3 id="voice-evidence" className="mb-2 text-ui-sm font-semibold text-ink-soft">
            Tin thoại
          </h3>
          <ol className="space-y-3">
            {spoken.map((r) => (
              <li key={r.report_id} className="space-y-3 rounded-control border border-rule bg-panel px-3 py-3 text-ui-sm">
                {/* Đổi vai thì bỏ âm thanh vai trước vừa mở */}
                <VoiceNotes key={`${identity.role}/${identity.actorId}`} request={r} />
                {r.transcript && <TranscriptView transcript={r.transcript} />}
              </li>
            ))}
          </ol>
        </section>
      )}
    </>
  );
}

/* ------------------------------------------------------------------ đọc lại với người gọi */

function Rereads({ detail, requests }: { detail: IncidentDetail; requests: VoiceRequest[] }) {
  const identity = useIdentity();
  const edit = useEditIncidentFields();
  const rows = requests.flatMap((r) => (r.reread ?? []).map((flag) => ({ flag, key: `${r.report_id}-${flag.field}` })));
  const open = rows.filter((r) => r.flag.status === "open");
  const settled = rows.filter((r) => r.flag.status !== "open");
  const mayConfirm = canDecidePriority(identity.role) && !CLOSED_STATES.includes(detail.state);
  // Dấu của giá trị đang hiện lúc mở hộp: tin mới đổi giá trị trong lúc hộp đang mở thì máy chủ trả 409, không ghi nhầm.
  const [seen, setSeen] = useState<Record<string, string>>({});
  const confirm = async (flag: RereadFlag) => {
    await edit.mutateAsync({
      id: detail.incident_id,
      body: { confirmed: [flag.field], confirmed_marks: seen, reason: REREAD_REASON },
    });
    toast.success(`${REREAD_FIELD_VI[flag.field]}: đã ghi là đúng theo người gọi`);
  };
  return (
    <section aria-labelledby="reread">
      <h3 id="reread" className="mb-2 text-ui-sm font-semibold text-ink-soft">
        {open.length ? "Đọc lại với người gọi" : "Đã đọc lại với người gọi"}
      </h3>
      <ul className="space-y-2 text-ui-sm">
        {open.map(({ flag, key }) => (
          <li key={key} className="rounded-control border border-review bg-review-soft px-3 py-2">
            <p className="flex flex-wrap items-center gap-2 font-semibold text-review-ink">
              {REREAD_FIELD_VI[flag.field]}
              <Chip tone="warn">Đọc lại</Chip>
            </p>
            <p className="mt-1 text-ui-base text-ink">{rereadVi(flag)}</p>
            {mayConfirm && (
              <ConfirmDialog
                trigger={
                  <button
                    type="button"
                    className="mt-1 min-h-8 font-semibold text-ink underline"
                    onClick={() => setSeen({ [flag.field]: detail.reread_marks?.[flag.field] ?? "" })}
                  >
                    Người gọi nói đúng
                  </button>
                }
                title={`Ghi ${REREAD_FIELD_VI[flag.field].toLowerCase()} là đúng?`}
                owner={roleLabel(identity.role)}
                confirmLabel="Ghi là đúng"
                onConfirm={() => confirm(flag)}
              >
                <p>
                  Chỉ ghi khi bạn đã đọc lại với người gọi và họ nói đúng. Phiếu {detail.ticket_code ?? detail.incident_id} giữ
                  nguyên {REREAD_FIELD_VI[flag.field].toLowerCase()} đang ghi.
                </p>
              </ConfirmDialog>
            )}
          </li>
        ))}
        {settled.map(({ flag, key }) => (
          <li key={key} className="text-ink">
            {REREAD_FIELD_VI[flag.field]}: {flag.status === "corrected" ? "đã sửa theo người gọi" : "người gọi nói đúng"}
          </li>
        ))}
      </ul>
      {open.length > 0 && mayConfirm && (
        <p className="mt-2 text-ui-sm text-ink-soft">
          Người gọi nói khác thì sửa ở “Sửa thông tin” trong nút ⋯, vị trí thì “Ghim vị trí”.
        </p>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ nghe âm thanh gốc */

function VoiceNotes({ request }: { request: VoiceRequest }) {
  const identity = useIdentity();
  const count = request.voice_count ?? (request.has_voice ? 1 : 0);
  const at = fmtTime(request.received_at);
  if (!count) return null;
  if (request.transcript && !request.transcript.audio_available) {
    return <p className="text-ink-soft">Tin lúc {at}. Âm thanh đã xóa theo hạn lưu.</p>;
  }
  if (!canDecidePriority(identity.role)) {
    return (
      <p className="text-ink-soft">
        Tin lúc {at}. Cần vai Cán bộ trực xã hoặc Người chỉ huy để nghe âm thanh gốc.
      </p>
    );
  }
  return (
    <div className="space-y-2">
      {Array.from({ length: count }, (_, i) => (
        <VoicePlayer key={i} msgId={request.report_id} index={i} name={count > 1 ? `Tin thoại ${i + 1}, lúc ${at}` : `Tin thoại lúc ${at}`} />
      ))}
    </div>
  );
}

function VoicePlayer({ msgId, index, name }: { msgId: string; index: number; name: string }) {
  const note = useVoiceNote();
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => () => void (url && URL.revokeObjectURL(url)), [url]);
  const load = () =>
    note.mutate({ msgId, index }, { onSuccess: (blob) => setUrl(URL.createObjectURL(blob)) });
  return (
    <div>
      {url ? (
        // Người trực vừa bấm "Nghe" nên phát luôn; bản phiên âm bên dưới là phần chữ
        <audio controls autoPlay src={url} aria-label={name} className="w-full" />
      ) : (
        <div className="flex items-center justify-between gap-3">
          <span>{name}</span>
          <button
            type="button"
            onClick={load}
            disabled={note.isPending}
            aria-label={`Nghe ${name.toLowerCase()}`}
            className={cn(QUIET, "h-8 shrink-0 px-3")}
          >
            {note.isPending ? <Loader2Icon className="size-4 animate-spin" aria-hidden /> : <PlayIcon className="size-4" aria-hidden />}
            Nghe
          </button>
        </div>
      )}
      <ErrorNotice error={note.error} describe={describeVoiceError} />
    </div>
  );
}

/** 410 là âm thanh đã xóa theo hạn lưu, không phải máy chủ hỏng. */
function describeVoiceError(err: unknown) {
  return err instanceof ApiError && err.status === 410
    ? { title: "Không nghe được", lines: [err.detail] }
    : describeError(err);
}

/* ------------------------------------------------------------------ bản phiên âm */

/** Số đoạn hiện sẵn; tin dài thì mở thêm, để khối không đẩy phần còn lại ra xa. */
const SHOWN = 6;

function TranscriptView({ transcript }: { transcript: Transcript }) {
  const [all, setAll] = useState(false);
  if (transcript.placeholder) {
    return <p className="text-ink">Máy chưa nghe được tin này. Hãy nghe lại rồi ghi thông tin vào phiếu.</p>;
  }
  const rows = all ? transcript.segments : transcript.segments.slice(0, SHOWN);
  return (
    <div>
      <p className="mb-2 flex flex-wrap items-center gap-2 font-semibold">
        Máy nghe thành chữ, có thể sai
        <SourceLabel source={transcript.source} />
        {transcript.synthetic && <SimulatedLabel>dữ liệu tổng hợp</SimulatedLabel>}
      </p>
      <ol className="space-y-2" aria-label="Bản phiên âm theo đoạn">
        {rows.map((s) => (
          <li key={s.start_s} className="grid grid-cols-[2.5rem_1fr] gap-x-2">
            <span className="text-ink-soft tabular">{atSecond(s.start_s)}</span>
            <div>
              <p className="flex justify-between gap-2 text-ink-soft">
                {SPEAKER_VI[s.speaker]}
                {!s.unclear && (
                  <span className={cn("shrink-0 tabular", s.confidence < UNSURE_BELOW && "font-semibold text-review-ink underline")}>
                    {sureVi(s.confidence)}
                  </span>
                )}
              </p>
              <p className={s.unclear ? "text-ink-soft italic" : "text-ink"}>{s.unclear ? "nghe không rõ" : s.text}</p>
            </div>
          </li>
        ))}
      </ol>
      {rows.length < transcript.segments.length && (
        <button type="button" onClick={() => setAll(true)} className="mt-2 min-h-8 font-semibold text-ink underline">
          Xem hết {transcript.segments.length} đoạn
        </button>
      )}
    </div>
  );
}
