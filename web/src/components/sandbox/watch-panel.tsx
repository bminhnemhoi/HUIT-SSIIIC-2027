"use client";

import { Loader2Icon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/console/confirm-dialog";
import { ErrorNotice } from "@/components/console/error-notice";
import { useSandboxWatch, useSaveWatch, useWatchPreview } from "@/lib/api/queries-sandbox";
import { ApiError } from "@/lib/api/client";
import { fmtTime } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { signedCm, type WatchPreview } from "@/lib/sandbox";

const BUTTON =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-control px-4 text-ui-sm font-semibold transition-colors max-[860px]:min-h-11";

/**
 * Đưa hộ của mực đang chọn vào hàng rà soát (F40 T043): chỉ người chỉ huy, luôn qua bản xem trước. Chỉ là gợi ý gọi hoặc đi
 * kiểm tra; không tạo sự vụ, không gửi tin, không điều đội.
 */
export function WatchPanel({ deltaCm }: { deltaCm: number }) {
  const { role } = useIdentity();
  const commander = role === "chi_huy";
  const watch = useSandboxWatch();
  const preview = useWatchPreview();
  const save = useSaveWatch();
  const [plan, setPlan] = useState<WatchPreview | null>(null);
  const [open, setOpen] = useState(false);
  const active = watch.data;

  const ask = async () => {
    const next = await preview.mutateAsync(deltaCm).catch(() => null);
    if (!next) return;
    if (next.to_add === 0) {
      toast.info("Không có hộ nào để thêm", {
        description: `${next.already_in_review} hộ đã ở hàng rà soát, ${next.skipped_known} hộ đã rõ tình trạng.`,
      });
      return;
    }
    setPlan(next);
    setOpen(true);
  };
  const confirm = async () => {
    if (!plan) return;
    try {
      await save.mutateAsync(plan);
      toast.success(`Đã thêm ${plan.to_add} hộ vào hàng rà soát`, { description: "Xếp sau các hộ đang ở vùng ngập." });
    } catch (error) {
      // Tình hình vừa đổi: xem lại số mới ngay trong hộp thoại rồi mới xác nhận lại được
      if (error instanceof ApiError && error.status === 409) setPlan(await preview.mutateAsync(plan.delta_cm));
      throw error;
    }
  };

  if (!commander && !active) return null;
  return (
    <section aria-label="Danh sách theo dõi" className="space-y-2">
      {active && (
        <p className="text-ui-sm text-ink">
          Đang rà soát <b className="font-semibold tabular">{active.household_ids.length}</b> hộ theo mô phỏng {signedCm(active.delta_cm_at_creation)}, chốt
          lúc {fmtTime(active.created_at)}.
        </p>
      )}
      {commander && (
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={ask} disabled={preview.isPending} className={`${BUTTON} bg-primary text-primary-foreground hover:bg-primary/80`}>
            {preview.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
            Đưa các hộ này vào rà soát
          </button>
          {active && (
            <ConfirmDialog
              trigger={
                <button type="button" className={`${BUTTON} bg-secondary text-ink hover:bg-select`}>
                  Xóa danh sách
                </button>
              }
              title="Xóa danh sách theo dõi mô phỏng?"
              owner={roleLabel(role)}
              confirmLabel="Xóa danh sách"
              onConfirm={() => save.mutateAsync(null)}
            >
              <p>{active.household_ids.length} hộ theo mô phỏng sẽ rời hàng rà soát. Hộ đang ở vùng ngập thật không bị ảnh hưởng.</p>
            </ConfirmDialog>
          )}
        </div>
      )}
      {!open && <ErrorNotice error={preview.error} />}
      <ConfirmDialog
        open={open}
        onOpenChange={setOpen}
        title={plan ? `Thêm ${plan.to_add} hộ vào hàng rà soát?` : "Đưa vào rà soát"}
        owner={roleLabel(role)}
        confirmLabel="Thêm vào hàng rà soát"
        onConfirm={confirm}
      >
        {plan && (
          <>
            <ul className="list-disc space-y-1 pl-5">
              <li>Thêm {plan.to_add} hộ chưa rõ tình trạng.</li>
              <li>Bỏ qua {plan.skipped_known} hộ đã rõ tình trạng.</li>
              <li>{plan.already_in_review} hộ đã ở trong hàng rà soát.</li>
            </ul>
            <p>
              Mực {signedCm(plan.delta_cm)}, dữ liệu {plan.dataset_version}. Chỉ là gợi ý để gọi hoặc đi kiểm tra: không tạo sự vụ, không gửi tin, không
              điều đội.
            </p>
            {active && <p>Danh sách đang theo dõi ({active.household_ids.length} hộ) sẽ được thay.</p>}
          </>
        )}
      </ConfirmDialog>
    </section>
  );
}
