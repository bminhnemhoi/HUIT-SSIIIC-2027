"use client";

import { useEffect, useRef, useState } from "react";
import { Volume2Icon } from "lucide-react";
import { ApiError, fetchAudioBlob, useSessionCookies, type Identity } from "@/lib/api/client";
import type { TranscriptView } from "@/lib/api/types";
import { useFieldSession, useIdentity } from "@/lib/identity";
import { AUDIO_UI_VI, SPEAKER_VI } from "@/lib/vocab";
import { audioPlaybackState, formatConfidencePct, formatSegmentTime } from "@/lib/voice-transcript";
import { SourceLabel } from "./marks";

/**
 * Nút tải và trình phát âm thanh gốc (được gắn `key` theo `msgId:role:audioAvailable`).
 * Khi đổi vai, đổi tin hoặc đóng phiếu, React hủy mount để thu hồi object URL và hủy tải đang chạy.
 */
function AudioPlayerControl({ msgId, identity }: { msgId: string; identity: Identity }) {
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  async function handleLoadAudio() {
    if (loading) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setError(null);
    try {
      const blob = await fetchAudioBlob(msgId, identity, controller.signal);
      if (controller.signal.aborted) return;
      const nextUrl = URL.createObjectURL(blob);
      setAudioUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return nextUrl;
      });
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiError ? err.detail : err instanceof Error ? err.message : "Không tải được âm thanh gốc");
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  return (
    <div className="space-y-1.5">
      {!audioUrl ? (
        <button
          type="button"
          onClick={handleLoadAudio}
          disabled={loading}
          aria-busy={loading}
          className="inline-flex h-7 items-center gap-1.5 rounded-control border border-rule bg-panel px-2.5 text-xs font-medium text-ink transition-colors hover:bg-secondary disabled:opacity-50"
        >
          <Volume2Icon className="size-3.5" aria-hidden />
          {loading ? AUDIO_UI_VI.loadingAudio : AUDIO_UI_VI.listenButton}
        </button>
      ) : (
        <audio
          controls
          preload="none"
          src={audioUrl}
          aria-label={AUDIO_UI_VI.audioPlayerLabel}
          className="h-8 w-full"
        />
      )}
      {error && (
        <p role="alert" className="text-p1-ink">
          {error}
        </p>
      )}
    </div>
  );
}

/**
 * Khối bản phiên âm theo đoạn và trình nghe âm thanh gốc có kiểm vai (F20 T024, AC-F20-09, AC-F20-21).
 *
 * - Hiện từng đoạn kèm mốc giờ, người nói và độ tin cậy, cùng nhãn nguồn (`live` / `cached`).
 * - Chỉ `truc_xa` và `chi_huy` thấy nút nghe và tải âm thanh qua `fetchAudioBlob` (header vai, `no-store`).
 * - `doi_truong` và `quan_tri` thấy thông báo từ chối, không gọi đường âm thanh.
 */
export function TranscriptBlock({ msgId, transcript }: { msgId: string; transcript: TranscriptView }) {
  const demo = useIdentity();
  const session = useFieldSession();
  const identity = useSessionCookies
    ? session.isSuccess ? { actorId: session.data.user_id, role: session.data.role } : null
    : demo;
  const playback = audioPlaybackState({ role: identity?.role, audioAvailable: transcript.audio_available });

  return (
    <section
      aria-label={AUDIO_UI_VI.sectionTitle}
      className="mt-2 rounded-control border border-rule bg-panel/70 px-2.5 py-2 text-xs"
    >
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="font-semibold text-ink">{AUDIO_UI_VI.sectionTitle}</span>
        <SourceLabel source={transcript.source} />
        {transcript.duration_s != null && (
          <span className="text-ink-soft tabular">{formatSegmentTime(transcript.duration_s)}</span>
        )}
        {transcript.synthetic && (
          <span className="rounded-full border border-rule px-1.5 py-0.5 text-[11px] text-ink-soft">
            {AUDIO_UI_VI.syntheticBadge}
          </span>
        )}
      </div>

      {transcript.placeholder ? (
        <p role="status" className="mt-1.5 text-review-ink">
          {AUDIO_UI_VI.placeholderNotice}
        </p>
      ) : (
        <ol aria-label="Các đoạn bản phiên âm" className="mt-1.5 space-y-1">
          {transcript.segments.map((seg, idx) => (
            <li key={`${idx}-${seg.start_s}`} className="flex items-baseline gap-2 leading-snug">
              <span className="shrink-0 font-mono text-[11px] text-ink-faint tabular">
                {formatSegmentTime(seg.start_s)}
              </span>
              <span className="shrink-0 font-medium text-ink-soft">{SPEAKER_VI[seg.speaker] ?? seg.speaker}:</span>
              <span className={seg.unclear || !seg.text.trim() ? "italic text-ink-faint" : "text-ink"} lang="vi">
                {seg.unclear || !seg.text.trim() ? AUDIO_UI_VI.unclearSegment : seg.text}
              </span>
              <span
                className="ml-auto shrink-0 font-mono text-[11px] text-ink-soft tabular"
                aria-label={`Độ tin cậy ${formatConfidencePct(seg.confidence)}`}
              >
                {formatConfidencePct(seg.confidence)}
              </span>
            </li>
          ))}
        </ol>
      )}

      <div className="mt-2 border-t border-rule/70 pt-2">
        {playback.kind === "denied" && (
          <p role="status" className="text-ink-soft">
            {playback.message}
          </p>
        )}
        {playback.kind === "purged" && (
          <p role="status" className="text-ink-soft">
            {playback.message}
          </p>
        )}
        {identity && playback.kind === "allowed" && (
          <AudioPlayerControl
            key={`${msgId}:${identity.actorId}:${identity.role}:${session.data?.expires_at ?? "demo"}`}
            msgId={msgId}
            identity={identity}
          />
        )}
      </div>
    </section>
  );
}
