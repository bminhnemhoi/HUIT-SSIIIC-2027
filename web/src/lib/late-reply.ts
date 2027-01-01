import type { MutateOptions } from "@tanstack/react-query";
import { toast } from "sonner";
import { describeError } from "@/lib/api/client";

interface Sender<TData, TVars, TContext> {
  mutateAsync: (vars: TVars, options?: MutateOptions<TData, Error, TVars, TContext>) => Promise<TData>;
}

/**
 * Gửi một thao tác mà biểu mẫu của nó có thể rời màn trước khi có câu trả lời: người trực sang sự vụ khác, hoặc dữ liệu
 * mới về trước và gỡ biểu mẫu.
 *
 * - `confirm` (lời xác nhận) luôn chạy khi máy chủ đã nhận.
 * - `close` (xóa ô đang gõ, đóng biểu mẫu) chỉ chạy khi biểu mẫu còn trên màn, để không đóng nhầm biểu mẫu của sự vụ kế tiếp.
 * - Bị từ chối khi biểu mẫu đã rời màn thì báo lỗi nổi; còn trên màn thì biểu mẫu tự hiện lỗi như cũ.
 *
 * Lời hứa trả về bị từ chối theo lỗi của máy chủ, cho hộp xác nhận cần chờ kết quả.
 */
export async function sendAndWait<TData, TVars, TContext>(
  m: Sender<TData, TVars, TContext>,
  vars: TVars,
  { confirm, close }: { confirm: (data: TData) => void; close?: (data: TData) => void },
): Promise<void> {
  let onScreen = false;
  let data: TData;
  try {
    data = await m.mutateAsync(vars, {
      onSuccess: (d) => close?.(d),
      onError: () => {
        onScreen = true;
      },
    });
  } catch (err) {
    if (!onScreen) {
      const { title, lines } = describeError(err);
      toast.error(`Chưa ghi được: ${title}`, { description: lines.join(" ") || undefined });
    }
    throw err;
  }
  confirm(data);
}

/** Như `sendAndWait`, cho nơi gọi không cần chờ: lỗi đã được báo nên không ném ra nữa. */
export function send<TData, TVars, TContext>(...args: Parameters<typeof sendAndWait<TData, TVars, TContext>>): void {
  void sendAndWait(...args).catch(() => undefined);
}
