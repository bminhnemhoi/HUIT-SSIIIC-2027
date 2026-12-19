"use client";

/**
 * Sa bàn 3D trên bản đồ: nhấn một điểm → camera bay tới (nghiêng 55°, 0,6 giây) → lấy mẫu dữ liệu nền quanh 200 m →
 * nhận diện kiểu → sinh cảnh → khối mọc lên từ tâm ra rìa. Không sửa các tệp bản đồ sẵn có: bản đồ nào muốn dùng thì
 * gọi `useSaBan3D` với đối tượng MapLibre của mình và đặt `SaBanPanel` lên trên.
 */
import { cn } from "@/lib/utils";
import { BoxIcon, InfoIcon, XIcon } from "lucide-react";
import type { Map as MLMap, MapMouseEvent } from "maplibre-gl";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { buildScene } from "./build-scene";
import { type Dem, localGround, reliefOf, terrainTextVi } from "./dem";
import { loadS1Dem } from "./dem-loader";
import { clampEvent, EVENT_KINDS, EVENT_LABEL_VI, type EventKind, type EventStats, eventSummaryVi, type HazardEvent, isEventActive, LEVEL_LABEL_VI, NO_EVENT } from "./events";
import { fireStats } from "./fire";
import { flashFloodStats } from "./flash-flood";
import { landslideStats } from "./landslide";
import { quakeStats } from "./quake";
import { at, type Elevation } from "./elevation";
import { FLIGHT_MS, flightOptions } from "./camera";
import { type AreaKind, type AreaResult, classifyArea, KIND_LABEL_VI } from "./classify";
import { confidenceVi, describeSaBan, realShareVi } from "./describe";
import { type FloodLink, floodLinkTextVi, linkFlood, type ZoneCollection } from "./flood-link";
import { generateScene, hashSeed, type Scene } from "./generate";
import {
  clampHazard,
  floodStats,
  type Hazard,
  hazardSummaryVi,
  isHazardActive,
  MAX_WATER_M,
  NO_HAZARD,
  STORMS,
  waterLabelVi,
  WATER_STEP_M,
} from "./hazard";
import type { DebugReading } from "./debug";
import { createSaBanLayer, SA_BAN_LAYER_ID, type SaBanLayer } from "./sa-ban-layer";
import { nextQuality, QUALITY_LEVELS, type QualityLevel } from "./quality";
import { type GeoFeature, sampleArea } from "./sample";

/** Kiểu dùng tạm khi dữ liệu quá ít để nhận diện: ít gây hiểu lầm nhất, và bảng ghi rõ "chưa đủ dữ liệu". */
const FALLBACK_KIND: AreaKind = "dancu_thua";
const KINDS: AreaKind[] = ["dothi_dong", "dancu_thua", "nongthon", "rungnui"];
/** Nhãn ngắn cho nút Đổi kiểu (bảng hẹp 288 px); nhãn đầy đủ vẫn ở tiêu đề và câu mô tả. */
const KIND_SHORT_VI: Record<AreaKind, string> = { dothi_dong: "Đô thị đông", dancu_thua: "Dân cư thưa", nongthon: "Nông thôn", rungnui: "Rừng núi" };
/** Chờ ô dữ liệu ở mức thu phóng mới nạp xong, nhưng không bắt người dùng chờ quá lâu. */
const IDLE_TIMEOUT_MS = 1200;

export type SaBanState =
  | { status: "tat" }
  | { status: "dang_bay"; center: [number, number] }
  | {
      status: "san_sang";
      center: [number, number];
      auto: AreaResult;
      scene: Scene;
      override: boolean;
      description: string;
      quality: QualityLevel;
      /** Máy không vẽ được 3D: bảng hiện câu mô tả thay cho cảnh. */
      textOnly: boolean;
      /** Thiên tai đang mô phỏng và câu mô tả kết quả ("33 trong 40 nhà bị ngập..."); rỗng khi không có. */
      hazard: Hazard;
      hazardText: string;
      /** Thiên tai thứ hai (lũ quét, sạt lở, ...) và câu mô tả kết quả; rỗng khi không chọn. */
      event: HazardEvent;
      eventText: string;
      /** Kết quả tra điểm nhấn trong lớp vùng ngập tham chiếu; null khi chưa có dữ liệu vùng ngập. */
      floodLink: FloodLink | null;
      /** Chênh cao (m) trong 200 m quanh điểm nếu có dữ liệu độ cao; null = nền phẳng. Kèm câu ghi nguồn bắt buộc của giấy phép. */
      reliefM: number | null;
      demNotice: { notice: string; disclaimer: string } | null;
    };

export type SaBanOptions = {
  /** Nguồn vector của tệp nền (Protomaps) để lấy nhà và vùng đất; không có thì toàn cảnh là mô phỏng. */
  sourceId?: string;
  /** Bật thì mọi cú nhấn bản đồ mở sa bàn; bản đồ nào đã dùng cú nhấn cho việc khác thì tự gọi `open`. */
  openOnClick?: boolean;
  /**
   * Lớp vùng ngập tham chiếu (F40, GeoJSON). Có dữ liệu thì mỗi lần mở sa bàn, mực nước tự đặt theo lớp độ sâu của vùng chứa
   * điểm nhấn (ngoài vùng thì 0 m); thanh trượt vẫn chỉnh tay được. Không có thì thanh trượt giữ nguyên như cũ.
   */
  floodZones?: ZoneCollection | null;
};

/** Số liệu của cảnh cho câu mô tả thiên tai thứ hai; mỗi loại chỉ dùng phần của nó. */
function eventStatsOf(event: HazardEvent, scene: Scene, ground: Elevation): EventStats {
  if (event.kind === "sat_lo") {
    const s = landslideStats(scene.objects, ground, event.level);
    return { houses: s.houses, affected: s.atRisk, flat: s.flat, maxSlopeDeg: s.maxSlopeDeg };
  }
  if (event.kind === "lu_quet") {
    const f = flashFloodStats(scene.objects, ground, event.level);
    return { houses: f.houses, affected: f.wet, flat: typeof ground === "number" };
  }
  if (event.kind === "chay_rung") {
    const f = fireStats(scene.objects, ground, event.level);
    return { houses: f.houses, affected: f.burnedHouses, trees: f.trees, treesAffected: f.burnedTrees };
  }
  if (event.kind === "dong_dat") {
    const q = quakeStats(scene.objects, event.level);
    return { houses: q.houses, affected: q.collapsed };
  }
  return {};
}

/**
 * Câu mô tả sự kiện, nhớ theo (cảnh, loại, mức). Lũ quét và cháy rừng phải chạy mô phỏng để đếm nhà, nên không tính lại mỗi lần
 * React gọi lại hàm cập nhật (StrictMode gọi hai lần) hay người dùng kéo qua lại giữa vài mức.
 */
const eventTextCache = new WeakMap<Scene, Map<string, string>>();
function eventTextFor(event: HazardEvent, scene: Scene, ground: Elevation): string {
  let byKey = eventTextCache.get(scene);
  if (!byKey) eventTextCache.set(scene, (byKey = new Map()));
  const key = `${event.kind}:${event.level}`;
  let text = byKey.get(key);
  if (text === undefined) byKey.set(key, (text = eventSummaryVi(event, eventStatsOf(event, scene, ground))));
  return text;
}

const prefersReducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function querySource(map: MLMap, sourceId: string | undefined, sourceLayer: string): GeoFeature[] {
  if (!sourceId || !map.getSource(sourceId)) return [];
  return map.querySourceFeatures(sourceId, { sourceLayer }) as unknown as GeoFeature[];
}

export function useSaBan3D(map: MLMap | null, lib: typeof import("maplibre-gl") | null, { sourceId, openOnClick = false, floodZones = null }: SaBanOptions = {}) {
  const [state, setState] = useState<SaBanState>({ status: "tat" });
  const layerRef = useRef<SaBanLayer | null>(null);
  const tokenRef = useRef(0);
  const timersRef = useRef<number[]>([]);
  const qualityRef = useRef<QualityLevel>(0);
  const textOnlyRef = useRef(false);
  const lastRef = useRef<{ center: [number, number]; kind: AreaKind | null } | null>(null);
  const rerenderRef = useRef<(() => void) | null>(null);
  const hazardRef = useRef<Hazard>(NO_HAZARD);
  const zonesRef = useRef<ZoneCollection | null>(floodZones);
  const linkRef = useRef<FloodLink | null>(null);
  const demRef = useRef<Dem | null>(null);
  const eventRef = useRef<HazardEvent>(NO_EVENT);
  /** Nền của cảnh đang hiện (độ cao tương đối so với điểm nhấn); số 0 là nền phẳng. Dùng để tính số nhà ngập khi kéo thanh trượt. */
  const groundRef = useRef<Elevation>(0);
  useEffect(() => {
    zonesRef.current = floodZones;
  }, [floodZones]);
  // Nạp dữ liệu độ cao một lần khi có bản đồ (màn không dùng sa bàn truyền map = null thì không nạp gì); chưa nạp xong
  // hoặc lỗi thì sa bàn cứ dùng nền phẳng.
  const hasMap = map !== null;
  useEffect(() => {
    if (!hasMap) return;
    let alive = true;
    void loadS1Dem().then((dem) => {
      if (alive) demRef.current = dem;
    });
    return () => {
      alive = false;
    };
  }, [hasMap]);

  useEffect(() => {
    if (!map || !lib) return;
    // Giữ chính đối tượng ref (không phải giá trị) để lúc dọn dẹp vô hiệu hóa mọi chuyến bay đang chờ.
    const token = tokenRef;
    const timers = timersRef;
    const layer = createSaBanLayer(lib.MercatorCoordinate, {
      // Chậm hơn 30 khung/giây (lúc hoạt cảnh mọc lên hoặc lúc mưa, sóng nước, gió đang chạy) thì hạ một mức và dựng lại
      // cảnh đang xem ngay, không chạy lại hoạt cảnh.
      onFrameSample: (frameMs) => {
        const next = nextQuality(qualityRef.current, frameMs);
        if (next === qualityRef.current) return;
        qualityRef.current = next;
        // Gọi từ trong khung vẽ của MapLibre: lùi sang sau khung, không thay cảnh giữa lúc đang vẽ.
        timers.current.push(window.setTimeout(() => rerenderRef.current?.(), 0));
      },
      onError: () => {
        textOnlyRef.current = true;
        timers.current.push(window.setTimeout(() => rerenderRef.current?.(), 0));
      },
    });
    // `isStyleLoaded()` còn chờ cả nguồn dữ liệu nạp xong, và sự kiện "load" có thể đã qua: cứ thử gắn ngay. Lớp tùy
    // biến cũng bị bỏ khi bản đồ đổi kiểu (`setStyle`), nên mỗi lần "styledata" đều gắn lại nếu thiếu; cảnh đang hiện
    // vẫn giữ trong lớp và được vẽ lại.
    const attach = () => {
      try {
        if (!map.getLayer(SA_BAN_LAYER_ID)) map.addLayer(layer);
      } catch {
        // Kiểu bản đồ chưa đọc xong: thử lại ở lần "styledata" kế tiếp.
      }
    };
    attach();
    map.on("styledata", attach);
    layerRef.current = layer;
    return () => {
      token.current++;
      for (const t of timers.current) window.clearTimeout(t);
      timers.current = [];
      map.off("styledata", attach);
      layerRef.current = null;
      layer.clear();
      // Bản đồ có thể đã bị gỡ trước (map.remove() xóa style): khi đó không còn gì để gỡ.
      try {
        if (map.getLayer(SA_BAN_LAYER_ID)) map.removeLayer(SA_BAN_LAYER_ID);
      } catch {
        // đã gỡ cùng bản đồ
      }
    };
  }, [map, lib]);

  const render = useCallback(
    (center: [number, number], kindOverride: AreaKind | null, animate: boolean) => {
      const layer = layerRef.current;
      if (!map || !layer) {
        setState({ status: "tat" });
        return;
      }
      const buildings = querySource(map, sourceId, "buildings");
      const landuse = [...querySource(map, sourceId, "landuse"), ...querySource(map, sourceId, "landcover")];
      const { features, real } = sampleArea({ center, buildings, landuse });
      const auto = classifyArea(features);
      const kind = kindOverride ?? auto.kind ?? FALLBACK_KIND;
      const scene = generateScene({ kind, seed: hashSeed(center[1], center[0]), real });
      const quality = qualityRef.current;
      const textOnly = textOnlyRef.current;
      const hazard = hazardRef.current;
      const dem = demRef.current;
      const ground = dem ? localGround(dem, center) : null;
      groundRef.current = ground ?? 0;
      const groundAt = (x: number, z: number) => at(groundRef.current, x, z);
      if (textOnly) layer.clear();
      else {
        const built = buildScene(scene, { quality, groundY: groundRef.current });
        built.setHazard(hazard);
        built.setEvent(eventRef.current);
        layer.show({ center, built, animate: animate && !prefersReducedMotion(), motion: !prefersReducedMotion() });
      }
      lastRef.current = { center, kind: kindOverride };
      const override = kindOverride !== null;
      setState({
        status: "san_sang",
        center,
        auto,
        scene,
        override,
        description: describeSaBan({ center, scene, auto, override }),
        quality,
        textOnly,
        hazard,
        floodLink: linkRef.current,
        reliefM: ground ? reliefOf(ground, 200) : null,
        demNotice: ground && dem ? { notice: dem.meta.notice, disclaimer: dem.meta.disclaimer } : null,
        hazardText: hazardSummaryVi(hazard, floodStats(scene.objects, hazard.water, groundAt)),
        event: eventRef.current,
        eventText: eventTextFor(eventRef.current, scene, groundRef.current),
      });
    },
    [map, sourceId],
  );

  useEffect(() => {
    rerenderRef.current = () => {
      const last = lastRef.current;
      if (last) render(last.center, last.kind, false);
    };
  }, [render]);

  const open = useCallback(
    (center: [number, number]) => {
      // Lớp 3D chưa gắn (thư viện MapLibre chưa nạp xong) thì chưa mở, để bảng không treo ở "Đang bay tới điểm".
      if (!map || !layerRef.current) return false;
      // Lần nạp đầu lỗi hoặc chưa xong thì thử lại ngay: chuyến bay còn vài trăm mili giây, thường kịp trước khi dựng cảnh.
      if (!demRef.current)
        void loadS1Dem().then((dem) => {
          if (dem) demRef.current = dem;
        });
      const token = ++tokenRef.current;
      // Điểm mới thì mực nước theo vùng ngập chứa điểm đó; mức mưa bão người dùng đang chọn thì giữ.
      const link = linkFlood(center, zonesRef.current);
      linkRef.current = link;
      if (link !== null) {
        const water = link.status === "trong_vung" ? (link.waterM ?? hazardRef.current.water) : 0;
        hazardRef.current = clampHazard({ ...hazardRef.current, water });
      }
      setState({ status: "dang_bay", center });
      const canvas = map.getCanvas();
      const reduced = prefersReducedMotion();
      const flight = flightOptions({
        center,
        viewportPx: Math.min(canvas.clientWidth, canvas.clientHeight),
        maxZoom: map.getMaxZoom(),
        reducedMotion: reduced,
      });
      map.easeTo(flight);
      let started = false;
      const go = () => {
        if (started || token !== tokenRef.current) return;
        started = true;
        render(center, null, true);
      };
      // Sau khi bay xong, đợi ô dữ liệu ở mức thu phóng mới (nhà riêng lẻ có từ z15) rồi mới lấy mẫu. Hẹn giờ được hủy
      // khi gỡ hook, và mọi lệnh gọi bản đồ đều kiểm `token` trước, để không chạm vào bản đồ đã gỡ.
      const later = (fn: () => void, ms: number) => timersRef.current.push(window.setTimeout(fn, ms));
      later(() => {
        if (token !== tokenRef.current) return;
        if (map.areTilesLoaded()) go();
        else {
          map.once("idle", go);
          later(go, IDLE_TIMEOUT_MS);
        }
      }, (reduced ? 0 : FLIGHT_MS) + 20);
      return true;
    },
    [map, render],
  );

  const changeKind = useCallback(
    (kind: AreaKind) => {
      if (state.status !== "san_sang") return;
      render(state.center, kind, true);
    },
    [render, state],
  );

  const changeHazard = useCallback((next: Hazard) => {
    const hazard = clampHazard(next);
    hazardRef.current = hazard;
    layerRef.current?.setHazard(hazard);
    setState((s) =>
      s.status === "san_sang"
        ? { ...s, hazard, hazardText: hazardSummaryVi(hazard, floodStats(s.scene.objects, hazard.water, (x, z) => at(groundRef.current, x, z))) }
        : s,
    );
  }, []);

  const changeEvent = useCallback((next: HazardEvent) => {
    const event = clampEvent(next);
    eventRef.current = event;
    layerRef.current?.setEvent(event);
    setState((s) =>
      s.status === "san_sang" ? { ...s, event, eventText: eventTextFor(event, s.scene, groundRef.current) } : s,
    );
  }, []);

  const close = useCallback(() => {
    tokenRef.current++;
    lastRef.current = null;
    hazardRef.current = NO_HAZARD;
    eventRef.current = NO_EVENT;
    linkRef.current = null;
    layerRef.current?.clear();
    setState({ status: "tat" });
    map?.easeTo({ pitch: 0, bearing: 0, duration: prefersReducedMotion() ? 0 : FLIGHT_MS });
  }, [map]);

  useEffect(() => {
    if (!map || !openOnClick) return;
    const onClick = (e: MapMouseEvent) => open([e.lngLat.lng, e.lngLat.lat]);
    map.on("click", onClick);
    return () => {
      map.off("click", onClick);
    };
  }, [map, open, openOnClick]);

  useEffect(() => {
    if (state.status === "tat") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      // Esc dành cho ô nhập, hộp thoại hay danh sách thả xuống khác thì để chúng xử lý, không đóng sa bàn.
      const target = e.target instanceof Element ? e.target : null;
      if (target?.closest("input, textarea, select, [contenteditable='true'], [role='dialog'], [role='listbox'], [role='menu']")) return;
      close();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close, state.status]);

  /** Số đo hiện tại cho hộp `?debug=1`; null khi chưa có cảnh nào được vẽ. */
  const readDebug = useCallback((): DebugReading | null => {
    const s = layerRef.current?.stats();
    if (!s) return null;
    return { ...s, qualityLabel: QUALITY_LEVELS[qualityRef.current].label };
  }, []);

  return { state, open, changeKind, changeHazard, changeEvent, close, readDebug };
}

export function SaBanPanel({
  state,
  onChangeKind,
  onChangeHazard,
  onChangeEvent,
  onClose,
  className,
}: {
  state: SaBanState;
  onChangeKind: (kind: AreaKind) => void;
  onChangeHazard: (hazard: Hazard) => void;
  onChangeEvent: (event: HazardEvent) => void;
  onClose: () => void;
  className?: string;
}) {
  const waterId = useId();
  const stormId = useId();
  const levelId = useId();
  const hazardText = state.status === "san_sang" ? state.hazardText : "";
  const linkText = state.status === "san_sang" ? floodLinkTextVi(state.floodLink, state.hazard.water) : "";
  const eventText = state.status === "san_sang" ? state.eventText : "";
  const spoken = [linkText, hazardText, eventText].filter((t) => t !== "").join(" ");
  // Kéo thanh trượt đổi giá trị liên tục: chỉ đọc lại cho trình đọc màn hình khi người dùng dừng tay.
  const [announced, setAnnounced] = useState("");
  useEffect(() => {
    const t = window.setTimeout(() => setAnnounced(spoken), 600);
    return () => window.clearTimeout(t);
  }, [spoken]);
  if (state.status === "tat") return null;
  const ready = state.status === "san_sang" ? state : null;
  const confidence = ready && !ready.override && ready.auto.kind !== null ? ready.auto.confidence : null;
  return (
    <section
      aria-label="Sa bàn 3D"
      className={cn(
        "w-72 rounded-xl border border-border/70 bg-background/95 p-3 text-sm shadow-lg shadow-black/5 backdrop-blur",
        "motion-safe:animate-in motion-safe:fade-in motion-safe:slide-in-from-left-2 motion-safe:duration-(--duration-slow)",
        className,
      )}
    >
      <header className="flex items-center gap-2">
        <BoxIcon className="size-4 text-muted-foreground" aria-hidden />
        <h2 className="font-semibold">Sa bàn 3D</h2>
        <Badge variant="outline" className="font-normal">
          mô phỏng
        </Badge>
        <Button size="icon-sm" variant="ghost" className="ml-auto" aria-label="Đóng sa bàn (Esc)" onClick={onClose}>
          <XIcon />
        </Button>
      </header>

      {ready === null ? (
        <p className="mt-3 text-muted-foreground" role="status">
          Đang bay tới điểm và đọc dữ liệu quanh 200 m…
        </p>
      ) : (
        <>
          <p className="mt-3 text-base font-semibold">{KIND_LABEL_VI[ready.scene.kind]}</p>
          {/* Không tô cam hay đỏ: các màu đó dành riêng cho mức ưu tiên sự vụ (P1, P2) trên bản đồ. */}
          <p
            className={cn(
              "flex items-start gap-1 text-xs",
              ready.auto.uncertain && !ready.override ? "font-medium text-foreground" : "text-muted-foreground",
            )}
          >
            {ready.auto.uncertain && !ready.override && <InfoIcon className="mt-px size-3.5 shrink-0" aria-hidden />}
            {ready.override ? "Kiểu do bạn chọn tay" : confidenceVi(ready.auto)}
          </p>
          {confidence !== null && (
            <div className="mt-2 h-1 overflow-hidden rounded-full bg-muted" aria-hidden>
              <div
                className="h-full w-full origin-left rounded-full bg-primary/70 transition-transform duration-(--duration-slow)"
                style={{ transform: `scaleX(${confidence})` }}
              />
            </div>
          )}
          <fieldset className="mt-3">
            <legend className="mb-1.5 text-xs font-medium text-muted-foreground">Đổi kiểu</legend>
            <div className="grid grid-cols-2 gap-1.5">
              {KINDS.map((k) => (
                <Button
                  key={k}
                  size="sm"
                  variant={ready.scene.kind === k ? "secondary" : "outline"}
                  aria-pressed={ready.scene.kind === k}
                  className="justify-start"
                  onClick={() => onChangeKind(k)}
                >
                  {KIND_SHORT_VI[k]}
                </Button>
              ))}
            </div>
          </fieldset>
          <fieldset className="mt-3">
            <legend className="mb-1.5 flex w-full items-center justify-between text-xs font-medium text-muted-foreground">
              Thiên tai (mô phỏng)
              {isHazardActive(ready.hazard) && (
                <Button size="xs" variant="ghost" className="-my-1 h-6 px-1.5 text-xs" onClick={() => onChangeHazard(NO_HAZARD)}>
                  Đặt lại
                </Button>
              )}
            </legend>
            <div className="space-y-2.5">
              <div>
                <label htmlFor={waterId} className="flex items-baseline justify-between text-xs">
                  <span>Mực nước dâng</span>
                  <output htmlFor={waterId} className="font-medium tabular-nums">
                    {waterLabelVi(ready.hazard.water)}
                  </output>
                </label>
                <input
                  id={waterId}
                  type="range"
                  min={0}
                  max={MAX_WATER_M}
                  step={WATER_STEP_M}
                  value={ready.hazard.water}
                  aria-valuetext={waterLabelVi(ready.hazard.water)}
                  className="mt-1 w-full accent-primary"
                  onChange={(e) => onChangeHazard({ ...ready.hazard, water: e.currentTarget.valueAsNumber })}
                />
              </div>
              <div>
                <label htmlFor={stormId} className="flex items-baseline justify-between text-xs">
                  <span>Mưa bão</span>
                  <output htmlFor={stormId} className="font-medium">
                    {STORMS[ready.hazard.storm].label}
                  </output>
                </label>
                <input
                  id={stormId}
                  type="range"
                  min={0}
                  max={3}
                  step={1}
                  value={ready.hazard.storm}
                  aria-valuetext={STORMS[ready.hazard.storm].label}
                  className="mt-1 w-full accent-primary"
                  onChange={(e) => onChangeHazard({ ...ready.hazard, storm: e.currentTarget.valueAsNumber as Hazard["storm"] })}
                />
              </div>
            </div>
            {linkText !== "" && <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{linkText}</p>}
            {ready.hazardText !== "" && <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{ready.hazardText}</p>}
          </fieldset>
          <fieldset className="mt-3">
            <legend className="mb-1.5 flex w-full items-center justify-between text-xs font-medium text-muted-foreground">
              Thiên tai khác (mô phỏng)
              {isEventActive(ready.event) && (
                <Button size="xs" variant="ghost" className="-my-1 h-6 px-1.5 text-xs" onClick={() => onChangeEvent(NO_EVENT)}>
                  Bỏ
                </Button>
              )}
            </legend>
            <div className="grid grid-cols-2 gap-1.5">
              {EVENT_KINDS.map((k: EventKind) => (
                <Button
                  key={k}
                  size="sm"
                  variant={ready.event.kind === k ? "secondary" : "outline"}
                  aria-pressed={ready.event.kind === k}
                  className="justify-start"
                  onClick={() => onChangeEvent({ kind: ready.event.kind === k ? null : k, level: ready.event.level })}
                >
                  {EVENT_LABEL_VI[k]}
                </Button>
              ))}
            </div>
            {isEventActive(ready.event) && (
              <div className="mt-2">
                <label htmlFor={levelId} className="flex items-baseline justify-between text-xs">
                  <span>Mức</span>
                  <output htmlFor={levelId} className="font-medium">
                    {LEVEL_LABEL_VI[ready.event.level]}
                  </output>
                </label>
                <input
                  id={levelId}
                  type="range"
                  min={1}
                  max={3}
                  step={1}
                  value={ready.event.level}
                  aria-valuetext={LEVEL_LABEL_VI[ready.event.level]}
                  className="mt-1 w-full accent-primary"
                  onChange={(e) => onChangeEvent({ ...ready.event, level: e.currentTarget.valueAsNumber as HazardEvent["level"] })}
                />
              </div>
            )}
            {ready.eventText !== "" && <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{ready.eventText}</p>}
          </fieldset>
          <p className="mt-3 text-xs leading-relaxed text-muted-foreground">{realShareVi(ready.scene)}.</p>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{terrainTextVi(ready.reliefM)}</p>
          {ready.demNotice !== null && (
            <p className="mt-1 text-xs leading-snug text-muted-foreground">
              {ready.demNotice.notice}. {ready.demNotice.disclaimer}
            </p>
          )}
          {ready.quality > 0 && !ready.textOnly && (
            <p className="mt-1 text-xs text-muted-foreground" role="status">
              Đã giảm chất lượng đồ họa (mức {QUALITY_LEVELS[ready.quality].label}) để mượt hơn.
            </p>
          )}
          {ready.textOnly && (
            <div className="mt-3 rounded-lg bg-muted p-2 text-xs leading-relaxed">
              <p className="font-medium">Máy này không vẽ được 3D; đang hiện mô tả bằng chữ.</p>
              <p className="mt-1 text-muted-foreground">{ready.description}</p>
            </div>
          )}
        </>
      )}
      <p className="sr-only" aria-live="polite">
        {ready?.description ?? ""}
      </p>
      <p className="sr-only" aria-live="polite">
        {announced}
      </p>
    </section>
  );
}
