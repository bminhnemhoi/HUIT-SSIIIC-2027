"use client";

import { cn } from "cn";
import { MaximizeIcon, PanelsLeftRightIcon } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ManualCallDialog } from "@/components/manual-call-dialog";
import { IncidentMap, type MapInset } from "@/components/map/incident-map";
import { useFloodZones, useHealth, useIncidents, useReplay, useReviews, useTeams } from "@/lib/api/queries";
import type { IncidentView, Team } from "@/lib/api/types";
import { useEventStream } from "@/lib/events";
import { activeOverdueIds } from "@/lib/overdue";
import { useMedia } from "@/lib/use-media";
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
  const open = all.filter((i) => !CLOSED_STATES.includes(i.state));
  const p1 = open.filter((i) => i.priority === "P1").length;
  const reports = all.reduce((s, i) => s + i.reports, 0);
  const busy = teams.filter((t) => t.status === "dang_lam_nhiem_vu").length;
  const safe = all.filter((i) => i.state === "RESOLVED").reduce((s, i) => s + (i.people_count ?? 0), 0);
  const stats: [string, string][] = [
    [String(reports), "tin nhận"],
    [String(open.length), "sự vụ mở"],
    [teams.length ? `${busy}/${teams.length}` : "0", "đội đang đi"],
    [String(safe), "đã an toàn"],
  ];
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
  const [callOpen, setCallOpen] = useState(false);
  const [pendingPin, setPendingPin] = useState<[number, number] | null>(null);
  // Sa bàn 3D (#41): bản đồ báo khi sa bàn mở, lúc đó thu hai bảng bên như chế độ "Mở rộng" để cảnh có chỗ.
  const [sandboxOn, setSandboxOn] = useState(false);
  const [sandboxReq, setSandboxReq] = useState<{ center: [number, number]; key: number } | null>(null);
  const sandboxSeq = useRef(0);
  const openSandbox = useCallback((center: [number, number]) => {
    sandboxSeq.current += 1;
    // Đang chờ bấm bản đồ để ghim thì thôi: trong sa bàn cú bấm không còn là chọn điểm ghim.
    setPinActive(false);
    setSandboxReq({ center, key: sandboxSeq.current });
  }, []);
  // Bản đồ báo sa bàn mở hay đóng. Yêu cầu mở chỉ có nghĩa khi sa bàn đang mở: để lại thì bản đồ dựng lại (đổi cỡ cửa sổ qua
  // mốc 1024 px làm bố cục khác) sẽ thấy yêu cầu cũ "chưa xử lý" và tự mở lại sa bàn.
  const onSandboxActive = useCallback((active: boolean) => {
    setSandboxOn(active);
    if (!active) setSandboxReq(null);
  }, []);
  const wideFull = full || sandboxOn;
  const searchRef = useRef<HTMLInputElement>(null);

  const all = useMemo(() => incidents.data ?? [], [incidents.data]);
  const rows = useMemo(() => applyFilters(all, filters), [all, filters]);
  const pendingSet = useMemo(() => new Set(reviews.data ?? []), [reviews.data]);
  // Cờ tắt khi sự vụ đã có đội hoặc đã đóng, và hiện lại nếu đội báo không tiếp cận được (lib/overdue.ts).
  const overdueSet = useMemo(() => activeOverdueIds(overdue, all), [overdue, all]);
  const now = health.data?.now;
  // Máy tính: chưa chọn gì thì mở sẵn sự vụ đứng đầu hàng đợi (khẩn cấp nhất), để phiếu không trống.
  const shownId = selectedId ?? (wide && rows.length ? rows[0].incident_id : null);
  const selected = all.find((i) => i.incident_id === shownId) ?? null;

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

  // Phím tắt: J/K (và ↑/↓ khi đang ở hàng đợi) chuyển sự vụ, / tìm, G ghim vị trí, Esc hủy.
  const state = useRef({ rows, selectedId: shownId, pinActive, pendingPin, sandboxOn });
  useEffect(() => {
    state.current = { rows, selectedId: shownId, pinActive, pendingPin, sandboxOn };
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
      // Sa bàn mở thì hai bảng bên đã thu lại (inert) và không còn nút «Mở rộng»: phím tắt chỉ có thể tác động ngầm lên
      // những thứ người trực không thấy (M đổi trạng thái «mở rộng» bị ẩn, J/K đổi sự vụ, G bật chế độ ghim).
      if (state.current.sandboxOn) return;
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
      } else if (e.key === "c" || e.key === "C") {
        e.preventDefault();
        setCallOpen(true);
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
      incidents={all}
      teams={teams.data ?? []}
      flood={flood.data}
      selectedId={shownId}
      onSelect={select}
      pinMode={pinActive}
      pendingPin={pendingPin}
      onPick={pick}
      pinTarget={selected?.ticket_code ?? null}
      inset={wide ? (wideFull ? FULL_INSET : roomy ? DESK_INSET : DESK_INSET_MD) : NO_INSET}
      sandbox3d
      sandboxRequest={sandboxReq}
      onSandboxActive={onSandboxActive}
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
      key={shownId ?? "none"}
      id={shownId}
      now={now}
      overdue={shownId ? overdueSet.has(shownId) : false}
      pin={{
        active: pinActive,
        pending: pendingPin,
        start: () => {
          setPendingPin(null);
          setPinActive(true);
        },
        cancel: cancelPin,
      }}
      sandbox={{ open: openSandbox }}
    />
  );
  const summary = <ShiftSummary all={all} teams={teams.data ?? []} scenario={replay.data?.scenario_id} />;
  // F05 T041: phím C mở hộp nhập tay cuộc gọi (cán bộ trực)
  const callDialog = <ManualCallDialog open={callOpen} onOpenChange={setCallOpen} />;

  if (!wide) {
    // Màn hẹp: xếp dọc, bản đồ giữa tổng quan và hàng đợi.
    return (
      <>
        <div className="flex flex-col gap-3 px-3">
          {summary}
          <div className="h-[52vh] overflow-hidden rounded-3xl border border-rule">{map}</div>
          <div className="glass max-h-[70vh] overflow-hidden rounded-3xl">{queue}</div>
          <div className="overflow-hidden rounded-3xl">{detail}</div>
        </div>
        {callDialog}
      </>
    );
  }

  return (
    <>
      <div className="fixed inset-0 z-0">{map}</div>
      <div className="map-vignette pointer-events-none fixed inset-0 z-10" aria-hidden />
      <div
        className={cn(
          "fixed top-[72px] bottom-4 left-[88px] z-20 flex w-[18.5rem] flex-col gap-3 xl:w-[22rem] transition-[translate,opacity] duration-500 ease-[cubic-bezier(0.32,0.72,0,1)]",
          wideFull && "pointer-events-none -translate-x-[calc(100%+7rem)] opacity-0",
        )}
        inert={wideFull}
      >
        {summary}
        <div className="glass min-h-0 flex-1 overflow-hidden rounded-3xl">{queue}</div>
      </div>
      <div
        className={cn(
          "fixed top-[72px] right-4 bottom-4 z-20 w-[21rem] xl:w-[26rem] transition-[translate,opacity] duration-500 ease-[cubic-bezier(0.32,0.72,0,1)]",
          wideFull && "pointer-events-none translate-x-[calc(100%+2rem)] opacity-0",
        )}
        inert={wideFull}
      >
        {detail}
      </div>
      {/* Khi sa bàn đang mở, bảng sa bàn thay chỗ hai bảng bên nên nút "Mở rộng" không còn tác dụng. */}
      {!sandboxOn && (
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
      )}
      {callDialog}
    </>
  );
}
