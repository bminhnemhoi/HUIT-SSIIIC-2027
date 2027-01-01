"use client";

import { Loader2Icon } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/api/client";
import { useSendMessage } from "@/lib/api/queries";
import { newId } from "@/lib/new-id";

const INPUT =
  "w-full rounded-control border border-rule-strong bg-panel px-4 text-ui-lg text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring";

/**
 * Người dân hỏi, sửa hay xin xóa dữ liệu của mình (F28 T073), nằm dưới phần tra mã phiếu. Tin đi đúng cổng tiếp nhận như
 * mọi tin, mở đầu bằng "Phản ánh". Tin có lời kêu cứu vẫn được máy chủ đưa vào hàng cứu nạn, nên màn này hiện nguyên câu
 * máy chủ trả lời chứ không tự nói thay.
 */
export function CitizenDataRequest({ ticket }: { ticket: string | undefined }) {
  const send = useSendMessage();
  const [text, setText] = useState("");
  const [phone, setPhone] = useState("");
  const last = useRef({ content: "", key: "" });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (send.isPending || text.trim().length < 3) return;
    const body = {
      text: `Phản ánh${ticket ? ` về phiếu ${ticket}` : ""}: ${text.trim()}`,
      channel: "web" as const,
      sender_kind: "khong_ro" as const,
      phone: phone.trim() || null,
    };
    // Gửi lại y nguyên sau khi rớt mạng vẫn là đúng phản ánh đó; sửa chữ hay số rồi mới gửi thì là phản ánh khác.
    const content = JSON.stringify(body);
    if (last.current.content !== content) last.current = { content, key: newId() };
    send.mutate({ body, idempotencyKey: last.current.key });
  };
  return (
    <details className="border-t border-rule pt-4">
      <summary className="flex min-h-11 cursor-pointer items-center text-ui-md font-semibold">Phản ánh về dữ liệu của tôi</summary>
      {send.data ? (
        <p role="status" className="mt-2 rounded-control bg-ok-soft px-4 py-2.5 text-ui-md text-ok-ink">
          {send.data.ack_vi}
        </p>
      ) : (
        <form onSubmit={submit} className="mt-2 space-y-4">
          <p className="text-ui-base text-ink-soft">
            Bạn được xem, sửa hoặc xin xóa dữ liệu của mình. Đang gặp nạn thì dùng mục Gửi yêu cầu, đừng gửi ở đây.
          </p>
          <div className="space-y-1.5">
            <label htmlFor="pa-noi-dung" className="block text-ui-md font-semibold">
              Bạn muốn gì
            </label>
            <textarea
              id="pa-noi-dung"
              required
              minLength={3}
              maxLength={1000}
              rows={3}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Ví dụ: tôi muốn sửa tên thôn trong phiếu"
              className={`${INPUT} py-3 placeholder:text-ink-soft/80`}
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="pa-so" className="block text-ui-md font-semibold">
              Số để cán bộ trả lời <span className="font-normal text-ink-soft">(không bắt buộc)</span>
            </label>
            <input
              id="pa-so"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              maxLength={20}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className={`${INPUT} h-12`}
            />
          </div>
          {send.error && (
            <p role="alert" className="rounded-control border border-destructive px-4 py-3 text-ui-md">
              {send.error instanceof ApiError && send.error.status === 422
                ? "Nội dung chưa hợp lệ, hãy viết rõ hơn."
                : "Chưa gửi được. Nội dung của bạn vẫn còn, hãy bấm gửi lại."}
            </p>
          )}
          <button
            type="submit"
            disabled={send.isPending || text.trim().length < 3}
            className="chrome-surface flex h-12 w-full items-center justify-center gap-2 rounded-full text-ui-md font-semibold hover:bg-secondary disabled:opacity-60"
          >
            {send.isPending && <Loader2Icon className="size-5 animate-spin" aria-hidden />}
            Gửi phản ánh
          </button>
        </form>
      )}
    </details>
  );
}
