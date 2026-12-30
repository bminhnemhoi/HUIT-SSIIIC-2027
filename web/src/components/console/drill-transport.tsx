"use client";

import { Loader2Icon, LockIcon, PauseIcon, PlayIcon, SquareIcon, StepForwardIcon } from "lucide-react";
import type { UseMutationResult } from "@tanstack/react-query";
import { useEffect } from "react";
import { Button } from "@/components/ui/button";
import type { ReplayStatus } from "@/lib/api/types";
import { describeReplayStartError } from "@/lib/api/commands";
import { describeReplayControlError } from "@/lib/api/replay";
import { useReplayControl } from "@/lib/api/queries-replay";
import type { DrillStage } from "@/lib/replay-state";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";

/**
 * Hàng nút của buổi phát (F04 T049). Bốn nút luôn đứng yên một chỗ và chỉ sáng khi bấm được: bấm đúp "Tạm dừng" không
 * rơi vào "Chạy tiếp", bấm đúp "Bắt đầu phát" rơi vào chính nút đó đã khóa. "Dừng hẳn" không phát tiếp lại được nên hỏi
 * lại; tạm dừng và chạy tiếp thì không. Nút tím duy nhất là việc hợp lý tiếp theo.
 */
export function DrillTransport({
  stage,
  status,
  canControl,
  canStart,
  starting,
  startError,
  stop,
  why,
}: {
  stage: DrillStage;
  status: ReplayStatus | undefined;
  /** Vai được bắt đầu, tạm dừng, chạy tiếp và tua. Dừng hẳn thì vai nào cũng được. */
  canControl: boolean;
  canStart: boolean;
  starting: boolean;
  startError: unknown;
  stop: UseMutationResult<ReplayStatus, Error, void, unknown>;
  /** Vì sao chưa bắt đầu được, hiện cạnh nút và đọc cùng nút. */
  why: string | null;
}) {
  const control = useReplayControl();
  const running = stage === "dang_phat" || stage === "tam_dung";
  const paused = stage === "tam_dung";
  // Hết lượt phát thì quên lỗi của lệnh điều khiển cũ, để lượt sau không mở ra với một câu lỗi đã lỗi thời.
  const resetControl = control.reset;
  useEffect(() => {
    if (!running) resetControl();
  }, [running, resetControl]);
  return (
    <section aria-label="Nút điều khiển buổi phát" className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <Button
          type="submit"
          variant={running || stage === "chua_dung_xong" ? "outline" : "default"}
          className="h-12 px-5"
          disabled={!canStart || starting}
          aria-describedby={why ? "replay-start-why" : undefined}
        >
          {starting ? <Loader2Icon className="animate-spin" aria-hidden /> : <PlayIcon aria-hidden />}
          Bắt đầu phát
        </Button>
        <Button
          type="button"
          variant="outline"
          className="h-12 px-5"
          disabled={!canControl || stage !== "dang_phat" || control.isPending}
          onClick={() => control.mutate("pause")}
        >
          <PauseIcon aria-hidden /> Tạm dừng
        </Button>
        <Button
          type="button"
          variant={paused ? "default" : "outline"}
          className="h-12 px-5"
          disabled={!canControl || !paused || control.isPending}
          onClick={() => control.mutate("resume")}
        >
          <StepForwardIcon aria-hidden /> Chạy tiếp
        </Button>
        <ConfirmDialog
          title="Dừng hẳn buổi phát?"
          confirmLabel="Dừng hẳn"
          onConfirm={() => stop.mutateAsync()}
          trigger={
            <Button type="button" variant="outline" className="h-12 px-5" disabled={!running || stop.isPending}>
              <SquareIcon aria-hidden /> Dừng hẳn
            </Button>
          }
        >
          <p>
            Mới phát {status?.sent ?? 0} trong {status?.total ?? 0} tin. Lượt này không phát tiếp được; muốn phát lại
            phải mở phiên mới.
          </p>
          <p>Chỉ cần nghỉ giữa chừng thì quay lại và chọn “Tạm dừng”.</p>
        </ConfirmDialog>
      </div>
      {why && (
        <p id="replay-start-why" className="flex max-w-[64ch] items-start gap-1.5 text-ui-sm text-ink-soft">
          {!canControl && <LockIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />}
          <span>{why}</span>
        </p>
      )}
      {startError ? (
        <ErrorNotice error={startError} describe={describeReplayStartError} />
      ) : (
        <ErrorNotice error={control.error} describe={describeReplayControlError} />
      )}
    </section>
  );
}
