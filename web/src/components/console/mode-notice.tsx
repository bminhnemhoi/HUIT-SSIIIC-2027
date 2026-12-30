"use client";

import { ArrowUpIcon, WifiOffIcon } from "lucide-react";
import { useRef, useState } from "react";
import { ModeChangeDialog, modeActionVi, type ModeChange } from "@/components/mode-switch";
import { SimulatedLabel } from "@/components/design/labels";
import { useMode } from "@/lib/api/gd1-queries";
import { canChangeMode, modeNotice } from "@/lib/api/mode";
import { useIdentity } from "@/lib/identity";

/**
 * Dòng chế độ dưới dải trạng thái (F19 T021, T022; AC-F19-15): máy tự hạ thì nói chế độ, giờ và lý do; có mạng lại thì
 * hiện nút nâng cho người có quyền; đang mô phỏng mất mạng thì ghi rõ "mô phỏng" ở mọi màn.
 */
export function ModeNotice() {
  const mode = useMode();
  const { role } = useIdentity();
  const [change, setChange] = useState<ModeChange | null>(null);
  const raiseRef = useRef<HTMLButtonElement>(null);
  const state = mode.data;
  const notice = state ? modeNotice(state) : null;
  const raiseTo = state && notice?.raiseTo && canChangeMode(state, notice.raiseTo, role) ? notice.raiseTo : null;
  return (
    <>
      {state && notice && (
        <div
          role="status"
          aria-label="Chế độ vận hành"
          className="pointer-events-auto shrink-0 space-y-1 border-t border-rule bg-review-soft px-3 py-2 text-ui-sm text-review-ink"
        >
          <p className="flex flex-wrap items-center gap-x-2 gap-y-1 font-semibold">
            <WifiOffIcon className="size-4 shrink-0" aria-hidden />
            {notice.title}
            {notice.simulated && <SimulatedLabel className="border-review text-review-ink">mô phỏng</SimulatedLabel>}
          </p>
          <div className="flex items-center justify-between gap-3">
            <p className="min-w-0">{notice.detail}</p>
            {raiseTo && (
              <button
                ref={raiseRef}
                type="button"
                onClick={() => setChange({ from: state.mode, to: raiseTo })}
                className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-control border border-review px-3 font-semibold transition-colors hover:bg-review/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring max-[860px]:min-h-11"
              >
                <ArrowUpIcon className="size-4" aria-hidden />
                {modeActionVi(state.mode, raiseTo)}
              </button>
            )}
          </div>
        </div>
      )}
      <ModeChangeDialog change={change} onChange={setChange} returnFocus={() => raiseRef.current?.focus()} />
    </>
  );
}
