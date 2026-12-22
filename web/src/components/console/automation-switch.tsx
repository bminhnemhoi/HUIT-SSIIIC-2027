"use client";

import { cn } from "@/lib/utils";
import { Loader2Icon } from "lucide-react";
import { Dialog as DialogPrimitive, Popover as PopoverPrimitive } from "radix-ui";
import { useId, useRef, useState, type ReactNode, type SubmitEvent } from "react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api/client";
import { AUTOMATION_RESUME_ROLES, AUTOMATION_STOP_ROLES } from "@/lib/api/gd1";
import {
  useAutomation,
  useBlindMode,
  useChangeMode,
  useMode,
  useResumeAutomation,
  useSetBlindMode,
  useStopAutomation,
} from "@/lib/api/gd1-queries";
import {
  MODE_REASON_MAX,
  MODE_REASON_MIN,
  MODE_VI,
  OPERATING_MODES,
  canChangeMode,
  describeModeError,
  type OperatingMode,
} from "@/lib/api/mode";
import { fmtTime } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { REASON_PII_HINT } from "@/lib/permissions";
import { ErrorNotice } from "./error-notice";

type Confirm =
  | { kind: "stop" | "resume" | "blind-on" | "blind-off" }
  /** `from` là chế độ người bấm nhìn thấy lúc mở hộp: backend so lại, lệch thì 409. */
  | { kind: "mode"; from: OperatingMode; to: OperatingMode };

interface Copy {
  title: string;
  consequence: string;
  confirm: string;
  toast: string;
}

/** Hệ quả của từng chế độ, nói theo việc của người trực. */
const MODE_EFFECT: Record<OperatingMode, string> = {
  ONLINE: "Được gọi mô hình đám mây; số điện thoại được che trước khi gửi.",
  DEGRADED: "Mạng chập chờn: tin ngắn gọi mô hình đám mây, tin dài đọc ngay trên máy này.",
  OFFLINE: "Không gọi ra ngoài. Mọi việc chạy trên máy này.",
};

/** Chữ của hộp xác nhận cho từng lệnh: dừng là hướng an toàn, bật lại chỉ người chỉ huy. */
const DIALOG: Record<Exclude<Confirm["kind"], "mode">, Copy> = {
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
  "blind-on": {
    title: "Bật đánh giá độc lập?",
    consequence: "Với sự vụ mới, người trực tự chọn mức trước rồi mới thấy đề xuất của máy. Sự vụ đang có không đổi.",
    confirm: "Xác nhận bật",
    toast: "Đã bật đánh giá độc lập",
  },
  "blind-off": {
    title: "Tắt đánh giá độc lập?",
    consequence: "Đề xuất của máy hiện ngay trên mọi sự vụ.",
    confirm: "Xác nhận tắt",
    toast: "Đã tắt đánh giá độc lập",
  },
};

function copyOf(c: Confirm): Copy {
  if (c.kind !== "mode") return DIALOG[c.kind];
  const to = MODE_VI[c.to];
  return {
    title: `Chuyển từ ${MODE_VI[c.from]} sang ${to}?`,
    consequence: MODE_EFFECT[c.to],
    confirm: `Xác nhận chuyển sang ${to}`,
    toast: `Đã chuyển sang ${to}`,
  };
}

/** Nút trong bảng điều khiển: nền bg-secondary, không tím (nút tím chỉ dành cho bước xác nhận). */
const PANEL_BUTTON =
  "inline-flex h-10 w-full items-center justify-center rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring";
const QUIET =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-secondary px-4 font-semibold text-ink transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring disabled:cursor-default disabled:text-ink-faint";
const SOLID =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-primary px-4 font-semibold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring disabled:cursor-default disabled:bg-secondary disabled:text-ink-faint max-[860px]:min-h-11";
const FIELD =
  "min-h-16 w-full rounded-control border border-input bg-background px-3 py-2 text-ui-md text-ink placeholder:text-ink-faint focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring";
const LABEL = "mb-2 block text-ui-sm font-medium text-ink-soft";

/**
 * Bảng điều khiển của ca trực: dừng tự động hóa (F13 US6, T039), chế độ vận hành (F19) và đánh giá độc lập (F13).
 * `children` là nội dung ô chế độ ở dải trạng thái. Bấm vào mở bảng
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
  const mode = useMode();
  const changeMode = useChangeMode();
  const blind = useBlindMode();
  const setBlind = useSetBlindMode();
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState<Confirm | null>(null);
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
  const active =
    confirm == null
      ? null
      : confirm.kind === "stop"
        ? stop
        : confirm.kind === "resume"
          ? resume
          : confirm.kind === "mode"
            ? changeMode
            : setBlind;
  const busy = active?.isPending ?? false;
  const error = active?.error ?? null;
  const copy = confirm ? copyOf(confirm) : null;
  const minReason = confirm?.kind === "mode" ? MODE_REASON_MIN : 1;
  // Lần đọc lại lỗi (kể cả 404 ở backend cũ) mà chưa từng có dữ liệu thì phần đó không hiện, không báo lỗi.
  const modeState = mode.data;
  const blindState = blind.data;
  const canSetBlind = identity.role === "chi_huy";

  const resetMutations = () => {
    stop.reset();
    resume.reset();
    changeMode.reset();
    setBlind.reset();
  };
  const closeDialog = () => {
    if (busy) return;
    setConfirm(null);
    setReason("");
    resetMutations();
  };
  const openDialog = (next: Confirm) => {
    resetMutations();
    setReason("");
    toDialogRef.current = true;
    setOpen(false);
    setConfirm(next);
  };
  const submit = (e: SubmitEvent) => {
    e.preventDefault();
    const text = reason.trim();
    if (!confirm || text.length < minReason || busy) return;
    const done = copyOf(confirm).toast;
    const onSuccess = () => {
      toast.success(done);
      setConfirm(null);
      setReason("");
    };
    if (confirm.kind === "stop") stop.mutate(text, { onSuccess });
    else if (confirm.kind === "resume") resume.mutate(text, { onSuccess });
    else if (confirm.kind === "mode") {
      const { from, to } = confirm;
      changeMode.mutate(
        { from_mode: from, to_mode: to, reason: text },
        {
          onSuccess,
          onError: async (err) => {
            // Người khác đổi trước: giữ lý do, đưa hộp về đúng chế độ đang chạy; người bấm tự xác nhận lại.
            if (!(err instanceof ApiError) || err.status !== 409) return;
            const now = (await mode.refetch()).data?.mode;
            if (now) setConfirm((c) => (c?.kind === "mode" ? { ...c, from: now } : c));
          },
        },
      );
    } else setBlind.mutate({ on: confirm.kind === "blind-on", reason: text }, { onSuccess });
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
              "inline-flex h-full items-center gap-2 px-2 pl-3 text-ui-sm whitespace-nowrap transition-colors hover:bg-secondary focus-visible:bg-secondary focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-focus-ring",
              className,
            )}
          >
            {children}
          </button>
        </PopoverPrimitive.Trigger>
        <PopoverPrimitive.Portal>
          <PopoverPrimitive.Content
            aria-label="Điều khiển ca trực"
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
            className="z-50 max-h-(--radix-popover-content-available-height) w-80 max-w-[calc(100vw-1rem)] overflow-y-auto rounded-control border border-rule bg-panel p-4 shadow-float text-ui-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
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
                <button type="button" onClick={() => openDialog({ kind: "resume" })} className={PANEL_BUTTON}>
                  Bật lại tự động hóa
                </button>
              )}
              {data && stopped && !canResume && <p className="text-ink-soft">Chỉ người chỉ huy được bật lại.</p>}
              {data && !stopped && canStop && (
                <button type="button" onClick={() => openDialog({ kind: "stop" })} className={PANEL_BUTTON}>
                  Dừng tự động hóa
                </button>
              )}
            </div>

            {modeState && (
              <div className="mt-4 space-y-2 border-t border-rule pt-4">
                <p className="font-semibold text-ink">Chế độ vận hành</p>
                <div role="group" aria-label="Chế độ vận hành" className="flex">
                  {OPERATING_MODES.map((m) => {
                    const current = m === modeState.mode;
                    return (
                      <button
                        key={m}
                        type="button"
                        aria-pressed={current}
                        disabled={!current && !canChangeMode(modeState, m, identity.role)}
                        onClick={() => {
                          if (!current) openDialog({ kind: "mode", from: modeState.mode, to: m });
                        }}
                        className={cn(
                          "h-10 flex-1 bg-secondary px-2 text-ui-sm font-semibold whitespace-nowrap text-ink transition-colors first:rounded-l-control last:rounded-r-control focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring",
                          current ? "bg-select" : "hover:bg-muted disabled:cursor-default disabled:bg-secondary disabled:text-ink-faint",
                        )}
                      >
                        {MODE_VI[m]}
                      </button>
                    );
                  })}
                </div>
                <p className="text-ink-soft">{MODE_EFFECT[modeState.mode]}</p>
                {modeState.mode_note && <p className="text-ink-soft">Lưu ý: {modeState.mode_note}.</p>}
                {modeState.upgrade_suggested && (
                  <p className="font-medium text-ok-ink">Mạng đã ổn định lại, có thể nâng chế độ.</p>
                )}
                {modeState.mode !== "ONLINE" && !modeState.allowed.nang.includes(identity.role) && (
                  <p className="text-ink-soft">Chỉ người chỉ huy hoặc quản trị được nâng chế độ.</p>
                )}
              </div>
            )}

            {blindState && (
              <div className="mt-4 space-y-2 border-t border-rule pt-4">
                <p className="font-semibold text-ink">Đánh giá độc lập: {blindState.on ? "đang bật" : "đang tắt"}</p>
                <p className="text-ink-soft">Người trực chọn mức trước, máy hiện sau. Chỉ áp cho sự vụ mới.</p>
                {blindState.source === "cau_hinh" ? (
                  <p className="text-ink-soft">Bật bằng cấu hình máy chủ nên không tắt được ở đây.</p>
                ) : canSetBlind ? (
                  <button
                    type="button"
                    onClick={() => openDialog({ kind: blindState.on ? "blind-off" : "blind-on" })}
                    className={PANEL_BUTTON}
                  >
                    {blindState.on ? "Tắt đánh giá độc lập" : "Bật đánh giá độc lập"}
                  </button>
                ) : (
                  <p className="text-ink-soft">Chỉ người chỉ huy được bật hoặc tắt.</p>
                )}
              </div>
            )}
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
            className="fixed top-1/2 left-1/2 z-50 grid w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 gap-4 rounded-control border border-rule-strong bg-panel p-5 shadow-float text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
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
                  maxLength={confirm?.kind === "mode" ? MODE_REASON_MAX : 500}
                  rows={2}
                  onChange={(e) => setReason(e.target.value)}
                  className={FIELD}
                />
                <p id={reasonHintId} className="mt-1 text-xs text-ink-soft">
                  {REASON_PII_HINT}
                </p>
              </div>
              <ErrorNotice
                error={error}
                describe={confirm?.kind === "mode" ? (err) => describeModeError(err, confirm.from) : undefined}
              />
              <div className="flex justify-end gap-2">
                <button type="button" onClick={closeDialog} disabled={busy} className={QUIET}>
                  Hủy
                </button>
                <button type="submit" disabled={busy || reason.trim().length < minReason} aria-busy={busy} className={SOLID}>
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
