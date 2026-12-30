"use client";

import { Loader2Icon, LockIcon, WifiIcon, WifiOffIcon } from "lucide-react";
import { toast } from "sonner";
import { SimulatedLabel } from "@/components/design/labels";
import { Button } from "@/components/ui/button";
import { ApiError, describeError } from "@/lib/api/client";
import { useMode } from "@/lib/api/gd1-queries";
import { MODE_VI } from "@/lib/api/mode";
import { useSimulateOutage } from "@/lib/api/queries-replay";
import { useIdentity } from "@/lib/identity";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";

function describeOutageError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) return { title: "Chưa mô phỏng được", lines: [err.detail] };
  return describeError(err);
}

/**
 * Mô phỏng mất mạng (F19 T022): máy coi như không còn mạng và tự hạ xuống Offline đúng đường như khi rút cáp. Mạng thật
 * không bị ngắt, nên mọi chỗ đều ghi "mô phỏng". Bật thì hỏi lại; kết thúc là hướng an toàn nên bấm một lần.
 */
export function OutageDrill() {
  const identity = useIdentity();
  const mode = useMode();
  const simulate = useSimulateOutage();
  const state = mode.data;
  if (!state) return null;
  const on = state.simulated_outage === true;
  const allowed = state.allowed.nang.includes(identity.role);
  const already = state.mode === "OFFLINE" && !on;
  const said = on
    ? state.mode === "OFFLINE"
      ? "Máy đang chạy Offline. Kết thúc mô phỏng thì máy đề nghị nâng lại khi mạng ổn định, người có quyền bấm mới nâng."
      : `Máy đang dò mạng và chưa thấy phản hồi. Sau vài lần dò lỗi liên tiếp, máy tự hạ từ ${MODE_VI[state.mode]} xuống Offline.`
    : already
      ? "Hệ thống đang ở Offline sẵn nên bật lên cũng không thấy máy tự hạ. Muốn diễn tập cảnh này thì nâng chế độ trước."
      : "Máy coi như mất mạng rồi tự hạ xuống Offline, như khi rút cáp. Mạng thật không bị ngắt.";

  return (
    <section aria-labelledby="outage-drill" className="space-y-3 border-t border-rule pt-5">
      <div>
        <h2 id="outage-drill" className="flex flex-wrap items-center gap-2 text-ui-md font-semibold">
          Mô phỏng mất mạng
          {on && <SimulatedLabel className="border-review text-review-ink">đang mô phỏng</SimulatedLabel>}
        </h2>
        <p role="status" className="mt-0.5 max-w-[72ch] text-ui-sm text-ink-soft">
          {said}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        {on ? (
          <Button
            type="button"
            variant="outline"
            className="h-10"
            disabled={!allowed || simulate.isPending}
            aria-describedby={allowed ? undefined : "outage-why"}
            onClick={() =>
              simulate.mutate(false, { onSuccess: () => toast.success("Đã kết thúc mô phỏng mất mạng") })
            }
          >
            {simulate.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <WifiIcon aria-hidden />}
            Kết thúc mô phỏng
          </Button>
        ) : (
          <ConfirmDialog
            title="Mô phỏng mất mạng?"
            confirmLabel="Bắt đầu mô phỏng"
            describe={describeOutageError}
            onConfirm={() =>
              simulate.mutateAsync(true).then(() => toast.success("Đang mô phỏng mất mạng", { description: "Mạng thật không bị ngắt." }))
            }
            trigger={
              <Button
                type="button"
                variant="outline"
                className="h-10"
                disabled={!allowed}
                aria-describedby={allowed ? undefined : "outage-why"}
              >
                <WifiOffIcon aria-hidden /> Mô phỏng mất mạng
              </Button>
            }
          >
            <p>
              {already
                ? "Hệ thống đang ở Offline sẵn, nên chế độ sẽ không đổi."
                : `Máy sẽ tự hạ từ ${MODE_VI[state.mode]} xuống Offline sau vài lần dò lỗi liên tiếp. Mọi màn hiện nhãn “mô phỏng”.`}
            </p>
            <p>Mạng thật không bị ngắt. Lần bật và tắt đều vào nhật ký.</p>
          </ConfirmDialog>
        )}
        {!allowed && (
          <p id="outage-why" className="flex items-start gap-1.5 text-xs text-ink-soft">
            <LockIcon className="mt-px size-3.5 shrink-0" aria-hidden />
            Chỉ người chỉ huy hoặc quản trị bật, tắt được.
          </p>
        )}
      </div>
      <ErrorNotice error={on ? simulate.error : null} describe={describeOutageError} />
    </section>
  );
}
