"use client";

import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useReturnToQueue } from "@/lib/api/gd1-queries";
import { ErrorNotice } from "./error-notice";
import { ReasonField, Submit } from "./incident-actions";

/** Trả sự vụ ESCALATED về hàng chờ xã (F13 T042): chỉ người chỉ huy, bắt buộc ghi lý do. */
export function ReturnQueueForm({ id, done }: { id: string; done: () => void }) {
  const m = useReturnToQueue();
  const [reason, setReason] = useState("");
  const valid = reason.trim().length >= 3;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    // Ghi xong thì biểu mẫu này rời màn hình trước khi `mutate` kịp gọi `onSuccess`: gắn câu báo vào lời hứa.
    void m.mutateAsync({ id, reason: reason.trim() }).then(
      () => {
        toast.success("Đã trả về hàng chờ xã");
        setReason("");
        done();
      },
      () => undefined,
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <ReasonField id="rq-reason" label="Lý do (bắt buộc)" value={reason} onChange={setReason} />
      <div className="flex justify-end">
        <Submit pending={m.isPending} disabled={!valid}>
          Trả về hàng chờ
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
