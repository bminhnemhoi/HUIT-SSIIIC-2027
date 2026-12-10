"use client";

import { cn } from "cn";
import { BellRingIcon, MapPinXIcon, SearchIcon } from "lucide-react";
import { useEffect, useRef } from "react";
import { isOutOfArea } from "@/components/map/geo";
import { Input } from "@/components/ui/input";
import type { IncidentView, Priority } from "@/lib/api/types";
import { fmtDuration, fmtDurationLong, minutesBetween } from "@/lib/format";
import { CLOSED_STATES, HAZARD_VI, OUT_OF_AREA_VI, PRIORITY_VI, STATE_GROUPS, STATE_VI, VULNERABLE_VI } from "@/lib/vocab";
import { Chip, PriorityBadge, SourceLabels } from "./marks";

export type PriorityFilter = Priority | "none";

export interface QueueFilters {
  priorities: PriorityFilter[];
  group: string;
  text: string;
}

export const DEFAULT_FILTERS: QueueFilters = { priorities: [], group: "open", text: "" };

const PRIORITY_ORDER: PriorityFilter[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3", "none"];
const PRIORITY_FILTER_STYLE: Record<PriorityFilter, string> = {
  P1: "data-[on=true]:bg-p1-ink data-[on=true]:border-p1-ink data-[on=true]:text-white",
  CHO_NGUOI_DUYET: "data-[on=true]:bg-review-soft data-[on=true]:border-review data-[on=true]:text-review-ink",
  P2: "data-[on=true]:bg-p2-ink data-[on=true]:border-p2-ink data-[on=true]:text-white",
  P3: "data-[on=true]:bg-p3-ink data-[on=true]:border-p3-ink data-[on=true]:text-white",
  none: "data-[on=true]:bg-ink data-[on=true]:border-ink data-[on=true]:text-white",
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
  const parts: string[] = [];
  if (i.hazards.length) parts.push(i.hazards.map((h) => HAZARD_VI[h] ?? h).join(", "));
  if (i.vulnerable.length) parts.push(i.vulnerable.map((v) => VULNERABLE_VI[v] ?? v).join(", "));
  parts.push(i.people_count ? `${i.people_count} người` : "chưa rõ số người");
  return parts.join(" · ");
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

  return (
    <section aria-labelledby="queue-title" className="flex h-full min-h-0 flex-col border-r border-rule bg-panel">
      <div className="space-y-2 border-b border-rule px-3 pt-3 pb-2.5">
        <div className="flex items-baseline justify-between">
          <h2 id="queue-title" className="text-[0.9375rem] font-semibold">
            Hàng đợi
          </h2>
          <p className="text-xs text-ink-soft tabular">
            {rows.length}/{all.length} sự vụ
          </p>
        </div>
        <div className="flex flex-wrap gap-1" role="group" aria-label="Lọc theo mức ưu tiên">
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
                "inline-flex h-6 items-center gap-1 rounded-sm border border-rule-strong/60 bg-panel px-1.5 text-xs font-medium text-ink transition-colors hover:bg-secondary",
                PRIORITY_FILTER_STYLE[p],
              )}
            >
              {p === "none" ? "Chưa xếp" : PRIORITY_VI[p]}
              <span className="tabular opacity-80">{n}</span>
            </button>
          ))}
        </div>
        <div className="flex gap-1.5">
          <div className="relative min-w-0 flex-1">
            <SearchIcon className="pointer-events-none absolute top-1/2 left-2 size-3.5 -translate-y-1/2 text-ink-soft" aria-hidden />
            <Input
              ref={searchRef}
              value={filters.text}
              onChange={(e) => onFilters({ ...filters, text: e.target.value })}
              placeholder="Mã phiếu, xã, tên cũ…  ( / )"
              aria-label="Tìm theo mã phiếu hoặc địa danh"
              className="h-7 pl-7 text-[0.8125rem]"
            />
          </div>
          <select
            value={filters.group}
            onChange={(e) => onFilters({ ...filters, group: e.target.value })}
            aria-label="Lọc theo nhóm trạng thái"
            className="h-7 rounded-md border border-input bg-panel px-1.5 text-[0.8125rem] text-ink"
          >
            {STATE_GROUPS.map((g) => (
              <option key={g.id} value={g.id}>
                {g.label}
              </option>
            ))}
          </select>
        </div>
        {overdueOpen > 0 && (
          <p className="flex items-center gap-1.5 rounded-sm border border-p1/40 bg-p1-soft px-2 py-1 text-xs font-medium text-p1-ink">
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
        className="min-h-0 flex-1 overflow-y-auto"
      >
        {loading &&
          Array.from({ length: 8 }).map((_, i) => (
            <li key={i} className="space-y-1.5 border-b border-rule px-3 py-2.5" aria-hidden>
              <div className="h-4 w-2/3 animate-pulse rounded-sm bg-secondary" />
              <div className="h-3 w-5/6 animate-pulse rounded-sm bg-secondary" />
            </li>
          ))}
        {!loading && error && (
          <li className="px-3 py-6 text-[0.8125rem] text-ink-soft">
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
          return (
            <li key={r.incident_id} id={`q-${r.incident_id}`} role="option" aria-selected={selected} data-id={r.incident_id}>
              <button
                type="button"
                onClick={() => onSelect(r.incident_id)}
                className={cn(
                  "block w-full border-b border-rule px-3 py-2 text-left outline-offset-[-2px] transition-colors",
                  selected ? "bg-select ring-1 ring-primary ring-inset" : "hover:bg-secondary/70",
                  closed && "opacity-70",
                )}
              >
                <span className="flex items-center gap-2">
                  <PriorityBadge priority={r.priority} />
                  <span className="font-mono text-[0.8125rem] font-semibold tracking-wide">{r.ticket_code ?? "—"}</span>
                  <span className="min-w-0 flex-1 truncate text-[0.8125rem] text-ink-soft">
                    {r.location.commune ?? "Chưa rõ xã"}
                  </span>
                  {closed ? (
                    <span className="text-xs text-ink-soft">{STATE_VI[r.state]}</span>
                  ) : (
                    <span
                      className={cn("text-xs tabular", wait != null && wait >= 60 && r.priority === "P1" ? "font-semibold text-p1-ink" : "text-ink")}
                      title={`Chờ ${fmtDurationLong(wait)} kể từ tin đầu tiên (theo đồng hồ hệ thống)`}
                    >
                      {fmtDuration(wait)}
                    </span>
                  )}
                </span>
                <span className="mt-0.5 block truncate text-[0.8125rem] text-ink">{summary(r)}</span>
                <span className="mt-1 flex flex-wrap items-center gap-1">
                  {!closed && <Chip tone="quiet">{STATE_VI[r.state]}</Chip>}
                  {pending.has(r.incident_id) && <Chip tone="warn">chờ duyệt</Chip>}
                  {overdue.has(r.incident_id) && !closed && <Chip tone="danger">P1 quá hạn</Chip>}
                  {outOfArea ? (
                    <Chip tone="warn">
                      <MapPinXIcon className="size-3" aria-hidden /> {OUT_OF_AREA_VI}
                    </Chip>
                  ) : (
                    noLoc && <Chip tone="warn">thiếu vị trí</Chip>
                  )}
                  {r.reports > 1 && <Chip tone="info">đã gộp {r.reports} tin</Chip>}
                  <SourceLabels sources={r.result_sources} />
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <p className="border-t border-rule px-3 py-1.5 text-xs text-ink-soft">
        <Kbd>J</Kbd>/<Kbd>K</Kbd> chuyển sự vụ · <Kbd>/</Kbd> tìm · <Kbd>G</Kbd> ghim vị trí · <Kbd>Esc</Kbd> hủy
      </p>
    </section>
  );
}

export function Kbd({ children }: { children: React.ReactNode }) {
  return (
    <kbd className="mx-0.5 inline-grid h-4.5 min-w-4.5 place-items-center rounded-[3px] border border-rule-strong/70 bg-panel px-1 font-sans text-[0.6875rem] font-semibold text-ink">
      {children}
    </kbd>
  );
}
