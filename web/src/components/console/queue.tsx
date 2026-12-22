"use client";

import { cn } from "@/lib/utils";
import { defaultRangeExtractor, useVirtualizer } from "@tanstack/react-virtual";
import { BellRingIcon, SearchIcon, XIcon } from "lucide-react";
import { memo, useEffect, useMemo, useRef } from "react";
import { isOutOfArea } from "@/components/map/geo";
import { communeKey } from "@/lib/address";
import type { IncidentView, Priority } from "@/lib/api/types";
import { fmtDurationLong, minutesBetween } from "@/lib/format";
import { CLOSED_STATES, HAZARD_VI, PRIORITY_VI, STATE_GROUPS, STATE_VI, VULNERABLE_VI } from "@/lib/vocab";
import { CommuneFilter } from "./commune-filter";
import { PriorityGlyph, SourceLabels } from "./marks";

export type PriorityFilter = Priority | "none";

export interface QueueFilters {
  priorities: PriorityFilter[];
  /** Một nhóm trong `STATE_GROUPS`, hoặc `SAFE_GROUP` (bấm "đã an toàn" ở dòng số liệu). */
  group: string;
  text: string;
  /** Tên xã MỚI đang lọc; rỗng nghĩa là không lọc theo xã. */
  communes: string[];
}

export const DEFAULT_FILTERS: QueueFilters = {
  priorities: [],
  group: "open",
  text: "",
  communes: [],
};
/** Nhóm riêng của dòng số liệu: chỉ các sự vụ đã an toàn (RESOLVED). */
export const SAFE_GROUP = "safe";

const PRIORITY_ORDER: PriorityFilter[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3", "none"];
/** Chip lọc mức: chữ ngắn để năm chip vừa một hàng 300 px; tên đầy đủ đọc qua aria-label. */
const CHIP_TEXT: Record<PriorityFilter, string> = {
  P1: "P1",
  CHO_NGUOI_DUYET: "Chờ duyệt",
  P2: "P2",
  P3: "P3",
  none: "Chưa xếp",
};

/** Chiều cao một dòng đo ở 1440×900; `measureElement` chỉnh lại khi phông chữ hoặc bề rộng đổi. */
const ROW_HEIGHT_PX = 59;
/** Số dòng vẽ thêm ngoài khung nhìn, đủ để cuộn nhanh không thấy khoảng trắng. */
const OVERSCAN = 8;

function fold(s: string): string {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
}

/**
 * F12 AC-F12-17: chỉ giữ sự vụ của các xã đã chọn; sự vụ chưa gán xã (chỉ có tọa độ) luôn hiện, không bị lọc ẩn.
 * Dùng chung cho hàng đợi (`applyFilters`) và bản đồ (Bàn trực): chỉ bộ lọc xã áp cho bản đồ. Tên xã so bằng
 * `communeKey` (bỏ dấu, bỏ tiền tố loại đơn vị) vì danh mục trả tên đầy đủ còn `location.commune` có thể là tên ngắn.
 * Không chọn xã nào thì trả lại đúng mảng cũ.
 */
export function byCommunes(rows: IncidentView[], communes: string[]): IncidentView[] {
  const keys = communes.map(communeKey).filter(Boolean);
  if (!keys.length) return rows;
  return rows.filter((r) => {
    const name = r.location.commune?.trim();
    return !name || keys.includes(communeKey(name));
  });
}

export function applyFilters(rows: IncidentView[], f: QueueFilters): IncidentView[] {
  const safe = f.group === SAFE_GROUP;
  const group = STATE_GROUPS.find((g) => g.id === f.group) ?? STATE_GROUPS[0];
  const q = fold(f.text.trim());
  return byCommunes(rows, f.communes).filter((r) => {
    if (safe) {
      if (r.state !== "RESOLVED") return false;
    } else {
      if (group.states === null && CLOSED_STATES.includes(r.state)) return false;
      if (group.states && group.states.length > 0 && !group.states.includes(r.state)) return false;
    }
    if (f.priorities.length) {
      const key: PriorityFilter = r.priority ?? "none";
      if (!f.priorities.includes(key)) return false;
    }
    if (q) {
      const hay = fold(
        [r.ticket_code, r.incident_id, r.location.commune, r.location.old_admin, r.location.province]
          .filter(Boolean)
          .join(" "),
      );
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

/**
 * F13 T030 (AC-F13-18): sự vụ đang chờ người trực tự đánh giá (`blind_pending`) đứng đầu hàng đợi, giữ nguyên thứ
 * tự tương đối của từng nhóm (không sắp lại theo điểm của máy để thứ tự không lộ mức đề xuất). Không có sự vụ nào
 * như vậy thì trả lại đúng mảng cũ, thứ tự giống hệt lúc chưa có tính năng này.
 */
export function sortBlindPendingFirst(rows: IncidentView[]): IncidentView[] {
  if (!rows.some((r) => r.blind_pending === true)) return rows;
  const waiting: IncidentView[] = [];
  const rest: IncidentView[] = [];
  for (const r of rows) (r.blind_pending === true ? waiting : rest).push(r);
  return [...waiting, ...rest];
}

/** "Chưa có mức": máy chưa xếp hoặc từ chối tự quyết (kể cả khi tự động hóa đang dừng). */
export function isUnleveled(r: IncidentView): boolean {
  return r.priority == null || r.priority === "CHO_NGUOI_DUYET";
}

/** Dấu hiệu tính mạng theo quy tắc (mã `R_TINH_MANG_*`; dữ liệu mẫu cũ dùng dấu gạch `R-TINH-MANG-…`). */
export function hasLifeSign(r: IncidentView): boolean {
  return (r.rule_hits ?? []).some((h) => h.startsWith("R_TINH_MANG") || h.startsWith("R-TINH-MANG"));
}

/**
 * F13 T039 (AC-F13-22): khi tự động hóa đã dừng, hàng đợi là hàng thủ công. Nhóm chờ đánh giá độc lập vẫn đứng
 * đầu như hiện nay; sau đó sự vụ P1, rồi sự vụ CHƯA có mức xếp theo giờ tin đến (`first_reported_at`, cũ nhất
 * trước), rồi phần còn lại theo thứ tự hiện có. Đang chạy bình thường thì trả lại đúng mảng cũ.
 */
export function manualOrder(rows: IncidentView[], stopped: boolean): IncidentView[] {
  if (!stopped) return rows;
  const blind: IncidentView[] = [];
  const p1: IncidentView[] = [];
  const unleveled: IncidentView[] = [];
  const rest: IncidentView[] = [];
  for (const r of rows) {
    if (r.blind_pending === true) blind.push(r);
    else if (r.priority === "P1") p1.push(r);
    else if (isUnleveled(r)) unleveled.push(r);
    else rest.push(r);
  }
  const time = (r: IncidentView) => {
    const t = Date.parse(r.first_reported_at);
    return Number.isNaN(t) ? Number.POSITIVE_INFINITY : t;
  };
  // `sort` ổn định: hai sự vụ cùng giờ đến thì giữ thứ tự hiện có.
  unleveled.sort((a, b) => time(a) - time(b));
  return [...blind, ...p1, ...unleveled, ...rest];
}

function summary(i: IncidentView): string {
  const who = i.people_count ? `${i.people_count} người` : "Chưa rõ số người";
  const what = i.hazards.length ? (HAZARD_VI[i.hazards[0]] ?? i.hazards[0]) : null;
  const vul = i.vulnerable.length ? (VULNERABLE_VI[i.vulnerable[0]] ?? i.vulnerable[0]).toLowerCase() : null;
  return [who, what, vul].filter(Boolean).join(", ");
}

/** Một cờ quan trọng nhất của dòng (không xếp chồng nhiều nhãn). */
function flag(
  r: IncidentView,
  o: { pending: boolean; overdue: boolean; outOfArea: boolean; noLoc: boolean },
): { text: string; tone: "danger" | "warn" | "info" } | null {
  if (o.overdue) return { text: "Quá hạn", tone: "danger" };
  if (o.outOfArea) return { text: "Ngoài địa bàn", tone: "warn" };
  if (o.noLoc) return { text: "Thiếu vị trí", tone: "warn" };
  if (o.pending) return { text: "Chờ duyệt", tone: "warn" };
  if (r.reports > 1) return { text: `${r.reports} tin`, tone: "info" };
  return null;
}

/** Thời gian chờ: số to, đơn vị nhỏ ("phút" dưới một giờ, "giờ" từ một giờ). */
function WaitText({ min, late }: { min: number | null; late: boolean }) {
  if (min == null) return <span className="text-ink-soft">—</span>;
  const [v, u] = min < 60 ? [min, "phút"] : [Math.floor(min / 60), "giờ"];
  return (
    <span className={cn("text-xs whitespace-nowrap", late ? "text-p1-ink" : "text-ink-soft")}>
      <span className={cn("num mr-1 text-ui-xl", late ? "text-p1-ink" : "text-ink")}>{v}</span>
      {u}
    </span>
  );
}

interface QueueRowProps {
  row: IncidentView;
  index: number;
  start: number;
  count: number;
  selected: boolean;
  hovered: boolean;
  now: string | undefined;
  pending: Set<string>;
  overdue: Set<string>;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
  measureElement: (node: HTMLElement | null) => void;
}

/** Một dòng hàng đợi. `memo`: bấm J/K chỉ vẽ lại dòng vừa chọn và dòng vừa bỏ chọn, không vẽ lại cả dải đang thấy. */
const QueueRow = memo(function QueueRow({
  row: r,
  index,
  start,
  count,
  selected,
  hovered,
  now,
  pending,
  overdue,
  onSelect,
  onHover,
  measureElement,
}: QueueRowProps) {
  const closed = CLOSED_STATES.includes(r.state);
  const wait = closed ? null : minutesBetween(r.first_reported_at, now);
  const noLoc = r.location.resolution === "khong_ro" || r.location.lat == null;
  const outOfArea = isOutOfArea(r.location);
  // F13 T030: chờ người trực tự đánh giá thì không hiện ký hiệu hay màu của mức nào (đề xuất của máy đang bị che).
  const blind = r.blind_pending === true;
  // F13 T039: sự vụ chưa có mức mà quy tắc vẫn thấy dấu hiệu tính mạng (khi tự động hóa đang dừng): hiện nhãn, không
  // được để nó chìm như một dòng chờ duyệt bình thường. Nhóm chờ đánh giá độc lập không lộ luật của máy.
  const lifeSign = !blind && !closed && isUnleveled(r) && hasLifeSign(r);
  const f = closed
    ? null
    : flag(r, {
        // Nhãn "Có dấu hiệu tính mạng" đã là cờ quan trọng nhất của dòng: không xếp chồng thêm "Chờ duyệt".
        pending: !lifeSign && pending.has(r.incident_id),
        overdue: overdue.has(r.incident_id),
        outOfArea,
        noLoc,
      });
  const late = wait != null && wait >= 60 && r.priority === "P1";
  // Nhãn nguồn chỉ hiện khi kết quả là lưu sẵn hoặc trực tiếp (bất biến 7); "rules" đã nằm ở tab Lý do.
  const sources = r.result_sources.filter((s) => s !== "rules");
  return (
    <li
      ref={measureElement}
      data-index={index}
      id={`q-${r.incident_id}`}
      role="option"
      aria-selected={selected}
      aria-setsize={count}
      aria-posinset={index + 1}
      data-id={r.incident_id}
      style={{
        position: "absolute",
        top: 0,
        left: 0,
        width: "100%",
        transform: `translateY(${start}px)`,
      }}
    >
      <button
        type="button"
        onClick={() => onSelect(r.incident_id)}
        onMouseEnter={() => onHover(r.incident_id)}
        onMouseLeave={() => onHover(null)}
        className={cn(
          "grid w-full grid-cols-[12px_minmax(0,1fr)_auto] items-center gap-x-3 rounded-control px-3 py-2.5 text-left outline-offset-[-2px] transition-colors",
          selected ? "bg-select" : hovered ? "bg-secondary" : "hover:bg-secondary",
          closed && "opacity-60",
        )}
      >
        {blind ? <span aria-hidden /> : <PriorityGlyph priority={r.priority} size={11} />}
        <span className="min-w-0">
          <span className="block truncate text-ui-md font-semibold">
            {r.location.commune ?? "Chưa rõ xã"}
            <span className="sr-only">, mã {r.ticket_code ?? r.incident_id}</span>
          </span>
          <span className="mt-0.5 flex min-w-0 items-center gap-1.5 text-ui-sm text-ink-soft">
            {blind && (
              <span className="shrink-0 rounded-full bg-review-soft px-1.5 text-xs font-medium text-review-ink">
                Chờ bạn đánh giá
              </span>
            )}
            {lifeSign && (
              <span className="shrink-0 rounded-full bg-p1-soft px-1.5 text-xs font-medium text-p1-ink">
                Có dấu hiệu tính mạng
              </span>
            )}
            {f && (
              <span
                className={cn(
                  "shrink-0 rounded-full px-1.5 text-xs font-medium",
                  f.tone === "danger"
                    ? "bg-p1-soft text-p1-ink"
                    : f.tone === "warn"
                      ? "bg-review-soft text-review-ink"
                      : "bg-primary/12 text-primary",
                )}
              >
                {f.text}
              </span>
            )}
            <span className="truncate">{closed ? STATE_VI[r.state] : summary(r)}</span>
            {sources.length > 0 && <SourceLabels sources={sources} focusable={false} />}
          </span>
        </span>
        {!closed && (
          <span className="text-right">
            <WaitText min={wait} late={late} />
            <span className="sr-only">Chờ {fmtDurationLong(wait)}</span>
          </span>
        )}
      </button>
    </li>
  );
});

const CHIP =
  "inline-flex h-7 shrink-0 items-center gap-1.5 rounded-full px-2.5 text-ui-sm transition-colors hover:bg-secondary aria-pressed:bg-select";
const ICON_BUTTON =
  "grid size-8 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink";

interface QueueProps {
  rows: IncidentView[];
  all: IncidentView[];
  loading: boolean;
  error: boolean;
  filters: QueueFilters;
  onFilters: (f: QueueFilters) => void;
  selectedId: string | null;
  onSelect: (id: string) => void;
  hoverId: string | null;
  onHover: (id: string | null) => void;
  pending: Set<string>;
  overdue: Set<string>;
  now: string | undefined;
  searchRef: React.RefObject<HTMLInputElement | null>;
  searchOpen: boolean;
  onSearchOpen: (open: boolean) => void;
  /** Đội đang làm nhiệm vụ / tổng số đội. */
  teams: { busy: number; total: number };
}

/**
 * Hàng đợi của Bàn trực (H-05): một dòng tiêu đề, chip lọc mức (ẩn mức 0 sự vụ) và kính lúp, danh sách, một dòng số
 * liệu. Khung (nền, viền, góc bo) do Bàn trực dựng.
 */
export const Queue = memo(function Queue({
  rows,
  all,
  loading,
  error,
  filters,
  onFilters,
  selectedId,
  onSelect,
  hoverId,
  onHover,
  pending,
  overdue,
  now,
  searchRef,
  searchOpen,
  onSearchOpen,
  teams,
}: QueueProps) {
  const listRef = useRef<HTMLUListElement>(null);
  // Phép đếm trên toàn danh sách chỉ chạy khi dữ liệu/bộ lọc đổi: bấm J/K chỉ đổi `selectedId`, không đếm lại 2 000 dòng.
  const selectedIndex = useMemo(
    () => (selectedId ? rows.findIndex((r) => r.incident_id === selectedId) : -1),
    [rows, selectedId],
  );

  // Danh sách ảo (F12 T065): 2 000 dòng vẫn chỉ vẽ phần đang thấy. Dòng đang chọn luôn nằm trong dải vẽ để
  // `aria-activedescendant` trỏ tới phần tử có thật. Dòng đầu danh sách cũng luôn có mặt để sự vụ P1 mới chen lên
  // đầu thành phần tử thật ngay, kể cả khi người trực đang cuộn ở giữa hàng đợi.
  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => listRef.current,
    estimateSize: () => ROW_HEIGHT_PX,
    overscan: OVERSCAN,
    // `<ul>` có p-2 (8px trên + 8px dưới) nằm trong chiều cao cuộn mà `getSize()` đo được. Trừ 16px ở mép cuối để
    // `scrollToIndex` đặt dòng sát mép vào trong vùng nội dung thật, không bị phần đệm dưới che mất mấy pixel.
    scrollPaddingEnd: 16,
    rangeExtractor: (range) => {
      const indexes = defaultRangeExtractor(range);
      const extra = [0, selectedIndex].filter((i) => i >= 0 && i < rows.length && !indexes.includes(i));
      if (!extra.length) return indexes;
      return [...indexes, ...extra].sort((a, b) => a - b);
    },
  });
  const selectedIndexRef = useRef(selectedIndex);
  selectedIndexRef.current = selectedIndex;

  useEffect(() => {
    if (!selectedId) return;
    const index = selectedIndexRef.current;
    if (index < 0) return;
    // Dải đang thấy (range), KHÔNG gồm overscan và không gồm dòng đang chọn do rangeExtractor luôn thêm vào:
    // dòng nằm giữa dải thì không cuộn; dòng ngoài dải (hoặc ở sát mép, chưa trọn trong khung) thì cuộn tới.
    const range = virtualizer.range;
    if (range && index > range.startIndex && index < range.endIndex) return;
    virtualizer.scrollToIndex(index, { align: "auto" });
  }, [selectedId, virtualizer]);

  const open = useMemo(() => all.filter((r) => !CLOSED_STATES.includes(r.state)), [all]);
  // F12 T042: số sự vụ đang mở theo từng xã (khóa `communeKey`) để chip xã đang lọc ghi kèm, ví dụ "Xã Hòa Mỹ 3".
  const openByCommune = useMemo(() => {
    const out: Record<string, number> = {};
    for (const r of open) {
      const name = r.location.commune?.trim();
      if (!name) continue;
      const key = communeKey(name);
      out[key] = (out[key] ?? 0) + 1;
    }
    return out;
  }, [open]);
  const counts = useMemo(
    () =>
      PRIORITY_ORDER.map((p) => ({
        p,
        n: open.filter((r) => (r.priority ?? "none") === p).length,
      })),
    [open],
  );
  const p1 = counts[0].n;
  const unranked = counts.reduce((s, c) => s + (c.p === "none" || c.p === "CHO_NGUOI_DUYET" ? c.n : 0), 0);
  const reports = useMemo(() => all.reduce((s, i) => s + i.reports, 0), [all]);
  const safe = useMemo(() => all.filter((i) => i.state === "RESOLVED").length, [all]);
  const overdueOpen = useMemo(() => open.filter((r) => overdue.has(r.incident_id)).length, [open, overdue]);
  const showingSafe = filters.group === SAFE_GROUP;

  const toggle = (p: PriorityFilter) => {
    const on = filters.priorities.includes(p);
    onFilters({
      ...filters,
      priorities: on ? filters.priorities.filter((x) => x !== p) : [...filters.priorities, p],
    });
  };

  return (
    <section aria-labelledby="queue-title" className="flex min-h-0 flex-auto flex-col">
      <h2 id="queue-title" className="sr-only">
        Hàng đợi
      </h2>
      {/* Bộ đếm "đang hiện / tổng" chỉ dành cho trình đọc màn hình (H-05 bỏ nó khỏi mắt nhìn vì chip đã nói đủ); kiểm
          thử chịu tải cũng đọc nó để so với máy chủ. */}
      <p className="sr-only">
        {rows.length} / {all.length} sự vụ
      </p>
      <h1 className="px-5 pt-4 pb-3 font-display text-ui-xl leading-tight [text-wrap:balance]">
        {/* Chưa có dữ liệu thì không được báo "không còn nơi cần cứu": người trực sẽ yên tâm nhầm. */}
        {loading ? (
          "Đang tải danh sách"
        ) : error ? (
          "Chưa tải được danh sách"
        ) : p1 > 0 ? (
          <>
            {p1} nơi cần cứu <em className="text-primary">ngay lúc này</em>
          </>
        ) : unranked > 0 ? (
          // Sự vụ chưa có mức (chờ duyệt, chờ đánh giá độc lập, hoặc tự động hóa đã dừng) vẫn có thể là P1: không được trấn an.
          <>{unranked} nơi chờ bạn xếp mức</>
        ) : (
          "Không còn nơi cần cứu ngay"
        )}
      </h1>

      {(all.length > 0 || searchOpen) && (
        <div className="flex h-10 shrink-0 items-center gap-1 border-y border-rule pr-2 pl-3">
          {searchOpen ? (
            <>
              <SearchIcon className="mx-1 size-4 shrink-0 text-ink-soft" aria-hidden />
              <input
                ref={searchRef}
                value={filters.text}
                onChange={(e) => onFilters({ ...filters, text: e.target.value })}
                placeholder="Tìm mã, xã, tên cũ"
                aria-label="Tìm theo mã phiếu hoặc địa danh"
                className="h-full min-w-0 flex-1 bg-transparent text-ui-base text-ink outline-none placeholder:text-ink-soft"
              />
              <button type="button" aria-label="Đóng tìm" onClick={() => onSearchOpen(false)} className={ICON_BUTTON}>
                <XIcon className="size-4" aria-hidden />
              </button>
            </>
          ) : (
            <>
              <div
                className="flex min-w-0 items-center gap-0.5 overflow-hidden"
                role="group"
                aria-label="Lọc theo mức ưu tiên"
              >
                {counts
                  .filter(({ p, n }) => n > 0 || filters.priorities.includes(p))
                  .map(({ p, n }) => (
                    <button
                      key={p}
                      type="button"
                      aria-pressed={filters.priorities.includes(p)}
                      aria-label={`${p === "none" ? "Chưa xếp" : PRIORITY_VI[p]}: ${n}`}
                      onClick={() => toggle(p)}
                      className={CHIP}
                    >
                      <PriorityGlyph priority={p === "none" ? null : p} size={10} />
                      <span className="font-semibold">{CHIP_TEXT[p]}</span>
                      <span className="text-ink-soft tabular">{n}</span>
                    </button>
                  ))}
              </div>
              {filters.communes.length > 0 && (
                <button
                  type="button"
                  onClick={() => onSearchOpen(true)}
                  className="inline-flex h-10 shrink-0 items-center rounded-full"
                >
                  <span className="inline-flex h-7 items-center gap-1 rounded-full bg-select px-2.5 text-ui-sm text-ink">
                    Đang lọc <span className="tabular">{filters.communes.length}</span> xã
                  </span>
                </button>
              )}
              <button
                type="button"
                aria-label="Tìm"
                onClick={() => onSearchOpen(true)}
                className={cn(ICON_BUTTON, "ml-auto")}
              >
                <SearchIcon className="size-4" aria-hidden />
              </button>
            </>
          )}
        </div>
      )}

      {searchOpen && (
        <div className="shrink-0 border-b border-rule">
          <div
            className="flex flex-wrap gap-1 px-3 pt-2 pb-2"
            role="group"
            aria-label="Lọc theo nhóm trạng thái"
          >
            {STATE_GROUPS.map((g) => (
              <button
                key={g.id}
                type="button"
                aria-pressed={filters.group === g.id}
                onClick={() => onFilters({ ...filters, group: g.id })}
                className={CHIP}
              >
                {g.label}
              </button>
            ))}
          </div>
          <CommuneFilter
            value={filters.communes}
            counts={openByCommune}
            onChange={(communes) => onFilters({ ...filters, communes })}
          />
        </div>
      )}

      {overdueOpen > 0 && (
        <p
          className="flex items-center gap-2 border-b border-rule bg-p1-soft px-5 py-2 text-ui-sm font-medium text-p1-ink"
          role="status"
        >
          <BellRingIcon className="size-4" aria-hidden />
          {overdueOpen} sự vụ P1 quá hạn chưa có đội
        </p>
      )}

      <ul
        ref={listRef}
        role="listbox"
        aria-label="Danh sách sự vụ"
        aria-activedescendant={selectedId ? `q-${selectedId}` : undefined}
        aria-busy={loading}
        className="min-h-0 flex-auto overflow-y-auto overscroll-contain p-2"
      >
        {loading &&
          Array.from({ length: 3 }).map((_, i) => (
            <li key={i} className="flex items-center gap-3 px-3 py-3" aria-hidden>
              <div className="size-3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              <div className="flex-1 space-y-2">
                <div className="h-4 w-2/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
                <div className="h-3 w-1/2 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              </div>
              <div className="h-6 w-10 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
            </li>
          ))}
        {!loading && error && (
          <li className="px-3 py-3 text-ui-sm text-ink-soft" role="status">
            Không tải được hàng đợi. Kiểm tra kết nối tới máy chủ của xã rồi tải lại trang.
          </li>
        )}
        {!loading && !error && all.length === 0 && (
          <li className="space-y-1 px-3 py-3 text-ui-sm text-ink-soft">
            <p className="font-medium text-ink">Chưa có tin kêu cứu nào.</p>
            <p>Tin đến từ cổng người dân, bot hoặc trình phát lại. Mở Diễn tập để phát kịch bản S1.</p>
          </li>
        )}
        {!loading && !error && all.length > 0 && rows.length === 0 && (
          <li className="px-3 py-3 text-ui-sm text-ink-soft">
            {filters.text
              ? "Không thấy sự vụ nào khớp."
              : showingSafe
                ? "Chưa có nơi nào đã an toàn."
                : filters.communes.length > 0
                  ? "Không có sự vụ nào ở các xã đang lọc."
                  : "Không có sự vụ nào ở mục này."}
          </li>
        )}
        {rows.length > 0 && (
          <div role="presentation" style={{ height: virtualizer.getTotalSize(), position: "relative" }}>
            {virtualizer.getVirtualItems().map((item) => {
              const r = rows[item.index];
              return (
                <QueueRow
                  key={r.incident_id}
                  row={r}
                  index={item.index}
                  start={item.start}
                  count={rows.length}
                  selected={r.incident_id === selectedId}
                  hovered={r.incident_id === hoverId}
                  now={now}
                  pending={pending}
                  overdue={overdue}
                  onSelect={onSelect}
                  onHover={onHover}
                  measureElement={virtualizer.measureElement}
                />
              );
            })}
          </div>
        )}
      </ul>

      {!error && !loading && (
        <div className="flex shrink-0 items-center justify-between gap-3 border-t border-rule px-5 py-2.5 text-ui-sm text-ink-soft">
          <span>
            <b className="font-semibold text-ink tabular">{reports}</b> tin nhận
          </span>
          <span>
            <b className="font-semibold text-ink tabular">
              {teams.busy}/{teams.total}
            </b>{" "}
            đội đang đi
          </span>
          <button
            type="button"
            aria-pressed={showingSafe}
            onClick={() =>
              onFilters({
                ...filters,
                priorities: [],
                group: showingSafe ? "open" : SAFE_GROUP,
              })
            }
            className="min-h-6 rounded-control underline-offset-4 transition-colors hover:text-ink hover:underline aria-pressed:text-ink aria-pressed:underline"
          >
            {showingSafe ? (
              "Về đang mở"
            ) : (
              <>
                <b className="font-semibold text-ink tabular">{safe}</b> đã an toàn
              </>
            )}
          </button>
        </div>
      )}
    </section>
  );
});

export function Kbd({ children }: { children: React.ReactNode }) {
  return (
    <kbd className="mx-0.5 inline-grid h-4.5 min-w-4.5 place-items-center rounded-control border border-rule-strong px-1 font-sans text-xs font-semibold text-ink">
      {children}
    </kbd>
  );
}
