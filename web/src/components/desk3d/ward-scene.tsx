"use client";

/**
 * Bản đồ 3D của Bàn trực (phường Đông Hòa và vùng quanh). Nhận cùng dữ liệu với bản đồ 2D, nên hàng đợi, phiếu sự vụ,
 * ghim vị trí và phím tắt dùng chung. Sự vụ chưa rõ vị trí chỉ có vòng ước lượng, không bao giờ trỏ vào một căn nhà.
 */
import { ChartNoAxesColumnIncreasingIcon, CrosshairIcon, DropletsIcon, MapIcon, MaximizeIcon, MinusIcon, PlusIcon } from "lucide-react";
import type { Map as MLMap, Marker } from "maplibre-gl";
import { memo, useEffect, useMemo, useRef, useState } from "react";
import { circlePolygon, locationRing } from "@/components/map/geo";
import { DATA_URL, loadWorld, pickHouse, type World3D } from "@/components/province3d/data";
import { drawsOnCpu, sharpRatio } from "@/components/province3d/gpu";
import { imageryUrl, sceneStyle } from "@/components/province3d/map-style";
import { exactPlace, place } from "@/components/province3d/places";
import { useFrameGuard } from "@/components/province3d/use-frame-guard";
import { createWorldLayer, type WorldLayer } from "@/components/province3d/world-layer";
import { TOKENS } from "@/design/tokens";
import { E2E_HOOKS } from "@/lib/config";
import { attachTestHook } from "@/lib/test-hook";
import { useMedia } from "@/lib/use-media";
import { CLOSED_STATES } from "@/lib/vocab";
import { LineKey } from "./line-key";
import { ABS, roomy, FLY_MS, boxOf, fitRoutes, useCrossFlags, usePinDrop, usePins, useSimTeams, useTeamMarks, type SceneProps } from "./marks";
import { inBounds, pinsOf, type Bounds } from "./pins";
import { planLines, routesInside, type DeskRoute } from "./plan-lines";
import { areaZoom } from "./scene-pick";
import { WaterTool } from "./water-tool";

const WARD_VIEW = { center: [109.345, 12.972] as [number, number], zoom: 12.7, pitch: 52, bearing: -18 };
const NO_ROUTES: DeskRoute[] = [];

export const WardScene = memo(function WardScene(props: SceneProps) {
  const { incidents, teams, selectedId, hoverId, pinMode, pendingPin, inset, refocus } = props;
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const layerRef = useRef<WorldLayer | null>(null);
  const worldRef = useRef<World3D | null>(null);
  const [stage, setStage] = useState<{ map: MLMap; layer: WorldLayer; world: World3D; Ctor: typeof Marker } | null>(null);
  const [water, setWater] = useState(true);
  const [testing, setTesting] = useState(false);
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
          live.current.onStage?.(m);
        });
        m.on("click", (ev) => {
          if (live.current.pinMode) live.current.onPick([Number(ev.lngLat.lng.toFixed(6)), Number(ev.lngLat.lat.toFixed(6))]);
        });
        // Lăn ra khi đã hết cỡ: người trực muốn nhìn rộng hơn vùng này. Chỉ tính một lượt lăn mới, không tính đà của lượt trước.
        let last = 0;
        m.on("wheel", (ev) => {
          const now = performance.now();
          const fresh = now - last > 350;
          last = now;
          if (!fresh || ev.originalEvent.deltaY <= 0) return;
          const from = m.getZoom();
          window.setTimeout(() => mapRef.current === m && Math.abs(m.getZoom() - from) < 0.01 && live.current.onSwitch(), 300);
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
      live.current.onStage?.(null);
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

  usePins(stage, pins, selectedId, hoverId, live);
  useTeamMarks(stage, bounds, teams);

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
    const { layer } = stage;
    layer.setPlanLines(planLines(shown).map((l) => ({ ...l, points: l.points.map(layer.toLocal) })));
  }, [stage, shown]);
  useCrossFlags(stage, shown);
  useSimTeams(stage, shown, teams, reduced);
  // Có phương án mới mà chưa chọn lệnh nào: thu khung cho thấy mọi tuyến một lần.
  const routeIds = shown.map((r) => `${r.id}/${r.team}`).join();
  useEffect(() => {
    if (!stage || !routeIds || live.current.selectedId) return;
    fitRoutes(stage.map, shownRef.current, insetRef.current, live.current.reduced, WARD_VIEW.bearing);
  }, [stage, routeIds]);

  // Bay tới sự vụ đang chọn. Khóa theo giá trị tọa độ để dữ liệu tự làm mới không kéo bản đồ đi lúc người trực đang xem chỗ khác.
  const [lon, lat] = at ?? [null, null];
  const exact = Boolean(selected && exactPlace(selected));
  const radius = selected && !exact ? (locationRing(selected.location)?.radiusM ?? 0) : 0;
  useEffect(() => {
    if (!stage || lon == null || lat == null || outside) return;
    const { map, layer, world } = stage;
    if (radius > 0) layer.setArea(circlePolygon(lon, lat, radius / 1000).coordinates[0].slice(0, -1).map((p) => layer.toLocal(p as [number, number])));
    else if (exact) layer.setSelected(pickHouse(world.houses, ...layer.toLocal([lon, lat]), 35));
    const zoom = radius > 0 ? areaZoom(radius, lat, 11.6) : exact ? 18.2 : 13;
    const own = shownRef.current.filter((r) => r.id === selectedId);
    if (own.length) fitRoutes(map, own, insetRef.current, live.current.reduced, WARD_VIEW.bearing);
    else map.flyTo({ center: [lon, lat], zoom, pitch: radius > 0 ? 50 : 64, padding: insetRef.current, duration: live.current.reduced ? 0 : FLY_MS, essential: false });
    return () => {
      layer.setArea(null);
      layer.setSelected(-1);
    };
  }, [stage, selectedId, lon, lat, exact, radius, outside, refocus]);

  usePinDrop(stage, pinMode, pendingPin, live);

  /** Thu lại để thấy mọi nơi còn cần cứu; chưa có nơi nào thì về khung cả phường. */
  const showAll = () => {
    if (!stage) return;
    const open = pins.filter((p) => p.key !== "closed").map((p) => p.at);
    const duration = reduced ? 0 : FLY_MS;
    if (!open.length) return void stage.map.flyTo({ ...WARD_VIEW, padding: inset, duration });
    stage.map.fitBounds(boxOf(open), { ...ABS, padding: roomy(inset), maxZoom: 13.4, pitch: 52, bearing: WARD_VIEW.bearing, duration });
  };
  const ms = reduced ? 0 : 300;
  const ctl = "flex min-w-10 items-center justify-center gap-2 border-l border-rule px-3 transition-colors first:border-l-0 hover:bg-secondary aria-pressed:bg-select";
  return (
    <div className="relative size-full overflow-hidden bg-background">
      <div ref={box} className="toan-canh ban-truc-3d size-full" role="region" aria-label="Bản đồ 3D phường Đông Hòa" style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties} />
      {!stage && (
        <p role="status" className="absolute inset-0 grid place-items-center text-ui-base text-ink-soft">
          Đang dựng bản đồ 3D Đông Hòa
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
                <button type="button" onClick={props.onSwitch} className="min-h-9 rounded-control bg-secondary px-3 font-semibold transition-colors hover:bg-select">
                  Xem trên bản đồ cả nước
                </button>
              )}
            </p>
          ) : null}
        </div>
      )}
      {stage && (shown.length > 0 || testing) && (
        <div className="absolute z-10 grid justify-items-end gap-2" style={{ right: inset.right + 12, bottom: 52 }}>
          {testing && <WaterTool stage={stage} at={exact && !outside ? at : null} inset={inset} reduced={reduced} onClose={() => setTesting(false)} />}
          {shown.length > 0 && <LineKey routes={shown} />}
        </div>
      )}
      {stage && (
        <div className="absolute right-0 bottom-0 z-10 flex h-10 items-stretch overflow-hidden rounded-tl-frame border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float">
          {hidden > 0 && <span className="flex items-center px-3 text-ink-soft tabular">{hidden} tuyến ở nơi khác</span>}
          <button type="button" onClick={props.onSwitch} className={ctl}>
            <MapIcon className="size-4" aria-hidden />
            <span className="tabular whitespace-nowrap">Cả nước{away > 0 && <span className="max-[1280px]:sr-only">, {away} sự vụ ở nơi khác</span>}</span>
          </button>
          <button type="button" aria-pressed={water} onClick={() => {
              setWater((v) => !v);
              setTesting(false);
            }} className={ctl}>
            <DropletsIcon className="size-4" aria-hidden />
            <span className="max-[1280px]:sr-only">Nước lũ 20/11/2025</span>
          </button>
          <button
            type="button"
            aria-pressed={testing}
            onClick={() => {
              setWater(true);
              setTesting((v) => !v);
            }}
            className={ctl}
          >
            <ChartNoAxesColumnIncreasingIcon className="size-4" aria-hidden />
            <span className="max-[1280px]:sr-only">Thử mức nước</span>
          </button>
          <button type="button" onClick={showAll} className={ctl}>
            <MaximizeIcon className="size-4" aria-hidden />
            <span className="max-[1280px]:sr-only">Xem tất cả</span>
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
