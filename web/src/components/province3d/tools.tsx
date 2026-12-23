"use client";

/** Ba công cụ của chỉ huy trên cảnh 3D: khoanh vùng để đếm, nơi bị cô lập, và so hai ngày. */
import { ChevronsLeftRightIcon, XIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { DOCK_LEFT, DOCK_SHEET } from "@/components/shell/console-shell";
import { cn } from "@/lib/utils";
import type { AreaCount, CutOff } from "./analysis";
import type { CareHome } from "./house-card";
import { DEPTH_TONE } from "./palette";

export type Tool = "route" | "area" | "cut" | "compare" | "hazard";

const num = new Intl.NumberFormat("vi-VN");
/** Tên cụm trên bản đồ và trong danh sách. */
export const groupName = (i: number) => String.fromCharCode(65 + i);
/** Số cụm được gọi tên; các cụm nhỏ hơn vẫn nằm trong tổng. */
export const NAMED_GROUPS = 5;

const LEVELS = [
  { tone: DEPTH_TONE.shallow, label: "dưới 1 m" },
  { tone: DEPTH_TONE.mid, label: "1–2 m" },
  { tone: DEPTH_TONE.deep, label: "trên 2 m" },
];

/** Màn rộng: thẻ nhỏ trên thanh nút. Màn hẹp: thay chỗ tấm dưới để không che bản đồ. */
function Panel({ title, sheet, onClose, children }: { title: string; sheet: boolean; onClose: () => void; children: ReactNode }) {
  return (
    <section
      aria-label={title}
      className={cn(
        "p-4 text-ui-sm text-ink animate-[rise-in_200ms_ease-out] motion-reduce:animate-none",
        sheet ? cn(DOCK_LEFT, DOCK_SHEET, "gap-3 overflow-y-auto") : "fixed right-3 bottom-13 z-20 grid w-72 gap-3 rounded-control border border-rule bg-panel shadow-float",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold">{title}</h2>
        <button type="button" onClick={onClose} aria-label={`Đóng ${title.toLowerCase()}`} className="-my-2 -mr-2 grid size-9 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink">
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>
      {children}
    </section>
  );
}

export function AreaPanel({ sheet, count, homes, onView, onRedo, onClose }: { sheet: boolean; count: AreaCount | null; homes: CareHome[]; onView: () => void; onRedo: () => void; onClose: () => void }) {
  return (
    <Panel title="Khoanh vùng" sheet={sheet} onClose={onClose}>
      {!count ? (
        <>
          <p className="text-ink-soft">Giữ và kéo trên bản đồ để khoanh.</p>
          <Button variant="secondary" onClick={onView}>
            Lấy vùng đang nhìn
          </Button>
        </>
      ) : (
        <>
          <p role="status" className="grid gap-1">
            <span className="text-ui-2xl leading-none font-bold tabular">{num.format(count.flooded)}</span>
            <span className="text-ink-soft">nhà ngập trong {num.format(count.houses)} nhà</span>
          </p>
          <dl className="grid grid-cols-3 gap-2">
            {LEVELS.map((l, i) => (
              <div key={l.label}>
                <dt className="flex items-center gap-1 text-ui-xs text-ink-soft">
                  <span className="size-2 rounded-full" style={{ background: l.tone }} aria-hidden />
                  {l.label}
                </dt>
                <dd className="font-semibold tabular">{num.format(count.levels[i])}</dd>
              </div>
            ))}
          </dl>
          {homes.length > 0 && (
            <p>
              <b className="font-semibold tabular">{homes.length} hộ cần ưu tiên</b>
              <span className="text-ink-soft">, {num.format(homes.reduce((a, h) => a + h.members, 0))} người (dữ liệu tổng hợp)</span>
            </p>
          )}
          <Button variant="secondary" onClick={onRedo}>
            Khoanh lại
          </Button>
        </>
      )}
    </Panel>
  );
}

export function CutPanel({ sheet, cut, onGo, onClose }: { sheet: boolean; cut: CutOff; onGo: (i: number) => void; onClose: () => void }) {
  return (
    <Panel title="Nơi bị cô lập" sheet={sheet} onClose={onClose}>
      <p role="status" className="grid gap-1">
        <span className="text-ui-2xl leading-none font-bold tabular">{num.format(cut.houses)}</span>
        <span className="text-ink-soft">nhà không còn đường khô để ra vào</span>
      </p>
      {cut.groups.length > 0 && (
        <ul className="-mx-2 grid" aria-label="Cụm đông nhà nhất">
          {cut.groups.slice(0, NAMED_GROUPS).map((g, i) => (
            <li key={i}>
              <button type="button" onClick={() => onGo(i)} className="flex min-h-9 w-full items-center justify-between rounded-control px-2 text-left transition-colors hover:bg-secondary max-[860px]:min-h-11">
                <span>Cụm {groupName(i)}</span>
                <b className="font-semibold tabular">{num.format(g.houses)} nhà</b>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="text-ui-xs text-ink-soft">Tính theo đường ngập từ 0,5 m. Đội cần xác minh.</p>
    </Panel>
  );
}

/** Vạch chia đôi màn; kéo bằng chuột, tay hoặc phím mũi tên. */
export function CompareBar({ x, left, right, onChange }: { x: number; left: string; right: string; onChange: (x: number) => void }) {
  const clamp = (v: number) => Math.min(Math.max(v, 0.05), 0.95);
  const tag = "absolute top-16 rounded-full border border-rule bg-panel px-3 py-1 text-ui-sm font-semibold text-ink shadow-float tabular max-[860px]:top-36";
  return (
    <div className="pointer-events-none absolute inset-y-0 z-10 w-0" style={{ left: `${x * 100}%` }}>
      <span className="absolute inset-y-0 -left-px w-0.5 bg-ink" aria-hidden />
      <span className={cn(tag, "right-3")}>{left}</span>
      <span className={cn(tag, "left-3")}>{right}</span>
      <div
        role="slider"
        tabIndex={0}
        aria-label="Vạch so hai ngày"
        aria-valuemin={5}
        aria-valuemax={95}
        aria-valuenow={Math.round(x * 100)}
        aria-valuetext={`Bên trái ${left}, bên phải ${right}, vạch ở ${Math.round(x * 100)}%`}
        className="pointer-events-auto absolute top-[46%] -left-6 grid size-12 cursor-ew-resize touch-none place-items-center rounded-full border border-rule bg-panel text-ink shadow-float focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring max-[860px]:top-[32%]"
        onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
        onPointerMove={(e) => {
          if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
          const r = e.currentTarget.parentElement?.parentElement?.getBoundingClientRect();
          if (r) onChange(clamp((e.clientX - r.left) / r.width));
        }}
        onKeyDown={(e) => {
          const step = e.key === "ArrowLeft" ? -0.02 : e.key === "ArrowRight" ? 0.02 : 0;
          if (!step) return;
          e.preventDefault();
          onChange(clamp(x + step));
        }}
      >
        <ChevronsLeftRightIcon className="size-5" aria-hidden />
      </div>
    </div>
  );
}
