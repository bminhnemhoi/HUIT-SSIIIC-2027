import type { LngLatBoundsLike, Map as MLMap, Marker } from "maplibre-gl";
import { useEffect, useRef, type RefObject } from "react";
import { midpoint } from "@/components/map/route-layers";
import type { MarkerKey } from "@/components/map/geo";
import type { MapInset } from "@/components/map/incident-map";
import type { IncidentView, Team, TeamMode } from "@/lib/api/types";
import { PRIORITY_VI, TEAM_MODE_VI, TEAM_STATUS_VI } from "@/lib/vocab";
import { groupPins, inBounds, notesThatFit, type Bounds, type Pin } from "./pins";
import { pointAlong } from "./drive";
import type { DeskRoute } from "./plan-lines";

/** Bản đồ đã dựng xong, đủ để cắm dấu lên. */
export type MarkStage = { map: MLMap; Ctor: typeof Marker };
export const FLY_MS = 1000;
/** Từ mức này mới ghi tên xã dưới ghim chưa rõ nhà. */
const NOTE_ZOOM = 10;
/** Khoảng 50 m: các tin chung một tâm xã, phóng tới đâu cũng không tách được. */
const SAME_SPOT = 0.0005;

export function boxOf(pts: readonly [number, number][]): [[number, number], [number, number]] {
  const xs = pts.map((p) => p[0]);
  const ys = pts.map((p) => p[1]);
  return [[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]];
}
/** Chừa thêm chỗ quanh các khối đang che bản đồ để dấu ở mép không bị cắt. */
export const roomy = (i: MapInset) => ({ top: i.top + 90, right: i.right + 70, bottom: i.bottom + 60, left: i.left + 70 });

export interface SceneProps {
  incidents: IncidentView[];
  teams: Team[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  hoverId: string | null;
  onHover: (id: string | null) => void;
  pinMode: boolean;
  pendingPin: [number, number] | null;
  onPick: (lonLat: [number, number]) => void;
  inset: MapInset;
  /** Tăng lên thì bay lại tới sự vụ đang chọn. */
  refocus: number;
  /** Không dựng được cảnh: Bàn trực đổi về bản đồ 2D. */
  onFail: () => void;
  /** Chuyển sang cảnh cả nước (ở cảnh Đông Hòa) hoặc về Đông Hòa (ở cảnh cả nước). */
  onSwitch: () => void;
  /** Cảnh báo cho khung ngoài bản đồ vừa dựng xong (để chụp và làm mờ dần khi đổi cảnh), `null` khi gỡ. */
  onStage?: (map: MLMap | null) => void;
  /** Tuyến của phương án điều động. Chọn sự vụ có tuyến thì khung nhìn ôm cả đội và nơi cần tới. */
  routes?: DeskRoute[];
}

/** Mọi lệnh thu khung phải có: thiếu thì khoảng chừa cộng dồn với lần bay trước, vượt bề ngang màn hình và lệnh bị bỏ qua. */
export const ABS = { absolutePadding: true } as const;

export function fitRoutes(map: MLMap, routes: readonly DeskRoute[], inset: MapInset, reduced: boolean, bearing = 0) {
  const box: LngLatBoundsLike = boxOf(routes.flatMap((r) => [r.from, r.to, ...(r.path ?? [])]));
  map.fitBounds(box, { ...ABS, padding: roomy(inset), maxZoom: 16.5, pitch: 50, bearing, duration: reduced ? 0 : FLY_MS });
}

const xy = ({ x, y }: { x: number; y: number }) => ({ x, y });
type Live = RefObject<SceneProps & { reduced: boolean }>;

/** Cùng bộ hình với `PriorityGlyph`: mức nhận ra bằng hình trước, màu sau. Ô vuông dành cho đội. */
const GLYPH: Record<MarkerKey, string> = {
  P1: '<path d="M6 0.8L11.4 11H0.6Z" fill="var(--p1)"/>',
  CHO_NGUOI_DUYET: '<path d="M6 0.6L11.4 6L6 11.4L0.6 6Z" fill="var(--review)"/>',
  P2: '<circle cx="6" cy="6" r="5" fill="var(--p2)"/>',
  P3: '<circle cx="6" cy="6" r="4.2" fill="none" stroke="var(--p3)" stroke-width="1.8"/>',
  none: '<path d="M1.5 6H10.5" stroke="var(--ink-faint)" stroke-width="1.8" stroke-linecap="round"/>',
  closed: '<path d="M2 6.5L5 9.5L10.5 3" fill="none" stroke="var(--ink-faint)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
};
/** Dấu đội nói cách đi: ca nô, xe, đi bộ. Tên đầy đủ hiện khi rê chuột hoặc chọn bằng bàn phím. */
const MODE_ICON: Record<TeamMode, string> = {
  ca_no: '<path d="M2 21c1.5 0 2-1 4-1s2.5 1 4 1 2-1 4-1 2.5 1 4 1 2-1 4-1M4 16l-1-5h18l-2.5 5M6 11V6h8l3 5"/>',
  duong_bo: '<path d="M3 17V6h11v11M14 10h4l3 4v3h-2M9 17h6M3 17h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>',
  di_bo: '<circle cx="13" cy="4" r="1.6"/><path d="M8 21l3-6-2-3 2-5 4 3 3 1M14 21l-2-5M8 12l1-4 2-1"/>',
};
const levelVi = (k: MarkerKey) => (k === "none" ? "chưa xếp mức" : k === "closed" ? "đã đóng" : `mức ${PRIORITY_VI[k]}`);

export function usePins(stage: MarkStage | null, pins: readonly Pin[], selectedId: string | null, hoverId: string | null, live: Live) {
  // Ghim: dựng lại khi dữ liệu đổi hoặc khi mức phóng đổi, không dựng theo từng khung lúc kéo.
  const known = useRef<Set<string> | null>(null);
  const els = useRef(new Map<string, HTMLElement>());
  useEffect(() => {
    if (!stage) return;
    const { map, Ctor } = stage;
    let made: Marker[] = [];
    let last = "";
    const fresh = new Set(known.current ? pins.filter((p) => !known.current!.has(p.id)).map((p) => p.id) : []);
    if (pins.length || known.current) known.current = new Set(pins.map((p) => p.id));
    const draw = () => {
      const groups = groupPins(pins, (p) => map.project(p), selectedId);
      // Nhìn cả nước thì tên xã chồng lên nhau: chỉ ghi khi đã lại gần một vùng.
      const named = map.getZoom() >= NOTE_ZOOM;
      const fits = named ? notesThatFit(groups.map((g) => ({ ...xy(map.project(g.at)), text: g.exact ? null : `${g.label}, chưa rõ nhà`, selected: g.ids[0] === selectedId }))) : new Set<number>();
      const sign = `${[...fits].join()}/${groups.map((g) => g.ids.join()).join("|")}`;
      if (sign === last && made.length) return;
      last = sign;
      made.forEach((x) => x.remove());
      els.current.clear();
      made = groups.map((g, at) => {
        const many = g.ids.length > 1;
        const el = document.createElement("button");
        el.type = "button";
        el.className = "desk-pin";
        el.dataset.level = g.key;
        el.dataset.exact = String(g.exact);
        el.dataset.selected = String(g.ids[0] === selectedId);
        if (g.ids.some((id) => fresh.has(id))) el.dataset.fresh = "true";
        el.setAttribute("aria-label", many ? `${g.ids.length} sự vụ gần ${g.label}, cao nhất ${levelVi(g.key)}. Bấm để phóng gần` : `${g.label}, ${levelVi(g.key)}${g.exact ? "" : ", chưa rõ nhà nào"}`);
        el.innerHTML = `<span class="desk-pin-head"><svg viewBox="0 0 12 12" width="14" height="14" aria-hidden="true">${GLYPH[g.key]}</svg>${many ? `<b>${g.ids.length}</b>` : g.key === "P1" ? "<b>P1</b>" : ""}</span>`;
        // Chưa biết đúng chỗ thì dấu không có chân: chân ghim sẽ chỉ vào một mảnh đất không liên quan gì tới tin.
        if (fits.has(at)) {
          const note = document.createElement("span");
          note.className = "desk-pin-note";
          note.textContent = `${g.label}, chưa rõ nhà`;
          el.append(note);
        }
        el.addEventListener("click", (ev) => {
          if (live.current.pinMode) return;
          ev.stopPropagation();
          // Nhiều tin chung một tâm xã thì phóng tới đâu cũng không tách được: khi đó mở tin khẩn nhất.
          const box = boxOf(pins.filter((p) => g.ids.includes(p.id)).map((p) => p.at));
          if (many && Math.max(box[1][0] - box[0][0], box[1][1] - box[0][1]) > SAME_SPOT && map.getZoom() < 16) map.fitBounds(box, { ...ABS, padding: roomy(live.current.inset), maxZoom: 16, pitch: map.getPitch(), bearing: map.getBearing(), duration: live.current.reduced ? 0 : 700 });
          else live.current.onSelect(g.ids[0]);
        });
        el.addEventListener("mouseenter", () => live.current.onHover(g.ids[0]));
        el.addEventListener("mouseleave", () => live.current.onHover(null));
        g.ids.forEach((id) => els.current.set(id, el));
        return new Ctor({ element: el, anchor: g.exact ? "bottom" : "center" }).setLngLat(g.at).addTo(map);
      });
    };
    draw();
    map.on("moveend", draw);
    return () => {
      map.off("moveend", draw);
      made.forEach((x) => x.remove());
    };
  }, [stage, pins, selectedId, live]);
  useEffect(() => {
    const el = hoverId ? els.current.get(hoverId) : undefined;
    if (!el) return;
    el.dataset.hover = "true";
    return () => void delete el.dataset.hover;
  }, [hoverId, pins, selectedId]);
}

export function useTeamMarks(stage: MarkStage | null, bounds: Bounds | undefined, teams: readonly Team[]) {
  useEffect(() => {
    if (!stage || !bounds) return;
    const made = teams
      .filter((t) => inBounds([t.lon, t.lat], bounds))
      .map((t) => {
        const el = document.createElement("div");
        el.className = "desk-team";
        el.tabIndex = 0;
        el.dataset.busy = String(t.status === "dang_lam_nhiem_vu");
        el.setAttribute("role", "img");
        el.setAttribute("aria-label", `${t.name}, ${TEAM_MODE_VI[t.mode].toLowerCase()}, ${TEAM_STATUS_VI[t.status].toLowerCase()}`);
        el.innerHTML = `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${MODE_ICON[t.mode]}</svg><span></span>`;
        el.querySelector("span")!.textContent = `${t.name}. ${TEAM_STATUS_VI[t.status]}`;
        return new stage.Ctor({ element: el, anchor: "center" }).setLngLat([t.lon, t.lat]).addTo(stage.map);
      });
    return () => made.forEach((x) => x.remove());
  }, [stage, bounds, teams]);
}

/** Dấu đội chạy mô phỏng. Tách khỏi dấu đội ở `useTeamMarks`, vốn luôn đứng ở vị trí đội báo gần nhất. */
export function useSimTeams(stage: MarkStage | null, shown: readonly DeskRoute[], teams: readonly Team[], reduced: boolean) {
  useEffect(() => {
    if (!stage) return;
    const runs = shown.flatMap((r) => {
      const team = r.drive && teams.find((t) => t.team_id === r.team);
      if (!r.drive || !team) return [];
      const el = document.createElement("div");
      el.className = "desk-sim";
      el.setAttribute("role", "img");
      el.setAttribute("aria-label", `${team.name}, vị trí mô phỏng`);
      el.innerHTML = `<i><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${MODE_ICON[team.mode]}</svg></i><b>Mô phỏng</b>`;
      const t = () => (Date.now() - r.drive!.startedAt) / r.drive!.ms;
      const mark = new stage.Ctor({ element: el, anchor: "center" }).setLngLat(pointAlong(r, t())).addTo(stage.map);
      return [{ r, t, mark }];
    });
    if (!runs.length) return;
    // Giảm chuyển động: dời từng nấc hai giây thay vì trượt liên tục.
    const wait = reduced ? 2000 : 0;
    let raf = 0;
    let last = 0;
    const step = (now: number) => {
      if (now - last >= wait) {
        last = now;
        runs.forEach((x) => x.mark.setLngLat(pointAlong(x.r, x.t())));
      }
      if (runs.some((x) => x.t() < 1 + wait / x.r.drive!.ms)) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => {
      cancelAnimationFrame(raf);
      runs.forEach((x) => x.mark.remove());
    };
  }, [stage, shown, teams, reduced]);
}

/** Dấu cảnh báo ở giữa tuyến thẳng cắt vùng ngập hoặc vùng chặn. */
export function useCrossFlags(stage: MarkStage | null, shown: readonly DeskRoute[]) {
  useEffect(() => {
    if (!stage) return;
    const { map, Ctor } = stage;
    const flags = shown
      .filter((r) => r.crosses)
      .map((r) => {
        const el = document.createElement("div");
        el.className = "desk-cross";
        el.setAttribute("role", "img");
        el.setAttribute("aria-label", "Đường thẳng cắt vùng ngập hoặc vùng chặn, kiểm với đội");
        el.textContent = "!";
        return new Ctor({ element: el, anchor: "center" }).setLngLat(midpoint(r.path ?? [r.from, r.to])).addTo(map);
      });
    return () => flags.forEach((x) => x.remove());
  }, [stage, shown]);
}

export function usePinDrop(stage: MarkStage | null, pinMode: boolean, pendingPin: [number, number] | null, live: Live) {
  useEffect(() => {
    if (!stage || !pendingPin) return;
    const el = document.createElement("div");
    el.className = "size-5 rounded-full border-3 border-background bg-primary shadow-[var(--shadow-pin)]";
    el.setAttribute("aria-label", "Vị trí đang ghim");
    const mk = new stage.Ctor({ element: el, draggable: true }).setLngLat(pendingPin).addTo(stage.map);
    mk.on("dragend", () => {
      const p = mk.getLngLat();
      live.current.onPick([Number(p.lng.toFixed(6)), Number(p.lat.toFixed(6))]);
    });
    return () => void mk.remove();
  }, [stage, pendingPin, live]);
  useEffect(() => {
    if (!stage) return;
    stage.map.getCanvas().style.cursor = pinMode ? "crosshair" : "";
  }, [stage, pinMode]);
}
