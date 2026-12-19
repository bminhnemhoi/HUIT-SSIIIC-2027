"use client";

import { cn } from "@/lib/utils";
import { Loader2Icon } from "lucide-react";
import { Dialog as DialogPrimitive, Popover as PopoverPrimitive } from "radix-ui";
import { useId, useRef, useState, type ReactNode, type SubmitEvent } from "react";
import { toast } from "sonner";
import { AUTOMATION_RESUME_ROLES, AUTOMATION_STOP_ROLES } from "@/lib/api/gd1";
import { useAutomation, useResumeAutomation, useStopAutomation } from "@/lib/api/gd1-queries";
import { fmtTime } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { REASON_PII_HINT } from "@/lib/permissions";
import { ErrorNotice } from "./error-notice";

type ConfirmKind = "stop" | "resume";

/** Chữ của hộp xác nhận cho từng lệnh: dừng là hướng an toàn, bật lại chỉ người chỉ huy. */
const DIALOG: Record<ConfirmKind, { title: string; consequence: string; confirm: string; toast: string }> = {
  stop: {
    title: "Dừng tự động hóa?",
    consequence: "Máy ngừng gộp tin, xếp mức và đề xuất; tin mới vẫn được nhận để người trực tự xử lý.",
    confirm: "Xác nhận dừng",
    toast: "Đã dừng tự động hóa",
  },
  resume: {
    title: "Bật lại tự động hóa?",
    consequence: "Máy sẽ gộp tin, xếp mức và đề xuất lại; mức người trực đã tự đặt được giữ nguyên.",
    confirm: "Xác nhận bật lại",
    toast: "Đã bật lại tự động hóa",
  },
};

/** Nút trong bảng điều khiển: nền bg-secondary, không tím (nút tím chỉ dành cho bước xác nhận). */
const PANEL_BUTTON =
  "inline-flex h-10 w-full items-center justify-center rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring";
const QUIET =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-secondary px-4 font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-default disabled:text-ink-faint";
const SOLID =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-primary px-4 font-semibold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-default disabled:bg-secondary disabled:text-ink-faint";
const FIELD =
  "min-h-16 w-full rounded-control border border-input bg-background px-3 py-2 text-ui-md text-ink outline-none placeholder:text-ink-faint focus-visible:border-primary";
const LABEL = "mb-2 block text-ui-sm font-medium text-ink-soft";

/**
 * Công tắc dừng tự động hóa (F13 US6, T039): `children` là nội dung ô chế độ ở dải trạng thái. Bấm vào mở bảng
 * điều khiển; dừng hoặc bật lại đều qua hộp xác nhận có ô lý do (lý do vào nhật ký). Bảng nổi trong portal để
 * khung dải trạng thái không cắt; hộp xác nhận dùng Dialog nên có `role="dialog"`.
 */
export function AutomationSwitch({
  children,
  hint,
  className,
}: {
  children: ReactNode;
  /** Nội dung gợi ý cũ của ô chế độ (chế độ vận hành, nguồn trích xuất, luồng trực tiếp). */
  hint: ReactNode;
  className?: string;
}) {
  const automation = useAutomation();
  const identity = useIdentity();
  const stop = useStopAutomation();
  const resume = useResumeAutomation();
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState<ConfirmKind | null>(null);
  const [reason, setReason] = useState("");
  const triggerRef = useRef<HTMLButtonElement>(null);
  const reasonId = useId();
  const reasonHintId = useId();
  /** Đang chuyển tiêu điểm từ bảng sang hộp xác nhận: bảng đừng giành lại tiêu điểm cho nút mở. */
  const toDialogRef = useRef(false);

  const data = automation.data;
  const stopped = data?.state === "DA_DUNG";
  const canStop = AUTOMATION_STOP_ROLES.includes(identity.role);
  const canResume = AUTOMATION_RESUME_ROLES.includes(identity.role);
  const busy = stop.isPending || resume.isPending;
  const error = confirm === "stop" ? stop.error : confirm === "resume" ? resume.error : null;
  const copy = confirm ? DIALOG[confirm] : null;

  const resetMutations = () => {
    stop.reset();
    resume.reset();
  };
  const closeDialog = () => {
    if (busy) return;
    setConfirm(null);
    setReason("");
    resetMutations();
  };
  const openDialog = (kind: ConfirmKind) => {
    resetMutations();
    setReason("");
    toDialogRef.current = true;
    setOpen(false);
    setConfirm(kind);
  };
  const submit = (e: SubmitEvent) => {
    e.preventDefault();
    const text = reason.trim();
    if (!confirm || !text || busy) return;
    const kind = confirm;
    const mutation = kind === "stop" ? stop : resume;
    mutation.mutate(text, {
      onSuccess: () => {
        toast.success(DIALOG[kind].toast);
        setConfirm(null);
        setReason("");
      },
    });
  };

  const sinceLine = (() => {
    if (!stopped || !data?.since) return null;
    const who = data.changed_by_role ? `, bởi ${roleLabel(data.changed_by_role)}` : "";
    return `Dừng lúc ${fmtTime(data.since)}${who}`;
  })();

  return (
    <>
      <PopoverPrimitive.Root open={open} onOpenChange={setOpen} modal={false}>
        <PopoverPrimitive.Trigger asChild>
          <button
            ref={triggerRef}
            type="button"
            aria-haspopup="dialog"
            aria-expanded={open}
            className={cn(
              "inline-flex h-full items-center gap-2 px-3 text-ui-sm whitespace-nowrap transition-colors hover:bg-secondary focus-visible:bg-secondary focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring",
              className,
            )}
          >
            {children}
          </button>
        </PopoverPrimitive.Trigger>
        <PopoverPrimitive.Portal>
          <PopoverPrimitive.Content
            aria-label="Tự động hóa"
            side="bottom"
            align="start"
            sideOffset={0}
            collisionPadding={8}
            onCloseAutoFocus={(e) => {
              if (toDialogRef.current) {
                toDialogRef.current = false;
                e.preventDefault();
              }
            }}
            className="z-50 w-80 rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink outline-none"
          >
            <div className="space-y-2">
              {!data ? (
                <>
                  <p className="font-semibold text-ink">Trạng thái tự động hóa</p>
                  <p className="text-ink-soft">Chưa đọc được trạng thái tự động hóa.</p>
                </>
              ) : stopped ? (
                <>
                  <p className="font-semibold text-ink">Tự động hóa đã dừng</p>
                  <p className="text-ink-soft">Tin vẫn nhận. Người trực tự xếp mức và xử lý.</p>
                  {sinceLine && <p className="text-ink-soft">{sinceLine}</p>}
                </>
              ) : (
                <>
                  <p className="font-semibold text-ink">Tự động hóa đang chạy</p>
                  <p className="text-ink-soft">
                    Máy đang gộp tin, xếp mức và đề xuất. Người chỉ huy vẫn duyệt từng lệnh.
                  </p>
                </>
              )}
              <div className="text-ui-sm text-ink-soft">{hint}</div>
              {data && stopped && canResume && (
                <button type="button" onClick={() => openDialog("resume")} className={PANEL_BUTTON}>
                  Bật lại tự động hóa
                </button>
              )}
              {data && stopped && !canResume && <p className="text-ink-soft">Chỉ người chỉ huy được bật lại.</p>}
              {data && !stopped && canStop && (
                <button type="button" onClick={() => openDialog("stop")} className={PANEL_BUTTON}>
                  Dừng tự động hóa
                </button>
              )}
            </div>
          </PopoverPrimitive.Content>
        </PopoverPrimitive.Portal>
      </PopoverPrimitive.Root>

      <DialogPrimitive.Root
        open={confirm != null}
        onOpenChange={(next) => {
          if (!next) closeDialog();
        }}
      >
        <DialogPrimitive.Portal>
          <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-overlay-scrim/45" />
          <DialogPrimitive.Content
            className="fixed top-1/2 left-1/2 z-50 grid w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 gap-4 rounded-control border border-rule-strong bg-panel p-5 text-ink outline-none"
            onCloseAutoFocus={(e) => {
              e.preventDefault();
              triggerRef.current?.focus();
            }}
          >
            <div className="grid gap-1.5">
              <DialogPrimitive.Title className="text-ui-md font-semibold text-ink">{copy?.title}</DialogPrimitive.Title>
              <DialogPrimitive.Description className="text-ui-sm text-ink-soft">
                {copy?.consequence}
              </DialogPrimitive.Description>
            </div>
            <form onSubmit={submit} className="space-y-3">
              <div>
                <label htmlFor={reasonId} className={LABEL}>
                  Lý do (bắt buộc)
                </label>
                <textarea
                  id={reasonId}
                  value={reason}
                  aria-describedby={reasonHintId}
                  required
                  maxLength={500}
                  rows={2}
                  onChange={(e) => setReason(e.target.value)}
                  className={FIELD}
                />
                <p id={reasonHintId} className="mt-1 text-xs text-ink-soft">
                  {REASON_PII_HINT}
                </p>
              </div>
              <ErrorNotice error={error} />
              <div className="flex justify-end gap-2">
                <button type="button" onClick={closeDialog} disabled={busy} className={QUIET}>
                  Hủy
                </button>
                <button type="submit" disabled={busy || reason.trim() === ""} aria-busy={busy} className={SOLID}>
                  {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
                  {copy?.confirm}
                </button>
              </div>
            </form>
          </DialogPrimitive.Content>
        </DialogPrimitive.Portal>
      </DialogPrimitive.Root>
    </>
  );
}
