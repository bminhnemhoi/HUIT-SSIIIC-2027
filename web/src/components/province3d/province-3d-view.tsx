"use client";

/**
 * Toàn cảnh 3D (Đông Hòa, Đắk Lắk): nhà, mặt nước và đường cứu dựng từ dữ liệu trận lũ 11/2025. Bình thường là một màn
 * làm việc; "Xem demo" mới chạy cảnh bay khoảng 20 giây và luôn mang nhãn Diễn tập.
 */
import gsap from "gsap";
import { InfoIcon, MaximizeIcon, MountainIcon, PlayIcon, RouteIcon, SirenIcon, XIcon } from "lucide-react";
import type { Map as MLMap, Marker } from "maplibre-gl";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { DOCK_LEFT, DOCK_SHEET, NARROW_QUERY } from "@/components/shell/console-shell";
import { Button } from "@/components/ui/button";
import { TOKENS } from "@/design/tokens";
import { useIncidents, useTeams } from "@/lib/api/queries";
import type { IncidentView } from "@/lib/api/types";
import { ARCGIS_KEY, E2E_HOOKS } from "@/lib/config";
import { attachTestHook } from "@/lib/test-hook";
import { useMedia } from "@/lib/use-media";
import { cn } from "@/lib/utils";
import { CLOSED_STATES } from "@/lib/vocab";
import { CLASS_DEPTH_M, CLASS_LABEL, DATA_URL, countsAt, countsRaised, depthClassAt, loadWorld, pickHouse, spareAt, toLocal, type World3D } from "./data";
import { raisedDepth } from "./flood";
import { SHARP_SOURCE, imageryUrl, sceneStyle } from "./map-style";
import { routeTo, routeToDry, type Path } from "./network";
import { DEPTH_TONE } from "./palette";
import { createWorldLayer, type WorldLayer } from "./world-layer";

/** Khử răng cưa: vẽ dày hơn màn hình khoảng 1,4 lần mỗi chiều rồi thu lại, cộng với MSAA của khung vẽ. */
const sharpRatio = () => Math.min(Math.max(window.devicePixelRatio * 1.35, 1.5), 2.1);
const num = new Intl.NumberFormat("vi-VN");
const km = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const metre = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const DAY = ["20/11", "22/11", "26/11"];
const HOME = { center: [109.3368, 12.9787] as [number, number], zoom: 16.5, pitch: 63, bearing: -38 };
const WARD_VIEW = { center: [109.345, 12.972] as [number, number], zoom: 12.5, pitch: 52, bearing: -18 };
const LEVELS = [
  { tone: DEPTH_TONE.shallow, label: "dưới 1 m" },
  { tone: DEPTH_TONE.mid, label: "1–2 m" },
  { tone: DEPTH_TONE.deep, label: "trên 2 m" },
];

/** Tuyến đang hiện cho căn nhà được chọn: đội tới cứu, hay đưa dân tới chỗ khô. */
type Goal = "rescue" | "dry";
type Plan = { goal: Goal; path: Path | null; from: string };
type Picked = { house: number; lngLat: [number, number]; incident: IncidentView | null };

const place = (i: IncidentView): [number, number] | null => (i.location.lon != null && i.location.lat != null ? [i.location.lon, i.location.lat] : null);

/** Chỉ vị trí chính xác mới được dựng cột sáng lên đúng một căn nhà; còn lại gom theo xã. */
const exactPlace = (i: IncidentView) => i.location.precise === true;

function metres(a: [number, number], b: [number, number]) {
  const k = Math.cos((a[1] * Math.PI) / 180);
  return Math.hypot((a[0] - b[0]) * 111320 * k, (a[1] - b[1]) * 110574);
}

export function Province3DView() {
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const layerRef = useRef<WorldLayer | null>(null);
  const worldRef = useRef<World3D | null>(null);
  const markerRef = useRef<{ card: Marker } | null>(null);
  const markerCtor = useRef<typeof Marker | null>(null);
  const demoRef = useRef<gsap.core.Timeline | null>(null);
  const timeTween = useRef<gsap.core.Tween | null>(null);
  const [world, setWorld] = useState<World3D | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [t, setT] = useState(0);
  const [extra, setExtra] = useState(0);
  const [goal, setGoal] = useState<Goal | null>(null);
  const [picked, setPicked] = useState<Picked | null>(null);
  const [routeOn, setRouteOn] = useState(false);
  const [infoOpen, setInfoOpen] = useState(false);
  const [sharp, setSharp] = useState(false);
  const [demo, setDemo] = useState<{ line: string; rise: number } | null>(null);
  const [cardEl, setCardEl] = useState<HTMLDivElement | null>(null);
  const narrow = useMedia(NARROW_QUERY, false);
  const reduced = useMedia("(prefers-reduced-motion: reduce)", false);
  const incidents = useIncidents();
  const teams = useTeams();

  const urgent = useMemo(() => {
    const ext = world?.meta.baseBounds;
    if (!ext) return [];
    return (incidents.data ?? []).filter((i) => {
      const p = place(i);
      return p && !CLOSED_STATES.includes(i.state) && (i.priority === "P1" || i.priority === "P2") && p[0] > ext[0] && p[0] < ext[2] && p[1] > ext[1] && p[1] < ext[3];
    });
  }, [incidents.data, world]);
  const p1 = useMemo(() => urgent.filter((i) => i.priority === "P1"), [urgent]);

  /** Nơi cần cứu chỉ biết tới xã: một nhãn cho mỗi xã, không chỉ vào nhà nào. */
  const communes = useMemo(() => {
    const by = new Map<string, { name: string; at: [number, number]; list: IncidentView[] }>();
    for (const i of p1) {
      if (exactPlace(i)) continue;
      const name = (i.location.commune ?? "Chưa rõ xã").replace(/^(Xã|Phường|Thị trấn) /, "");
      const g = by.get(name);
      if (g) g.list.push(i);
      else by.set(name, { name, at: place(i)!, list: [i] });
    }
    return [...by.values()];
  }, [p1]);

  const live = useRef({ urgent, reduced, demo: false, t });
  useEffect(() => {
    live.current = { urgent, reduced, demo: demo != null, t };
  });

  const pick = useCallback((lngLat: [number, number], known?: IncidentView) => {
    const w = worldRef.current;
    const layer = layerRef.current;
    const map = mapRef.current;
    if (!w || !layer || !map) return;
    const incident = known ?? live.current.urgent.find((i) => exactPlace(i) && metres(place(i)!, lngLat) < 35) ?? null;
    if (incident && !exactPlace(incident)) {
      const rough = place(incident)!;
      setPicked({ house: -1, lngLat: rough, incident });
      map.flyTo({ center: rough, zoom: 12.8, pitch: 52, duration: live.current.reduced ? 0 : 1600, essential: false });
      return;
    }
    const [x, y] = layer.toLocal(incident ? place(incident)! : lngLat);
    const house = pickHouse(w.houses, x, y, incident ? 60 : 5);
    if (house < 0 && !incident) {
      setPicked(null);
      return;
    }
    const at = house >= 0 ? layer.toLngLat(w.houses.x[house], w.houses.y[house]) : place(incident!)!;
    setPicked({ house, lngLat: at, incident });
    // Màn hẹp: tấm thông tin che nửa dưới, nên đẩy căn nhà lên phần còn nhìn thấy.
    const up = window.matchMedia(NARROW_QUERY).matches ? -0.1 * window.innerHeight : 0;
    map.flyTo({ center: at, offset: [0, up], zoom: Math.max(map.getZoom(), 17.3), pitch: 64, duration: live.current.reduced ? 0 : 1600, essential: false });
  }, []);
  const pickRef = useRef(pick);
  const pickedHouse = picked?.house ?? -1;

  // Dựng bản đồ một lần.
  useEffect(() => {
    const ctrl = new AbortController();
    let map: MLMap | null = null;
    let detach: () => void = () => {};
    void (async () => {
      try {
        const [ml, w, ward] = await Promise.all([
          import("maplibre-gl"),
          loadWorld(ctrl.signal),
          fetch(`${DATA_URL}/ward.geojson`, { signal: ctrl.signal }).then((r) => r.json() as Promise<GeoJSON.FeatureCollection>),
        ]);
        if (ctrl.signal.aborted || !box.current) return;
        ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
        const [bw, bs, be, bn] = w.meta.baseBounds;
        const m = new ml.Map({
          container: box.current,
          style: sceneStyle(w.meta, ward, window.location.origin),
          ...HOME,
          minZoom: 11.2,
          maxZoom: 19.6,
          maxPitch: 78,
          maxBounds: [bw + 0.01, bs + 0.01, be + 0.12, bn - 0.01],
          attributionControl: false,
          canvasContextAttributes: { antialias: true, powerPreference: "high-performance" },
          pixelRatio: sharpRatio(),
        });
        map = m;
        mapRef.current = m;
        worldRef.current = w;
        m.addControl(new ml.AttributionControl({ compact: false, customAttribution: "Copernicus EMS, Sentinel-2, GLO-30 | Meta, WRI | © OpenStreetMap, Overture" }), "bottom-left");
        const layer = createWorldLayer(ml.MercatorCoordinate, w, { imageryUrl, onError: () => setError("Máy này không dựng được cảnh 3D. Dùng bản đồ ở Bàn trực.") });
        layerRef.current = layer;
        const card = document.createElement("div");
        markerCtor.current = ml.Marker;
        markerRef.current = {
          card: new ml.Marker({ element: card, anchor: "bottom", offset: [0, -26] }).setLngLat(HOME.center),
        };
        setCardEl(card);
        detach = attachTestHook(window, "__kairos3d", { map: m, layer, world: w }, E2E_HOOKS);
        m.on("load", () => {
          m.addLayer(layer);
          layer.setMotion(!live.current.reduced);
          setWorld(w);
          setReady(true);
        });
        m.on("click", (e) => {
          if (!live.current.demo) pickRef.current([e.lngLat.lng, e.lngLat.lat]);
        });
        m.on("data", (e) => {
          if (e.dataType === "source" && e.sourceId === SHARP_SOURCE && "tile" in e && e.tile) setSharp(true);
        });
        // Ô ảnh nét lỗi (khóa sai, mất mạng) không phải lỗi của màn: ảnh lưu sẵn vẫn ở dưới.
        m.on("error", () => undefined);
      } catch {
        if (!ctrl.signal.aborted) setError("Chưa tải được dữ liệu cảnh 3D.");
      }
    })();
    return () => {
      ctrl.abort();
      demoRef.current?.kill();
      timeTween.current?.kill();
      detach();
      setCardEl(null);
      map?.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, [attempt]);

  // Tự giảm tải: ba lô khung liên tiếp dưới 55 khung/giây thì hạ độ phân giải, rồi bỏ bóng đổ.
  useEffect(() => {
    const m = mapRef.current;
    const layer = layerRef.current;
    if (!ready || !m || !layer || reduced) return;
    let last = 0;
    let buf: number[] = [];
    let slow = 0;
    let step = 0;
    const onRender = () => {
      const now = performance.now();
      const gap = now - last;
      last = now;
      if (gap > 250) return;
      buf.push(gap);
      if (buf.length < 90) return;
      const p75 = buf.sort((a, b) => a - b)[67];
      buf = [];
      slow = p75 > 18.2 ? slow + 1 : 0;
      if (slow < 3) return;
      slow = 0;
      step += 1;
      // Bỏ phần vẽ dư trước, rồi mới giảm nét, sau cùng mới bỏ bóng đổ.
      if (step === 1) m.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
      else if (step === 2) m.setPixelRatio(1);
      else if (step === 3) layer.setShadows(false);
      else if (step === 4) m.setPixelRatio(0.8);
      else if (step === 5) layer.setClose(false);
    };
    m.on("render", onRender);
    return () => {
      m.off("render", onRender);
    };
  }, [ready, reduced]);

  useEffect(() => {
    layerRef.current?.setMotion(!reduced);
  }, [ready, reduced]);
  useEffect(() => {
    layerRef.current?.setTime(t);
  }, [ready, t]);
  useEffect(() => {
    if (demo) return;
    layerRef.current?.setBeams(urgent.filter(exactPlace).map((i) => ({ lngLat: place(i)!, color: i.priority === "P1" ? TOKENS.dark["p1"] : TOKENS.dark["p2"], strength: i.priority === "P1" ? 1 : 0.6 })));
  }, [ready, urgent, demo]);
  useEffect(() => {
    const m = mapRef.current;
    const Ctor = markerCtor.current;
    if (!ready || !m || !Ctor || demo) return;
    const made = communes.map((c) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "flex min-h-9 items-center gap-1.5 rounded-full border border-rule bg-panel px-3 text-ui-sm font-semibold text-ink shadow-float";
      el.setAttribute("aria-label", `${c.name}: ${c.list.length} nơi cần cứu, vị trí ước lượng`);
      const n = document.createElement("span");
      n.className = "text-p1-ink tabular";
      n.textContent = String(c.list.length);
      el.append(c.name, n);
      el.addEventListener("click", (e) => {
        e.stopPropagation();
        pickRef.current(c.at, c.list[0]);
      });
      return new Ctor({ element: el }).setLngLat(c.at).addTo(m);
    });
    return () => made.forEach((x) => x.remove());
  }, [ready, communes, demo]);
  useEffect(() => {
    if (demo) return;
    const layer = layerRef.current;
    if (!layer) return;
    const o = { v: 0 };
    layer.setRoute("short", routeOn ? 1 : 0);
    if (!routeOn) {
      layer.setRoute("safe", 0);
      return;
    }
    const tw = gsap.to(o, { v: 1, duration: live.current.reduced ? 0 : 1.6, ease: "power2.inOut", onUpdate: () => layer.setRoute("safe", o.v) });
    return () => {
      tw.kill();
    };
  }, [ready, routeOn, demo]);

  // Tuyến tới nhà đang chọn, tính lại khi đổi nhà, đổi ngày hoặc đổi mức nước giả định.
  const day = Math.round(t);
  const plan = useMemo<Plan | null>(() => {
    if (!world || !goal || pickedHouse < 0) return null;
    const at: [number, number] = [world.houses.x[pickedHouse], world.houses.y[pickedHouse]];
    if (goal === "dry") return { goal, path: routeToDry(world.net, at, (x, y) => spareAt(world, day, x, y), day, extra), from: "" };
    const [x0, y0, x1, y1] = world.meta.extent;
    const near = (teams.data ?? [])
      .map((x) => ({ name: x.name, p: toLocal(world.meta.origin, [x.lon, x.lat]) }))
      .filter(({ p: [x, y] }) => x > x0 && x < x1 && y > y0 && y < y1)
      .sort((a, b) => Math.hypot(a.p[0] - at[0], a.p[1] - at[1]) - Math.hypot(b.p[0] - at[0], b.p[1] - at[1]))[0];
    const start = near ?? { name: "Tuy Hòa", p: toLocal(world.meta.origin, world.meta.routes.safe.line[0]) };
    return { goal, path: routeTo(world.net, start.p, at, day, extra), from: start.name };
  }, [world, goal, pickedHouse, day, extra, teams.data]);

  useEffect(() => {
    const layer = layerRef.current;
    const m = mapRef.current;
    if (!ready || !layer || !m || demo || !plan?.path) return;
    const { pts, km: long } = plan.path;
    layer.setHouseRoute(pts);
    const box = pts.map(([x, y]) => layer.toLngLat(x, y));
    const lon = box.map((p) => p[0]);
    const lat = box.map((p) => p[1]);
    const calm = live.current.reduced;
    m.fitBounds([[Math.min(...lon), Math.min(...lat)], [Math.max(...lon), Math.max(...lat)]], { padding: narrow ? { top: 130, right: 40, bottom: Math.round(window.innerHeight * 0.46) + 80, left: 40 } : { top: 90, right: 290, bottom: 90, left: 380 }, pitch: 50, bearing: m.getBearing(), maxZoom: 17, duration: calm ? 0 : 1800 });
    const o = { draw: 0, go: 0 };
    const tl = gsap.timeline();
    tl.to(o, { draw: 1, duration: calm ? 0 : 1.6, ease: "power2.inOut", onUpdate: () => layer.setRoute("house", o.draw) }, calm ? 0 : 0.5);
    if (calm) layer.setMover("house", 0);
    else tl.to(o, { go: 1, duration: Math.min(Math.max(long * 2.2, 7), 26), ease: "none", repeat: -1, repeatDelay: 0.8, onUpdate: () => layer.setMover("house", o.go) });
    return () => {
      tl.kill();
      layer.setMover("house", null);
      layer.setHouseRoute(null);
    };
  }, [ready, plan, demo, narrow]);
  useEffect(() => {
    layerRef.current?.setRise(demo ? 0 : extra);
  }, [ready, extra, demo]);

  // Thẻ nhỏ bám theo căn nhà đang chọn.
  useEffect(() => {
    const m = mapRef.current;
    const mk = markerRef.current?.card;
    if (!m || !mk) return;
    layerRef.current?.setSelected(picked?.house ?? -1);
    if (picked && !demo) mk.setLngLat(picked.lngLat).addTo(m);
    else mk.remove();
  }, [picked, demo]);

  /** Kéo mức nước giả định: luôn tính từ một ngày đo, không tính từ lúc nội suy. */
  const raise = (v: number) => {
    timeTween.current?.kill();
    setT((x) => Math.round(x));
    setExtra(v);
  };
  const goTime = (v: number) => {
    timeTween.current?.kill();
    const o = { v: live.current.t };
    timeTween.current = gsap.to(o, { v, duration: reduced ? 0 : 1.4 * Math.max(Math.abs(v - o.v), 0.4), ease: "power2.inOut", onUpdate: () => setT(o.v) });
  };

  const showRoutes = () => {
    const next = !routeOn;
    setRouteOn(next);
    if (next) mapRef.current?.flyTo({ center: [109.322, 13.012], zoom: 12.9, pitch: 48, bearing: -12, duration: reduced ? 0 : 1800 });
  };

  const stopDemo = useCallback(() => {
    demoRef.current?.kill();
    demoRef.current = null;
    const layer = layerRef.current;
    const m = mapRef.current;
    layer?.setMover("safe", null);
    layer?.setWaterAlpha(1);
    layer?.setGrow(1);
    layer?.setRoute("safe", 0);
    layer?.setSelected(-1);
    setRouteOn(false);
    setDemo(null);
    m?.stop();
    m?.easeTo({ ...HOME, duration: live.current.reduced ? 0 : 1200 });
  }, []);

  const startDemo = () => {
    const m = mapRef.current;
    const layer = layerRef.current;
    const w = worldRef.current;
    if (!m || !layer || !w) return;
    const line = w.meta.routes.safe.line;
    const goal = line[line.length - 1];
    // Căn nhà ngập trên 1 m gần cuối tuyến nhất: nơi kêu cứu của kịch bản diễn tập.
    const [gx, gy] = layer.toLocal(goal);
    let house = 0;
    let best = Infinity;
    for (let i = 0; i < w.houses.n; i++) {
      if (w.houses.depth[i] < 3) continue;
      const d = Math.hypot(w.houses.x[i] - gx, w.houses.y[i] - gy);
      if (d < best) {
        best = d;
        house = i;
      }
    }
    const home = layer.toLngLat(w.houses.x[house], w.houses.y[house]);
    const calm = live.current.reduced;
    timeTween.current?.kill();
    setPicked(null);
    setInfoOpen(false);
    setGoal(null);
    setExtra(0);
    setT(0);
    layer.setWaterAlpha(0);
    layer.setBeams([]);
    layer.setRoute("safe", 0);
    layer.setRoute("short", 0);
    const o = { water: 0, beam: 0, draw: 0, team: 0 };
    const say = (text: string) => () => setDemo((d) => ({ line: text, rise: d?.rise ?? 0 }));
    setDemo({ line: "Đông Hòa, Đắk Lắk", rise: 0 });
    m.jumpTo({ center: [109.405, 12.965], zoom: 12.3, pitch: 74, bearing: -72 });
    const fly = (opt: Parameters<MLMap["easeTo"]>[0]) => () => void m.easeTo({ easing: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2), ...opt, duration: calm ? 0 : opt.duration });
    const tl = gsap.timeline({ onComplete: stopDemo });
    demoRef.current = tl;
    tl.call(fly({ center: [109.345, 12.972], zoom: 13.3, pitch: 62, bearing: -30, duration: 6000 }), [], 0.1)
      .call(say("Nước lũ ngày 20/11/2025"), [], 3)
      .to(
        o,
        {
          water: 1,
          duration: 3.4,
          ease: "power2.out",
          onUpdate: () => {
            layer.setWaterAlpha(o.water);
            setDemo((d) => (d ? { ...d, rise: o.water } : d));
          },
        },
        3,
      )
      .call(say("Một nhà kêu cứu"), [], 7)
      .call(fly({ center: home, zoom: 16.9, pitch: 68, bearing: 18, duration: 4200 }), [], 7)
      .call(() => layer.setSelected(house), [], 9.2)
      .to(o, { beam: 1, duration: 1.2, ease: "power3.out", onUpdate: () => layer.setBeams([{ lngLat: home, color: TOKENS.dark["p1"], strength: 1 }], o.beam) }, 9.2)
      .call(say(`Đường tránh ngập: ${km.format(w.meta.routes.safe.km)} km`), [], 12.4)
      .call(fly({ center: [109.322, 13.012], zoom: 12.75, pitch: 54, bearing: -10, duration: 3600 }), [], 12.4)
      .to(o, { draw: 1, duration: 3, ease: "power1.inOut", onUpdate: () => layer.setRoute("safe", o.draw) }, 13.6)
      .call(say("Đội cứu hộ lên đường"), [], 16.8)
      .to(o, { team: 1, duration: 4, ease: "power1.inOut", onUpdate: () => layer.setMover("safe", o.team) }, 16.8)
      .to({}, { duration: 0.8 });
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (demoRef.current) stopDemo();
      else if (infoOpen) setInfoOpen(false);
      else if (goal) setGoal(null);
      else setPicked(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [infoOpen, goal, stopDemo]);

  const meta = world?.meta;
  const raised = useMemo(() => (world && extra > 0 ? countsRaised(world.houses, day, extra) : null), [world, day, extra]);
  const now = meta ? (!demo && raised ? raised : countsAt(meta.counts, demo ? 0 : t)) : null;
  const rise = demo ? demo.rise : 1;
  const total = now ? Math.round((now[0] + now[1] + now[2]) * rise) : 0;
  const more = raised && meta && !demo ? total - meta.counts[day].reduce((a, b) => a + b, 0) : 0;
  const card = picked && world && (
    <HouseCard world={world} picked={picked} t={t} extra={extra} plan={plan} onGoal={(g) => setGoal((x) => (x === g ? null : g))} teams={teams.data ?? []} sheet={narrow} onClose={() => setPicked(null)} />
  );
  const exact = Math.abs(t - Math.round(t)) < 0.02;
  const nextUrgent = () => {
    if (!p1.length) return;
    const i = p1.findIndex((x) => x.incident_id === picked?.incident?.incident_id);
    const target = p1[(i + 1) % p1.length];
    pick(place(target)!, target);
  };

  return (
    <div className="fixed inset-0 overflow-hidden bg-background min-[861px]:left-14">
      <div ref={box} className="toan-canh size-full" style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties} role="region" aria-label="Cảnh 3D phường Đông Hòa" />

      {!ready && !error && (
        <p role="status" className="absolute inset-0 grid place-items-center text-ui-base text-ink-soft">
          Đang dựng cảnh 3D…
        </p>
      )}
      {error && (
        <div role="alert" className="absolute inset-0 grid place-content-center justify-items-center gap-3 p-6 text-center">
          <p className="text-ui-md text-ink">{error}</p>
          <Button
            onClick={() => {
              setError(null);
              setReady(false);
              setAttempt((n) => n + 1);
            }}
          >
            Tải lại cảnh
          </Button>
        </div>
      )}

      {ready && meta && now && !(narrow && picked && !demo) && (
        <section aria-label="Tình hình ngập" className={cn(DOCK_LEFT, narrow ? cn(DOCK_SHEET, "overflow-y-auto") : "top-0 left-14 w-[300px] rounded-br-frame border-r border-b", "gap-4 p-4")}>
          <div>
            <h1 className="text-ui-md font-semibold text-ink">Phường Đông Hòa</h1>
            <p className="mt-2 grid gap-1">
              <span className="text-ui-3xl leading-none font-bold tracking-tight text-ink tabular">{num.format(total)}</span>
              <span className="text-ui-sm text-ink-soft">nhà trong vùng ngập</span>
            </p>
          </div>

          <div>
            <div className="flex h-2 overflow-hidden rounded-full bg-secondary" aria-hidden>
              {LEVELS.map((l, i) => (
                <span key={l.label} style={{ width: `${((now[i] * rise) / meta.wardHouses) * 100}%`, background: l.tone }} />
              ))}
            </div>
            <dl className="mt-2 grid grid-cols-3 gap-2">
              {LEVELS.map((l, i) => (
                <div key={l.label}>
                  <dt className="flex items-center gap-1 text-ui-xs text-ink-soft">
                    <span className="size-2 rounded-full" style={{ background: l.tone }} aria-hidden />
                    {l.label}
                  </dt>
                  <dd className="text-ui-md font-semibold text-ink tabular">{num.format(Math.round(now[i] * rise))}</dd>
                </div>
              ))}
            </dl>
          </div>

          {!demo && (
            <>
              <div>
                <input
                  type="range"
                  min={0}
                  max={2}
                  step={0.01}
                  value={t}
                  onChange={(e) => {
                    timeTween.current?.kill();
                    const v = Number(e.target.value);
                    setT(extra > 0 ? Math.round(v) : v);
                  }}
                  aria-label="Ngày"
                  aria-valuetext={exact ? `${DAY[Math.round(t)]}/2025` : `giữa ${DAY[Math.floor(t)]} và ${DAY[Math.floor(t) + 1]}, nội suy`}
                  className="h-6 w-full cursor-pointer accent-primary"
                />
                <div className="flex justify-between">
                  {DAY.map((d, i) => (
                    <button
                      key={d}
                      type="button"
                      onClick={() => goTime(i)}
                      aria-pressed={exact && Math.round(t) === i}
                      className="min-h-8 rounded-control px-2 text-ui-sm text-ink-soft tabular transition-colors hover:bg-secondary aria-pressed:font-semibold aria-pressed:text-ink max-[860px]:min-h-11"
                    >
                      {d}
                    </button>
                  ))}
                </div>
                <p className="text-ui-xs text-ink-faint">{exact ? "Mô hình Copernicus từ ảnh vệ tinh" : "Nội suy giữa hai ngày đo"}</p>
              </div>
              <div>
                <div className="flex items-baseline justify-between gap-2 text-ui-sm">
                  <label htmlFor="nuoc-len" className="text-ink">
                    Nếu nước lên thêm
                  </label>
                  <output htmlFor="nuoc-len" className="font-semibold text-ink tabular">
                    {extra > 0 ? `${metre.format(extra)} m` : "0 m"}
                  </output>
                </div>
                <input id="nuoc-len" type="range" min={0} max={2} step={0.1} value={extra} onChange={(e) => raise(Number(e.target.value))} aria-valuetext={`${metre.format(extra)} mét, giả định`} className="h-6 w-full cursor-pointer accent-primary" />
                {extra > 0 && (
                  <p role="status" className="text-ui-xs text-ink-soft">
                    <b className="font-semibold text-ink tabular">+{num.format(more)} nhà ngập</b>, giả định
                  </p>
                )}
              </div>
              {p1.length > 0 && (
                <button
                  type="button"
                  onClick={nextUrgent}
                  className="flex min-h-11 items-center gap-2 rounded-control bg-p1-soft px-3 text-left text-ui-base font-semibold text-p1-ink transition-colors hover:bg-secondary"
                >
                  <SirenIcon className="size-4 shrink-0" aria-hidden />
                  {p1.length} nơi cần cứu quanh đây
                </button>
              )}
            </>
          )}
        </section>
      )}

      {ready && !demo && (
        <div className="fixed right-0 bottom-0 z-20 flex h-10 items-stretch overflow-hidden rounded-tl-frame border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float max-[860px]:top-11 max-[860px]:bottom-auto max-[860px]:rounded-tl-none max-[860px]:rounded-bl-frame max-[860px]:border-b">
          <button type="button" onClick={() => mapRef.current?.flyTo({ ...WARD_VIEW, duration: reduced ? 0 : 1400 })} className="flex min-w-10 items-center gap-2 px-3 transition-colors hover:bg-secondary">
            <MaximizeIcon className="size-4" aria-hidden />
            <span className="max-[480px]:sr-only">Toàn phường</span>
          </button>
          <button type="button" onClick={showRoutes} aria-pressed={routeOn} className="flex min-w-10 items-center gap-2 border-l border-rule px-3 transition-colors hover:bg-secondary aria-pressed:bg-secondary">
            <RouteIcon className="size-4" aria-hidden />
            <span className="max-[480px]:sr-only">Đường cứu</span>
          </button>
          <button type="button" onClick={() => setInfoOpen((v) => !v)} aria-expanded={infoOpen} aria-label="Nguồn dữ liệu" className="flex min-w-10 items-center justify-center border-l border-rule transition-colors hover:bg-secondary aria-expanded:bg-secondary">
            <InfoIcon className="size-4" aria-hidden />
          </button>
          <button type="button" onClick={startDemo} className="flex items-center gap-2 bg-primary px-4 font-semibold whitespace-nowrap text-primary-foreground transition-colors hover:bg-primary/85">
            <PlayIcon className="size-4" aria-hidden />
            Xem demo
          </button>
        </div>
      )}

      {ready && !demo && routeOn && meta && (
        <p role="status" className="fixed right-3 bottom-13 z-20 rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm text-ink shadow-float max-[860px]:top-25 max-[860px]:bottom-auto">
          Tránh ngập <b className="text-ok-ink tabular">{km.format(meta.routes.safe.km)} km</b>, đường ngắn {km.format(meta.routes.short.km)} km nhưng{" "}
          <b className="text-p2-ink tabular">{km.format(meta.routes.short.floodedKm)} km ngập</b>
        </p>
      )}

      {infoOpen && !demo && (
        <div role="dialog" aria-label="Nguồn dữ liệu" className="fixed right-3 bottom-13 z-30 w-80 rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink shadow-float max-[860px]:top-25 max-[860px]:bottom-auto">
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2">
            <dt className="font-semibold">Nước</dt>
            <dd className="text-ink-soft">Độ sâu do mô hình Copernicus EMSR848 tính, không phải đo tại chỗ.</dd>
            <dt className="font-semibold">Nhà</dt>
            <dd className="text-ink-soft">Vị trí thật từ Overture, gồm cả kho và chuồng. {sharp ? "Màu mái theo ảnh vệ tinh; kiểu nhà và số tầng là minh họa." : "Kiểu nhà và số tầng là minh họa."}</dd>
            <dt className="font-semibold">Đường</dt>
            <dd className="text-ink-soft">Tính trên mạng đường Overture, ngập từ 0,5 m ngày 20/11, không tính cầu.</dd>
            <dt className="font-semibold">Nước lên</dt>
            <dd className="text-ink-soft">Giả định: so mực nước gần nhất với nền cao độ 30 m, không phải dự báo.</dd>
            <dt className="font-semibold">Cây</dt>
            <dd className="text-ink-soft">Vị trí theo chiều cao tán lá (Meta, WRI) và màu ảnh; dáng cây là minh họa.</dd>
            <dt className="font-semibold">Ảnh nền</dt>
            <dd className="text-ink-soft">{sharp ? "Ảnh vệ tinh nét, tải trực tuyến." : "Ảnh lưu sẵn, nét 10 m."}</dd>
          </dl>
        </div>
      )}

      {demo && (
        <div className="fixed inset-x-0 bottom-10 z-30 grid justify-items-center gap-3 px-4 min-[861px]:left-14 max-[860px]:top-14 max-[860px]:bottom-auto">
          <div className="flex items-center gap-3 rounded-full border border-rule bg-panel py-2 pr-2 pl-4 shadow-float">
            <span className="rounded-full bg-review-soft px-2 py-0.5 text-ui-xs font-semibold text-review-ink">Diễn tập</span>
            <p role="status" className="text-ui-lg font-semibold text-ink tabular">
              {demo.line}
            </p>
            <button type="button" onClick={stopDemo} className="flex h-9 items-center gap-1 rounded-full px-3 text-ui-sm text-ink-soft transition-colors hover:bg-secondary hover:text-ink">
              <XIcon className="size-4" aria-hidden />
              Bỏ qua
            </button>
          </div>
        </div>
      )}

      {/* Màn rộng: thẻ bám theo nhà. Màn hẹp: thẻ thay chỗ tấm dưới để không che bản đồ. */}
      {card && !narrow && cardEl && createPortal(card, cardEl)}
      {card && narrow && !demo && <section aria-label="Nơi đang chọn" className={cn(DOCK_LEFT, DOCK_SHEET, "overflow-y-auto p-4")}>{card}</section>}

      {ready && ARCGIS_KEY && !sharp && <span className="sr-only">Đang dùng ảnh nền lưu sẵn</span>}
    </div>
  );
}

function HouseCard({
  world,
  picked,
  t,
  extra,
  plan,
  onGoal,
  teams,
  sheet,
  onClose,
}: {
  world: World3D;
  picked: Picked;
  t: number;
  extra: number;
  plan: Plan | null;
  onGoal: (g: Goal) => void;
  teams: { name: string; lat: number; lon: number }[];
  /** Nằm trong tấm dưới của màn hẹp: không tự vẽ khung. */
  sheet: boolean;
  onClose: () => void;
}) {
  const h = world.houses;
  const base = picked.house >= 0 ? depthClassAt(h, picked.house, t) : null;
  const depth = base === null ? 0 : raisedDepth(CLASS_DEPTH_M[base], h.free[Math.round(t) * h.n + picked.house], extra);
  const cls = base === null || extra <= 0 ? base : depth < 0.05 ? 0 : depth < 0.5 ? 1 : depth < 1 ? 2 : depth < 2 ? 3 : depth < 4 ? 4 : 5;
  const tone = cls === null ? "var(--ink-faint)" : cls === 0 ? "var(--ok-ink)" : cls < 3 ? DEPTH_TONE.shallow : cls === 3 ? DEPTH_TONE.mid : DEPTH_TONE.deep;
  const inc = picked.incident;
  const rough = inc != null && !exactPlace(inc);
  const near = inc && !rough && teams.length ? teams.map((x) => ({ name: x.name, d: metres(picked.lngLat, [x.lon, x.lat]) })).sort((a, b) => a.d - b.d)[0] : null;
  return (
    <div
      role="dialog"
      aria-label={rough ? "Nơi cần cứu" : "Nhà đang chọn"}
      onClick={(e) => e.stopPropagation()}
      className={cn("animate-[rise-in_200ms_ease-out] text-ink motion-reduce:animate-none", !sheet && "w-60 rounded-control border border-rule bg-panel p-3 shadow-float")}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="flex items-center gap-2">
          <span className="h-8 w-1 rounded-full" style={{ background: tone }} aria-hidden />
          <span>
            <span className="block text-ui-xl leading-tight font-bold tabular">{rough ? (inc.location.commune ?? "Chưa rõ xã") : cls === null ? "Chưa rõ" : CLASS_LABEL[cls]}</span>
            <span className="block text-ui-xs text-ink-soft">{rough ? "vị trí ước lượng" : extra > 0 ? `nếu nước lên ${metre.format(extra)} m` : cls === 0 ? "ngày đang xem" : "nước quanh nhà"}</span>
          </span>
        </p>
        <button type="button" onClick={onClose} aria-label="Đóng" className="-mt-1 -mr-1 grid size-8 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink">
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>
      {picked.house >= 0 && (
        <div className="mt-3 grid gap-2">
          <div className="grid grid-cols-2 gap-2">
            {(
              [
                ["rescue", RouteIcon, "Đường cứu"],
                ["dry", MountainIcon, "Chỗ khô"],
              ] as const
            ).map(([g, Icon, label]) => (
              <button
                key={g}
                type="button"
                onClick={() => onGoal(g)}
                aria-pressed={plan?.goal === g}
                className="flex min-h-11 items-center justify-center gap-2 rounded-control border border-rule text-ui-sm font-semibold transition-colors hover:bg-secondary aria-pressed:border-primary aria-pressed:bg-secondary"
              >
                <Icon className="size-4" aria-hidden />
                {label}
              </button>
            ))}
          </div>
          {plan && (
            <p role="status" className="text-ui-sm text-ink-soft">
              {!plan.path ? (
                "Không tìm được đường. Gọi đội xác minh."
              ) : (
                <>
                  <b className="font-semibold text-ink tabular">{plan.path.km < 1 ? `${num.format(Math.round(plan.path.km * 100) * 10)} m` : `${km.format(plan.path.km)} km`}</b>
                  {plan.goal === "rescue" && ` từ ${plan.from}`}
                  {plan.path.floodedKm >= 0.05 ? `, ${km.format(plan.path.floodedKm)} km ngập từ 0,5 m` : ", không đoạn nào ngập 0,5 m"}
                  {plan.goal === "dry" && <span className="block text-ui-xs">Gợi ý theo dữ liệu, cần xác minh tại chỗ.</span>}
                </>
              )}
            </p>
          )}
        </div>
      )}
      {inc && (
        <div className="mt-3 grid gap-2 border-t border-rule pt-3 text-ui-sm">
          <p>
            <b className="font-semibold">{inc.people_count != null ? `${inc.people_count} người` : "Chưa rõ số người"}</b> cần cứu
          </p>
          {near && (
            <p className="text-ink-soft">
              {near.name}, cách {km.format(near.d / 1000)} km
            </p>
          )}
          <Button asChild size="lg" className="mt-1 w-full">
            <Link href={`/?id=${encodeURIComponent(inc.incident_id)}`}>Mở sự vụ</Link>
          </Button>
        </div>
      )}
    </div>
  );
}
