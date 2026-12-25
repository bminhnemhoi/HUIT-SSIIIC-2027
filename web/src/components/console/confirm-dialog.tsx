"use client";

import { Loader2Icon } from "lucide-react";
import { useEffect, useRef, useState, type MouseEvent, type ReactNode } from "react";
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

/** Một dòng chữ người dùng đã nhập ở form, hiện lại trong thân hộp xác nhận. */
export interface ConfirmEntered {
  label: string;
  value: string;
}

interface Props {
  /** Nút mở hộp thoại: đúng một phần tử, nhận thuộc tính qua `asChild`. Bỏ trống khi dùng `open` điều khiển từ ngoài. */
  trigger?: ReactNode;
  title: string;
  /** Nhắc lại đúng đối tượng sẽ bị tác động (mã phiếu, số người, phạm vi dữ liệu) và hậu quả. */
  children: ReactNode;
  /** Tên vai người chịu trách nhiệm (dùng `roleLabel`), hiện sau câu hậu quả. */
  owner?: string;
  /** Chữ người dùng đã nhập ở form, hiện lại trong thân hộp. Giá trị rỗng thì bỏ qua. */
  entered?: readonly ConfirmEntered[];
  confirmLabel: string;
  cancelLabel?: string;
  confirmClassName?: string;
  /** `destructive` cho việc khó đảo ngược (hạ P1, bác bỏ): nút xác nhận nền đỏ có chữ. */
  tone?: "default" | "destructive";
  /** Hộp thoại giữ mở cho tới khi lời hứa xong; lỗi hiện ngay trong hộp thoại, đóng lại thì thử lại được. */
  onConfirm: () => Promise<unknown>;
  describe?: typeof describeError;
  /** Mở/đóng do bên ngoài điều khiển (nút submit của form); bỏ trống thì hộp tự giữ như trước. */
  open?: boolean;
  onOpenChange?: (next: boolean) => void;
}

const DESTRUCTIVE = "bg-destructive text-on-solid hover:bg-destructive/90";

/**
 * Xác nhận trước một thao tác không đảo ngược được. Radix AlertDialog: bẫy focus, Esc để đóng, focus đầu tiên
 * nằm ở nút "Quay lại" nên bấm Enter vội không gây ra thao tác; bấm ra ngoài không đóng.
 */
export function ConfirmDialog({
  trigger,
  title,
  children,
  owner,
  entered,
  confirmLabel,
  cancelLabel = "Quay lại",
  confirmClassName,
  tone = "default",
  onConfirm,
  describe,
  open: controlledOpen,
  onOpenChange: onControlledChange,
}: Props) {
  const [innerOpen, setInnerOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const isOpen = controlledOpen ?? innerOpen;
  // Mở từ nút submit của form (không có trigger): nhớ phần tử đang có tiêu điểm lúc còn đóng để trả về khi đóng.
  const lastFocus = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (isOpen) return;
    const remember = () => {
      if (document.activeElement instanceof HTMLElement) lastFocus.current = document.activeElement;
    };
    remember();
    document.addEventListener("focusin", remember);
    return () => document.removeEventListener("focusin", remember);
  }, [isOpen]);

  const applyOpen = (next: boolean) => {
    if (controlledOpen === undefined) setInnerOpen(next);
    else onControlledChange?.(next);
  };
  const onOpenChange = (next: boolean) => {
    if (busy) return;
    applyOpen(next);
    if (next) setError(null);
  };
  const confirm = async (e: MouseEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onConfirm();
      applyOpen(false);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };
  const lines = (entered ?? []).filter((l) => l.value.trim().length > 0);

  return (
    <AlertDialog open={isOpen} onOpenChange={onOpenChange}>
      {trigger !== undefined && <AlertDialogTrigger asChild>{trigger}</AlertDialogTrigger>}
      <AlertDialogContent
        onCloseAutoFocus={(e) => {
          if (trigger !== undefined) return;
          e.preventDefault();
          lastFocus.current?.focus();
        }}
      >
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div className="space-y-2">
              {children}
              {lines.map((l) => (
                <p key={l.label} className="whitespace-pre-wrap">
                  {l.label}: {l.value}
                </p>
              ))}
              {owner && (
                <p className="text-ui-sm text-ink-soft">
                  Người chịu trách nhiệm: <span className="font-medium text-ink">{owner}</span>
                </p>
              )}
            </div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <ErrorNotice error={error} describe={describe} />
        <AlertDialogFooter>
          <AlertDialogCancel disabled={busy}>{cancelLabel}</AlertDialogCancel>
          <AlertDialogAction
            onClick={confirm}
            disabled={busy}
            aria-busy={busy}
            className={confirmClassName ?? (tone === "destructive" ? DESTRUCTIVE : undefined)}
          >
            {busy && <Loader2Icon className="animate-spin" aria-hidden />}
            {confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
