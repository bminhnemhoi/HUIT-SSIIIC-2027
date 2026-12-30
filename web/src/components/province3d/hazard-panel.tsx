"use client";

/** Bảng "Thiên tai hôm nay": bốn dòng, bấm dòng nào thì lớp đó hiện hoặc ẩn trên bản đồ. */
import { CloudRainIcon, TornadoIcon, WavesIcon, WavesLadderIcon, XIcon } from "lucide-react";
import { DOCK_LEFT, DOCK_SHEET } from "@/components/shell/console-shell";
import { cn } from "@/lib/utils";
import { TOKENS } from "@/design/tokens";
import type { HazardKind, HazardRow } from "./hazard-data";
import { DEPTH_TONE } from "./palette";

const ICON = { flood: WavesLadderIcon, rain: CloudRainIcon, river: WavesIcon, storm: TornadoIcon } as const;

type Lines = {
  rows: HazardRow[];
  on: Record<HazardKind, boolean>;
  /** `cached`: có lớp đang dùng bản lưu. */
  state: "loading" | "error" | "cached" | "live";
  onToggle: (k: HazardKind) => void;
  onRetry: () => void;
  /** Bản đồ có đang phủ mờ phần vệ tinh chưa thấy không. */
  masked?: boolean;
  /** Có thì phần phủ mờ là tùy chọn, bật tắt ngay trong chú giải. */
  onMask?: () => void;
};

/** Bốn dòng ngập, mưa, sông, bão cùng chú giải; dùng cho cả màn một phường và màn cả nước. */
export function HazardLines({ rows, on, state, onToggle, onRetry, masked = true, onMask }: Lines) {
  const flood = rows.find((r) => r.kind === "flood");
  const copernicusYear = rows.find((r) => r.year)?.year;
  return (
    <>
      {state === "loading" ? (
        <p role="status" className="text-ui-sm text-ink-soft">
          Đang lấy số liệu…
        </p>
      ) : state === "error" ? (
        <div role="alert" className="grid justify-items-start gap-2 text-ui-sm text-ink">
          <p>Chưa lấy được số liệu thiên tai.</p>
          <button type="button" onClick={onRetry} className="min-h-10 rounded-control border border-rule px-3 font-semibold transition-colors hover:bg-secondary">
            Thử lại
          </button>
        </div>
      ) : (
        <>
          <ul className="-mx-2 grid gap-1">
            {rows.map((r) => {
              const Icon = ICON[r.kind];
              const shown = r.drawable && on[r.kind];
              return (
                <li key={r.kind}>
                  <button
                    type="button"
                    disabled={!r.drawable}
                    aria-pressed={r.drawable ? shown : undefined}
                    onClick={() => onToggle(r.kind)}
                    className="grid w-full grid-cols-[auto_1fr] items-start gap-x-3 rounded-control p-2 text-left transition-colors enabled:hover:bg-secondary aria-pressed:bg-secondary"
                  >
                    <Icon className={cn("mt-0.5 size-5", shown ? "text-ink" : "text-ink-faint")} aria-hidden />
                    <span className="grid gap-0.5">
                      <span className="text-ui-sm text-ink-soft">{r.label}</span>
                      <span className="text-ui-base font-semibold text-ink tabular">{r.value}</span>
                      <span className="text-ui-xs text-ink-soft tabular">{r.from}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          {onMask && flood && (
            <button type="button" aria-pressed={masked} onClick={onMask} className="-my-1 flex min-h-10 items-center gap-2 justify-self-start rounded-control px-2 text-ui-sm text-ink-soft transition-colors hover:bg-secondary hover:text-ink aria-pressed:bg-secondary aria-pressed:text-ink">
              <span className="size-3 rounded-full opacity-50" style={{ background: TOKENS.dark["map-label"] }} aria-hidden />
              {masked ? "Ẩn vùng vệ tinh chưa thấy" : "Xem vùng vệ tinh chưa thấy"}
            </button>
          )}
          {flood?.drawable && on.flood && (
            <ul className="flex flex-wrap gap-x-4 gap-y-1 text-ui-xs text-ink-soft" aria-label="Chú giải ngập">
              <li className="flex items-center gap-1.5">
                <span className="size-3 rounded-full" style={{ background: DEPTH_TONE.mid }} aria-hidden />
                Có nước
              </li>
              {masked && !onMask && (
                <li className="flex items-center gap-1.5">
                  <span className="size-3 rounded-full opacity-50" style={{ background: TOKENS.dark["map-label"] }} aria-hidden />
                  Vệ tinh chưa thấy, chưa rõ có ngập
                </li>
              )}
            </ul>
          )}
          {state === "cached" && <p className="text-ui-xs text-ink-soft">Đang dùng bản lưu, có thể đã cũ.</p>}
          {/* F28 T074: hai câu nguồn bắt buộc, giữ nguyên văn tiếng Anh. */}
          <p className="text-ui-xs text-ink-soft">
            <a href="https://open-meteo.com/" target="_blank" rel="noreferrer" lang="en" className="underline underline-offset-2 hover:text-ink">
              Weather data by Open-Meteo.com
            </a>
            {copernicusYear && <span lang="en">. Contains modified Copernicus Emergency Management Service information {copernicusYear}</span>}.
          </p>
        </>
      )}
    </>
  );
}

export function HazardPanel({
  sheet,
  place,
  rows,
  on,
  state,
  onToggle,
  onRetry,
  onClose,
}: {
  sheet: boolean;
  place: string;
  onClose: () => void;
} & Lines) {
  return (
    <section aria-label="Thiên tai hôm nay" className={cn(DOCK_LEFT, sheet ? cn(DOCK_SHEET, "overflow-y-auto") : "top-0 left-14 w-[300px] rounded-br-frame border-r border-b", "gap-3 p-4")}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <h1 className="text-ui-md font-semibold text-ink">Thiên tai hôm nay</h1>
          <p className="text-ui-sm text-ink-soft">Quanh {place}</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Đóng thiên tai" className="-mt-1 -mr-2 grid size-9 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink max-[860px]:size-11">
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>

      <HazardLines rows={rows} on={on} state={state} onToggle={onToggle} onRetry={onRetry} />
    </section>
  );
}
