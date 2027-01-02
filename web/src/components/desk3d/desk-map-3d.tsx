"use client";

/**
 * Bản đồ 3D của Bàn trực (phường Đông Hòa và vùng quanh). Nhận cùng dữ liệu với bản đồ 2D, nên hàng đợi, phiếu sự vụ,
 * ghim vị trí và phím tắt dùng chung. Sự vụ chưa rõ vị trí chỉ có vòng ước lượng, không bao giờ trỏ vào một căn nhà.
 */
import { CrosshairIcon, DropletsIcon, MaximizeIcon, MinusIcon, PlusIcon } from "lucide-react";
import type { Map as MLMap, Marker } from "maplibre-gl";
import { memo, useEffect, useMemo, useRef, useState } from "react";
import { circlePolygon, locationRing, type MarkerKey } from "@/components/map/geo";
import type { MapInset } from "@/components/map/incident-map";
import { DATA_URL, loadWorld, pickHouse, type World3D } from "@/components/province3d/data";
import { drawsOnCpu, sharpRatio } from "@/components/province3d/gpu";
import { imageryUrl, sceneStyle } from "@/components/province3d/map-style";
import { exactPlace, place } from "@/components/province3d/places";
import { useFrameGuard } from "@/components/province3d/use-frame-guard";
import { createWorldLayer, type WorldLayer } from "@/components/province3d/world-layer";
import { TOKENS } from "@/design/tokens";
import type { IncidentView, Team, TeamMode } from "@/lib/api/types";
import { E2E_HOOKS } from "@/lib/config";
import { attachTestHook } from "@/lib/test-hook";
import { useMedia } from "@/lib/use-media";
import { CLOSED_STATES, PRIORITY_VI, TEAM_MODE_VI, TEAM_STATUS_VI } from "@/lib/vocab";
import { midpoint } from "@/components/map/route-layers";
import { LineKey } from "./line-key";
import { groupPins, inBounds, pinsOf, type Bounds } from "./pins";
import { planLines, routesInside, type DeskRoute } from "./plan-lines";

const WARD_VIEW = { center: [109.345, 12.972] as [number, number], zoom: 12.7, pitch: 52, bearing: -18 };
const FLY_MS = 1000;
const NO_ROUTES: DeskRoute[] = [];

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

export interface DeskMap3DProps {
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
  onOpen2d: () => void;
  /** Tuyến của phương án điều động. Chọn sự vụ có tuyến thì khung nhìn ôm cả đội và nơi cần tới. */
  routes?: DeskRoute[];
}

function fitRoutes(map: MLMap, routes: readonly DeskRoute[], inset: MapInset, reduced: boolean) {
  const pts = routes.flatMap((r) => [r.from, r.to, ...(r.path ?? [])]);
  const xs = pts.map((p) => p[0]);
  const ys = pts.map((p) => p[1]);
  const padding = { top: inset.top + 90, right: inset.right + 70, bottom: inset.bottom + 60, left: inset.left + 70 };
  map.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]], { padding, maxZoom: 16.5, pitch: 50, bearing: WARD_VIEW.bearing, duration: reduced ? 0 : FLY_MS });
}

export const DeskMap3D = memo(function DeskMap3D(props: DeskMap3DProps) {
  const { incidents, teams, selectedId, hoverId, pinMode, pendingPin, inset, refocus } = props;
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const layerRef = useRef<WorldLayer | null>(null);
  const worldRef = useRef<World3D | null>(null);
  const [stage, setStage] = useState<{ map: MLMap; layer: WorldLayer; world: World3D; Ctor: typeof Marker } | null>(null);
  const [water, setWater] = useState(true);
  const insetRef = useRef(inset);
  useEffect(() => {
    insetRef.current = inset;
  }, [inset]);
  const reduced = useMedia("(prefers-reduced-motion: reduce)", false);
  const live = useRef({ ...props, reduced });
  useEffect(() => {
    live.current = { ...props, reduced };
  });

  useEffect(() => {
    const ctrl = new AbortController();
    let map: MLMap | null = null;
    let detach = () => {};
    void (async () => {
      try {
        const [ml, world, ward] = await Promise.all([
          import("maplibre-gl"),
          loadWorld(ctrl.signal),
          fetch(`${DATA_URL}/ward.geojson`, { signal: ctrl.signal }).then((r) => r.json() as Promise<GeoJSON.FeatureCollection>),
        ]);
        if (ctrl.signal.aborted || !box.current) return;
        ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
        const [w, s, e, n] = world.meta.baseBounds;
        const lite = drawsOnCpu();
        const m = new ml.Map({
          container: box.current,
          style: sceneStyle(world.meta, ward, window.location.origin),
          ...WARD_VIEW,
          minZoom: 11.2,
          maxZoom: 20.5,
          maxPitch: 75,
          maxBounds: [w + 0.01, s + 0.01, e + 0.12, n - 0.01],
          attributionControl: false,
          canvasContextAttributes: { antialias: !lite, powerPreference: "high-performance" },
          pixelRatio: lite ? 0.5 : sharpRatio(),
        });
        map = m;
        mapRef.current = m;
        worldRef.current = world;
        m.addControl(new ml.AttributionControl({ compact: false, customAttribution: "Copernicus EMS, Sentinel-2, GLO-30 | Meta, WRI | © OpenStreetMap, Overture" }), "bottom-left");
        const layer = createWorldLayer(ml.MercatorCoordinate, world, { lite, imageryUrl: lite ? undefined : imageryUrl, onError: () => live.current.onFail() });
        layerRef.current = layer;
        detach = attachTestHook(window, "__desk3d", { map: m, layer, world }, E2E_HOOKS);
        m.once("style.load", () => {
          m.addLayer(layer);
          layer.setMotion(!live.current.reduced);
          layer.setTime(0);
          setStage({ map: m, layer, world, Ctor: ml.Marker });
        });
        m.on("click", (ev) => {
          if (live.current.pinMode) live.current.onPick([Number(ev.lngLat.lng.toFixed(6)), Number(ev.lngLat.lat.toFixed(6))]);
        });
        // Ô ảnh vệ tinh lỗi (mất mạng) không phải lỗi của bản đồ: ảnh lưu sẵn vẫn ở dưới.
        m.on("error", () => undefined);
      } catch {
        if (!ctrl.signal.aborted) live.current.onFail();
      }
    })();
    return () => {
      ctrl.abort();
      detach();
      setStage(null);
      map?.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useFrameGuard(mapRef, layerRef, stage != null && !reduced);
  useEffect(() => stage?.layer.setMotion(!reduced), [stage, reduced]);
  useEffect(() => stage?.layer.setFlood(water), [stage, water]);

  const bounds = stage?.world.meta.baseBounds as Bounds | undefined;
  const pins = useMemo(() => (bounds ? pinsOf(incidents, bounds) : []), [incidents, bounds]);
  const selected = incidents.find((i) => i.incident_id === selectedId) ?? null;
  const at = selected ? place(selected) : null;
  const outside = Boolean(bounds && at && !inBounds(at, bounds));
  const away = bounds ? incidents.filter((i) => !CLOSED_STATES.includes(i.state)).length - pins.filter((p) => p.key !== "closed").length : 0;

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
      const sign = groups.map((g) => g.ids.join()).join("|");
      if (sign === last && made.length) return;
      last = sign;
      made.forEach((x) => x.remove());
      els.current.clear();
      made = groups.map((g) => {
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
        if (!g.exact) {
          const note = document.createElement("span");
          note.className = "desk-pin-note";
          note.textContent = `${g.label}, chưa rõ nhà`;
          el.append(note);
        }
        el.addEventListener("click", (ev) => {
          if (live.current.pinMode) return;
          ev.stopPropagation();
          // Nhiều tin chung một tâm xã thì phóng tới đâu cũng không tách được: khi đó mở tin khẩn nhất.
          if (many && map.getZoom() < 16) map.easeTo({ center: g.at, zoom: map.getZoom() + 2, duration: live.current.reduced ? 0 : 500 });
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
  }, [stage, pins, selectedId]);
  useEffect(() => {
    const el = hoverId ? els.current.get(hoverId) : undefined;
    if (!el) return;
    el.dataset.hover = "true";
    return () => void delete el.dataset.hover;
  }, [hoverId, pins, selectedId]);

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

  useEffect(() => {
    stage?.layer.setBeams(
      incidents
        .filter((i) => exactPlace(i) && i.blind_pending !== true && !CLOSED_STATES.includes(i.state) && i.priority === "P1")
        .map((i) => ({ lngLat: place(i)!, color: TOKENS.dark["p1"], strength: 1 })),
    );
  }, [stage, incidents]);

  const shown = useMemo(() => (bounds && props.routes ? routesInside(props.routes, bounds) : NO_ROUTES), [bounds, props.routes]);
  const hidden = (props.routes?.length ?? 0) - shown.length;
  const shownRef = useRef(shown);
  useEffect(() => {
    shownRef.current = shown;
    if (!stage) return;
    const { map, layer, Ctor } = stage;
    layer.setPlanLines(planLines(shown).map((l) => ({ ...l, points: l.points.map(layer.toLocal) })));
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
  // Có phương án mới mà chưa chọn lệnh nào: thu khung cho thấy mọi tuyến một lần.
  const routeIds = shown.map((r) => `${r.id}/${r.team}`).join();
  useEffect(() => {
    if (!stage || !routeIds || live.current.selectedId) return;
    fitRoutes(stage.map, shownRef.current, insetRef.current, live.current.reduced);
  }, [stage, routeIds]);

  // Bay tới sự vụ đang chọn. Khóa theo giá trị tọa độ để dữ liệu tự làm mới không kéo bản đồ đi lúc người trực đang xem chỗ khác.
  const [lon, lat] = at ?? [null, null];
  const radius = selected && !exactPlace(selected) ? (locationRing(selected.location)?.radiusM ?? 0) : 0;
  useEffect(() => {
    if (!stage || lon == null || lat == null || outside) return;
    const { map, layer, world } = stage;
    if (radius > 0) layer.setArea(circlePolygon(lon, lat, radius / 1000).coordinates[0].slice(0, -1).map((p) => layer.toLocal(p as [number, number])));
    else layer.setSelected(pickHouse(world.houses, ...layer.toLocal([lon, lat]), 35));
    const metresPerPixel = (156543 * Math.cos((lat * Math.PI) / 180)) / 2;
    const zoom = radius > 0 ? Math.min(16.5, Math.max(11.6, Math.log2((metresPerPixel * 230) / radius))) : 18.2;
    const own = shownRef.current.filter((r) => r.id === selectedId);
    if (own.length) fitRoutes(map, own, insetRef.current, live.current.reduced);
    else map.flyTo({ center: [lon, lat], zoom, pitch: radius > 0 ? 50 : 64, padding: insetRef.current, duration: live.current.reduced ? 0 : FLY_MS, essential: false });
    return () => {
      layer.setArea(null);
      layer.setSelected(-1);
    };
  }, [stage, selectedId, lon, lat, radius, outside, refocus]);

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
  }, [stage, pendingPin]);
  useEffect(() => {
    if (!stage) return;
    stage.map.getCanvas().style.cursor = pinMode ? "crosshair" : "";
  }, [stage, pinMode]);

  /** Thu lại để thấy mọi nơi còn cần cứu; chưa có nơi nào thì về khung cả phường. */
  const showAll = () => {
    if (!stage) return;
    const open = pins.filter((p) => p.key !== "closed").map((p) => p.at);
    const duration = reduced ? 0 : FLY_MS;
    if (!open.length) return void stage.map.flyTo({ ...WARD_VIEW, padding: inset, duration });
    const xs = open.map((p) => p[0]);
    const ys = open.map((p) => p[1]);
    stage.map.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]], { padding: inset, maxZoom: 13.4, pitch: 52, bearing: WARD_VIEW.bearing, duration });
  };
  const ms = reduced ? 0 : 300;
  const ctl = "flex min-w-10 items-center justify-center gap-2 border-l border-rule px-3 transition-colors first:border-l-0 hover:bg-secondary aria-pressed:bg-select";
  return (
    <div className="relative size-full overflow-hidden bg-background">
      <div ref={box} className="toan-canh size-full" role="region" aria-label="Bản đồ 3D phường Đông Hòa" style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties} />
      {!stage && (
        <p role="status" className="absolute inset-0 grid place-items-center text-ui-base text-ink-soft">
          Đang dựng bản đồ 3D
        </p>
      )}
      {stage && (
        <div className="absolute z-10 grid justify-items-center gap-2" style={{ left: inset.left, right: inset.right, top: 56 }}>
          {pinMode ? (
            <p role="status" className="flex items-center gap-2 rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm font-medium text-ink shadow-float">
              <CrosshairIcon className="size-4 shrink-0" aria-hidden />
              Bấm vào bản đồ để ghim vị trí. Esc để hủy
            </p>
          ) : outside || (selected && !at) ? (
            <p role="status" className="flex items-center gap-3 rounded-control border border-rule bg-panel py-1 pr-1 pl-3 text-ui-sm text-ink shadow-float">
              {outside ? "Sự vụ này nằm ngoài vùng 3D" : "Sự vụ này chưa có vị trí"}
              {outside && (
                <button type="button" onClick={props.onOpen2d} className="min-h-9 rounded-control bg-secondary px-3 font-semibold transition-colors hover:bg-select">
                  Mở bản đồ 2D
                </button>
              )}
            </p>
          ) : null}
        </div>
      )}
      {stage && shown.length > 0 && (
        <div className="absolute z-10" style={{ right: inset.right + 12, bottom: 52 }}>
          <LineKey routes={shown} />
        </div>
      )}
      {stage && (
        <div className="absolute right-0 bottom-0 z-10 flex h-10 items-stretch overflow-hidden rounded-tl-frame border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float">
          {away > 0 && <span className="flex items-center px-3 text-ink-soft tabular">{away} sự vụ ngoài vùng 3D</span>}
          {hidden > 0 && <span className="flex items-center px-3 text-ink-soft tabular">{hidden} tuyến ngoài vùng 3D</span>}
          <button type="button" aria-pressed={water} onClick={() => setWater((v) => !v)} className={ctl}>
            <DropletsIcon className="size-4" aria-hidden />
            Nước lũ 20/11/2025
          </button>
          <button type="button" onClick={showAll} className={ctl}>
            <MaximizeIcon className="size-4" aria-hidden />
            Xem tất cả
          </button>
          <button type="button" aria-label="Thu nhỏ" onClick={() => stage.map.zoomOut({ duration: ms })} className={ctl}>
            <MinusIcon className="size-4" aria-hidden />
          </button>
          <button type="button" aria-label="Phóng to" onClick={() => stage.map.zoomIn({ duration: ms })} className={ctl}>
            <PlusIcon className="size-4" aria-hidden />
          </button>
        </div>
      )}
    </div>
  );
});
