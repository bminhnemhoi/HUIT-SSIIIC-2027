"use client";

import { cn } from "@/lib/utils";
import { useSearchParams } from "next/navigation";
import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { IncidentMap, type MapInset } from "@/components/map/incident-map";
import { NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { useFloodZones, useHealth, useIncidents, useReviews, useTeams } from "@/lib/api/queries";
import { useEventStream } from "@/lib/events";
import { activeOverdueIds } from "@/lib/overdue";
import { useMedia } from "@/lib/use-media";
import { useThrottledValue } from "@/lib/use-throttled-value";
import { IncidentDetailPanel, type DetailPart } from "./incident-detail";
import { DEFAULT_FILTERS, Queue, SAFE_GROUP, applyFilters, type QueueFilters } from "./queue";

/** Kích thước thật của một khối (ResizeObserver): bản đồ chừa đúng phần bị khối che, không đoán theo số cố định. */
function useBox(el: HTMLElement | null) {
  const [box, setBox] = useState({ w: 0, h: 0 });
  useEffect(() => {
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(() => {
      const w = Math.round(el.offsetWidth);
      const h = Math.round(el.offsetHeight);
      setBox((b) => (b.w === w && b.h === h ? b : { w, h }));
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [el]);
  return box;
}

/** Popup của Radix (menu tài khoản, chọn) đang mở: Esc là của nó, Bàn trực không lùi bước. */
const popupOpen = () => document.querySelector("[data-radix-popper-content-wrapper]") != null;

/**
 * Bàn trực xã (F12, bố cục H-05 theo docs/design/ban-truc-xa-layout-v3.html): bản đồ phủ hết phần bên phải thanh
 * icon; hàng đợi dính góc trên trái, trạng thái và chi tiết dính góc trên phải, cả hai cao vừa nội dung. Từ 860 px trở
 * xuống hàng đợi thành tấm ở nửa dưới màn, chi tiết đè lên hàng đợi.
 */
export function DeskView() {
  const params = useSearchParams();
  const incidents = useIncidents();
  const teams = useTeams();
  const reviews = useReviews();
  const health = useHealth();
  const flood = useFloodZones();
  const { overdue } = useEventStream();
  const narrow = useMedia(NARROW_QUERY, false);

  const [selectedId, setSelectedId] = useState<string | null>(() => params.get("id"));
  // Người trực đã đóng chi tiết: không tự mở lại sự vụ đầu hàng đợi.
  const [userClosed, setUserClosed] = useState(false);
  const [filters, setFilters] = useState<QueueFilters>(DEFAULT_FILTERS);
  const [searchOpen, setSearchOpen] = useState(false);
  const [part, setPart] = useState<DetailPart | null>(null);
  const [pinActive, setPinActive] = useState(false);
  const [pendingPin, setPendingPin] = useState<[number, number] | null>(null);
  const [full, setFull] = useState(false);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const [leftEl, leftRef] = useState<HTMLDivElement | null>(null);
  const [rightEl, rightRef] = useState<HTMLDivElement | null>(null);
  const [sheetEl, sheetRef] = useState<HTMLDivElement | null>(null);
  const leftBox = useBox(leftEl);
  const rightBox = useBox(rightEl);
  const sheetBox = useBox(sheetEl);

  const all = useMemo(() => incidents.data ?? [], [incidents.data]);
  const rows = useMemo(() => applyFilters(all, filters), [all, filters]);
  // Chỉ bản đồ dùng bản tiết lưu (tối đa 4 lần/giây): sự kiện dồn về từng khung thì bản đồ không dựng lại GeoJSON
  // 2 000 điểm mỗi khung. Hàng đợi và phiếu chi tiết vẫn dùng `all` ngay.
  const mapIncidents = useThrottledValue(all, 250);
  const pendingSet = useMemo(() => new Set(reviews.data ?? []), [reviews.data]);
  // Cờ tắt khi sự vụ đã có đội hoặc đã đóng, và hiện lại nếu đội báo không tiếp cận được (lib/overdue.ts).
  const overdueSet = useMemo(() => activeOverdueIds(overdue, all), [overdue, all]);
  const teamCount = useMemo(() => {
    const list = teams.data ?? [];
    return { busy: list.filter((t) => t.status === "dang_lam_nhiem_vu").length, total: list.length };
  }, [teams.data]);
  const now = health.data?.now;
  // Máy tính: chưa chọn gì thì mở sẵn sự vụ đầu hàng đợi (khẩn cấp nhất), trừ khi người trực vừa đóng chi tiết.
  const shownId = selectedId ?? (!narrow && !userClosed && rows.length ? rows[0].incident_id : null);
  // Hàng đợi nhận `shownId` ngay; bản đồ và phiếu chi tiết vẽ sau bằng giá trị hoãn. Bấm J/K liên tiếp thì phần nặng
  // (dựng lại 2 000 điểm bản đồ, tải phiếu) chỉ chạy một lần cho sự vụ dừng lại, không chạy cho mỗi lần bấm.
  const deferredId = useDeferredValue(shownId);
  const selected = all.find((i) => i.incident_id === deferredId) ?? null;

  // Chuyển sang sự vụ khác (kể cả khi sự vụ đầu hàng đợi tự đổi) thì đóng tab và form của sự vụ cũ.
  const [partFor, setPartFor] = useState(shownId);
  if (partFor !== shownId) {
    setPartFor(shownId);
    setPart(null);
    setPinActive(false);
    setPendingPin(null);
  }

  const cancelPin = useCallback(() => {
    setPinActive(false);
    setPendingPin(null);
  }, []);
  const select = useCallback((id: string) => setSelectedId(id), []);
  const closeDetail = useCallback(() => {
    const id = shownId;
    setSelectedId(null);
    setUserClosed(true);
    setPart(null);
    cancelPin();
    if (id) {
      requestAnimationFrame(() =>
        document.querySelector<HTMLElement>(`[data-id="${CSS.escape(id)}"] button`)?.focus({ preventScroll: true }),
      );
    }
  }, [shownId, cancelPin]);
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
  const openSearch = useCallback((open: boolean) => {
    setSearchOpen(open);
    if (open) requestAnimationFrame(() => searchRef.current?.focus());
    // Đóng tìm thì bỏ chữ đã gõ và nhóm trạng thái đã chọn trong ô tìm (nhóm "đã an toàn" ở dòng số liệu giữ nguyên).
    else setFilters((f) => ({ ...f, text: "", group: f.group === SAFE_GROUP ? f.group : "open" }));
  }, []);
  const toggleFull = useCallback(() => setFull((v) => !v), []);

  // Phím tắt: ↑ ↓ (và J K) chuyển sự vụ, / tìm, G ghim vị trí, M ẩn hoặc hiện các khối, Esc lùi từng bước.
  const state = useRef({ rows, shownId, pinActive, pendingPin, searchOpen, part, closeDetail });
  useEffect(() => {
    state.current = { rows, shownId, pinActive, pendingPin, searchOpen, part, closeDetail };
  });
  useEffect(() => {
    const move = (delta: number) => {
      const { rows: list, shownId: cur } = state.current;
      if (!list.length) return;
      const i = list.findIndex((r) => r.incident_id === cur);
      const next = i < 0 ? (delta > 0 ? 0 : list.length - 1) : Math.min(list.length - 1, Math.max(0, i + delta));
      select(list[next].incident_id);
      return list[next].incident_id;
    };
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const s = state.current;
      if (e.key === "Escape") {
        if (e.defaultPrevented || popupOpen()) return;
        // Lùi từng bước: bỏ ghim, đóng tìm, đóng form hoặc tab, đóng chi tiết.
        if (s.pinActive || s.pendingPin) {
          cancelPin();
          if (s.part === "ghim") setPart(null);
        } else if (s.searchOpen) openSearch(false);
        else if (s.part) setPart(null);
        else if (s.shownId) s.closeDetail();
        else return;
        e.preventDefault();
        return;
      }
      const typing = target?.closest("input, textarea, select, [contenteditable='true'], [role='combobox'], [role='radio']");
      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
      const arrow = e.key === "ArrowDown" || e.key === "ArrowUp";
      // Mũi tên trên bản đồ đang có tiêu điểm là để di chuyển bản đồ.
      if (arrow && target?.closest(".maplibregl-canvas-container, [role='tablist'], [role='toolbar']")) return;
      if (e.key === "j" || e.key === "k" || arrow) {
        e.preventDefault();
        const id = move(e.key === "j" || e.key === "ArrowDown" ? 1 : -1);
        if (id && target?.closest("[role='listbox']")) {
          requestAnimationFrame(() =>
            document.querySelector<HTMLElement>(`[data-id="${CSS.escape(id)}"] button`)?.focus({ preventScroll: true }),
          );
        }
      } else if (e.key === "m" || e.key === "M") {
        e.preventDefault();
        setFull((v) => !v);
      } else if (e.key === "/") {
        e.preventDefault();
        openSearch(true);
      } else if ((e.key === "g" || e.key === "G") && s.shownId) {
        e.preventDefault();
        setPart("ghim");
        setPendingPin(null);
        setPinActive(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [select, cancelPin, openSearch]);

  const detailOpen = deferredId != null && !full;
  const inset: MapInset = useMemo(() => {
    if (narrow) {
      // Bản đồ nằm giữa dải trạng thái và thanh icon đáy; tấm dưới che phần cuối bản đồ.
      return { top: 52, right: 12, bottom: (detailOpen ? sheetBox.h : leftBox.h) + 12, left: 12 };
    }
    return {
      top: 56,
      right: (detailOpen ? rightBox.w : 0) + 12,
      bottom: 52,
      left: (full ? 0 : leftBox.w) + 12,
    };
  }, [narrow, detailOpen, full, leftBox, rightBox, sheetBox]);

  const detail = (
    <IncidentDetailPanel
      key={deferredId ?? "none"}
      id={deferredId}
      now={now}
      overdue={deferredId ? overdueSet.has(deferredId) : false}
      pin={pinControl}
      part={part}
      onPart={setPart}
      onClose={closeDetail}
    />
  );

  return (
    <>
      <div className={cn("fixed z-0", narrow ? "inset-x-0 top-11 bottom-13" : "inset-y-0 right-0 left-14")}>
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
          inset={inset}
          deskControls
          full={full}
          onToggleFull={toggleFull}
          hoverId={hoverId}
          onHover={setHoverId}
        />
      </div>

      <div
        ref={leftRef}
        className={cn(
          "fixed z-20 flex flex-col overflow-hidden border-rule bg-panel",
          narrow
            ? "inset-x-0 bottom-13 max-h-[46dvh] rounded-t-frame border-t"
            : "top-0 left-14 max-h-[calc(100dvh-44px)] w-[348px] rounded-br-frame border-r border-b max-[1180px]:w-[300px]",
          full && !narrow && "hidden",
        )}
      >
        <Queue
          rows={rows}
          all={all}
          loading={incidents.isPending}
          error={incidents.isError}
          filters={filters}
          onFilters={setFilters}
          selectedId={shownId}
          onSelect={select}
          hoverId={hoverId}
          onHover={setHoverId}
          pending={pendingSet}
          overdue={overdueSet}
          now={now}
          searchRef={searchRef}
          searchOpen={searchOpen}
          onSearchOpen={openSearch}
          teams={teamCount}
        />
      </div>

      <div
        ref={rightRef}
        className={cn(
          "fixed top-0 right-0 z-30 flex flex-col overflow-hidden border-b border-rule bg-panel",
          narrow ? "left-0" : "max-h-[calc(100dvh-56px)] w-[400px] rounded-bl-frame border-l max-[1180px]:w-[372px]",
        )}
      >
        <StatusCluster strip />
        {!narrow && !full && detail}
      </div>

      {narrow && deferredId && (
        <div ref={sheetRef} className="fixed inset-x-0 bottom-13 z-30 flex max-h-[62dvh] flex-col overflow-hidden rounded-t-frame bg-panel">
          {detail}
        </div>
      )}
    </>
  );
}
