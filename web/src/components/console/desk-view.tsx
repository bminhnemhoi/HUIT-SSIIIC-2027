"use client";

import { cn } from "cn";
import { MaximizeIcon, PanelsLeftRightIcon } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { IncidentMap, type MapInset } from "@/components/map/incident-map";
import { useFloodZones, useHealth, useIncidents, useReplay, useReviews, useTeams } from "@/lib/api/queries";
import type { IncidentView, Team } from "@/lib/api/types";
import { useEventStream } from "@/lib/events";
import { activeOverdueIds } from "@/lib/overdue";
import { useMedia } from "@/lib/use-media";
import { useThrottledValue } from "@/lib/use-throttled-value";
import { CLOSED_STATES } from "@/lib/vocab";
import { CountUp } from "@/lib/count-up";
import { IncidentDetailPanel } from "./incident-detail";
import { DEFAULT_FILTERS, Kbd, Queue, applyFilters, type QueueFilters } from "./queue";

/** Vùng bản đồ bị thẻ nổi che trên máy tính: cột trái 88 + 352 + 12, cột phải 16 + 416 + 12, thanh trên 72. */
const DESK_INSET: MapInset = { top: 72, right: 444, bottom: 16, left: 452 };
/** Dưới 1280px: cột trái 18.5rem, cột phải 21rem. */
const DESK_INSET_MD: MapInset = { top: 72, right: 364, bottom: 16, left: 396 };
const NO_INSET: MapInset = { top: 0, right: 0, bottom: 0, left: 0 };
/** Chế độ toàn bản đồ: chỉ chừa thanh trên và thanh bên. */
const FULL_INSET: MapInset = { top: 72, right: 16, bottom: 64, left: 88 };

/** Thẻ tổng quan ca trực: một câu lớn và bốn con số, không thêm gì khác. */
function ShiftSummary({ all, teams, scenario }: { all: IncidentView[]; teams: Team[]; scenario?: string | null }) {
  // Chỉ đếm lại khi dữ liệu đổi: đổi sự vụ đang chọn (J/K) không phải quét lại 2 000 dòng.
  const open = useMemo(() => all.filter((i) => !CLOSED_STATES.includes(i.state)), [all]);
  const p1 = useMemo(() => open.filter((i) => i.priority === "P1").length, [open]);
  const reports = useMemo(() => all.reduce((s, i) => s + i.reports, 0), [all]);
  const busy = useMemo(() => teams.filter((t) => t.status === "dang_lam_nhiem_vu").length, [teams]);
  const safe = useMemo(
    () => all.filter((i) => i.state === "RESOLVED").reduce((s, i) => s + (i.people_count ?? 0), 0),
    [all],
  );
  const stats = useMemo<[string, string][]>(
    () => [
      [String(reports), "tin nhận"],
      [String(open.length), "sự vụ mở"],
      [teams.length ? `${busy}/${teams.length}` : "0", "đội đang đi"],
      [String(safe), "đã an toàn"],
    ],
    [reports, open, teams, busy, safe],
  );
  return (
    <section aria-label="Tổng quan ca trực" className="glass rounded-3xl p-5">
      <p className="truncate text-xs text-ink-soft">{scenario ? `Phát lại ${scenario}` : "Ca trực hiện tại"}</p>
      <h1 className="mt-1.5 font-display text-[1.875rem] leading-[1.1]">
        {p1 > 0 ? (
          <>
            {p1} nơi cần cứu
            <br />
            <em className="text-primary">ngay lúc này</em>
          </>
        ) : open.length > 0 ? (
          <>
            {open.length} sự vụ
            <br />
            <em className="text-primary">đang theo dõi</em>
          </>
        ) : (
          <>
            Chưa có tin
            <br />
            <em className="text-primary">kêu cứu nào</em>
          </>
        )}
      </h1>
      <dl className="mt-4 grid grid-cols-4 gap-2 border-t border-rule pt-4 xl:gap-3">
        {stats.map(([v, l]) => (
          <div key={l} className="min-w-0">
            <dd className="num text-[1.5rem]">{/^\d+$/.test(v) ? <CountUp value={Number(v)} /> : v}</dd>
            <dt className="mt-1.5 text-[0.6875rem] leading-tight whitespace-nowrap text-ink-soft xl:text-xs">{l}</dt>
          </div>
        ))}
      </dl>
    </section>
  );
}

/** Bàn trực xã (F12): bản đồ là sân khấu; tổng quan + hàng đợi nổi bên trái, phiếu sự vụ bên phải. SSE trực tiếp. */
export function DeskView() {
  const params = useSearchParams();
  const incidents = useIncidents();
  const teams = useTeams();
  const reviews = useReviews();
  const health = useHealth();
  const flood = useFloodZones();
  const replay = useReplay();
  const { overdue } = useEventStream();
  const wide = useMedia("(min-width: 1024px)");
  const roomy = useMedia("(min-width: 1280px)");

  const [selectedId, setSelectedId] = useState<string | null>(() => params.get("id"));
  const [filters, setFilters] = useState<QueueFilters>(DEFAULT_FILTERS);
  const [pinActive, setPinActive] = useState(false);
  const [full, setFull] = useState(false);
  const [pendingPin, setPendingPin] = useState<[number, number] | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const all = useMemo(() => incidents.data ?? [], [incidents.data]);
  const rows = useMemo(() => applyFilters(all, filters), [all, filters]);
  // Chỉ bản đồ dùng bản tiết lưu (tối đa 4 lần/giây): sự kiện dồn về từng khung thì bản đồ không dựng lại GeoJSON
  // 2 000 điểm mỗi khung. Hàng đợi, tổng quan và phiếu chi tiết vẫn dùng `all` ngay.
  const mapIncidents = useThrottledValue(all, 250);
  const pendingSet = useMemo(() => new Set(reviews.data ?? []), [reviews.data]);
  // Cờ tắt khi sự vụ đã có đội hoặc đã đóng, và hiện lại nếu đội báo không tiếp cận được (lib/overdue.ts).
  const overdueSet = useMemo(() => activeOverdueIds(overdue, all), [overdue, all]);
  const now = health.data?.now;
  // Máy tính: chưa chọn gì thì mở sẵn sự vụ đứng đầu hàng đợi (khẩn cấp nhất), để phiếu không trống.
  const shownId = selectedId ?? (wide && rows.length ? rows[0].incident_id : null);
  // Hàng đợi nhận `shownId` ngay; bản đồ và phiếu chi tiết vẽ sau bằng giá trị hoãn. Bấm J/K liên tiếp thì phần nặng
  // (dựng lại 2 000 điểm bản đồ, tải phiếu) chỉ chạy một lần cho sự vụ dừng lại, không chạy cho mỗi lần bấm.
  const deferredId = useDeferredValue(shownId);
  const selected = all.find((i) => i.incident_id === deferredId) ?? null;

  const cancelPin = useCallback(() => {
    setPinActive(false);
    setPendingPin(null);
  }, []);
  const select = useCallback(
    (id: string) => {
      setSelectedId(id);
      cancelPin();
    },
    [cancelPin],
  );
  const pick = useCallback((p: [number, number]) => {
    setPendingPin(p);
    setPinActive(false);
  }, []);
  const startPin = useCallback(() => {
    setPendingPin(null);
    setPinActive(true);
  }, []);
  // Đối tượng này được truyền nguyên xuống phiếu chi tiết; giữ ổn định để `memo` của phiếu có tác dụng.
  const pinControl = useMemo(
    () => ({ active: pinActive, pending: pendingPin, start: startPin, cancel: cancelPin }),
    [pinActive, pendingPin, startPin, cancelPin],
  );

  // Phím tắt: J/K (và ↑/↓ khi đang ở hàng đợi) chuyển sự vụ, / tìm, G ghim vị trí, Esc hủy.
  const state = useRef({ rows, selectedId: shownId, pinActive, pendingPin });
  useEffect(() => {
    state.current = { rows, selectedId: shownId, pinActive, pendingPin };
  });
  useEffect(() => {
    const move = (delta: number) => {
      const { rows: list, selectedId: cur } = state.current;
      if (!list.length) return;
      const i = list.findIndex((r) => r.incident_id === cur);
      const next = i < 0 ? (delta > 0 ? 0 : list.length - 1) : Math.min(list.length - 1, Math.max(0, i + delta));
      select(list[next].incident_id);
      return list[next].incident_id;
    };
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (e.key === "Escape" && (state.current.pinActive || state.current.pendingPin)) {
        e.preventDefault();
        cancelPin();
        return;
      }
      const typing = target?.closest("input, textarea, select, [contenteditable='true'], [role='combobox'], [role='radio']");
      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
      const inQueue = Boolean(target?.closest("[role='listbox']"));
      if (e.key === "j" || e.key === "k" || (inQueue && (e.key === "ArrowDown" || e.key === "ArrowUp"))) {
        e.preventDefault();
        const id = move(e.key === "j" || e.key === "ArrowDown" ? 1 : -1);
        if (inQueue && id) {
          requestAnimationFrame(() =>
            document.querySelector<HTMLElement>(`[data-id="${CSS.escape(id)}"] button`)?.focus({ preventScroll: true }),
          );
        }
      } else if (e.key === "m" || e.key === "M") {
        e.preventDefault();
        setFull((v) => !v);
      } else if (e.key === "/") {
        e.preventDefault();
        searchRef.current?.focus();
      } else if ((e.key === "g" || e.key === "G") && state.current.selectedId) {
        e.preventDefault();
        setPendingPin(null);
        setPinActive(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [select, cancelPin]);

  const map = (
    <IncidentMap
      incidents={mapIncidents}
      teams={teams.data ?? []}
      flood={flood.data}
      selectedId={deferredId}
      onSelect={select}
      pinMode={pinActive}
      pendingPin={pendingPin}
      onPick={pick}
      pinTarget={selected?.ticket_code ?? null}
      inset={wide ? (full ? FULL_INSET : roomy ? DESK_INSET : DESK_INSET_MD) : NO_INSET}
    />
  );
  const queue = (
    <Queue
      rows={rows}
      all={all}
      loading={incidents.isPending}
      error={incidents.isError}
      filters={filters}
      onFilters={setFilters}
      selectedId={shownId}
      onSelect={select}
      pending={pendingSet}
      overdue={overdueSet}
      now={now}
      searchRef={searchRef}
    />
  );
  const detail = (
    <IncidentDetailPanel
      key={deferredId ?? "none"}
      id={deferredId}
      now={now}
      overdue={deferredId ? overdueSet.has(deferredId) : false}
      pin={pinControl}
    />
  );
  const summary = <ShiftSummary all={all} teams={teams.data ?? []} scenario={replay.data?.scenario_id} />;

  if (!wide) {
    // Màn hẹp: xếp dọc, bản đồ giữa tổng quan và hàng đợi.
    return (
      <div className="flex flex-col gap-3 px-3">
        {summary}
        <div className="h-[52vh] overflow-hidden rounded-3xl border border-rule">{map}</div>
        <div className="glass max-h-[70vh] overflow-hidden rounded-3xl">{queue}</div>
        <div className="overflow-hidden rounded-3xl">{detail}</div>
      </div>
    );
  }

  return (
    <>
      <div className="fixed inset-0 z-0">{map}</div>
      <div className="map-vignette pointer-events-none fixed inset-0 z-10" aria-hidden />
      <div
        className={cn(
          "fixed top-[72px] bottom-4 left-[88px] z-20 flex w-[18.5rem] flex-col gap-3 xl:w-[22rem] transition-[translate,opacity] duration-500 ease-[cubic-bezier(0.32,0.72,0,1)]",
          full && "pointer-events-none -translate-x-[calc(100%+7rem)] opacity-0",
        )}
        inert={full}
      >
        {summary}
        <div className="glass min-h-0 flex-1 overflow-hidden rounded-3xl">{queue}</div>
      </div>
      <div
        className={cn(
          "fixed top-[72px] right-4 bottom-4 z-20 w-[21rem] xl:w-[26rem] transition-[translate,opacity] duration-500 ease-[cubic-bezier(0.32,0.72,0,1)]",
          full && "pointer-events-none translate-x-[calc(100%+2rem)] opacity-0",
        )}
        inert={full}
      >
        {detail}
      </div>
      <button
        type="button"
        onClick={() => setFull((v) => !v)}
        aria-pressed={full}
        className={cn(
          "chrome-surface fixed bottom-5 z-30 flex h-10 -translate-x-1/2 items-center gap-2 rounded-full px-4 text-[0.8125rem] font-medium transition-[left] duration-500 ease-[cubic-bezier(0.32,0.72,0,1)] hover:bg-secondary",
          full ? "left-1/2" : "left-[calc(396px+(100vw-396px-364px)/2)] max-xl:w-10 max-xl:justify-center max-xl:px-0 xl:left-[calc(452px+(100vw-452px-444px)/2)]",
        )}
      >
        {full ? <PanelsLeftRightIcon className="size-4" aria-hidden /> : <MaximizeIcon className="size-4" aria-hidden />}
        <span className={cn(!full && "max-xl:sr-only")}>{full ? "Thu lại" : "Mở rộng"}</span>
        <span className={cn(!full && "max-xl:hidden")}>
          <Kbd>M</Kbd>
        </span>
      </button>
    </>
  );
}
