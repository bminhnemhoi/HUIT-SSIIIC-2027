import { ShieldAlertIcon, TriangleAlertIcon } from "lucide-react";
import { ApiError, describeError } from "@/lib/api/client";

/**
 * Lỗi ngay dưới biểu mẫu: lá chắn chính sách (403) được nói rõ bằng lời của bộ luật. `describe` cho phép một
 * thao tác nói lỗi theo ngữ cảnh của nó (ví dụ 409 khi làm mới dữ liệu demo lúc đang phát lại).
 */
export function ErrorNotice({ error, describe = describeError }: { error: unknown; describe?: typeof describeError }) {
  if (!error) return null;
  const { title, lines } = describe(error);
  const policy = error instanceof ApiError && error.isPolicy;
  const Icon = policy ? ShieldAlertIcon : TriangleAlertIcon;
  return (
    <div
      role="alert"
      className="mt-2 rounded-md border border-p1/40 bg-p1-soft px-3 py-2 text-[0.8125rem] text-p1-ink"
    >
      <p className="flex items-center gap-1.5 font-semibold">
        <Icon className="size-4 shrink-0" aria-hidden />
        {title}
      </p>
      {lines.filter(Boolean).length > 0 && (
        <ul className="mt-1 space-y-0.5 pl-5.5 text-ink">
          {lines.filter(Boolean).map((l, i) => (
            <li key={i}>{l}</li>
          ))}
        </ul>
      )}
      {policy && <p className="mt-1 pl-5.5 text-xs text-ink-soft">Không có thay đổi nào được thực hiện. Lần chặn đã được ghi vào nhật ký.</p>}
    </div>
  );
}
