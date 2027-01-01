"use client";

import { Loader2Icon } from "lucide-react";
import { Dialog as DialogPrimitive } from "radix-ui";
import { useId, useState, type ReactNode, type SubmitEvent } from "react";
import { ErrorNotice } from "@/components/console/error-notice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { describeError } from "@/lib/api/client";

/**
 * Hộp nhập lại mật khẩu, dùng cho phiên hết hạn và cho lần duyệt điều động. Không đóng khi bấm ra ngoài; `onCancel` bỏ
 * trống thì Esc cũng không đóng (phiên đã hết, đóng hộp lại không làm được gì).
 */
export function PasswordDialog({
  title,
  description,
  who,
  submitLabel,
  onSubmit,
  describe,
  onCancel,
  secondary,
}: {
  title: string;
  description: string;
  who: string;
  submitLabel: string;
  onSubmit: (password: string) => Promise<unknown>;
  describe?: typeof describeError;
  onCancel?: () => void;
  secondary: ReactNode;
}) {
  const id = useId();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const submit = async (e: SubmitEvent) => {
    e.preventDefault();
    e.stopPropagation(); // hộp nằm trong cây React của biểu mẫu đang mở: đừng gửi luôn biểu mẫu đó
    if (busy || !password) return;
    setBusy(true);
    setError(null);
    try {
      await onSubmit(password);
    } catch (err) {
      setError(err);
      setPassword("");
      setBusy(false);
      document.getElementById(id)?.focus();
    }
  };

  return (
    <DialogPrimitive.Root open onOpenChange={(next) => !next && !busy && onCancel?.()}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-overlay-scrim/45" />
        <DialogPrimitive.Content
          onPointerDownOutside={(e) => e.preventDefault()}
          onInteractOutside={(e) => e.preventDefault()}
          className="fixed top-1/2 left-1/2 z-50 grid w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 gap-4 rounded-control border border-rule-strong bg-panel p-5 text-ink shadow-float focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
        >
          <div className="grid gap-1.5">
            <DialogPrimitive.Title className="text-ui-md font-semibold">{title}</DialogPrimitive.Title>
            <DialogPrimitive.Description className="text-ui-sm text-ink-soft">{description}</DialogPrimitive.Description>
          </div>
          <form onSubmit={submit} className="space-y-4">
            {/* Trình quản lý mật khẩu cần biết mật khẩu này của tài khoản nào. */}
            <input type="text" name="username" autoComplete="username" value={who} readOnly hidden />
            <div className="space-y-2">
              <Label htmlFor={id}>Mật khẩu của {who}</Label>
              <Input
                id={id}
                type="password"
                autoComplete="current-password"
                autoFocus
                required
                maxLength={256}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? `${id}-loi` : undefined}
                className="h-11 rounded-control"
              />
              <div id={`${id}-loi`}>
                <ErrorNotice error={error} describe={describe} />
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-end gap-2">
              {secondary}
              <Button type="submit" className="h-11 rounded-control px-4" disabled={busy || !password} aria-busy={busy}>
                {busy && <Loader2Icon className="animate-spin" aria-hidden />}
                {submitLabel}
              </Button>
            </div>
          </form>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
