"use client";

/**
 * Cảnh 3D cả nước của Bàn trực: cùng hàng đợi, ghim, đội và tuyến với cảnh Đông Hòa. Sự vụ chưa rõ vị trí chỉ có vòng ước
 * lượng, không bao giờ trỏ vào một căn nhà.
 */
import { CrosshairIcon, DropletsIcon, HomeIcon, MaximizeIcon, MinusIcon, PlusIcon } from "lucide-react";
import type { GeoJSONSource } from "maplibre-gl";
import { memo, useEffect, useMemo, useRef, useState } from "react";
import { circlePolygon, locationRing } from "@/components/map/geo";
import { VN, openNation, type NationMap } from "@/components/nation3d/boot";
import type { BBox4 } from "@/components/nation3d/communes";
import { clipTo, type Shape } from "@/components/nation3d/scope";
import { useNationFlood } from "@/components/nation3d/use-nation-flood";
import { exactPlace, place } from "@/components/province3d/places";
import { useHazards } from "@/components/province3d/use-hazards";
import { TOKENS } from "@/design/tokens";
import { useFloodZones } from "@/lib/api/queries";
import { E2E_HOOKS } from "@/lib/config";
import { attachTestHook } from "@/lib/test-hook";
import { useMedia } from "@/lib/use-media";
import { CLOSED_STATES } from "@/lib/vocab";
import { LineKey } from "./line-key";
import { ABS, FLY_MS, boxOf, fitRoutes, roomy, useCrossFlags, usePinDrop, usePins, useSimTeams, useTeamMarks, type SceneProps } from "./marks";
import { pinsOf } from "./pins";
import { planLines, type DeskRoute, type PlanLine } from "./plan-lines";
import { areaZoom } from "./scene-pick";

const NATION: BBox4 = [102, 6.5, 117.5, 23.5];
const CREDIT = "© OpenStreetMap, Overture | Copernicus | ESA WorldCover | Meta, WRI";
const NO_ROUTES: DeskRoute[] = [];
const NO_SHAPES: Shape[] = [];
/** Nét theo bề rộng đường, cùng nghĩa với `LineKey`. */
const DASH: Record<PlanLine["stroke"], number[] | undefined> = { short: [1.2, 1.2], long: [4, 1.2], solid: undefined };
const STROKES = Object.keys(DASH) as PlanLine["stroke"][];
const line = (coordinates: [number, number][], color: string, stroke: string): GeoJSON.Feature => ({ type: "Feature", properties: { color, stroke }, geometry: { type: "LineString", coordinates } });
const all = (features: GeoJSON.Feature[]): GeoJSON.FeatureCollection => ({ type: "FeatureCollection", features });

/** Vòng ước lượng và tuyến: nằm trên nhà và mặt đất nhìn gần, dưới tên tỉnh. */
function addDrawings({ map }: NationMap) {
  const t = TOKENS.dark;
  const round = { "line-cap": "butt", "line-join": "round" } as const;
  map.addSource("bt-vong", { type: "geojson", data: all([]) });
  map.addLayer({ id: "bt-vong-nen", type: "fill", source: "bt-vong", paint: { "fill-color": t["map-label"], "fill-opacity": 0.1 } }, "ten-tinh");
  map.addLayer({ id: "bt-vong-vien", type: "line", source: "bt-vong", layout: round, paint: { "line-color": t["map-label"], "line-width": 2.5, "line-dasharray": [3, 2] } }, "ten-tinh");
  map.addSource("bt-tuyen", { type: "geojson", data: all([]) });
  map.addLayer({ id: "bt-tuyen-vien", type: "line", source: "bt-tuyen", layout: round, paint: { "line-color": t["map-ink"], "line-width": 8 } }, "ten-tinh");
  for (const s of STROKES) map.addLayer({ id: `bt-tuyen-${s}`, type: "line", source: "bt-tuyen", filter: ["==", ["get", "stroke"], s], layout: round, paint: { "line-color": ["get", "color"], "line-width": 5, ...(DASH[s] && { "line-dasharray": DASH[s] }) } }, "ten-tinh");
}

export const NationScene = memo(function NationScene(props: SceneProps) {
  const { incidents, teams, selectedId, hoverId, pinMode, pendingPin, inset, refocus } = props;
  const box = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState<NationMap | null>(null);
  const [water, setWater] = useState(true);
  const reduced = useMedia("(prefers-reduced-motion: reduce)", false);
  const live = useRef({ ...props, reduced });
  useEffect(() => {
    live.current = { ...props, reduced };
  });

  const selected = incidents.find((i) => i.incident_id === selectedId) ?? null;
  const at = selected ? place(selected) : null;
  const [lon, lat] = at ?? [null, null];
  const exact = Boolean(selected && exactPlace(selected));
  const radius = selected && !exact ? (locationRing(selected.location)?.radiusM ?? 0) : 0;
  const view = useMemo(
    () => (lon == null || lat == null ? null : { center: [lon, lat] as [number, number], zoom: radius > 0 ? areaZoom(radius, lat, 8) : exact ? 17.4 : 13, pitch: radius > 0 ? 50 : 62 }),
    [lon, lat, exact, radius],
  );
  const start = useRef(view);

  useEffect(() => {
    const ctrl = new AbortController();
    let close = () => {};
    void openNation(() => box.current, ctrl.signal, {
      // Mở thẳng ở chỗ đang chọn: bay từ cả nước xuống một căn nhà phải tải qua mọi mức ở giữa.
      view: start.current ?? { bounds: [[VN[0], VN[1]], [VN[2], VN[3]]], fitBoundsOptions: { padding: live.current.inset } },
      credit: CREDIT,
      onLost: () => live.current.onFail(),
      onReady: (n) => {
        addDrawings(n);
        setStage(n);
        live.current.onStage?.(n.map);
      },
    }).then(
      (n) => {
        if (n === "missing") return live.current.onFail();
        if (!n) return;
        const detach = attachTestHook(window, "__desk3dVN", { map: n.map, layer: n.layer }, E2E_HOOKS);
        n.map.on("click", (ev) => {
          if (live.current.pinMode) live.current.onPick([Number(ev.lngLat.lng.toFixed(6)), Number(ev.lngLat.lat.toFixed(6))]);
        });
        close = () => {
          detach();
          n.dispose();
        };
      },
      () => !ctrl.signal.aborted && live.current.onFail(),
    );
    return () => {
      ctrl.abort();
      live.current.onStage?.(null);
      setStage(null);
      close();
    };
  }, []);

  const pins = useMemo(() => pinsOf(incidents, NATION), [incidents]);
  const unplaced = incidents.filter((i) => !CLOSED_STATES.includes(i.state) && !place(i)).length;
  usePins(stage, pins, selectedId, hoverId, live);
  useTeamMarks(stage, NATION, teams);
  usePinDrop(stage, pinMode, pendingPin, live);

  const hazards = useHazards(stage ? NATION : null);
  const shapes = stage?.shapes;
  const picked = useMemo(() => (hazards.data && shapes ? clipTo(hazards.data, shapes) : undefined), [hazards.data, shapes]);
  const on = useMemo(() => ({ flood: water, rain: false, river: false, storm: false }), [water]);
  const event = useFloodZones().data;
  useNationFlood(stage, shapes ?? NO_SHAPES, picked, on, hazards.dataUpdatedAt, event);
  const saved = Boolean(event?.features.length) || hazards.data?.layers.some((l) => l.status === "cached");

  const routes = props.routes ?? NO_ROUTES;
  const routesRef = useRef(routes);
  useEffect(() => {
    routesRef.current = routes;
    stage?.map.getSource<GeoJSONSource>("bt-tuyen")?.setData(all(planLines(routes).map((l) => line(l.points, l.color, l.stroke))));
  }, [stage, routes]);
  useCrossFlags(stage, routes);
  useSimTeams(stage, routes, teams, reduced);
  // Có phương án mới mà chưa chọn lệnh nào: thu khung cho thấy mọi tuyến một lần.
  const routeIds = routes.map((r) => `${r.id}/${r.team}`).join();
  useEffect(() => {
    if (!stage || !routeIds || live.current.selectedId) return;
    fitRoutes(stage.map, routesRef.current, live.current.inset, live.current.reduced);
  }, [stage, routeIds]);

  // Bay tới sự vụ đang chọn. Khóa theo giá trị tọa độ để dữ liệu tự làm mới không kéo bản đồ đi lúc người trực đang xem chỗ khác.
  useEffect(() => {
    if (!stage || !view) return;
    const { map } = stage;
    const ring = map.getSource<GeoJSONSource>("bt-vong");
    if (radius > 0) ring?.setData({ type: "Feature", properties: {}, geometry: circlePolygon(...view.center, radius / 1000) });
    const own = routesRef.current.filter((r) => r.id === selectedId);
    if (own.length) fitRoutes(map, own, live.current.inset, live.current.reduced);
    else map.flyTo({ ...view, padding: live.current.inset, curve: 1.3, duration: live.current.reduced ? 0 : FLY_MS * 1.6, essential: false });
    return () => {
      if (map.style) ring?.setData(all([]));
    };
  }, [stage, selectedId, view, radius, refocus]);

  const showAll = () => {
    if (!stage) return;
    const open = pins.filter((p) => p.key !== "closed").map((p) => p.at);
    const duration = reduced ? 0 : FLY_MS * 1.4;
    stage.map.fitBounds(open.length ? boxOf(open) : [[VN[0], VN[1]], [VN[2], VN[3]]], { ...ABS, padding: roomy(inset), maxZoom: 13, pitch: 0, bearing: 0, duration });
  };
  const ms = reduced ? 0 : 300;
  const ctl = "flex min-w-10 items-center justify-center gap-2 border-l border-rule px-3 transition-colors first:border-l-0 hover:bg-secondary aria-pressed:bg-select";
  return (
    <div className="relative size-full overflow-hidden bg-background">
      <div ref={box} className="toan-canh ban-truc-3d size-full" role="region" aria-label="Bản đồ 3D cả nước" style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties} />
      {!stage && (
        <p role="status" className="absolute inset-0 grid place-items-center text-ui-base text-ink-soft">
          Đang dựng bản đồ 3D cả nước
        </p>
      )}
      {stage && (pinMode || (selected && !at)) && (
        <div className="absolute z-10 grid justify-items-center" style={{ left: inset.left, right: inset.right, top: 56 }}>
          <p role="status" className="flex items-center gap-2 rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm font-medium text-ink shadow-float">
            {pinMode && <CrosshairIcon className="size-4 shrink-0" aria-hidden />}
            {pinMode ? "Bấm vào bản đồ để ghim vị trí. Esc để hủy" : "Sự vụ này chưa có vị trí"}
          </p>
        </div>
      )}
      {stage && routes.length > 0 && (
        <div className="absolute z-10" style={{ right: inset.right + 12, bottom: 52 }}>
          <LineKey routes={routes} />
        </div>
      )}
      {stage && (
        <div className="absolute right-0 bottom-0 z-10 flex h-10 items-stretch overflow-hidden rounded-tl-frame border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float">
          {unplaced > 0 && <span className="flex items-center px-3 text-ink-soft tabular">{unplaced} sự vụ chưa có vị trí</span>}
          <button type="button" onClick={props.onSwitch} className={ctl}>
            <HomeIcon className="size-4" aria-hidden />
            Đông Hòa
          </button>
          <button type="button" aria-pressed={water} onClick={() => setWater((v) => !v)} className={ctl}>
            <DropletsIcon className="size-4" aria-hidden />
            <span className="max-[1280px]:sr-only">{saved ? "Ngập vệ tinh, bản lưu" : "Ngập vệ tinh"}</span>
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
