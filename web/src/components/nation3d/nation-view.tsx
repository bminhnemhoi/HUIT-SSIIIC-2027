"use client";

/**
 * Bản đồ 3D cả nước: lùi ra thấy vùng ngập, bão và số nơi cần cứu mỗi tỉnh; lại gần thì nhà dựng đúng vị trí, đúng tỉ lệ.
 * Bình thường chỉ một bảng bên trái: tìm nơi, rồi bốn dòng thiên tai của nơi đó.
 */
import { InfoIcon, LifeBuoyIcon, SearchIcon, Undo2Icon, XIcon } from "lucide-react";
import type { Map as MLMap, Marker } from "maplibre-gl";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { drawsOnCpu, sharpRatio } from "@/components/province3d/gpu";
import { floodShapes } from "@/components/nation3d/flood-mask";
import { hazardRows, layerOf, rivers, type HazardKind } from "@/components/province3d/hazard-data";
import { HazardLines } from "@/components/province3d/hazard-panel";
import { imageryUrl } from "@/components/province3d/map-style";
import { boxAround, cellsOf, useHazardCells, useHazardLayers, useHazards } from "@/components/province3d/use-hazards";
import { DOCK_LEFT, DOCK_SHEET, NARROW_QUERY } from "@/components/shell/console-shell";
import { Button } from "@/components/ui/button";
import { TOKENS } from "@/design/tokens";
import { useIncidents } from "@/lib/api/queries";
import { E2E_HOOKS, PRESENT_MODE, VN_PROVINCES_URL } from "@/lib/config";
import { attachTestHook } from "@/lib/test-hook";
import { useMedia } from "@/lib/use-media";
import { cn } from "@/lib/utils";
import { CLOSED_STATES } from "@/lib/vocab";
import { ARCHIPELAGOS, centre, communeAt, fold, heartOf, levelOf, provincesOf, search, shortName, type BBox4, type Commune, type Hit, type Level, type Province } from "./communes";
import { HOUSE_MIN_ZOOM, NATION_LAYER_ID, createNationLayer, type NationLayer } from "./house-layer";
import { DEM_SCHEME, sharpDem, withSharpDem } from "./sharp-dem";
import { skipIdlePairs } from "./terrain-pairs";
import { LANDMARK_DIR, landmarkZoom, searchLandmarks, type Landmark, type SightPhoto } from "./landmarks";
import { cloudPatched } from "./cloud-patch";
import { VN_DATA, keepSharpFar, nationStyle } from "./nation-style";
import { addPoints, hasPoints, pointAt, type RescuePoint } from "./points";
import { SightCard } from "./sight-card";
import { createSeaLayer } from "./sea-layer";
import { SEA_PROTOCOL, createSeaTiles, seaProtocol, withSea } from "./sea-tiles";
import { shareTiles } from "./shared-tiles";
import { blend, clipTo, isFine, paintUnseen, shapeAt, shapesOf, softened, type Shape } from "./scope";

/** Khung mở đầu phải thấy trọn đất liền, Hoàng Sa và Trường Sa. */
const VN: BBox4 = [102.1, 7.2, 116.4, 23.4];
/** Từ mức này một ô ngập 160 m đã to hơn 20 điểm ảnh: cần bản mịn. */
const FINE_ZOOM = 12.8;
const NATION: BBox4 = [102, 6.5, 117.5, 23.5];
/** Khung tấm ảnh phủ mờ: trọn lãnh thổ. */
const FOG: BBox4 = [102, 6, 118, 24];
/** Xã của người trực: nơi hạ xuống khi tâm nhìn đang ở ngoài khơi. */
const HOME = "22258";
/** Điểm bay sẵn khi trình chiếu, sau phím 1 (cả nước): Hà Nội, Huế, xã của người trực, miền Tây. */
const STOPS = ["lang-bac", "ngo-mon", HOME, "cau-can-tho"];
const LEVELS: [Level, string][] = [
  ["nation", "Cả nước"],
  ["commune", "Xã"],
  ["house", "Nhà"],
];
const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const num = new Intl.NumberFormat("vi-VN");
const metre = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });

type House = NonNullable<ReturnType<NationLayer["houseAt"]>>;
type Pose = { center: [number, number]; zoom: number; pitch: number; bearing: number; chosen: Place | null };
type Place = { kind: "commune"; item: Commune } | { kind: "province"; item: Province };

/** Màn hẹp: tấm thông tin chiếm nửa dưới, nên dời điểm đến vào giữa phần bản đồ còn nhìn thấy. */
function clearShift(card: number): number {
  if (!window.matchMedia(NARROW_QUERY).matches) return 0;
  const h = window.innerHeight;
  return Math.round((124 + h * 0.54 - 52 - card) / 2 - h / 2);
}

export function NationView() {
  const box = useRef<HTMLDivElement>(null);
  const layerRef = useRef<NationLayer | null>(null);
  const [stage, setStage] = useState<{ map: MLMap; Ctor: typeof Marker } | null>(null);
  const [communes, setCommunes] = useState<Commune[]>([]);
  const [shapes, setShapes] = useState<Shape[]>([]);
  const [landmarks, setLandmarks] = useState<Landmark[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [chosen, setChosen] = useState<Place | null>(null);
  const [house, setHouse] = useState<House | null>(null);
  const [spot, setSpot] = useState<RescuePoint | null>(null);
  const [sight, setSight] = useState<Landmark | null>(null);
  const [photos, setPhotos] = useState<Record<string, SightPhoto>>({});
  /** null: máy chủ này không có tệp điểm. */
  const [points, setPoints] = useState<boolean | null>(null);
  const [text, setText] = useState("");
  const [infoOpen, setInfoOpen] = useState(false);
  const [unseen, setUnseen] = useState(false);
  const [level, setLevel] = useState<Level>("nation");
  /** Khung nửa độ đang nhìn khi đã phóng gần, để xin bản ngập 20 m dù người dùng chưa chọn xã nào. */
  const [look, setLook] = useState("");
  /** Các chỗ đứng trước, để quay lại từng bước. */
  const [trail, setTrail] = useState<Pose[]>([]);
  const lastFlight = useRef(0);
  const [on, setOn] = useState<Record<HazardKind, boolean>>({ flood: true, rain: false, river: false, storm: true });
  const narrow = useMedia(NARROW_QUERY, false);
  const provinces = useMemo(() => provincesOf(communes), [communes]);
  const sights = useMemo(() => searchLandmarks(landmarks, text), [landmarks, text]);
  const hits = useMemo(() => search(communes, provinces, text, 7 - sights.length), [communes, provinces, text, sights.length]);

  const padding = useCallback(() => (window.matchMedia(NARROW_QUERY).matches ? { top: 136, right: 24, bottom: Math.round(window.innerHeight * 0.46) + 76, left: 24 } : { top: 70, right: 40, bottom: 70, left: 340 }), []);
  const go = useCallback(
    (map: MLMap, b: BBox4, tilt: number) => map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: padding(), pitch: tilt, bearing: 0, maxZoom: 15.2, duration: still() ? 0 : 2200, essential: false }),
    [padding],
  );
  /** Ghi chỗ đang đứng trước mỗi chuyến bay; hai lần bấm của một cú bấm đúp chỉ tính một. */
  const remember = useCallback(() => {
    const map = stage?.map;
    if (!map || performance.now() - lastFlight.current < 500) return;
    lastFlight.current = performance.now();
    const c = map.getCenter();
    const pose: Pose = { center: [c.lng, c.lat], zoom: map.getZoom(), pitch: map.getPitch(), bearing: map.getBearing(), chosen };
    setTrail((t) => [...t.slice(-19), pose]);
  }, [stage, chosen]);
  const choose = useCallback(
    (p: Place | null, move = true) => {
      if (move) remember();
      setChosen(p);
      setHouse(null);
      setSpot(null);
      setSight(null);
      setText("");
      const map = stage?.map;
      if (!map) return;
      map.setFilter("xa-chon", ["==", ["get", "code"], p?.kind === "commune" ? p.item.code : ""]);
      if (move) go(map, p?.item.bbox ?? VN, !p ? 0 : p.kind === "commune" ? 52 : 30);
    },
    [stage, go, remember],
  );
  const flyIn = useCallback(
    (at: [number, number], zoom: number, pitch: number, card = 0) => {
      remember();
      stage?.map.flyTo({ center: at, zoom, pitch, offset: [0, clearShift(card)], padding: { top: 0, right: 0, bottom: 0, left: 0 }, curve: 1.3, duration: still() ? 0 : 1800, essential: false });
    },
    [stage, remember],
  );
  const see = useCallback(
    (l: Landmark) => {
      setText("");
      setHouse(null);
      setSpot(null);
      setSight(l);
      flyIn([l.lon, l.lat], landmarkZoom(l), 62, 108);
    },
    [flyIn],
  );
  const toLevel = (l: Level) => {
    const map = stage?.map;
    if (!map) return;
    if (l === "nation") return choose(null);
    const c = map.getCenter();
    const here = levelOf(map.getZoom()) === "nation" ? null : communeAt(communes, [c.lng, c.lat]);
    const target = chosen?.kind === "commune" ? chosen.item : (here ?? (chosen ? communeAt(communes, chosen.item.at) : null) ?? communes.find((x) => x.code === HOME) ?? communes[0]);
    if (l === "commune") return choose({ kind: "commune", item: target });
    // Từ xa thì hạ xuống khu đông nhà nhất của xã, không rơi vào giữa ruộng.
    const inside = here && c.lng >= target.bbox[0] && c.lng <= target.bbox[2] && c.lat >= target.bbox[1] && c.lat <= target.bbox[3];
    flyIn(house?.at ?? (inside && levelOf(map.getZoom()) === "house" ? [c.lng, c.lat] : heartOf(target)), 17.4, 62);
  };
  const back = () => {
    const pose = trail[trail.length - 1];
    if (!pose || !stage) return;
    setTrail((t) => t.slice(0, -1));
    choose(pose.chosen, false);
    stage.map.flyTo({ center: pose.center, zoom: pose.zoom, pitch: pose.pitch, bearing: pose.bearing, padding: { top: 0, right: 0, bottom: 0, left: 0 }, curve: 1.3, duration: still() ? 0 : 1500, essential: false });
  };
  const live = useRef({ choose, communes, provinces, shapes, flyIn, see });
  useEffect(() => {
    live.current = { choose, communes, provinces, shapes, flyIn, see };
  });

  useEffect(() => {
    const ctrl = new AbortController();
    let map: MLMap | null = null;
    let detach: () => void = () => {};
    let dropSea: () => void = () => {};
    void (async () => {
      try {
        const base = window.location.origin;
        const [ml, pm, list, borders, sightList] = await Promise.all([
          import("maplibre-gl"),
          import("pmtiles"),
          fetch(`${VN_DATA}/communes.json`, { signal: ctrl.signal }).then((r) => (r.ok ? (r.json() as Promise<{ communes: Commune[] }>) : null)),
          fetch(VN_PROVINCES_URL, { signal: ctrl.signal }).then((r) => {
            if (!r.ok) throw new Error("ranh giới tỉnh");
            return r.json() as Promise<GeoJSON.FeatureCollection>;
          }),
          // Thiếu bảng này thì bản đồ vẫn chạy, chỉ không có danh thắng.
          fetch(`${LANDMARK_DIR}/bang.json`, { signal: ctrl.signal }).then((r) => (r.ok ? (r.json() as Promise<Landmark[]>) : []), () => []),
          document.fonts.load('600 13px "Be Vietnam Pro"'),
        ]);
        if (ctrl.signal.aborted || !box.current) return;
        if (!list) {
          setError("Máy chủ này chưa có dữ liệu bản đồ cả nước.");
          return;
        }
        ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
        // Ô nước chờ dữ liệu cũng giữ suất tải; mặc định 16 suất thì ảnh vệ tinh phải đứng đợi.
        ml.setMaxParallelImageRequests(48);
        const protocol = new pm.Protocol();
        ml.addProtocol("pmtiles", protocol.tile);
        const lite = drawsOnCpu();
        const [water, roads, surface] = ["water", "roads", "be-mat"].map((f) => shareTiles(new pm.PMTiles(`${base}${VN_DATA}/${f}.pmtiles`)));
        protocol.add(water);
        protocol.add(roads);
        const seaTiles = createSeaTiles(new pm.PMTiles(`${base}${VN_DATA}/bien.pmtiles`), water, roads);
        const sea = seaProtocol(seaTiles);
        dropSea = sea.dispose;
        ml.addProtocol(SEA_PROTOCOL, sea.load);
        const waves = lite ? null : createSeaLayer(ml, seaTiles, still);
        const terrain = new pm.PMTiles(`${base}${VN_DATA}/terrain.pmtiles`);
        ml.addProtocol(DEM_SCHEME, sharpDem(terrain, new pm.PMTiles(`${base}${VN_DATA}/vach-3.pmtiles`), new pm.PMTiles(`${base}${VN_DATA}/vien.pmtiles`)));
        const style = withSea(nationStyle(list.communes, provincesOf(list.communes), base, sightList));
        const m = new ml.Map({
          container: box.current,
          style: lite ? style : withSharpDem(style),
          bounds: [[VN[0], VN[1]], [VN[2], VN[3]]],
          fitBoundsOptions: { padding: padding() },
          minZoom: 2.5,
          maxZoom: 19.5,
          maxPitch: 75,
          // Rộng hơn lãnh thổ nhiều để điện thoại lùi ra vẫn thấy trọn đất nước phía trên tấm thông tin.
          maxBounds: [[60, -35], [160, 55]],
          attributionControl: false,
          doubleClickZoom: false,
          canvasContextAttributes: { antialias: !lite, powerPreference: "high-performance" },
          pixelRatio: lite ? 0.5 : sharpRatio(),
        });
        map = m;
        m.addControl(new ml.AttributionControl({ compact: false, customAttribution: "© OpenStreetMap" }), "bottom-left");
        const layer = createNationLayer(
          ml,
          { houses: new pm.PMTiles(`${base}${VN_DATA}/houses.pmtiles`), terrain, roads, water, surface, coast: seaTiles.raw },
          { lite, landmarks: sightList, imageryUrl: lite || !imageryUrl ? undefined : cloudPatched(imageryUrl, new pm.PMTiles(`${base}${VN_DATA}/anh-va-gan-2.pmtiles`)), onError: () => setError("Máy này không dựng được cảnh 3D. Dùng bản đồ ở Bàn trực.") },
        );
        layerRef.current = layer;
        detach = attachTestHook(window, "__kairosVN", { map: m, layer, waves }, E2E_HOOKS);
        // Không chờ "load": sự kiện đó đợi đủ ảnh vệ tinh, mạng chậm thì cảnh 3D có sẵn cũng phải đứng chờ.
        m.once("style.load", () => {
          m.addLayer(layer, "ten-tinh");
          if (waves) m.addLayer(waves, "ten-tinh");
          skipIdlePairs(m.terrain);
          keepSharpFar(m);
          setCommunes(list.communes);
          setLandmarks(sightList);
          void fetch(`${LANDMARK_DIR}/anh.json`, { signal: ctrl.signal }).then(async (r) => r.ok && setPhotos(await r.json()), () => {});
          setShapes(shapesOf(borders));
          setStage({ map: m, Ctor: ml.Marker });
          void hasPoints(ctrl.signal).then((ok) => !ctrl.signal.aborted && setPoints(ok || null));
        });
        m.scrollZoom.setWheelZoomRate(1 / 320);
        m.on("zoom", () => setLevel(levelOf(m.getZoom())));
        m.on("moveend", () => {
          const { lng, lat } = m.getCenter();
          const inside = lng > VN[0] && lng < VN[2] && lat > VN[1] && lat < VN[3];
          setLook(m.getZoom() >= FINE_ZOOM && inside ? boxAround([lng, lat]).join() : "");
        });
        // Bấm đúp: bay tới đúng chỗ của cú bấm đầu, vì cú đầu có thể đã làm bản đồ trôi đi.
        let first: { at: [number, number]; zoom: number; t: number } | null = null;
        m.on("dblclick", (e) => {
          const f = first ?? { at: [e.lngLat.lng, e.lngLat.lat] as [number, number], zoom: m.getZoom() };
          const z = f.zoom < 9 ? 12.5 : f.zoom < 14.5 ? 16.4 : Math.min(f.zoom + 1.4, 18.8);
          live.current.flyIn(f.at, z, z > 15 ? 62 : 50);
        });
        m.on("click", (e) => {
          const { choose: pick, communes: all, provinces: big, shapes: borders } = live.current;
          const at: [number, number] = [e.lngLat.lng, e.lngLat.lat];
          if (first && performance.now() - first.t < 400) return;
          first = { at, zoom: m.getZoom(), t: performance.now() };
          const z = m.getZoom();
          const name = m.queryRenderedFeatures(e.point, { layers: ["ten-danh-thang"] })[0]?.properties.name;
          const sight = sightList.find((x) => x.ten === name);
          if (sight) return live.current.see(sight);
          setSight(null);
          const s = pointAt(m, e.point);
          setSpot(s);
          if (s) return setHouse(null);
          if (z >= HOUSE_MIN_ZOOM + 0.5) {
            const h = layer.houseAt(at, 4, e.point);
            setHouse(h);
            if (h) return;
          }
          // Nhìn xa thì xét theo ranh giới tỉnh; ô ranh giới xã chưa tải ở mức này. Bấm quần đảo thì mở đúng quần đảo.
          if (z < 8) {
            const p = big.find((x) => x.code === shapeAt(at, borders)?.code);
            const isle = all.find((x) => ARCHIPELAGOS.includes(x.name) && at[0] >= x.bbox[0] && at[0] <= x.bbox[2] && at[1] >= x.bbox[1] && at[1] <= x.bbox[3]);
            if (isle) pick({ kind: "commune", item: isle });
            else if (p) pick({ kind: "province", item: p });
            return;
          }
          const code = m.queryRenderedFeatures(e.point, { layers: ["xa-cham"] })[0]?.properties;
          const c = all.find((x) => x.code === code?.code);
          if (!c) return;
          pick({ kind: "commune", item: c }, z < 13);
        });
        m.on("error", () => undefined);
      } catch {
        if (!ctrl.signal.aborted) setError("Chưa tải được bản đồ cả nước.");
      }
    })();
    return () => {
      ctrl.abort();
      detach();
      setStage(null);
      map?.remove();
      dropSea();
      layerRef.current = null;
    };
  }, [attempt, padding]);

  useEffect(() => (stage && points ? addPoints(stage.map) : undefined), [stage, points]);

  // Hai quần đảo luôn có tên, ở mọi mức nhìn xa.
  useEffect(() => {
    if (!stage) return;
    const made = communes
      .filter((c) => ARCHIPELAGOS.includes(c.name))
      .map((c) => {
        const el = document.createElement("div");
        el.className = "pointer-events-none text-center text-ui-sm font-semibold whitespace-nowrap";
        el.style.color = TOKENS.dark["map-label"];
        el.style.textShadow = `0 0 3px ${TOKENS.dark["map-ink"]}, 0 0 6px ${TOKENS.dark["map-ink"]}`;
        el.textContent = `Quần đảo ${shortName(c.name)} (Việt Nam)`;
        return new stage.Ctor({ element: el }).setLngLat(centre(c.bbox)).addTo(stage.map);
      });
    return () => made.forEach((x) => x.remove());
  }, [stage, communes]);

  // Nơi cần cứu ngay, gom theo tỉnh; tỉnh không có việc thì để trơn.
  const incidents = useIncidents();
  const urgent = useMemo(() => (incidents.data ?? []).filter((i) => i.priority === "P1" && !CLOSED_STATES.includes(i.state)), [incidents.data]);
  const calls = useMemo(() => {
    const code = new Map(communes.map((c) => [c.code, c.province_code]));
    const by = new Map<string, { p: Province; n: number; at: [number, number][] }>();
    for (const i of urgent) {
      const l = i.location;
      const p = provinces.find((x) => x.code === code.get(l.commune_code ?? "")) ?? provinces.find((x) => l.province && fold(shortName(x.name)) === fold(shortName(l.province)));
      if (!p) continue;
      const g = by.get(p.code) ?? { p, n: 0, at: [] };
      g.n++;
      if (l.lon != null && l.lat != null) g.at.push([l.lon, l.lat]);
      by.set(p.code, g);
    }
    return [...by.values()];
  }, [urgent, communes, provinces]);
  // Nơi chưa biết ở tỉnh nào thì không lên được bản đồ: phải nói ra, kẻo số ở bảng và số trên bản đồ lệch nhau.
  const unplaced = provinces.length ? urgent.length - calls.reduce((a, c) => a + c.n, 0) : 0;
  useEffect(() => {
    if (!stage) return;
    const made = calls.map(({ p, n, at }) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "grid h-9 min-w-9 place-items-center rounded-full border-2 border-panel bg-p1 px-2 text-ui-base font-bold text-background shadow-float tabular max-[860px]:h-11 max-[860px]:min-w-11";
      el.textContent = String(n);
      el.setAttribute("aria-label", `${p.name}: ${n} nơi cần cứu ngay`);
      el.addEventListener("click", (e) => {
        e.stopPropagation();
        live.current.choose({ kind: "province", item: p });
      });
      const mid: [number, number] = at.length ? [at.reduce((a, q) => a + q[0], 0) / at.length, at.reduce((a, q) => a + q[1], 0) / at.length] : p.at;
      return new stage.Ctor({ element: el }).setLngLat(mid).addTo(stage.map);
    });
    return () => made.forEach((x) => x.remove());
  }, [stage, calls]);

  const at = useMemo<[number, number]>(() => (chosen ? (chosen.kind === "commune" ? centre(chosen.item.bbox) : chosen.item.at) : [108, 16]), [chosen]);
  // Số liệu luôn cắt theo ranh giới thật: khung của máy chủ gồm cả nước láng giềng.
  const zone = useMemo<BBox4 | null>(() => (chosen ? boxAround(at) : null), [chosen, at]);
  const wide = useHazards(stage ? NATION : null);
  const close = useHazards(stage && zone ? zone : null);
  const hazards = zone ? close : wide;
  const nation = useMemo(() => (wide.data && shapes.length ? clipTo(wide.data, shapes) : undefined), [wide.data, shapes]);
  const local = useMemo(() => (zone && close.data && shapes.length ? clipTo(close.data, shapes) : undefined), [zone, close.data, shapes]);
  const day = hazards.dataUpdatedAt;
  const fog = useMemo(() => (wide.data && shapes.length ? paintUnseen(wide.data, shapes, FOG, 2048, TOKENS.dark["map-label"]) : null), [wide.data, shapes]);
  const rows = useMemo(() => {
    const own = chosen?.kind === "province" ? shapes.filter((s) => s.code === chosen.item.code) : [];
    const area = chosen?.kind === "province" ? nation && clipTo(nation, own) : zone ? local : nation;
    const all = hazardRows(zone ? local : nation, at, day);
    const riverFrom = hazardRows(nation, at, day).find((r) => r.kind === "river")!.from;
    if (!area) return all;
    const seen = !zone ? (fog?.seen ?? 0) : chosen?.kind === "province" ? paintUnseen(area, own, chosen.item.bbox, 384, "black").seen : paintUnseen(area, shapes, zone, 384, "black").seen;
    const wet = hazardRows(area, at, day).find((r) => r.kind === "flood")!;
    const water = rivers(layerOf(area, "river"), day).points[0];
    const rain = [...(layerOf(area, "rain")?.data?.features ?? [])].sort((a, b) => (b.properties.next_24h_mm ?? -1) - (a.properties.next_24h_mm ?? -1))[0];
    return all.map((r) => {
      if (r.kind === "flood")
        return seen < 0.005
          ? { ...wet, value: "Vệ tinh chưa nhìn rõ nơi này", from: "Chưa biết có ngập hay không" }
          : { ...wet, value: chosen?.kind === "commune" ? wet.value.replace("có nước ngập", "ngập trong vùng 55 km quanh đây") : wet.value, from: `Vệ tinh nhìn rõ ${Math.max(1, Math.round(seen * 100))}% diện tích${wet.from.replace(/^Vệ tinh Copernicus/, "")}` };
      // Lùi ra xa thì "mưa ở điểm gần nhất" vô nghĩa: nói nơi mưa nhiều nhất.
      if (r.kind === "rain" && !zone && rain?.properties.next_24h_mm != null) return { ...r, value: `Nhiều nhất ${num.format(Math.round(rain.properties.next_24h_mm))} mm trong 24 giờ, ở ${shapeAt(rain.geometry.coordinates, shapes)?.name}` };
      if (r.kind === "river" && chosen?.kind !== "commune") return water ? { ...r, value: `${water.name ?? "Đoạn sông"}: ${num.format(Math.round(water.flow))} m³/s${water.trend && `, ${water.trend}`}`, from: riverFrom, drawable: true } : { ...r, value: "Chưa có số liệu sông ở tỉnh này", from: riverFrom, drawable: false };
      return r;
    });
  }, [chosen, zone, nation, local, shapes, at, day, fog]);
  const lookBox = useMemo(() => (look ? (look.split(",").map(Number) as BBox4) : null), [look]);
  const cells = useMemo(() => (lookBox ? cellsOf(lookBox) : []), [lookBox]);
  const nearby = useHazardCells(cells);
  // Nơi chưa có bản 20 m thì giữ nguyên bản cả nước, không vẽ lại lớp ngập cho khỏi chớp.
  const fine = useMemo(() => (shapes.length ? cells.flatMap((box, i) => (isFine(nearby[i]) ? [{ box, data: clipTo(nearby[i], shapes) }] : [])) : []), [nearby, cells, shapes]);
  const drawn = useMemo(() => {
    const picked = nation && local && zone ? blend(nation, local, zone) : nation;
    if (!picked || !lookBox) return picked;
    // Nước ngoài khung nửa độ vẫn thấy ở chân trời, nên khung làm mềm rộng hơn một chút.
    const [w, s, e, n] = lookBox;
    const soft = softened(picked, [w - 0.1, s - 0.1, e + 0.1, n + 0.1]);
    return fine.reduce((all, c) => blend(all, c.data, c.box), soft);
  }, [nation, local, zone, fine, lookBox]);
  useHazardLayers(stage?.map ?? null, stage?.Ctor ?? null, drawn, on, day, NATION_LAYER_ID, false);
  useEffect(() => {
    if (stage) layerRef.current?.setFlood(on.flood && drawn ? floodShapes(layerOf(drawn, "flood")?.data?.features ?? []) : []);
  }, [stage, drawn, on.flood]);
  // Nước lũ nhìn gần cùng màu phù sa với sông: giữ viền sáng tới khi mặt đất nhìn gần tự vẽ viền. Lớp ngập dựng lại mỗi khi một trong các mục dưới đổi.
  useEffect(() => {
    if (!stage?.map.getLayer("tt-ngap-1")) return;
    stage.map.setPaintProperty("tt-ngap-1", "line-opacity", ["interpolate", ["linear"], ["zoom"], 15.6, 1, 16.6, 0.35]);
    stage.map.setPaintProperty("tt-ngap-1", "line-width", ["interpolate", ["linear"], ["zoom"], 13, 1, 15, 1.8]);
  }, [stage, drawn, on, day]);

  // Phần vệ tinh chưa nhìn rõ phủ mờ theo đúng hình đất nước; lại gần thì tan đi, bảng bên trái nói thay.
  useEffect(() => {
    const map = stage?.map;
    if (!map || !fog || !unseen) return;
    const [w, s, e, n] = FOG;
    map.addSource("vn-chua-thay", { type: "image", url: fog.canvas.toDataURL(), coordinates: [[w, n], [e, n], [e, s], [w, s]] });
    map.addLayer({ id: "vn-chua-thay", type: "raster", source: "vn-chua-thay", paint: { "raster-opacity": ["interpolate", ["linear"], ["zoom"], 5, 0.42, 8, 0.3, 10.5, 0], "raster-fade-duration": 0 } }, "tinh-vien");
    return () => {
      if (!map.style) return;
      if (map.getLayer("vn-chua-thay")) map.removeLayer("vn-chua-thay");
      if (map.getSource("vn-chua-thay")) map.removeSource("vn-chua-thay");
    };
  }, [stage, fog, unseen]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (infoOpen) setInfoOpen(false);
      else if (text) setText("");
      else if (sight) setSight(null);
      else if (spot) setSpot(null);
      else if (house) setHouse(null);
      else if (chosen) choose(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [infoOpen, text, sight, spot, house, chosen, choose]);

  const [bare, setBare] = useState(false);
  useEffect(() => {
    if (!PRESENT_MODE || !stage) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement).closest("input, textarea, select")) return;
      if (e.shiftKey && e.code === "KeyP") return setBare((v) => !v);
      const n = Number(e.key);
      if (!(n >= 1 && n <= STOPS.length + 1)) return;
      if (n === 1) return choose(null);
      const l = landmarks.find((x) => x.id === STOPS[n - 2]);
      const c = communes.find((x) => x.code === STOPS[n - 2]);
      if (l) see(l);
      else if (c) flyIn(heartOf(c), 16.2, 62);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [stage, landmarks, communes, choose, see, flyIn]);
  useEffect(() => {
    document.documentElement.toggleAttribute("data-trinh-chieu", bare);
    return () => document.documentElement.removeAttribute("data-trinh-chieu");
  }, [bare]);

  // Dấu nhỏ trên căn nhà đang chọn.
  useEffect(() => {
    if (!stage || !house) return;
    const el = document.createElement("div");
    el.className = "pointer-events-none size-4 rounded-full border-2 border-panel bg-primary shadow-float";
    const mk = new stage.Ctor({ element: el, offset: [0, -18] }).setLngLat(house.at).addTo(stage.map);
    return () => {
      mk.remove();
    };
  }, [stage, house]);

  const callsHere = chosen ? (calls.find((c) => c.p.code === (chosen.kind === "commune" ? chosen.item.province_code : chosen.item.code))?.n ?? 0) : urgent.length;
  const hitLabel = (h: Hit) => (h.kind === "province" ? "Tỉnh, thành phố" : h.item.province);

  return (
    <div className="canh-chieu fixed inset-0 overflow-hidden bg-background min-[861px]:left-14">
      {bare && <p className="absolute right-3 bottom-3 z-20 rounded-full bg-panel px-3 py-1 text-ui-xs text-ink-soft">Dữ liệu diễn tập</p>}
      <div ref={box} className="toan-canh size-full" style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties} role="region" aria-label="Bản đồ 3D cả nước" />

      {!stage && !error && (
        <p role="status" className="absolute inset-0 grid place-items-center text-ui-base text-ink-soft">
          Đang mở bản đồ cả nước…
        </p>
      )}
      {error && (
        <div role="alert" className="absolute inset-0 z-10 grid place-content-center justify-items-center gap-3 bg-background p-6 text-center">
          <p className="text-ui-md text-ink">{error}</p>
          <div className="flex gap-2">
            <Button
              onClick={() => {
                setError(null);
                setAttempt((n) => n + 1);
              }}
            >
              Tải lại
            </Button>
            <Button variant="outline" asChild>
              <Link href="/toan-canh">Về Đông Hòa</Link>
            </Button>
          </div>
        </div>
      )}

      {stage && !error && (
        <section aria-label="Tình hình cả nước" className={cn(DOCK_LEFT, narrow ? cn(DOCK_SHEET, "overflow-y-auto") : "top-0 left-14 max-h-[calc(100dvh-44px)] w-[300px] overflow-y-auto rounded-br-frame border-r border-b", "gap-3 p-4")}>
          <form
            role="search"
            onSubmit={(e) => {
              e.preventDefault();
              if (sights[0]) see(sights[0]);
              else if (hits[0]) choose(hits[0]);
            }}
          >
            <label className="flex h-10 items-center gap-2 rounded-control border border-rule px-3 focus-within:border-primary max-[860px]:h-11">
              <SearchIcon className="size-4 shrink-0 text-ink-soft" aria-hidden />
              <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Tìm xã, tỉnh, danh thắng" aria-label="Tìm xã, tỉnh, danh thắng" autoComplete="off" className="min-w-0 flex-1 bg-transparent text-ui-base text-ink outline-none placeholder:text-ink-soft" />
            </label>
            {text.trim().length > 1 && (
              <ul className="-mx-2 mt-2 grid" aria-label="Kết quả tìm">
                {sights.map((l) => (
                  <li key={l.id}>
                    <button type="button" onClick={() => see(l)} className="grid min-h-11 w-full content-center rounded-control px-2 py-1 text-left transition-colors hover:bg-secondary">
                      <span className="text-ui-base font-semibold text-ink">{l.ten}</span>
                      <span className="text-ui-xs text-ink-soft">Danh thắng, {l.tinh}</span>
                    </button>
                  </li>
                ))}
                {hits.map((h) => (
                  <li key={`${h.kind}${h.item.code}`}>
                    <button type="button" onClick={() => choose(h)} className="grid min-h-11 w-full content-center rounded-control px-2 py-1 text-left transition-colors hover:bg-secondary">
                      <span className="text-ui-base font-semibold text-ink">{h.item.name}</span>
                      <span className="text-ui-xs text-ink-soft">{hitLabel(h)}</span>
                    </button>
                  </li>
                ))}
                {!hits.length && !sights.length && <li className="px-2 text-ui-sm text-ink-soft">Không thấy nơi này.</li>}
              </ul>
            )}
          </form>

          <div className="flex items-start justify-between gap-2">
            <div>
              <h1 className="text-ui-md font-semibold text-ink">{chosen ? chosen.item.name : "Cả nước"}</h1>
              {chosen && (
                <p className="text-ui-sm text-ink-soft tabular">
                  {chosen.kind === "commune" && `${chosen.item.province}, `}
                  {num.format(chosen.item.houses)} nhà
                </p>
              )}
            </div>
            {chosen && (
              <button type="button" onClick={() => choose(null)} aria-label="Về cả nước" className="-mt-1 -mr-2 grid size-9 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink max-[860px]:size-11">
                <XIcon className="size-4" aria-hidden />
              </button>
            )}
          </div>
          {callsHere > 0 && (
            <p className="rounded-control bg-p1-soft px-3 py-2 text-ui-base font-semibold text-p1-ink tabular">
              {callsHere} nơi cần cứu ngay{chosen?.kind === "commune" && " trong tỉnh"}
              {!chosen && unplaced > 0 && <span className="block text-ui-sm font-normal">{unplaced} nơi chưa rõ ở đâu, cần gọi lại</span>}
            </p>
          )}
          <HazardLines
            rows={rows}
            on={on}
            state={rows.length && hazards.data && shapes.length ? (hazards.data.layers.some((l) => l.status === "cached") ? "cached" : "live") : hazards.isError ? "error" : "loading"}
            onToggle={(k) => setOn((o) => ({ ...o, [k]: !o[k] }))}
            masked={!zone && unseen}
            onMask={zone ? undefined : () => setUnseen((v) => !v)}
            onRetry={() => void hazards.refetch()}
          />
          {points != null && (
            <button
              type="button"
              aria-pressed={points}
              onClick={() => {
                setPoints(!points);
                setSpot(null);
              }}
              className="-mx-2 grid grid-cols-[auto_1fr] items-center gap-x-3 rounded-control p-2 text-left transition-colors hover:bg-secondary aria-pressed:bg-secondary"
            >
              <LifeBuoyIcon className={cn("size-5", points ? "text-ink" : "text-ink-faint")} aria-hidden />
              <span className="grid gap-0.5">
                <span className="text-ui-base font-semibold text-ink">Điểm cho đội cứu hộ</span>
                <span className="text-ui-xs text-ink-soft">{points && level === "nation" ? "Lại gần một xã để thấy" : "Y tế, cứu hỏa, bến thuyền, trụ sở, trạm xăng"}</span>
              </span>
            </button>
          )}
        </section>
      )}

      {stage && sight && <SightCard sight={sight} photo={photos[sight.id]} onClose={() => setSight(null)} />}
      {stage && spot && (
        <section aria-label="Điểm đang chọn" className="fixed right-3 bottom-13 z-20 grid w-64 gap-1 rounded-control border border-rule bg-panel p-3 text-ui-sm shadow-float max-[860px]:top-25 max-[860px]:bottom-auto">
          <p className="text-ui-md font-semibold text-balance text-ink">{spot.name}</p>
          <p className="text-ink-soft">
            {spot.name !== spot.kind && `${spot.kind}. `}Chưa ai xác nhận nơi này đang mở hay an toàn, cần gọi trước.
          </p>
          <p className="text-ui-xs text-ink-soft">Nguồn: {spot.source}</p>
        </section>
      )}
      {stage && house && (
        <section aria-label="Căn nhà đang chọn" className="fixed right-3 bottom-13 z-20 grid w-64 gap-1 rounded-control border border-rule bg-panel p-3 text-ui-sm shadow-float max-[860px]:top-25 max-[860px]:bottom-auto">
          <p className="text-ui-md font-semibold text-ink tabular">
            Nền nhà {metre.format(house.length)} × {metre.format(house.width)} m
          </p>
          <p className="text-ink-soft tabular">{house.measured ? `Cao ${metre.format(house.height)} m, theo dữ liệu mở` : "Chưa có số đo chiều cao, hình là minh họa"}</p>
        </section>
      )}

      {stage && (
        <div className="fixed right-0 bottom-0 z-20 flex h-10 items-stretch overflow-hidden rounded-tl-frame border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float max-[860px]:top-11 max-[860px]:bottom-auto max-[860px]:rounded-tl-none max-[860px]:rounded-bl-frame max-[860px]:border-b">
          {trail.length > 0 && (
            <button type="button" onClick={back} aria-label="Quay lại chỗ trước" title="Quay lại chỗ trước" className="flex min-w-10 items-center justify-center border-r border-rule transition-colors hover:bg-secondary">
              <Undo2Icon className="size-4" aria-hidden />
            </button>
          )}
          <div role="group" aria-label="Mức nhìn" className="flex">
            {LEVELS.map(([l, name]) => (
              <button key={l} type="button" aria-pressed={level === l} onClick={() => toLevel(l)} className="min-w-12 px-3 transition-colors hover:bg-secondary aria-pressed:bg-secondary aria-pressed:font-semibold">
                {name}
              </button>
            ))}
          </div>
          <Link href="/toan-canh" className="flex min-w-10 items-center border-l border-rule px-3 transition-colors hover:bg-secondary">
            Đông Hòa
          </Link>
          <button type="button" onClick={() => setInfoOpen((v) => !v)} aria-expanded={infoOpen} aria-label="Nguồn dữ liệu" className="flex min-w-10 items-center justify-center border-l border-rule transition-colors hover:bg-secondary aria-expanded:bg-secondary">
            <InfoIcon className="size-4" aria-hidden />
          </button>
        </div>
      )}
      {infoOpen && (
        <div role="dialog" aria-label="Nguồn dữ liệu" className="fixed right-3 bottom-13 z-30 max-h-[calc(100dvh-7rem)] w-80 overflow-y-auto overscroll-contain rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink shadow-float max-[860px]:top-25 max-[860px]:bottom-auto max-[860px]:max-h-[calc(100dvh-10.5rem)]">
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2">
            <dt className="font-semibold">Nhà</dt>
            <dd className="text-ink-soft">47,2 triệu nền nhà đúng vị trí và kích thước theo Overture, không phải số hộ. So với OpenStreetMap, tâm nhà thường lệch khoảng 4 m. Chiều cao hầu hết là ước tính.</dd>
            <dt className="font-semibold">Núi</dt>
            <dd className="text-ink-soft">Độ cao Copernicus 30 m, đúng tỉ lệ thật. Vách núi đá vôi được làm dốc hơn số đo; vân đá, tảng đá, bụi cây và bờ ruộng bậc thang là minh họa.</dd>
            <dt className="font-semibold">Biển, sông</dt>
            <dd className="text-ink-soft">Màu biển theo độ sâu ETOPO 2022 và độ đục NOAA đo từ vệ tinh, không dùng để đi biển. Màu sông, hồ theo ảnh Sentinel-2 cả năm 2021, chỉnh sáng cho dễ nhìn, không phải màu hôm nay. Sóng, bọt và cây ven bãi là minh họa.</dd>
            <dt className="font-semibold">Mặt đất</dt>
            <dd className="text-ink-soft">Ảnh vệ tinh Esri, Vantor. Chỗ có mây thay bằng ảnh Copernicus Sentinel 2023–2026 đã chỉnh, mờ hơn. Kiểu nhà và màu tường khi nhìn gần là minh họa. Mái đỏ tươi được làm dịu để màu đỏ chỉ dành cho nơi cần cứu.</dd>
            <dt className="font-semibold">Cây, ruộng</dt>
            <dd className="text-ink-soft">Loại đất ESA WorldCover 2021, chiều cao cây Meta và WRI (ảnh gốc © 2016 Maxar). Khoảng 31% diện tích rừng không có số đo chiều cao; nơi trống cả vùng thì cây là minh họa.</dd>
            <dt className="font-semibold">Danh thắng</dt>
            <dd className="text-ink-soft">Mẫu tự dựng theo ảnh tham khảo, không phải bản đo đạc. Ảnh chụp từ Wikimedia Commons, tác giả ghi trên từng thẻ.</dd>
            <dt className="font-semibold">Ranh giới</dt>
            <dd className="text-ink-soft">34 tỉnh, 3.321 xã. Đang chờ duyệt, chưa phải bản đồ chính thức.</dd>
            <dt className="font-semibold">Điểm cứu hộ</dt>
            <dd className="text-ink-soft">OpenStreetMap và Overture, chưa kiểm tại chỗ. Thiếu trên bản đồ không có nghĩa là không có.</dd>
            <dt className="font-semibold">Nơi cần cứu</dt>
            <dd className="text-ink-soft">Lấy từ Bàn trực, dữ liệu tổng hợp để diễn tập.</dd>
          </dl>
        </div>
      )}
    </div>
  );
}
