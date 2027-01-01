"use client";

import { ChevronRightIcon, LocateFixedIcon, XIcon } from "lucide-react";
import { householdStateVi, householdThonLabel } from "@/lib/household-state";
import { depthClass, type SandboxHome } from "@/lib/sandbox";
import { DEPTH_VI } from "@/lib/vocab";

const LIST_MAX = 60;

function depthText(home: SandboxHome, stageCm: number): string {
  if (home.hand_cm === null) return home.method === "ngoai_khu_vuc" ? "Ngoài khu vực mô hình" : "Chưa có dữ liệu độ cao ở vị trí này";
  return home.hand_cm > stageCm ? "Chưa ngập ở mực này" : `Ngập ước tính ${DEPTH_VI[depthClass(stageCm - home.hand_cm)]}`;
}

/** Thẻ của hộ đang chọn: mã hộ, thôn, cờ, trạng thái và lớp độ sâu. Không tên, không số xăng-ti-mét (AC-F40-09). */
export function HomeCard({
  home,
  stageCm,
  roofDepthCm,
  onLocate,
  onClose,
}: {
  home: SandboxHome;
  stageCm: number;
  roofDepthCm: number;
  /** Phóng bản đồ tới nhà; không có khi máy không vẽ được bản đồ. */
  onLocate?: () => void;
  onClose: () => void;
}) {
  const flags = [
    home.cannot_self_move && "Có người không tự di chuyển được",
    home.vulnerable_any && !home.cannot_self_move && "Có người yếu thế",
    home.single_storey && "Nhà một tầng",
  ].filter(Boolean);
  const roof = home.single_storey && home.hand_cm !== null && stageCm - home.hand_cm >= roofDepthCm;
  return (
    <section aria-label={`Hộ ${home.household_id}`} className="rounded-control bg-secondary p-3">
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-ui-md font-semibold text-ink">
          {householdThonLabel(home.thon)} <span className="text-ui-sm font-normal text-ink-soft">{home.household_id}</span>
        </h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="Bỏ chọn hộ"
          className="-mt-1 -mr-1 grid size-8 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-select hover:text-ink max-[860px]:size-11"
        >
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>
      <p className="mt-1 text-ui-sm font-medium text-ink">
        {depthText(home, stageCm)}
        {roof && ", có thể ngập tới mái"}
      </p>
      <p className="text-ui-sm text-ink-soft">{householdStateVi(home.state)}</p>
      {flags.length > 0 && <p className="text-ui-sm text-ink-soft">{flags.join(" · ")}</p>}
      {home.location_resolution === "thon" && <p className="mt-1 text-ui-xs text-ink-faint">Vị trí theo tâm thôn, chưa có tọa độ nhà.</p>}
      {onLocate && (
        <button
          type="button"
          onClick={onLocate}
          className="mt-2 inline-flex min-h-10 items-center gap-2 rounded-control bg-panel px-3 text-ui-sm font-semibold text-ink transition-colors hover:bg-select max-[860px]:min-h-11"
        >
          <LocateFixedIcon className="size-4" aria-hidden />
          Phóng tới chỗ này
        </button>
      )}
    </section>
  );
}

/** Danh sách hộ ngập ở mực đang chọn, hộ ngập trước đứng trước: đường vào thẻ hộ cho người dùng bàn phím. */
export function HomesList({ homes, stageCm, pickedId, onPick }: { homes: SandboxHome[]; stageCm: number; pickedId: string | null; onPick: (id: string) => void }) {
  const wet = homes.filter((h) => h.hand_cm !== null && h.hand_cm <= stageCm);
  if (wet.length === 0) return null;
  return (
    <details className="group">
      <summary className="flex min-h-10 cursor-pointer items-center gap-1 text-ui-sm font-semibold text-ink max-[860px]:min-h-11">
        <ChevronRightIcon className="size-4 shrink-0 transition-transform group-open:rotate-90" aria-hidden />
        Danh sách {wet.length} hộ ngập ở mực này
      </summary>
      <ul className="divide-y divide-rule">
        {wet.slice(0, LIST_MAX).map((h) => (
          <li key={h.household_id}>
            <button
              type="button"
              aria-pressed={h.household_id === pickedId}
              onClick={() => onPick(h.household_id)}
              className="flex min-h-10 w-full items-baseline justify-between gap-2 py-2 text-left text-ui-sm transition-colors hover:bg-secondary aria-pressed:bg-secondary max-[860px]:min-h-11"
            >
              <span className="min-w-0 text-ink">
                {householdThonLabel(h.thon)} <span className="text-ink-soft">{h.household_id}</span>
              </span>
              <span className="shrink-0 text-ink-soft tabular">{DEPTH_VI[depthClass(stageCm - (h.hand_cm ?? 0))]}</span>
            </button>
          </li>
        ))}
      </ul>
      {wet.length > LIST_MAX && <p className="py-2 text-ui-xs text-ink-soft">Hiện {LIST_MAX} hộ ngập trước.</p>}
    </details>
  );
}
