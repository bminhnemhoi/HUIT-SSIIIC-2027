"use client";

import type { RereadFlag } from "@/lib/api/types";
import { AUDIO_UI_VI, REREAD_STATUS_VI } from "@/lib/vocab";
import { formatRereadHeard, rereadFieldLabel } from "@/lib/voice-transcript";
import { Chip } from "./marks";

/**
 * Khối cờ "Đọc lại" gắn trên một tin (bản phiên âm tin thoại hoặc bản ghi cuộc gọi dạng văn bản, F20 T033).
 * Hiện chip "Đọc lại" cho cờ đang mở, tên trường tiếng Việt và các giá trị nghe được (ví dụ "5 → 6 (người gọi tự sửa)").
 */
export function RereadFlagsList({ flags }: { flags?: readonly RereadFlag[] | null }) {
  if (!flags || flags.length === 0) return null;
  return (
    <section
      aria-label={AUDIO_UI_VI.rereadSectionTitle}
      className="mt-2 rounded-control border border-review bg-review-soft/60 px-2.5 py-2 text-xs"
    >
      <ul className="space-y-1.5">
        {flags.map((flag, idx) => {
          const open = flag.status === "open";
          return (
            <li key={`${flag.field}-${flag.reason}-${idx}`} className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <Chip tone={open ? "warn" : "ok"}>{REREAD_STATUS_VI[flag.status] ?? flag.status}</Chip>
              <span className="font-semibold text-ink">{rereadFieldLabel(flag.field)}:</span>
              <span className="text-ink" lang="vi">
                {formatRereadHeard(flag)}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/**
 * 4 câu hỏi cố định khi gọi lại với sự vụ có cờ vị trí đang mở (F20 T033, AC-F20-15).
 */
export function CallbackQuestionsCard({ questions }: { questions: readonly string[] }) {
  if (questions.length === 0) return null;
  return (
    <section
      aria-label={AUDIO_UI_VI.callbackQuestionsTitle}
      className="rounded-control border border-review bg-review-soft px-3 py-2.5 text-ui-sm"
    >
      <h3 className="font-semibold text-review-ink">{AUDIO_UI_VI.callbackQuestionsTitle}</h3>
      <ol className="mt-1.5 list-decimal space-y-1 pl-4 text-ink">
        {questions.map((q) => (
          <li key={q} lang="vi">
            {q}
          </li>
        ))}
      </ol>
    </section>
  );
}
