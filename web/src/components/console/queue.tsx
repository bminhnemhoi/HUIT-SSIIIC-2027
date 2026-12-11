"use client";

import { cn } from "cn";
import { BellRingIcon, KeyboardIcon, SearchIcon } from "lucide-react";
import { useEffect, useRef } from "react";
import { isOutOfArea } from "@/components/map/geo";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { IncidentView, Priority } from "@/lib/api/types";
import { fmtDurationLong, minutesBetween } from "@/lib/format";
import { CLOSED_STATES, HAZARD_VI, PRIORITY_VI, STATE_GROUPS, STATE_VI, VULNERABLE_VI } from "@/lib/vocab";
import { PriorityGlyph, SourceLabels } from "./marks";

export type PriorityFilter = Priority | "none";

export interface QueueFilters {
  priorities: PriorityFilter[];
  group: string;
  text: string;
}

export const DEFAULT_FILTERS: QueueFilters = { priorities: [], group: "open", text: "" };

const PRIORITY_ORDER: PriorityFilter[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3", "none"];
const PRIORITY_FILTER_STYLE: Record<PriorityFilter, string> = {
  P1: "data-[on=true]:bg-p1-solid data-[on=true]:border-p1-solid data-[on=true]:text-on-solid",
  CHO_NGUOI_DUYET: "data-[on=true]:bg-review-soft data-[on=true]:border-review data-[on=true]:text-review-ink",
  P2: "data-[on=true]:bg-p2-solid data-[on=true]:border-p2-solid data-[on=true]:text-on-solid",
  P3: "data-[on=true]:bg-p3-solid data-[on=true]:border-p3-solid data-[on=true]:text-on-solid",
  none: "data-[on=true]:bg-ink data-[on=true]:border-ink data-[on=true]:text-background",
};

function fold(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
}

export function applyFilters(rows: IncidentView[], f: QueueFilters): IncidentView[] {
  const group = STATE_GROUPS.find((g) => g.id === f.group) ?? STATE_GROUPS[0];
  const q = fold(f.text.trim());
  return rows.filter((r) => {
    if (group.states === null && CLOSED_STATES.includes(r.state)) return false;
    if (group.states && group.states.length > 0 && !group.states.includes(r.state)) return false;
    if (f.priorities.length) {
      const key: PriorityFilter = r.priority ?? "none";
      if (!f.priorities.includes(key)) return false;
    }
    if (q) {
      const hay = fold(
        [r.ticket_code, r.incident_id, r.location.commune, r.location.old_admin, r.location.province].filter(Boolean).join(" "),
      );
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function summary(i: IncidentView): string {
  const who = i.people_count ? `${i.people_count} người` : "Chưa rõ số người";
  const what = i.hazards.length ? HAZARD_VI[i.hazards[0]] ?? i.hazards[0] : null;
  const vul = i.vulnerable.length ? VULNERABLE_VI[i.vulnerable[0]] ?? i.vulnerable[0] : null;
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

/** Thời gian chờ: số to, đơn vị nhỏ (phút dùng dấu ′, giờ ghi "giờ"). */
function WaitText({ min }: { min: number | null }) {
  if (min == null) return <>—</>;
  if (min < 60) return <>{min}′</>;
  return (
    <>
      {Math.floor(min / 60)}
      <span className="ml-0.5 font-sans text-[0.6875rem] text-ink-soft">giờ</span>
    </>
  );
}

interface QueueProps {
  rows: IncidentView[];
  all: IncidentView[];
  loading: boolean;
  error: boolean;
  filters: QueueFilters;
  onFilters: (f: QueueFilters) => void;
  selectedId: string | null;
  onSelect: (id: string) => void;
  pending: Set<string>;
  overdue: Set<string>;
  now: string | undefined;
  searchRef: React.RefObject<HTMLInputElement | null>;
}

export function Queue({
  rows,
  all,
  loading,
  error,
  filters,
  onFilters,
  selectedId,
  onSelect,
  pending,
  overdue,
  now,
  searchRef,
}: QueueProps) {
  const listRef = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (!selectedId) return;
    const el = listRef.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(selectedId)}"]`);
    el?.scrollIntoView({ block: "nearest" });
  }, [selectedId]);

  const open = all.filter((r) => !CLOSED_STATES.includes(r.state));
  const counts = PRIORITY_ORDER.map((p) => ({
    p,
    n: open.filter((r) => (r.priority ?? "none") === p).length,
  }));
  const overdueOpen = open.filter((r) => overdue.has(r.incident_id)).length;

  const toggle = (p: PriorityFilter) => {
    const on = filters.priorities.includes(p);
    onFilters({ ...filters, priorities: on ? filters.priorities.filter((x) => x !== p) : [...filters.priorities, p] });
  };

  // Mọi dòng cùng nguồn (thường gặp: chỉ bộ luật) thì ghi nhãn nguồn một lần ở đầu hàng đợi, không lặp từng dòng.
  const sourceKeys = new Set(rows.map((r) => r.result_sources.join("+")));
  const sharedSources = sourceKeys.size === 1 && rows.length ? rows[0].result_sources : null;

  return (
    <section aria-labelledby="queue-title" className="flex h-full min-h-0 flex-col">
      <div className="space-y-3 px-4 pt-4 pb-3">
        <div className="flex items-baseline justify-between">
          <h2 id="queue-title" className="text-[0.9375rem] font-semibold">
            Hàng đợi
          </h2>
          <p className="flex items-center gap-2 text-xs text-ink-soft tabular">
            {sharedSources && <SourceLabels sources={sharedSources} />}
            {rows.length} / {all.length} sự vụ
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Lọc theo mức ưu tiên">
          {counts
            .filter(({ p, n }) => p !== "none" || n > 0 || filters.priorities.includes(p))
            .map(({ p, n }) => (
              <button
                key={p}
                type="button"
                data-on={filters.priorities.includes(p)}
                aria-pressed={filters.priorities.includes(p)}
                onClick={() => toggle(p)}
                className={cn(
                  "inline-flex h-7 items-center gap-1.5 rounded-full border border-rule bg-transparent px-2.5 text-xs font-medium text-ink transition-colors hover:bg-secondary",
                  PRIORITY_FILTER_STYLE[p],
                )}
              >
                {p !== "none" && <PriorityGlyph priority={p} size={9} className="[[data-on=true]_&]:hidden" />}
                {p === "none" ? "Chưa xếp" : PRIORITY_VI[p]}
                <span className="tabular opacity-80">{n}</span>
              </button>
            ))}
        </div>
        <div className="flex gap-2">
          <div className="relative min-w-0 flex-1">
            <SearchIcon className="pointer-events-none absolute top-1/2 left-3 size-3.5 -translate-y-1/2 text-ink-soft" aria-hidden />
            <Input
              ref={searchRef}
              value={filters.text}
              onChange={(e) => onFilters({ ...filters, text: e.target.value })}
              placeholder="Tìm mã, xã, tên cũ"
              aria-label="Tìm theo mã phiếu hoặc địa danh"
              className="h-8 rounded-full border-rule bg-background/40 pl-8 text-[0.8125rem]"
            />
          </div>
          <select
            value={filters.group}
            onChange={(e) => onFilters({ ...filters, group: e.target.value })}
            aria-label="Lọc theo nhóm trạng thái"
            className="h-8 rounded-full border border-rule bg-background/40 px-3 text-[0.8125rem] text-ink"
          >
            {STATE_GROUPS.map((g) => (
              <option key={g.id} value={g.id}>
                {g.label}
              </option>
            ))}
          </select>
        </div>
        {overdueOpen > 0 && (
          <p className="flex items-center gap-2 rounded-xl bg-p1-soft px-3 py-2 text-xs font-medium text-p1-ink" role="status">
            <BellRingIcon className="size-3.5" aria-hidden />
            {overdueOpen} sự vụ P1 quá hạn chưa có đội
          </p>
        )}
      </div>

      <ul
        ref={listRef}
        role="listbox"
        aria-label="Danh sách sự vụ"
        aria-activedescendant={selectedId ? `q-${selectedId}` : undefined}
        aria-busy={loading}
        className="min-h-0 flex-1 overflow-y-auto border-t border-rule px-2 py-2"
      >
        {loading &&
          Array.from({ length: 6 }).map((_, i) => (
            <li key={i} className="flex items-center gap-3 px-3 py-3" aria-hidden>
              <div className="size-3 animate-pulse rounded-full bg-secondary" />
              <div className="flex-1 space-y-1.5">
                <div className="h-4 w-2/3 animate-pulse rounded-full bg-secondary" />
                <div className="h-3 w-1/2 animate-pulse rounded-full bg-secondary" />
              </div>
              <div className="h-6 w-8 animate-pulse rounded-md bg-secondary" />
            </li>
          ))}
        {!loading && error && (
          <li className="px-3 py-6 text-[0.8125rem] text-ink-soft" role="status">
            Không tải được hàng đợi. Kiểm tra backend (<span className="font-mono">uv run cuunan-api</span>) đang chạy.
          </li>
        )}
        {!loading && !error && all.length === 0 && (
          <li className="space-y-1 px-3 py-6 text-[0.8125rem] text-ink-soft">
            <p className="font-medium text-ink">Chưa có tin kêu cứu nào.</p>
            <p>Tin đến từ cổng người dân, bot hoặc trình phát lại. Mở Diễn tập để phát kịch bản S1.</p>
          </li>
        )}
        {!loading && !error && all.length > 0 && rows.length === 0 && (
          <li className="px-3 py-6 text-[0.8125rem] text-ink-soft">Không có sự vụ khớp bộ lọc.</li>
        )}
        {rows.map((r) => {
          const selected = r.incident_id === selectedId;
          const closed = CLOSED_STATES.includes(r.state);
          const wait = closed ? null : minutesBetween(r.first_reported_at, now);
          const noLoc = r.location.resolution === "khong_ro" || r.location.lat == null;
          const outOfArea = isOutOfArea(r.location);
          const f = closed
            ? null
            : flag(r, { pending: pending.has(r.incident_id), overdue: overdue.has(r.incident_id), outOfArea, noLoc });
          const late = wait != null && wait >= 60 && r.priority === "P1";
          return (
            <li key={r.incident_id} id={`q-${r.incident_id}`} role="option" aria-selected={selected} data-id={r.incident_id}>
              <button
                type="button"
                onClick={() => onSelect(r.incident_id)}
                className={cn(
                  "flex w-full items-center gap-3 rounded-2xl px-3 py-2.5 text-left outline-offset-[-2px] transition-colors duration-150",
                  selected ? "bg-select ring-1 ring-primary/60 ring-inset" : "hover:bg-secondary/70",
                  closed && "opacity-60",
                )}
              >
                <PriorityGlyph priority={r.priority} />
                <span className="min-w-0 flex-1">
                  <span className="flex items-baseline gap-2">
                    <span className="truncate text-[0.875rem] font-semibold">{r.location.commune ?? "Chưa rõ xã"}</span>
                    <span className="shrink-0 font-mono text-[0.6875rem] text-ink-faint">{r.ticket_code ?? ""}</span>
                  </span>
                  <span className="mt-0.5 flex min-w-0 items-center gap-1.5 text-xs text-ink-soft">
                    {f && (
                      <span
                        className={cn(
                          "shrink-0 rounded-full px-1.5 py-px text-[0.6875rem] font-medium",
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
                    {!sharedSources && <SourceLabels sources={r.result_sources} />}
                  </span>
                </span>
                {!closed && (
                  <span className="shrink-0 text-right">
                    <span className={cn("num block text-[1.375rem]", late && "text-p1-ink")}><WaitText min={wait} /></span>
                    <span className="sr-only">Chờ {fmtDurationLong(wait)}</span>
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
      <div className="flex justify-end border-t border-rule px-3 py-1.5 max-xl:hidden">
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              className="inline-flex h-7 items-center gap-1.5 rounded-full px-2.5 text-[0.75rem] text-ink-faint transition-colors hover:bg-secondary hover:text-ink"
            >
              <KeyboardIcon className="size-3.5" aria-hidden />
              Phím tắt
            </button>
          </TooltipTrigger>
          <TooltipContent side="top" className="block space-y-1 py-2 leading-5">
            <span className="block">J / K: chuyển sự vụ</span>
            <span className="block">/ : tìm</span>
            <span className="block">G: ghim vị trí</span>
            <span className="block">M: mở rộng bản đồ</span>
            <span className="block">Esc: hủy</span>
          </TooltipContent>
        </Tooltip>
      </div>
    </section>
  );
}

export function Kbd({ children }: { children: React.ReactNode }) {
  return (
    <kbd className="mx-0.5 inline-grid h-4.5 min-w-4.5 place-items-center rounded-[4px] border border-rule-strong/70 bg-secondary px-1 font-sans text-[0.6875rem] font-semibold text-ink">
      {children}
    </kbd>
  );
}
