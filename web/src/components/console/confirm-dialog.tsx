"use client";

import { Loader2Icon } from "lucide-react";
import { useState, type MouseEvent, type ReactNode } from "react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import type { describeError } from "@/lib/api/client";
import { ErrorNotice } from "./error-notice";

interface Props {
  /** Nút mở hộp thoại: đúng một phần tử, nhận thuộc tính qua `asChild`. */
  trigger: ReactNode;
  title: string;
  /** Nhắc lại đúng đối tượng sẽ bị tác động (mã phiếu, số người, phạm vi dữ liệu) và hậu quả. */
  children: ReactNode;
  confirmLabel: string;
  cancelLabel?: string;
  confirmClassName?: string;
  /** Hộp thoại giữ mở cho tới khi lời hứa xong; lỗi hiện ngay trong hộp thoại, đóng lại thì thử lại được. */
  onConfirm: () => Promise<unknown>;
  describe?: typeof describeError;
}

/**
 * Xác nhận trước một thao tác không đảo ngược được. Radix AlertDialog: bẫy focus, Esc để đóng, focus đầu tiên
 * nằm ở nút "Quay lại" nên bấm Enter vội không gây ra thao tác; bấm ra ngoài không đóng.
 */
export function ConfirmDialog({
  trigger,
  title,
  children,
  confirmLabel,
  cancelLabel = "Quay lại",
  confirmClassName,
  onConfirm,
  describe,
}: Props) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const onOpenChange = (next: boolean) => {
    if (busy) return;
    setOpen(next);
    if (next) setError(null);
  };
  const confirm = async (e: MouseEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onConfirm();
      setOpen(false);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogTrigger asChild>{trigger}</AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div className="space-y-2">{children}</div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <ErrorNotice error={error} describe={describe} />
        <AlertDialogFooter>
          <AlertDialogCancel disabled={busy}>{cancelLabel}</AlertDialogCancel>
          <AlertDialogAction onClick={confirm} disabled={busy} aria-busy={busy} className={confirmClassName}>
            {busy && <Loader2Icon className="animate-spin" aria-hidden />}
            {confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
