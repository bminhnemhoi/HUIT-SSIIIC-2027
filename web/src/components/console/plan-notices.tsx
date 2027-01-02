import { TriangleAlertIcon } from "lucide-react";
import { useEffect, useRef } from "react";
import { SourceLabel } from "@/components/design/labels";
import { Button } from "@/components/ui/button";
import type { DispatchPlan } from "@/lib/api/types";
import type { PlanChange } from "@/lib/plan-change";

/**
 * Phương án đã khác lúc người chỉ huy mở xem (F14, máy chủ trả 409 khi `seen_version` cũ). Nêu đúng phần đã đổi và
 * giữ nút duyệt khóa cho tới khi người chỉ huy bấm đã xem; màn hình không bao giờ tự gửi lại quyết định cũ.
 */
export function PlanChangedNotice({
  changes,
  nameOf,
  reloading,
  sinceProposed,
  onSeen,
}: {
  changes: PlanChange[];
  nameOf: (incidentId: string) => string;
  reloading: boolean;
  /** Đổi trước khi người này mở màn: mốc so là lúc lập phương án. */
  sinceProposed: boolean;
  onSeen: () => void;
}) {
  const box = useRef<HTMLElement>(null);
  // Nút duyệt nằm cuối tờ lệnh, thông báo nằm đầu tờ: đưa người đọc tới chỗ phải xem lại. Đang gõ ghi chú thì để yên con trỏ,
  // dòng cạnh nút duyệt đã nói phương án vừa đổi.
  useEffect(() => {
    if (document.activeElement?.matches("input, textarea, select")) return;
    box.current?.scrollIntoView({ block: "nearest" });
    box.current?.focus({ preventScroll: true });
  }, []);
  return (
    <section
      ref={box}
      tabIndex={-1}
      role="alert"
      aria-label="Phương án vừa đổi"
      className="mx-6 mt-3 rounded-control border border-rule-strong bg-secondary px-3 py-3 text-ui-sm outline-none"
    >
      <h3 className="flex items-start gap-2 font-semibold">
        <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
        {sinceProposed ? "Phương án đã đổi từ lúc máy lập" : "Phương án đã đổi từ lúc bạn xem"}
      </h3>
      {changes.length > 0 ? (
        <ul aria-label="Phần đã đổi" className="mt-2 space-y-1">
          {changes.map((c) => (
            <li key={`${c.incidentId}-${c.text}`}>
              {c.incidentId ? (
                <>
                  <span className="font-semibold">{nameOf(c.incidentId)}:</span> {c.text}
                </>
              ) : (
                c.text
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-2">Máy chủ báo phương án đã khác nhưng màn hình không thấy phần nào đổi. Đọc lại từng lệnh.</p>
      )}
      <p className="mt-2 text-ink-soft">Chưa lệnh nào được giao. Xem lại các lệnh rồi mới duyệt được.</p>
      <Button variant="outline" className="mt-3 h-10 w-full" disabled={reloading} onClick={onSeen}>
        {reloading ? "Đang tải lại phương án…" : "Tôi đã xem lại phương án"}
      </Button>
    </section>
  );
}

/** Lời diễn giải của phương án (F14 T034): chỉ để đọc, lệnh và số phút lấy từ bảng lệnh bên dưới. */
export function PlanExplanation({ explanation }: { explanation: DispatchPlan["explanation"] }) {
  // Backend cũ không gửi trường này; phương án nằm từ trước khi có lời diễn giải thì là `null`.
  if (explanation === undefined) return null;
  return (
    <section aria-label="Vì sao ghép như vậy" className="px-6 pt-3 text-ui-sm">
      <h3 className="flex items-center gap-2 font-semibold">
        Vì sao ghép như vậy
        {explanation && <SourceLabel source={explanation.source} />}
      </h3>
      {explanation ? (
        <p className="mt-1 whitespace-pre-line text-ink-soft">{explanation.text_vi}</p>
      ) : (
        <p className="mt-1 text-ink-soft">Chưa viết được lời diễn giải. Các lệnh bên dưới vẫn đủ để xem và duyệt.</p>
      )}
    </section>
  );
}
