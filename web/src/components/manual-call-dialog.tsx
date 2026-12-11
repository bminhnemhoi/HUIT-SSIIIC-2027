"use client";

import { Loader2Icon } from "lucide-react";
import { useState, type FormEvent } from "react";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { describeError } from "@/lib/api/client";
import { useManualCall } from "@/lib/api/queries";
import type { TicketReceipt } from "@/lib/api/types";

/**
 * F05 T042 (AC-F05-20): cán bộ trực nhập tay một cuộc gọi vào cổng tiếp nhận (kênh hotline).
 * Mở bằng phím C ở bàn trực. Mã phiếu hiện thật to để đọc cho người gọi.
 */
export function ManualCallDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const call = useManualCall();
  const [text, setText] = useState("");
  const [phone, setPhone] = useState("");
  const [done, setDone] = useState<TicketReceipt | null>(null);

  const reset = () => {
    setText("");
    setPhone("");
    setDone(null);
    call.reset();
  };
  const close = (next: boolean) => {
    onOpenChange(next);
    if (!next) reset();
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim().length < 3) return;
    call.mutate({ text: text.trim(), phone: phone.trim() || null }, { onSuccess: (r) => setDone(r) });
  };
  const err = call.error ? describeError(call.error) : null;

  return (
    <AlertDialog open={open} onOpenChange={close}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Nhập cuộc gọi</AlertDialogTitle>
          <AlertDialogDescription>
            Ghi lại nội dung người gọi nói. Số điện thoại lưu riêng, không gửi cho mô hình AI.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {done ? (
          <div className="space-y-3">
            <p className="text-[0.9375rem] text-ink-soft">Đọc mã này cho người gọi:</p>
            <p data-testid="ticket-code" className="font-mono text-5xl font-bold tracking-[0.18em]">
              {done.ticket_code}
            </p>
            <p className="text-[0.9375rem] text-ink-soft">{done.ack_vi}</p>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={reset}
                className="h-11 flex-1 rounded-md border-2 border-ink bg-panel font-semibold hover:bg-secondary"
              >
                Nhập cuộc gọi khác
              </button>
              <AlertDialogCancel className="h-11 flex-1">Đóng</AlertDialogCancel>
            </div>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-3">
            <label htmlFor="call-text" className="block font-semibold">
              Nội dung cuộc gọi
            </label>
            <textarea
              id="call-text"
              required
              minLength={3}
              maxLength={2000}
              rows={5}
              value={text}
              onChange={(e) => setText(e.target.value)}
              className="w-full rounded-md border-2 border-input bg-panel px-3 py-2 text-[1rem]"
            />
            <label htmlFor="call-phone" className="block font-semibold">
              Số gọi lại (không bắt buộc)
            </label>
            <input
              id="call-phone"
              type="tel"
              inputMode="tel"
              maxLength={20}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="h-11 w-full rounded-md border-2 border-input bg-panel px-3"
            />
            {err && (
              <p role="alert" className="rounded-md border-2 border-p1 bg-p1-soft px-3 py-2 text-p1-ink">
                {err.title}
              </p>
            )}
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={call.isPending || text.trim().length < 3}
                className="flex h-11 flex-1 items-center justify-center gap-2 rounded-md bg-primary font-semibold text-primary-foreground disabled:opacity-60"
              >
                {call.isPending ? <Loader2Icon className="size-4 animate-spin" aria-hidden /> : null}
                Ghi cuộc gọi
              </button>
              <AlertDialogCancel className="h-11 flex-1">Hủy</AlertDialogCancel>
            </div>
          </form>
        )}
      </AlertDialogContent>
    </AlertDialog>
  );
}
