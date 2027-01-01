"use client";

import { Loader2Icon, MicIcon, SendIcon, XIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { sendVoiceNote, voiceFileProblemVi, voiceSendErrorVi, type VoiceRecording, type VoiceTicket } from "@/lib/api/voice-note";
import type { SenderKind } from "@/lib/api/types";
import { newId } from "@/lib/new-id";

/**
 * Gửi tin thoại (F20) cho người không gõ được: chọn bản ghi âm có sẵn hoặc ghi bằng ứng dụng của điện thoại, nghe lại, rồi
 * gửi. Tin thoại đi riêng, không kèm chữ và ảnh ở form. Tải theo nhu cầu nên không nằm trong gói mở trang (F05 T039).
 */
export function CitizenVoice({
  who,
  phone,
  notIncluded,
  recording,
  onPick,
  busy,
  alone,
  onSent,
  onClose,
}: {
  who: SenderKind;
  phone: string;
  /** Phần đã nhập ở form mà tin thoại không mang theo, ví dụ "ảnh và vị trí". */
  notIncluded: string | null;
  /** Bản ghi âm do form giữ, để gửi phần chữ trước thì bản ghi không mất theo. */
  recording: VoiceRecording | null;
  onPick: (recording: VoiceRecording | null) => void;
  /** Đang gửi phần chữ hay tin thoại. */
  busy: false | "chu" | "thoai";
  /** Chạy một lượt gửi khi không có lượt nào khác đang chạy. */
  alone: (task: () => Promise<void>) => Promise<void>;
  onSent: (ticket: VoiceTicket) => void;
  onClose: () => void;
}) {
  const [problem, setProblem] = useState<string | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  // Địa chỉ tạm sống cùng khối này; tạo khi vẽ thì không thu hồi được
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!recording) return;
    const next = URL.createObjectURL(recording.file);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [recording]);
  /* eslint-enable react-hooks/set-state-in-effect */

  const pick = (file: File | undefined) => {
    if (!file) return;
    const bad = voiceFileProblemVi(file);
    setProblem(bad);
    onPick(bad ? null : { file, key: newId() });
  };
  const submit = () =>
    alone(async () => {
      if (!recording) return;
      setProblem(null);
      try {
        onSent(await sendVoiceNote(recording.file, { who, phone: phone.trim(), key: recording.key }));
      } catch (err) {
        setProblem(voiceSendErrorVi(err));
      }
    });

  return (
    <section aria-label="Gửi tin thoại" className="paper space-y-3 rounded-frame px-4 py-4">
      <div className="flex items-start justify-between gap-3">
        <p className="text-ui-md font-semibold">Nói rõ: ai gặp nạn, ở đâu, mấy người, nguy hiểm gì.</p>
        <button
          type="button"
          onClick={onClose}
          disabled={!!busy}
          aria-label="Đóng phần tin thoại"
          className="-mt-1.5 -mr-1.5 grid size-10 shrink-0 place-items-center rounded-full hover:bg-secondary disabled:opacity-60"
        >
          <XIcon className="size-5" aria-hidden />
        </button>
      </div>
      <label className="chrome-surface flex min-h-12 w-full cursor-pointer items-center justify-center gap-2 rounded-full px-4 text-ui-md font-semibold hover:bg-secondary has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-focus-ring has-disabled:opacity-60">
        <MicIcon className="size-5" aria-hidden />
        {recording ? "Chọn bản khác" : "Ghi âm hoặc chọn bản ghi"}
        <input
          type="file"
          accept="audio/*,.amr,.m4a,.ogg,.opus,.3gp"
          disabled={!!busy}
          onChange={(e) => {
            pick(e.target.files?.[0]);
            e.target.value = "";
          }}
          className="sr-only"
        />
      </label>
      {recording && url && (
        <>
          <audio controls src={url} aria-label="Nghe lại tin thoại trước khi gửi" className="w-full" />
          <button
            type="button"
            onClick={submit}
            disabled={!!busy}
            className="flex h-12 w-full items-center justify-center gap-2 rounded-full border border-primary text-ui-md font-semibold text-primary hover:bg-select disabled:opacity-60"
          >
            {busy === "thoai" ? <Loader2Icon className="size-5 animate-spin" aria-hidden /> : <SendIcon className="size-5" aria-hidden />}
            {problem ? "Gửi lại tin thoại" : "Gửi tin thoại"}
          </button>
        </>
      )}
      {problem && (
        <p role="alert" className="rounded-control border border-p1 bg-p1-soft px-4 py-3 text-ui-md text-p1-ink">
          {problem}
        </p>
      )}
      <p className="text-ui-base text-ink-soft">
        {notIncluded
          ? `Tin thoại đi riêng, chưa kèm ${notIncluded} ở trên. Gửi xong hãy gửi tiếp phần đó.`
          : "Cán bộ xã sẽ nghe tin này. Số điện thoại bạn ghi ở trên được gửi kèm."}
      </p>
    </section>
  );
}
