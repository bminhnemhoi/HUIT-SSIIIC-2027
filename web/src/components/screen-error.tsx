"use client";

/**
 * Màn thay chỗ khi mã giao diện hỏng giữa chừng (các tệp `error.tsx`). Không có nó thì Next hiện một trang trắng tiếng Anh.
 * Nút viết thẳng, không dùng `ui/button`: tệp này nằm trong mọi trang, gồm trang người dân phải mở nhanh trên mạng yếu.
 * Tải lại cả trang chứ không vẽ lại tại chỗ: dữ liệu làm hỏng màn vẫn nằm trong bộ nhớ đệm.
 */
export function ScreenError({ error, children }: { error: Error; children: React.ReactNode }) {
  return (
    <div role="alert" className="mx-auto max-w-[36rem] space-y-3 px-4 py-12">
      <h1 className="font-display text-ui-2xl leading-tight">Trang này vừa gặp lỗi</h1>
      <div className="text-ink">{children}</div>
      <button
        type="button"
        onClick={() => window.location.reload()}
        className="inline-flex min-h-11 items-center rounded-lg bg-primary px-4 font-medium text-primary-foreground hover:bg-primary/80 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
      >
        Tải lại trang
      </button>
      <details className="text-ui-sm text-ink-soft">
        <summary className="cursor-pointer">Chi tiết cho người kỹ thuật</summary>
        <p className="mt-1 break-words font-mono">{error.message}</p>
      </details>
    </div>
  );
}
