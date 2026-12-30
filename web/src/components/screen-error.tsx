"use client";

import { Button } from "@/components/ui/button";

/**
 * Màn thay chỗ khi mã giao diện hỏng giữa chừng (các tệp `error.tsx`). Không có nó thì Next hiện một trang trắng tiếng Anh.
 * Tải lại cả trang chứ không vẽ lại tại chỗ: dữ liệu làm hỏng màn vẫn nằm trong bộ nhớ đệm.
 */
export function ScreenError({ error, children }: { error: Error; children: React.ReactNode }) {
  return (
    <main role="alert" className="mx-auto max-w-[36rem] space-y-3 px-4 py-12">
      <h1 className="font-display text-ui-2xl leading-tight">Trang này vừa gặp lỗi</h1>
      <div className="text-ink">{children}</div>
      <Button size="lg" onClick={() => window.location.reload()}>
        Tải lại trang
      </Button>
      <details className="text-ui-sm text-ink-soft">
        <summary className="cursor-pointer">Chi tiết cho người kỹ thuật</summary>
        <p className="mt-1 break-words font-mono">{error.message}</p>
      </details>
    </main>
  );
}
