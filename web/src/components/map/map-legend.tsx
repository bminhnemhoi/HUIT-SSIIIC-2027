import { cn } from "@/lib/utils";
import { ChevronUpIcon } from "lucide-react";
import { type RefObject, useEffect, useId, useState, useSyncExternalStore } from "react";
import { MAP_COLORS } from "./geo";
import { type ChoiceStorage, createLegendChoiceStore, legendBottomPx, legendOpen } from "./legend-state";

function sessionStore(): ChoiceStorage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

/** Lựa chọn mở/thu gọn của người trực, dùng chung cho cả phiên (xem legend-state.ts). */
const legendChoice = createLegendChoiceStore(sessionStore);

/** Chấm mẫu trong chú giải: cùng viền trắng và viền mực ngoài như trên bản đồ. */
function Dot({ color, ring }: { color: string; ring?: string }) {
  const inner = ring ? 2.5 : 1.5;
  return (
    <span
      className="inline-block size-3 shrink-0 rounded-full"
      style={{
        background: color,
        boxShadow: `0 0 0 ${inner}px ${ring ?? MAP_COLORS.cream}, 0 0 0 ${inner + 1.25}px ${MAP_COLORS.ink}`,
      }}
      aria-hidden
    />
  );
}

function P1Tag() {
  return (
    <span
      className="inline-grid h-3.5 shrink-0 place-items-center rounded-full px-1 text-[0.5625rem] leading-none font-bold text-on-solid"
      style={{ background: MAP_COLORS.P1 }}
      aria-hidden
    >
      P1
    </span>
  );
}

/**
 * Chú giải thu gọn được. Nút "Chú giải" (aria-expanded) mở/thu phần nội dung; mặc định thu gọn khi khung bản đồ thấp
 * hơn khoảng 640 px, đo bằng ResizeObserver chứ không theo chiều cao cửa sổ. Chú giải luôn đặt trên dòng ghi công
 * của MapLibre (ODbL/Protomaps/OpenStreetMap, ghi chú vùng ngập tổng hợp), nên dòng đó luôn hiện, mở hay thu cũng vậy.
 *
 * `mapBox` là khung chứa bản đồ (có dòng ghi công bên trong); `ready` báo bản đồ đã dựng để tìm dòng ghi công.
 */
export function MapLegend({ mapBox, ready }: { mapBox: RefObject<HTMLDivElement | null>; ready: boolean }) {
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
        <LegendList />
      </div>
    </div>
  );
}

/** Nội dung chú giải (đủ các mục), dùng chung cho chú giải nổi và bảng chú giải ở thanh nút của Bàn trực. */
export function LegendList() {
  return (
    <>
      <p className="mb-1.5 text-[0.6875rem] font-semibold text-ink-faint">Mức ưu tiên</p>
      <ul className="flex flex-wrap gap-x-3 gap-y-1.5 leading-4">
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P1} />
          <P1Tag />
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P2} /> P2
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} /> P3
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.CHO_NGUOI_DUYET} /> Chờ duyệt
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} ring={MAP_COLORS.primary} /> Đã giao đội
        </li>
      </ul>
      <p className="mt-2.5 mb-1.5 border-t border-rule pt-2 text-[0.6875rem] font-semibold text-ink-faint">Trên bản đồ</p>
      <ul className="grid grid-cols-2 gap-x-4 gap-y-1.5 leading-4">
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 shrink-0 border-2 border-background bg-ink outline-1 outline-ink" aria-hidden />
          Đội cứu hộ
        </li>
        <li className="flex items-center gap-1.5">
          <span
            className="inline-grid size-[1.125rem] shrink-0 place-items-center rounded-full border-[3px] bg-panel text-[0.625rem] leading-none font-bold text-ink"
            style={{ borderColor: MAP_COLORS.P2, boxShadow: `0 0 0 1px ${MAP_COLORS.ink}` }}
            aria-hidden
          >
            9
          </span>
          Nhóm sự vụ
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3.5 shrink-0 rounded-full border-[1.5px] border-dashed border-ink-soft" aria-hidden />
          Vị trí ước lượng
        </li>
        <li className="flex items-center gap-1.5">
          <span
            className="inline-block h-3 w-4 shrink-0 border"
            style={{
              background: `color-mix(in srgb, ${MAP_COLORS.flood} 35%, transparent)`,
              borderColor: MAP_COLORS.floodLine,
            }}
            aria-hidden
          />
          Vùng ngập (mô phỏng)
        </li>
      </ul>
      <p className="mt-2 text-[0.6875rem] leading-snug text-ink-faint">
        Chấm to = nhiều người. Bấm nhóm để phóng to hoặc xem danh sách. Vòng nét đứt là sai số vị trí.
      </p>
    </>
  );
}
