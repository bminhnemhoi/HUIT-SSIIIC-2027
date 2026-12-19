import { cn } from "@/lib/utils";
import { ChevronUpIcon, SailboatIcon } from "lucide-react";
import { type RefObject, useEffect, useId, useState, useSyncExternalStore } from "react";
import { PriorityGlyph } from "@/components/console/marks";
import type { Priority } from "@/lib/api/types";
import { householdStateVi } from "@/lib/household-state";
import { DEPTH_VI } from "@/lib/vocab";
import { MAP_COLORS } from "./geo";
import { type ChoiceStorage, createLegendChoiceStore, legendBottomPx, legendOpen } from "./legend-state";
import { HOUSEHOLD_STATES, type HouseholdShape, householdShape } from "./silence-layers";

function sessionStore(): ChoiceStorage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

/** Lựa chọn mở/thu gọn của người trực, dùng chung cho cả phiên (xem legend-state.ts). */
const legendChoice = createLegendChoiceStore(sessionStore);

/** Biểu tượng đội trong chú giải: ô vuông bo nhẹ, cùng hình ca nô như trên bản đồ. */
function TeamSwatch({ busy }: { busy?: boolean }) {
  return (
    <span
      className="inline-grid size-5 shrink-0 place-items-center rounded-control border"
      style={{ background: busy ? MAP_COLORS.primary : MAP_COLORS.cream, borderColor: MAP_COLORS.ink, color: MAP_COLORS.ink }}
      aria-hidden
    >
      <SailboatIcon className="size-3.5" strokeWidth={2.25} />
    </span>
  );
}

/** Trạng thái hai lớp F38 và câu nguồn dữ liệu, do bản đồ truyền xuống (mặc định tắt, xem `silence-layers.ts`). */
export interface OverlayLegend {
  households: boolean;
  silence: boolean;
  onToggleHouseholds: (on: boolean) => void;
  onToggleSilence: (on: boolean) => void;
  householdsNote: string;
  silenceNote: string;
}

/** Công tắc lớp: cả hàng bấm được, cao 40 px; trạng thái nói bằng chữ và hình, không chỉ màu. */
function LayerSwitch({
  label,
  on,
  note,
  onChange,
  children,
}: {
  label: string;
  on: boolean;
  note: string;
  onChange: (on: boolean) => void;
  children: React.ReactNode;
}) {
  return (
    <li>
      <button
        type="button"
        role="switch"
        aria-checked={on}
        onClick={() => onChange(!on)}
        className="flex min-h-10 w-full items-center gap-2 rounded-control px-2 py-1 text-left text-ink transition-colors hover:bg-secondary has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
      >
        {children}
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">{label}</span>
          <span className="block text-xs text-ink-soft">{note}</span>
        </span>
        <span
          className={cn(
            "relative h-5 w-9 shrink-0 rounded-full border transition-colors",
            on ? "border-ink bg-ink" : "border-rule-strong bg-secondary",
          )}
          aria-hidden
        >
          <span
            className={cn(
              "absolute top-0.5 left-0.5 size-3.5 rounded-full transition-transform",
              on ? "translate-x-4 bg-panel" : "bg-ink-soft",
            )}
          />
        </span>
      </button>
    </li>
  );
}

/** Hình trạng thái hộ trong chú giải, cùng bảng hình với điểm trên bản đồ. */
function HouseholdGlyph({ shape, className }: { shape: HouseholdShape; className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={cn("size-4 shrink-0 text-ink", className)} aria-hidden>
      {shape === "circle" && <circle cx="8" cy="8" r="5" fill="currentColor" />}
      {shape === "dot" && (
        <>
          <circle cx="8" cy="8" r="5" fill="currentColor" />
          <circle cx="8" cy="8" r="1.6" className="fill-panel" />
        </>
      )}
      {shape === "open" && <circle cx="8" cy="8" r="4.25" fill="none" stroke="currentColor" strokeWidth="1.25" />}
      {shape === "ring" && <circle cx="8" cy="8" r="4.25" fill="none" stroke="currentColor" strokeWidth="2.5" />}
      {shape === "diamond" && <path d="M8 3l5 5-5 5-5-5z" fill="currentColor" />}
      {shape === "square" && <rect x="3.75" y="3.75" width="8.5" height="8.5" fill="currentColor" />}
    </svg>
  );
}

/**
 * Chú giải thu gọn được. Nút "Chú giải" (aria-expanded) mở/thu phần nội dung; mặc định thu gọn khi khung bản đồ thấp
 * hơn khoảng 640 px, đo bằng ResizeObserver chứ không theo chiều cao cửa sổ. Chú giải luôn đặt trên dòng ghi công
 * của MapLibre (ODbL/Protomaps/OpenStreetMap, ghi chú vùng ngập tổng hợp), nên dòng đó luôn hiện, mở hay thu cũng vậy.
 *
 * `mapBox` là khung chứa bản đồ (có dòng ghi công bên trong); `ready` báo bản đồ đã dựng để tìm dòng ghi công.
 */
export function MapLegend({
  mapBox,
  ready,
  overlay,
}: {
  mapBox: RefObject<HTMLDivElement | null>;
  ready: boolean;
  overlay?: OverlayLegend;
}) {
  const panelId = useId();
  const choice = useSyncExternalStore(legendChoice.subscribe, legendChoice.get, () => null);
  const [box, setBox] = useState<{ mapHeight: number | null; attribution: number | null }>({
    mapHeight: null,
    attribution: null,
  });

  useEffect(() => {
    const el = mapBox.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const attribution = el.querySelector<HTMLElement>(".maplibregl-ctrl-attrib");
    // Đo phần bản đồ còn nhìn thấy (trừ thẻ nổi che, biến --mi-*); phần thấy được hẹp dưới 640 px thì coi như bản đồ nhỏ.
    const measure = () => {
      const cs = getComputedStyle(el);
      const px = (v: string) => Number.parseFloat(cs.getPropertyValue(v)) || 0;
      const visibleH = el.clientHeight - px("--mi-t") - px("--mi-b");
      const visibleW = el.clientWidth - px("--mi-l") - px("--mi-r");
      setBox({ mapHeight: visibleW < 640 ? Math.min(visibleH, visibleW) : visibleH, attribution: attribution?.offsetHeight ?? null });
    };
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    if (attribution) observer.observe(attribution);
    return () => observer.disconnect();
  }, [mapBox, ready]);

  const open = legendOpen(choice, box.mapHeight);

  return (
    <div
      className="pointer-events-none absolute left-[calc(var(--mi-l,0px)+12px)] flex max-h-[calc(100%-6rem)] max-w-[min(24rem,calc(100%-1.5rem))] flex-col-reverse items-start gap-1 text-xs text-ink"
      style={{ bottom: `calc(var(--mi-b, 0px) + ${legendBottomPx(box.attribution)}px)` }}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => legendChoice.set(!open)}
        className="chrome-surface pointer-events-auto inline-flex h-8 shrink-0 items-center gap-1 rounded-full px-3 font-semibold transition-colors hover:bg-secondary"
      >
        Chú giải
        <ChevronUpIcon className={cn("size-3.5 text-ink-soft", open && "rotate-180")} aria-hidden />
      </button>
      <div
        id={panelId}
        hidden={!open}
        className="glass legend-pop pointer-events-auto min-h-0 w-[19rem] max-w-full overflow-y-auto rounded-frame px-3.5 py-3"
      >
        <LegendList overlay={overlay} />
      </div>
    </div>
  );
}

const LEVELS: { priority: Priority; text: string }[] = [
  { priority: "P1", text: "P1 · nguy hiểm tính mạng" },
  { priority: "CHO_NGUOI_DUYET", text: "Chờ người duyệt" },
  { priority: "P2", text: "P2 · khẩn" },
  { priority: "P3", text: "P3 · cần hỗ trợ" },
];
const ROW = "flex items-center gap-2.5";

/** Nội dung chú giải (đủ các mục), dùng chung cho chú giải nổi và bảng chú giải ở thanh nút của Bàn trực. */
export function LegendList({ overlay }: { overlay?: OverlayLegend }) {
  return (
    <div className="space-y-3 text-ui-sm">
      {overlay && (
        <div>
          <p className="mb-2 font-semibold">Lớp dữ liệu</p>
          <ul className="space-y-1">
            <LayerSwitch
              label="Hộ dân"
              on={overlay.households}
              note={overlay.householdsNote}
              onChange={overlay.onToggleHouseholds}
            >
              <HouseholdGlyph shape={householdShape("da_so_tan")} />
            </LayerSwitch>
            <LayerSwitch
              label="Vùng im lặng"
              on={overlay.silence}
              note={overlay.silenceNote}
              onChange={overlay.onToggleSilence}
            >
              <span className="size-4 shrink-0 border border-dashed border-ink-soft" aria-hidden />
            </LayerSwitch>
          </ul>
          {overlay.households && (
            <ul className="mt-2 space-y-1 border-t border-rule pt-2">
              {HOUSEHOLD_STATES.map((state) => (
                <li key={state} className={ROW}>
                  <HouseholdGlyph shape={householdShape(state)} />
                  <span className="text-ink-soft">{householdStateVi(state)}</span>
                  {state === "mat_lien_lac" && <span className="text-xs text-ink-faint">có người không tự di chuyển: đứng riêng</span>}
                </li>
              ))}
            </ul>
          )}
          {overlay.silence && (
            <p className="mt-2 flex items-center gap-2 border-t border-rule pt-2 text-ink-soft">
              <span className="size-4 shrink-0 border border-dashed border-ink-soft bg-secondary" aria-hidden />
              Ô nền mờ, viền nét đứt: vùng im lặng
            </p>
          )}
        </div>
      )}
      <div>
        <p className="mb-2 font-semibold">Nơi cần cứu</p>
        <ul className="space-y-1.5">
          {LEVELS.map((l) => (
            <li key={l.priority} className={ROW}>
              <span className="grid w-5 place-items-center">
                <PriorityGlyph priority={l.priority} size={14} />
              </span>
              {l.text}
            </li>
          ))}
          <li className={ROW}>
            <span className="inline-block size-4 shrink-0 rounded-full border-2 border-primary" style={{ marginInline: 2 }} aria-hidden />
            Viền tím: đã giao đội
          </li>
          <li className={ROW}>
            <span
              className="inline-grid size-5 shrink-0 place-items-center rounded-full border-2 bg-panel text-xs leading-none font-semibold"
              style={{ borderColor: MAP_COLORS.P2 }}
              aria-hidden
            >
              9
            </span>
            Số trong vòng: nhiều nơi gần nhau
          </li>
          <li className={ROW}>
            <span className="inline-block size-5 shrink-0 rounded-full border border-dashed border-ink-soft" aria-hidden />
            Vòng nét đứt: chỉ biết vị trí gần đúng
          </li>
        </ul>
      </div>
      <div className="border-t border-rule pt-3">
        <p className="mb-2 font-semibold">Đội cứu hộ</p>
        <ul className="space-y-1.5">
          <li className={ROW}>
            <TeamSwatch /> Sẵn sàng
          </li>
          <li className={ROW}>
            <TeamSwatch busy /> Đang làm nhiệm vụ
          </li>
        </ul>
      </div>
      <div className="border-t border-rule pt-3">
        <p className="mb-2 font-semibold">Vùng ngập</p>
        <div className="grid grid-cols-4 text-center text-xs text-ink-soft">
          {Object.entries(DEPTH_VI).map(([code, text], i) => (
            <span key={code}>
              <span className="mb-1 block h-3" style={{ background: `color-mix(in srgb, ${MAP_COLORS.flood} ${25 + i * 22}%, transparent)` }} aria-hidden />
              {text}
            </span>
          ))}
        </div>
        <p className="mt-2 text-xs text-ink-soft">Nguồn: dữ liệu tổng hợp (bản demo); ô thông tin ghi nguồn từng vùng.</p>
      </div>
      <p className="text-xs text-ink-soft">Hình càng to thì càng nhiều người.</p>
    </div>
  );
}
