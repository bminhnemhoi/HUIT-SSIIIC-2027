"use client";

import { cn } from "@/lib/utils";
import dynamic from "next/dynamic";
import { useSearchParams } from "next/navigation";
import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { ManualCallDialog } from "@/components/manual-call-dialog";
import { ClosurePanel, closureLink, useClosureDraft } from "@/components/map/closure-draw";
import type { MapFocus } from "@/components/map/closure-layer";
import { IncidentMap, type MapInset } from "@/components/map/incident-map";
import { useDeskMap } from "@/components/desk3d/use-desk-map";
import { NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { useFloodZones, useHealth, useIncidents, useReviews, useTeams } from "@/lib/api/queries";
import { useAutomation } from "@/lib/api/gd1-queries";
import { CLOSURE_ROLES } from "@/lib/api/queries-ban-do";
import type { Team } from "@/lib/api/types";
import { useEventStream } from "@/lib/events";
import { useIdentity } from "@/lib/identity";
import { activeOverdueIds } from "@/lib/overdue";
import { useMedia } from "@/lib/use-media";
import { useThrottledValue } from "@/lib/use-throttled-value";
import { CallbackQueue, CallbackQueueFooter } from "./callback-queue";
import { HouseholdFooter, HouseholdReview } from "./household-review";
import { IncidentDetailPanel, type DetailPart } from "./incident-detail";
import { NeedsReview, NeedsReviewFooter } from "./needs-review";
import { DEFAULT_FILTERS, Queue, SAFE_GROUP, applyFilters, byCommunes, manualOrder, sortBlindPendingFirst, type QueueFilters } from "./queue";

/** Cảnh 3D nặng (three.js): chỉ tải khi Bàn trực thật sự mở ở 3D. */
const DeskMap3D = dynamic(() => import("@/components/desk3d/desk-map-3d").then((m) => m.DeskMap3D), { ssr: false });

/** Thẻ thay chỗ hàng đợi trong khối trái: "Rà soát hộ", "Tin cần người xem", "Vùng chặn đường", "Cần gọi lại", hoặc không có gì (hiện hàng đợi). */
type LeftPanel = "households" | "needs-review" | "closures" | "callback" | null;

const NO_TEAMS: Team[] = [];

/** Khóa lưu lựa chọn lọc xã trong trình duyệt (F12 AC-F12-17: tải lại trang vẫn giữ). */
const COMMUNES_KEY = "desk.communes";

/** Đọc danh sách xã đã lưu; hỏng, sai dạng hoặc bộ nhớ bị chặn thì trả rỗng. */
function readSavedCommunes(): string[] {
  try {
    const raw = window.localStorage.getItem(COMMUNES_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === "string" && x.trim() !== "") : [];
  } catch {
    return [];
  }
}

function saveCommunes(communes: string[]): void {
  try {
    if (communes.length) window.localStorage.setItem(COMMUNES_KEY, JSON.stringify(communes));
    else window.localStorage.removeItem(COMMUNES_KEY);
  } catch {
    /* chế độ riêng tư: vẫn lọc trong phiên này */
  }
}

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

/** Con trỏ đang ở trong một form của phiếu sự vụ, và form đó đã có ô có chữ. */
const hasTypedText = (target: HTMLElement) =>
  Array.from(
    target.closest('aside[aria-label^="Phiếu sự vụ"] form')?.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>(
      "input:not([type='radio'], [type='checkbox']), textarea",
    ) ?? [],
  ).some((field) => field.value.trim() !== "");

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
  // F13 T039 (AC-F13-22): tự động hóa đã dừng thì hàng đợi thành hàng thủ công, chưa có mức xếp theo giờ đến.
  const stopped = useAutomation().data?.state === "DA_DUNG";
  const flood = useFloodZones();
  const { overdue } = useEventStream();
  const narrow = useMedia(NARROW_QUERY, false);
  const deskMap = useDeskMap(narrow);

  const [selectedId, setSelectedId] = useState<string | null>(() => params.get("id"));
  // Bấm "Xem" ở thông báo khi đang đứng sẵn tại Bàn trực: địa chỉ đổi thì chọn đúng sự vụ đó.
  const linked = params.get("id");
  const [seenLink, setSeenLink] = useState(linked);
  if (linked !== seenLink) {
    setSeenLink(linked);
    if (linked) setSelectedId(linked);
  }
  // Người trực đã đóng chi tiết: không tự mở lại sự vụ đầu hàng đợi.
  const [userClosed, setUserClosed] = useState(false);
  const [filters, setFilters] = useState<QueueFilters>(DEFAULT_FILTERS);
  const [searchOpen, setSearchOpen] = useState(false);
  const [part, setPart] = useState<DetailPart | null>(null);
  // Thẻ "Rà soát hộ" / "Tin cần người xem" thay chỗ hàng đợi trong khối trái khi người trực bấm dòng đếm ở cuối.
  const [panel, setPanel] = useState<LeftPanel>(() => (closureLink(params) ? "closures" : null));
  // F23 T027: vẽ vùng chặn đường. Màn khác mở sẵn công cụ bằng `/?ve=chan&lat=…&lng=…`; đang đứng ở đây mà địa chỉ đổi thì
  // cũng mở, như liên kết `?id=`.
  const canClose = CLOSURE_ROLES.includes(useIdentity().role);
  const closureDraft = useClosureDraft();
  const drawing = panel === "closures";
  const [mapFocus, setMapFocus] = useState<MapFocus | null>(() => {
    const at = closureLink(params)?.at;
    return at ? { at, reported: true, key: 1 } : null;
  });
  const linkKey = closureLink(params) ? params.toString() : null;
  const [seenClosureLink, setSeenClosureLink] = useState(linkKey);
  if (linkKey !== seenClosureLink) {
    setSeenClosureLink(linkKey);
    const at = closureLink(params)?.at;
    if (linkKey) setPanel("closures");
    if (at) setMapFocus((f) => ({ at, reported: true, key: (f?.key ?? 0) + 1 }));
  }
  const closeClosures = useCallback(() => {
    setPanel(null);
    setMapFocus(null);
  }, []);
  const showOnMap = useCallback(
    (at: [number, number]) => setMapFocus((f) => ({ at, reported: false, key: (f?.key ?? 0) + 1 })),
    [],
  );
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
  const sandboxControl = useMemo(() => ({ open: openSandbox }), [openSandbox]);
  // Vẽ vùng chặn đường và sa bàn là công cụ của bản đồ 2D: mở chúng thì tạm về 2D, xong thì trở lại 3D.
  const on3d = deskMap.mode === "3d" && !drawing && !sandboxReq && !sandboxOn;
  const choose2d = useCallback(() => deskMap.choose("2d"), [deskMap]);
  const [refocus, setRefocus] = useState(0);
  /** Các khối đang ẩn: người trực bấm "Mở rộng", hoặc sa bàn 3D đang mở. */
  const hidden = full || sandboxOn;
  const [hoverId, setHoverId] = useState<string | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const [leftEl, leftRef] = useState<HTMLDivElement | null>(null);
  const [rightEl, rightRef] = useState<HTMLDivElement | null>(null);
  const [sheetEl, sheetRef] = useState<HTMLDivElement | null>(null);
  const leftBox = useBox(leftEl);
  const rightBox = useBox(rightEl);
  const sheetBox = useBox(sheetEl);

  const all = useMemo(() => incidents.data ?? [], [incidents.data]);
  // F13 T030: sự vụ chờ người trực tự đánh giá đứng đầu hàng đợi; không có thì giữ nguyên thứ tự của bộ lọc.
  // F13 T039: khi tự động hóa đã dừng thì xếp lại hàng thủ công (P1, rồi chưa có mức theo giờ đến, rồi còn lại).
  const rows = useMemo(
    () => manualOrder(sortBlindPendingFirst(applyFilters(all, filters)), stopped),
    [all, filters, stopped],
  );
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
  // F12 T042 (AC-F12-17): bản đồ chỉ theo bộ lọc XÃ; lọc mức, nhóm trạng thái và ô chữ không áp cho bản đồ. Sự vụ
  // đang mở ở phiếu chi tiết luôn có trên bản đồ, kể cả khi ngoài xã đã chọn.
  const mapAll = useMemo(() => {
    const list = byCommunes(all, filters.communes);
    if (!selected || list.some((r) => r.incident_id === selected.incident_id)) return list;
    return [...list, selected];
  }, [all, filters.communes, selected]);
  // Chỉ bản đồ dùng bản tiết lưu (tối đa 4 lần/giây): sự kiện dồn về từng khung thì bản đồ không dựng lại GeoJSON
  // 2 000 điểm mỗi khung. Hàng đợi và phiếu chi tiết vẫn dùng `all` ngay.
  const mapIncidents = useThrottledValue(mapAll, 250);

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
  const select = useCallback((id: string) => {
    setSelectedId(id);
    setRefocus((n) => n + 1); // bấm lại đúng sự vụ đang mở thì bản đồ 3D bay về chỗ đó
  }, []);
  // Phiếu đang hiện có thể là phiếu tự mở của dòng đầu hàng (chưa ai chọn). Mở một form hay một tab ở đó là đã chọn nó: sự
  // vụ mới chen lên đầu hàng không được đổi phiếu và xóa chữ đang gõ.
  const openPart = useCallback(
    (p: DetailPart | null) => {
      if (p) setSelectedId((id) => id ?? shownId);
      setPart(p);
    },
    [shownId],
  );
  /** Sự vụ vừa đóng phiếu: con trỏ bàn phím của hàng đợi còn đứng ở đó. */
  const [lastId, setLastId] = useState<string | null>(null);
  const closeDetail = useCallback(() => {
    const id = shownId;
    setLastId(id);
    setSelectedId(null);
    setUserClosed(true);
    setPart(null);
    cancelPin();
    if (id) {
      requestAnimationFrame(() =>
        // Con trỏ về hàng đợi (hoặc về dòng của danh sách cần gọi lại đang mở) để bàn phím đi tiếp được.
        document
          .querySelector<HTMLElement>(`[data-callback-id="${CSS.escape(id)}"], [role="listbox"][aria-label="Danh sách sự vụ"]`)
          ?.focus({ preventScroll: true }),
      );
    }
  }, [shownId, cancelPin]);
  const pick = useCallback((p: [number, number]) => {
    setPendingPin(p);
    setPinActive(false);
  }, []);
  const toggleClosures = useCallback(() => {
    cancelPin();
    setFull(false);
    setPanel((p) => (p === "closures" ? null : "closures"));
    setMapFocus(null);
  }, [cancelPin]);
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
    if (open) setPanel(null); // ô tìm nằm trong hàng đợi, đang bị thẻ "Rà soát hộ" hoặc "Tin cần người xem" thay chỗ
    if (open) requestAnimationFrame(() => searchRef.current?.focus());
    // Đóng tìm thì bỏ chữ đã gõ và nhóm trạng thái đã chọn trong ô tìm (nhóm "đã an toàn" ở dòng số liệu giữ nguyên).
    // Lọc xã KHÔNG bị xóa khi đóng ô tìm (F12 T042).
    else setFilters((f) => ({ ...f, text: "", group: f.group === SAFE_GROUP ? f.group : "open" }));
  }, []);
  // Lọc xã được nhớ trong trình duyệt: đọc sau khi gắn (tránh lệch SSR), ghi lại mỗi lần người trực đổi lựa chọn.
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    const saved = readSavedCommunes();
    if (saved.length) setFilters((f) => ({ ...f, communes: saved }));
  }, []);
  /* eslint-enable react-hooks/set-state-in-effect */
  const changeFilters = useCallback(
    (next: QueueFilters) => {
      if (next.communes !== filters.communes) saveCommunes(next.communes);
      setFilters(next);
    },
    [filters],
  );
  const toggleFull = useCallback(() => setFull((v) => !v), []);

  // Thẻ "Tin cần người xem" và mã phiếu ở cờ "có thể trùng": đóng thẻ rồi mở sự vụ đó, kể cả khi bộ lọc hàng đợi đang
  // giấu nó (phiếu chi tiết đọc từ toàn bộ danh sách, không từ danh sách đã lọc).
  const openFromNeedsReview = useCallback((id: string) => {
    setPanel(null);
    setSelectedId(id);
    setUserClosed(false);
    setPart(null);
    cancelPin();
  }, [cancelPin]);

  // Danh sách cần gọi lại (F10 T045): mở phiếu với ô ghi gọi lại bung sẵn, danh sách vẫn đứng đó để gọi ca kế tiếp.
  const openForCallback = useCallback((id: string) => {
    setSelectedId(id);
    setUserClosed(false);
    setPartFor(id);
    setPart("goi-lai");
    cancelPin();
  }, [cancelPin]);

  // Phím tắt: ↑ ↓ (và J K) chuyển sự vụ, / tìm, G ghim vị trí, C nhập cuộc gọi, M ẩn hoặc hiện các khối, Esc lùi từng bước.
  const state = useRef({ rows, shownId, lastId, pinActive, pendingPin, searchOpen, part, closeDetail, sandboxOn, panel });
  useEffect(() => {
    state.current = { rows, shownId, lastId, pinActive, pendingPin, searchOpen, part, closeDetail, sandboxOn, panel };
  });
  useEffect(() => {
    const move = (delta: number) => {
      const { rows: list, shownId, lastId } = state.current;
      const cur = shownId ?? lastId;
      if (!list.length) return;
      const i = list.findIndex((r) => r.incident_id === cur);
      const next = i < 0 ? (delta > 0 ? 0 : list.length - 1) : Math.min(list.length - 1, Math.max(0, i + delta));
      select(list[next].incident_id);
    };
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const s = state.current;
      if (e.key === "Escape") {
        // Sa bàn 3D đang mở thì Esc là để đóng sa bàn (sa-ban-3d.tsx tự nghe), không đóng chi tiết đang ẩn bên dưới.
        if (s.sandboxOn) return;
        if (e.defaultPrevented || popupOpen()) return;
        // Đang gõ trong form của phiếu mà đã có chữ: lần bấm đầu chỉ rời ô, không đóng form và xóa chữ vừa nghe qua máy.
        if (target && hasTypedText(target)) {
          target.blur();
          e.preventDefault();
          return;
        }
        // Lùi từng bước: bỏ ghim, đóng thẻ (rà soát hộ / tin cần người xem), đóng tìm, đóng form hoặc tab, đóng chi tiết.
        // Danh sách cần gọi lại mở cùng lúc với ô ghi gọi lại: đóng ô ghi trước, danh sách sau.
        if (s.pinActive || s.pendingPin) {
          cancelPin();
          if (s.part === "ghim") setPart(null);
        } else if (s.panel === "closures") closeClosures();
        else if (s.panel === "callback" && s.part) setPart(null);
        else if (s.panel) setPanel(null);
        else if (s.searchOpen) openSearch(false);
        else if (s.part) setPart(null);
        else if (s.shownId) s.closeDetail();
        else return;
        e.preventDefault();
        return;
      }
      // Sa bàn mở thì hai bảng bên đã thu lại (inert) và không còn nút «Mở rộng»: phím tắt chỉ có thể tác động ngầm lên
      // những thứ người trực không thấy (M đổi trạng thái «mở rộng» bị ẩn, J/K đổi sự vụ, G bật chế độ ghim).
      if (state.current.sandboxOn) return;
      const typing = target?.closest("input, textarea, select, [contenteditable='true'], [role='combobox'], [role='radio'], [role='dialog']");
      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
      // Đang vẽ vùng chặn: chỉ còn phím M, để một phím gõ nhầm không thay thẻ vẽ bằng việc khác.
      if (s.panel === "closures" && e.key !== "m" && e.key !== "M") return;
      const arrow = e.key === "ArrowDown" || e.key === "ArrowUp";
      // Mũi tên trên bản đồ đang có tiêu điểm là để di chuyển bản đồ.
      if (arrow && target?.closest(".maplibregl-canvas-container, [role='tablist'], [role='toolbar']")) return;
      // Đang mở thẻ thay chỗ hàng đợi (rà soát hộ / tin cần người xem) thì hàng đợi không hiện: đừng đổi sự vụ ngầm,
      // để mũi tên cuộn danh sách trong thẻ.
      if (s.panel && (e.key === "j" || e.key === "k" || arrow)) return;
      if (e.key === "j" || e.key === "k" || arrow) {
        e.preventDefault();
        move(e.key === "j" || e.key === "ArrowDown" ? 1 : -1);
      } else if (e.key === "m" || e.key === "M") {
        e.preventDefault();
        setFull((v) => !v);
      } else if (e.key === "c" || e.key === "C") {
        e.preventDefault();
        setCallOpen(true);
      } else if (e.key === "/") {
        e.preventDefault();
        openSearch(true);
      } else if ((e.key === "g" || e.key === "G") && s.shownId) {
        e.preventDefault();
        select(s.shownId);
        setPart("ghim");
        setPendingPin(null);
        setPinActive(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [select, cancelPin, openSearch, closeClosures]);

  // Đang vẽ vùng chặn thì phiếu sự vụ thu lại: bản đồ có chỗ để vẽ, và chỉ còn một nút chính trên màn.
  const detailOpen = deferredId != null && !hidden && !drawing;
  const inset: MapInset = useMemo(() => {
    if (narrow) {
      // Bản đồ nằm giữa dải trạng thái và thanh icon đáy; tấm dưới che phần cuối bản đồ.
      return { top: 52, right: 12, bottom: (detailOpen ? sheetBox.h : sandboxOn ? 0 : leftBox.h) + 12, left: 12 };
    }
    return {
      top: 56,
      right: (detailOpen ? rightBox.w : 0) + 12,
      bottom: 52,
      left: (hidden ? 0 : leftBox.w) + 12,
    };
  }, [narrow, detailOpen, hidden, sandboxOn, leftBox, rightBox, sheetBox]);

  const detail = (
    <IncidentDetailPanel
      key={deferredId ?? "none"}
      id={deferredId}
      now={now}
      overdue={deferredId ? overdueSet.has(deferredId) : false}
      pin={pinControl}
      sandbox={sandboxControl}
      part={part}
      onPart={openPart}
      onClose={closeDetail}
      onOpenIncident={openFromNeedsReview}
    />
  );

  return (
    <>
      <div className={cn("fixed z-0", narrow ? "inset-x-0 top-11 bottom-13" : "inset-y-0 right-0 left-14")}>
        {on3d ? (
          <DeskMap3D
            incidents={mapIncidents}
            teams={teams.data ?? NO_TEAMS}
            selectedId={deferredId}
            onSelect={select}
            hoverId={hoverId}
            onHover={setHoverId}
            pinMode={pinActive}
            pendingPin={pendingPin}
            onPick={pick}
            inset={inset}
            refocus={refocus}
            onFail={deskMap.fail}
            onOpen2d={choose2d}
          />
        ) : deskMap.mode === null ? null : (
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
          sandbox3d
          sandboxRequest={sandboxReq}
          onSandboxActive={onSandboxActive}
          full={full}
          onToggleFull={toggleFull}
          hoverId={hoverId}
          onHover={setHoverId}
          areaDraw={drawing && canClose && !sandboxOn ? closureDraft.draw : null}
          onDrawClosure={canClose ? toggleClosures : undefined}
          focus={drawing ? mapFocus : null}
        />
        )}
        {deskMap.mode !== null && !narrow && !drawing && !sandboxOn && (
          <div
            role="group"
            aria-label="Kiểu bản đồ"
            className="absolute top-3 z-10 flex h-8 overflow-hidden rounded-control border border-rule bg-panel text-ui-sm font-semibold text-ink-soft shadow-float"
            style={{ left: inset.left }}
          >
            {(["3d", "2d"] as const).map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={deskMap.mode === m}
                onClick={() => deskMap.choose(m)}
                className="min-w-11 px-3 transition-colors hover:text-ink aria-pressed:bg-primary aria-pressed:text-primary-foreground"
              >
                {m === "3d" ? "3D" : "2D"}
              </button>
            ))}
            {on3d && (
              <button type="button" aria-pressed={full} onClick={toggleFull} className="border-l border-rule px-3 font-medium transition-colors hover:text-ink">
                {full ? "Hiện danh sách" : "Ẩn danh sách"}
              </button>
            )}
          </div>
        )}
      </div>

      <div
        ref={leftRef}
        className={cn(
          "fixed z-20 flex flex-col overflow-hidden border-rule bg-panel shadow-float",
          narrow
            ? "inset-x-0 bottom-13 max-h-[46dvh] rounded-t-frame border-t"
            : "top-0 left-14 max-h-[calc(100dvh-44px)] w-[348px] rounded-br-frame border-r border-b max-[1180px]:w-[300px]",
          (sandboxOn || (full && !narrow)) && "hidden",
        )}
      >
        {panel === "households" ? (
          <HouseholdReview onClose={() => setPanel(null)} />
        ) : panel === "closures" ? (
          <ClosurePanel draft={closureDraft} onClose={closeClosures} onShow={showOnMap} />
        ) : panel === "needs-review" ? (
          <NeedsReview onClose={() => setPanel(null)} onOpenIncident={openFromNeedsReview} />
        ) : panel === "callback" ? (
          <CallbackQueue incidents={all} selectedId={shownId} onClose={() => setPanel(null)} onOpen={openForCallback} />
        ) : (
          <>
            <Queue
              rows={rows}
              all={all}
              loading={incidents.isPending}
              error={incidents.isError}
              filters={filters}
              onFilters={changeFilters}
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
              lastId={lastId}
            />
            <CallbackQueueFooter onOpen={() => setPanel("callback")} />
            <NeedsReviewFooter onOpen={() => setPanel("needs-review")} />
            <HouseholdFooter onOpen={() => setPanel("households")} />
          </>
        )}
      </div>

      <div
        ref={rightRef}
        className={cn(
          "fixed top-0 right-0 z-30 flex flex-col overflow-hidden border-b border-rule bg-panel shadow-float",
          narrow ? "left-0" : "max-h-[calc(100dvh-56px)] w-[400px] rounded-bl-frame border-l max-[1180px]:w-[372px]",
        )}
      >
        <StatusCluster strip />
        {/* Chỉ ẩn, không gỡ: mở sa bàn hay "Mở rộng" không được làm mất ghi chú đang gõ. */}
        {!narrow && <div className={hidden || drawing ? "hidden" : "contents"}>{detail}</div>}
      </div>

      {narrow && !sandboxOn && !drawing && deferredId && (
        <div ref={sheetRef} className="fixed inset-x-0 bottom-13 z-30 flex max-h-[62dvh] flex-col overflow-hidden rounded-t-frame bg-panel shadow-float">
          {detail}
        </div>
      )}
      {/* F05 T041: phím C mở hộp nhập tay cuộc gọi. */}
      <ManualCallDialog open={callOpen} onOpenChange={setCallOpen} />
    </>
  );
}
