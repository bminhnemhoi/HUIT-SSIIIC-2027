"use client";

import { Loader2Icon } from "lucide-react";
import { Dialog as DialogPrimitive } from "radix-ui";
import { useId, useState, type SubmitEvent } from "react";
import { toast } from "sonner";
import { ErrorNotice } from "@/components/console/error-notice";
import { SimulatedLabel } from "@/components/design/labels";
import { ApiError } from "@/lib/api/client";
import { useChangeMode, useMode } from "@/lib/api/gd1-queries";
import {
  MODE_REASON_MAX,
  MODE_REASON_MIN,
  MODE_VI,
  OPERATING_MODES,
  canChangeMode,
  describeModeError,
  isLowering,
  modeChangeVi,
  type ModeState,
  type OperatingMode,
} from "@/lib/api/mode";
import { useIdentity } from "@/lib/identity";
import { REASON_PII_HINT } from "@/lib/permissions";

/** Lệnh đổi chế độ đang chờ xác nhận. `from` là chế độ người bấm nhìn thấy lúc mở hộp: backend so lại, lệch thì 409. */
export interface ModeChange {
  from: OperatingMode;
  to: OperatingMode;
}

/** Hệ quả của từng chế độ, nói theo việc của người trực. */
const MODE_EFFECT: Record<OperatingMode, string> = {
  ONLINE: "Được gọi mô hình đám mây; số điện thoại được che trước khi gửi.",
  DEGRADED: "Mạng chập chờn: tin ngắn gọi mô hình đám mây, tin dài đọc ngay trên máy này.",
  OFFLINE: "Không gọi ra ngoài. Mọi việc chạy trên máy này.",
};

const PANEL_BUTTON =
  "inline-flex h-10 w-full items-center justify-center rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring";
const QUIET =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-secondary px-4 font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring disabled:cursor-default disabled:text-ink-faint max-[860px]:min-h-11";
const SOLID =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-primary px-4 font-semibold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring disabled:cursor-default disabled:bg-secondary disabled:text-ink-faint max-[860px]:min-h-11";
const FIELD =
  "min-h-16 w-full rounded-control border border-input bg-background px-3 py-2 text-ui-md text-ink placeholder:text-ink-faint focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring";

/** "Hạ xuống Offline", "Nâng lên Trực tuyến": nút nói cả hướng lẫn kết quả. */
export function modeActionVi(from: OperatingMode, to: OperatingMode): string {
  return `${isLowering(from, to) ? "Hạ xuống" : "Nâng lên"} ${MODE_VI[to]}`;
}

/**
 * Công tắc chế độ vận hành (F19 US2, T017). Chỉ hiện lựa chọn mà vai đang dùng được đổi: người không có quyền thấy chế độ,
 * lý do và ai đổi được, không thấy nút khóa. Quyền thật do POL-013 ở backend quyết. Nghe `mode.changed` qua luồng SSE.
 */
export function ModeSwitch({ state, onPick }: { state: ModeState; onPick: (change: ModeChange) => void }) {
  const { role } = useIdentity();
  const options = OPERATING_MODES.filter((to) => canChangeMode(state, to, role));
  const canRaise = state.allowed.nang.includes(role);
  return (
    <div className="space-y-2">
      <p className="flex flex-wrap items-center gap-2 font-semibold text-ink">
        Chế độ vận hành: {MODE_VI[state.mode]}
        {state.simulated_outage && <SimulatedLabel>mô phỏng mất mạng</SimulatedLabel>}
      </p>
      <p className="text-ink-soft">{MODE_EFFECT[state.mode]}</p>
      <p className="text-ink-soft">{modeChangeVi(state)}</p>
      {state.mode_note && <p className="text-ink-soft">Lưu ý: {state.mode_note}.</p>}
      {state.upgrade_suggested && <p className="font-medium text-ok-ink">Mạng đã ổn định lại, có thể nâng chế độ.</p>}
      {options.length > 0 && (
        <div role="group" aria-label="Đổi chế độ vận hành" className="space-y-2">
          {options.map((to) => (
            <button key={to} type="button" className={PANEL_BUTTON} onClick={() => onPick({ from: state.mode, to })}>
              {modeActionVi(state.mode, to)}
            </button>
          ))}
        </div>
      )}
      {state.mode !== "ONLINE" && !canRaise && (
        <p className="text-ink-soft">Chỉ người chỉ huy hoặc quản trị được nâng chế độ.</p>
      )}
      {state.mode === "ONLINE" && options.length === 0 && (
        <p className="text-ink-soft">Vai của bạn chỉ xem được chế độ. Trực xã, chỉ huy hoặc quản trị hạ được.</p>
      )}
    </div>
  );
}

/** Hộp xác nhận đổi chế độ, có ô lý do bắt buộc (lý do vào nhật ký). 409 thì giữ lý do và đưa hộp về đúng chế độ đang chạy. */
export function ModeChangeDialog({
  change,
  onChange,
  returnFocus,
}: {
  change: ModeChange | null;
  onChange: (next: ModeChange | null) => void;
  returnFocus: () => void;
}) {
  const mode = useMode();
  const mutation = useChangeMode();
  const [reason, setReason] = useState("");
  const reasonId = useId();
  const hintId = useId();
  const busy = mutation.isPending;
  const ready = reason.trim().length >= MODE_REASON_MIN;

  const close = () => {
    if (busy) return;
    onChange(null);
    setReason("");
    mutation.reset();
  };
  const submit = (e: SubmitEvent) => {
    e.preventDefault();
    if (!change || !ready || busy) return;
    const { from, to } = change;
    mutation.mutate(
      { from_mode: from, to_mode: to, reason: reason.trim() },
      {
        onSuccess: () => {
          toast.success(`Đã chuyển sang ${MODE_VI[to]}`);
          onChange(null);
          setReason("");
        },
        onError: async (err) => {
          // Người khác đổi trước: giữ lý do, đưa hộp về đúng chế độ đang chạy; người bấm tự xác nhận lại.
          if (!(err instanceof ApiError) || err.status !== 409) return;
          const now = (await mode.refetch()).data?.mode;
          if (!now) return;
          if (now === to) {
            // Người kia đổi sang đúng chế độ này rồi: không còn gì để xác nhận.
            toast.info(`Người khác vừa chuyển sang ${MODE_VI[to]}`);
            mutation.reset();
            onChange(null);
            setReason("");
          } else onChange({ from: now, to });
        },
      },
    );
  };

  return (
    <DialogPrimitive.Root
      open={change != null}
      onOpenChange={(next) => {
        if (!next) close();
      }}
    >
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-overlay-scrim/45" />
        <DialogPrimitive.Content
          className="fixed top-1/2 left-1/2 z-50 grid w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 gap-4 rounded-control border border-rule-strong bg-panel p-5 shadow-float text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
          onPointerDownOutside={(e) => e.preventDefault()}
          onCloseAutoFocus={(e) => {
            e.preventDefault();
            returnFocus();
          }}
        >
          <div className="grid gap-1.5">
            <DialogPrimitive.Title className="text-ui-md font-semibold text-ink">
              {change && `Chuyển từ ${MODE_VI[change.from]} sang ${MODE_VI[change.to]}?`}
            </DialogPrimitive.Title>
            <DialogPrimitive.Description className="text-ui-sm text-ink-soft">
              {change && MODE_EFFECT[change.to]}
            </DialogPrimitive.Description>
          </div>
          <form onSubmit={submit} className="space-y-3">
            <div>
              <label htmlFor={reasonId} className="mb-2 block text-ui-sm font-medium text-ink-soft">
                Lý do (bắt buộc)
              </label>
              <textarea
                id={reasonId}
                value={reason}
                aria-describedby={hintId}
                required
                maxLength={MODE_REASON_MAX}
                rows={2}
                onChange={(e) => setReason(e.target.value)}
                className={FIELD}
              />
              <p id={hintId} className="mt-1 text-xs text-ink-soft">
                {REASON_PII_HINT}
              </p>
            </div>
            <ErrorNotice error={mutation.error} describe={(err) => describeModeError(err, change?.from)} />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={close} disabled={busy} className={QUIET}>
                Hủy
              </button>
              <button type="submit" disabled={busy || !ready} aria-busy={busy} className={SOLID}>
                {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
                {change && `Xác nhận chuyển sang ${MODE_VI[change.to]}`}
              </button>
            </div>
          </form>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
