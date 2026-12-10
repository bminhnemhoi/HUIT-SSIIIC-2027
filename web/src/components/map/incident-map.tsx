"use client";

import { cn } from "cn";
import { CrosshairIcon, ExpandIcon, MapPinOffIcon } from "lucide-react";
import type { GeoJSONSource, MapGeoJSONFeature, Map as MLMap, Marker, Popup } from "maplibre-gl";
import { useEffect, useMemo, useRef, useState } from "react";
import type { FloodCollection } from "@/lib/api/queries";
import type { IncidentView, Team } from "@/lib/api/types";
import { DEFAULT_BOUNDS, DEFAULT_CENTER, MAP_MAX_BOUNDS, MAP_MAX_ZOOM, MAP_MIN_ZOOM } from "@/lib/config";
import { DEPTH_VI, OUT_OF_AREA_VI, PRIORITY_VI } from "@/lib/vocab";
import { type BasemapFiles, basemapStyle } from "./basemap";
import {
  type LocationHintProps,
  MAP_COLORS,
  clusterIcon,
  graticule,
  inMapArea,
  incidentFeatures,
  locationHintVi,
  p1TagIcon,
  selectedFeature,
  teamFeatures,
  teamIcon,
} from "./geo";
import {
  CLICKABLE_LAYERS,
  INCIDENT_CLUSTER,
  INCIDENT_SOURCE,
  P1_TAG_IMAGE,
  SELECTED_SOURCE,
  SELECT_MIN_ZOOM,
  clusterClickAction,
  clusterSummaryVi,
  incidentLayers,
  orderSpot,
  parseClusterImage,
} from "./incident-layers";
import { SpotList } from "./spot-list";

export interface IncidentMapProps {
  incidents: IncidentView[];
  teams: Team[];
  flood?: FloodCollection;
  selectedId: string | null;
  onSelect: (id: string) => void;
  pinMode: boolean;
  pendingPin: [number, number] | null;
  onPick: (lonLat: [number, number]) => void;
  pinTarget?: string | null;
}

const FLOOD_OPACITY: unknown[] = [
  "match",
  ["get", "depth_class"],
  "duoi_0_5m",
  0.1,
  "0_5_1m",
  0.16,
  "1_2m",
  0.22,
  "tren_2m",
  0.3,
  0.14,
];

/** Tệp nền nào đang có trong web/public (route cục bộ, không gây yêu cầu 404). */
async function basemapStatus(): Promise<BasemapFiles> {
  try {
    const res = await fetch("/basemap-status", { cache: "no-store" });
    const body = (await res.json()) as Partial<BasemapFiles>;
    return { tiles: Boolean(body.tiles), labels: Boolean(body.tiles && body.labels) };
  } catch {
    return { tiles: false, labels: false };
  }
}

let protocolReady = false;

/** Danh sách đang mở cho một điểm có nhiều sự vụ (`key` đổi mỗi lần mở để đưa tiêu điểm vào lại). */
type Spot = { ids: string[]; samePlace: boolean; key: number };

/** Bản đồ sự vụ: chạy hoàn toàn cục bộ (PMTiles trong public/ hoặc nền trống), không gọi Internet. */
export function IncidentMap(props: IncidentMapProps) {
  const { incidents, teams, flood, selectedId, pinMode, pendingPin, pinTarget } = props;
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const markerRef = useRef<Marker | null>(null);
  const libRef = useRef<typeof import("maplibre-gl") | null>(null);
  const [ready, setReady] = useState(false);
  const [basemap, setBasemap] = useState<BasemapFiles | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [spot, setSpot] = useState<Spot | null>(null);
  const spotSeq = useRef(0);

  // Đóng danh sách của một điểm khi người trực chọn sự vụ ở nơi khác (hàng đợi, J/K, chấm khác) hoặc bắt đầu ghim.
  const [seen, setSeen] = useState({ selectedId, pinMode });
  if (seen.selectedId !== selectedId || seen.pinMode !== pinMode) {
    setSeen({ selectedId, pinMode });
    if (spot && (pinMode || (selectedId && !spot.ids.includes(selectedId)))) setSpot(null);
  }

  // Gọi lại mới nhất cho trình xử lý sự kiện của bản đồ (đăng ký một lần).
  const live = useRef(props);
  useEffect(() => {
    live.current = props;
  });

  // Khởi tạo bản đồ một lần.
  useEffect(() => {
    let cancelled = false;
    let map: MLMap | null = null;
    (async () => {
      const [ml, pm, basemaps, { tiles, labels }] = await Promise.all([
        import("maplibre-gl"),
        import("pmtiles"),
        import("@protomaps/basemaps"),
        basemapStatus(),
      ]);
      if (cancelled || !container.current) return;
      libRef.current = ml;
      ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
      if (!protocolReady) {
        const protocol = new pm.Protocol();
        ml.addProtocol("pmtiles", protocol.tile);
        protocolReady = true;
      }
      const style = basemapStyle({ tiles, labels }, window.location.origin, basemaps);
      setBasemap({ tiles, labels });

      map = new ml.Map({
        container: container.current,
        style,
        bounds: DEFAULT_BOUNDS,
        center: DEFAULT_CENTER,
        // Khóa trong tỉnh Đắk Lắk: khung nhìn không bao giờ ra ngoài MAP_MAX_BOUNDS (xem config.ts).
        maxBounds: MAP_MAX_BOUNDS,
        renderWorldCopies: false,
        attributionControl: { compact: false },
        maxZoom: MAP_MAX_ZOOM,
        minZoom: MAP_MIN_ZOOM,
        dragRotate: false,
        pitchWithRotate: false,
        cooperativeGestures: false,
      });
      map.touchZoomRotate.disableRotation();
      map.addControl(new ml.NavigationControl({ showCompass: false }), "top-right");
      map.addControl(new ml.ScaleControl({ unit: "metric", maxWidth: 120 }), "bottom-right");
      mapRef.current = map;

      map.on("error", (e) => {
        // Lỗi một ô bản đồ không được làm hỏng bàn trực; chỉ báo nhẹ.
        const msg = e.error instanceof Error ? e.error.message : String(e.error ?? "");
        if (msg) setError(msg);
      });

      map.on("load", () => {
        if (!map) return;
        const m = map;
        m.addImage("team-ready", teamIcon(false), { pixelRatio: 2 });
        m.addImage("team-busy", teamIcon(true), { pixelRatio: 2 });
        m.addImage(P1_TAG_IMAGE, p1TagIcon(), { pixelRatio: 2 });
        // Dấu nhóm (số sự vụ + màu mức cao nhất) vẽ khi lần đầu cần tới, không cần phông glyph.
        m.setMissingStyleImageResolver((id) => {
          const c = parseClusterImage(id);
          if (c && !m.hasImage(id)) m.addImage(id, clusterIcon(c.count, c.top), { pixelRatio: 2 });
        });
        const empty: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

        if (!tiles) {
          m.addSource("graticule", { type: "geojson", data: graticule(MAP_MAX_BOUNDS) });
          m.addLayer({
            id: "graticule",
            type: "line",
            source: "graticule",
            paint: {
              "line-color": ["case", ["get", "major"], MAP_COLORS.gridMajor, MAP_COLORS.grid],
              "line-width": ["case", ["get", "major"], 1.2, 0.7],
            },
          });
        }
        m.addSource("flood", {
          type: "geojson",
          data: empty,
          attribution: "Vùng ngập: dữ liệu tổng hợp cho demo",
        });
        m.addLayer({
          id: "flood-fill",
          type: "fill",
          source: "flood",
          paint: { "fill-color": MAP_COLORS.flood, "fill-opacity": FLOOD_OPACITY as never },
        });
        m.addLayer({
          id: "flood-line",
          type: "line",
          source: "flood",
          paint: { "line-color": MAP_COLORS.floodLine, "line-width": 1, "line-opacity": 0.7 },
        });
        m.addSource("areas", { type: "geojson", data: empty });
        m.addLayer({
          id: "areas-fill",
          type: "fill",
          source: "areas",
          paint: { "fill-color": ["get", "color"], "fill-opacity": 0.07 },
        });
        m.addLayer({
          id: "areas-line",
          type: "line",
          source: "areas",
          paint: { "line-color": ["get", "color"], "line-width": 1.4, "line-dasharray": [2, 2], "line-opacity": 0.9 },
        });
        m.addSource("teams", { type: "geojson", data: empty });
        m.addLayer({
          id: "teams",
          type: "symbol",
          source: "teams",
          layout: {
            "icon-image": ["case", ["get", "busy"], "team-busy", "team-ready"],
            "icon-allow-overlap": true,
            "icon-ignore-placement": true,
          },
        });
        m.addSource(INCIDENT_SOURCE, { type: "geojson", data: empty, ...INCIDENT_CLUSTER });
        m.addSource(SELECTED_SOURCE, { type: "geojson", data: empty });
        for (const layer of incidentLayers()) m.addLayer(layer);

        const popup: Popup = new ml.Popup({ closeButton: false, closeOnClick: false, offset: 12, maxWidth: "260px" });
        m.on("mousemove", CLICKABLE_LAYERS, (e) => {
          if (live.current.pinMode) return;
          m.getCanvas().style.cursor = "pointer";
          const f = e.features?.[0];
          if (!f) return;
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          const strong = document.createElement("strong");
          let hints: string[];
          if (f.properties.cluster) {
            strong.textContent = clusterSummaryVi(f.properties);
            hints = ["Bấm để phóng to hoặc xem danh sách"];
          } else {
            const p = f.properties as LocationHintProps & { ticket: string; priority: string };
            strong.textContent = `${PRIORITY_VI[p.priority as keyof typeof PRIORITY_VI] ?? "Chưa xếp"} · ${p.ticket}`;
            hints = locationHintVi(p);
          }
          el.appendChild(strong);
          for (const text of hints) {
            const hint = document.createElement("div");
            hint.textContent = text;
            el.appendChild(hint);
          }
          popup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        });
        m.on("mouseleave", CLICKABLE_LAYERS, () => {
          m.getCanvas().style.cursor = "";
          popup.remove();
        });
        m.on("mousemove", "teams", (e) => {
          if (live.current.pinMode) return;
          const f = e.features?.[0];
          if (!f) return;
          const p = f.properties as { name: string; busy: boolean };
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          el.textContent = `${p.name}${p.busy ? " · đang làm nhiệm vụ" : " · sẵn sàng"}`;
          popup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        });
        m.on("mouseleave", "teams", () => popup.remove());
        m.on("mousemove", "flood-fill", (e) => {
          if (live.current.pinMode || m.queryRenderedFeatures(e.point, { layers: [...CLICKABLE_LAYERS, "teams"] }).length) {
            return;
          }
          const f = e.features?.[0];
          if (!f) return;
          const p = f.properties as { zone_id: string; depth_class: string };
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          el.textContent = `Vùng ngập ${p.zone_id} · sâu ${DEPTH_VI[p.depth_class] ?? p.depth_class} · dữ liệu tổng hợp`;
          popup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        });
        m.on("mouseleave", "flood-fill", () => popup.remove());

        /** Bấm một nhóm: phóng tới mức tách nhóm, hoặc mở danh sách nếu trùng tọa độ / đã ở mức tối đa. */
        const openCluster = async (f: MapGeoJSONFeature) => {
          const src = m.getSource(INCIDENT_SOURCE) as GeoJSONSource | undefined;
          if (!src) return;
          const clusterId = Number(f.properties.cluster_id);
          const center = (f.geometry as GeoJSON.Point).coordinates as [number, number];
          try {
            const [leaves, expansionZoom] = await Promise.all([
              src.getClusterLeaves(clusterId, Number(f.properties.point_count), 0),
              src.getClusterExpansionZoom(clusterId),
            ]);
            const action = clusterClickAction({
              leaves: leaves.map((l) => (l.geometry as GeoJSON.Point).coordinates),
              expansionZoom,
              zoom: m.getZoom(),
              maxZoom: MAP_MAX_ZOOM,
            });
            if (action.kind === "zoom") {
              setSpot(null);
              m.easeTo({ center, zoom: action.zoom, duration: 450 });
            } else {
              spotSeq.current += 1;
              const ids = leaves.map((l) => String(l.properties?.id ?? "")).filter(Boolean);
              setSpot({ ids, samePlace: action.samePlace, key: spotSeq.current });
            }
          } catch {
            // Dữ liệu vừa đổi (SSE) nên nhóm không còn: bỏ qua, người trực bấm lại nhóm mới.
          }
        };

        m.on("click", (e) => {
          if (live.current.pinMode) {
            live.current.onPick([Number(e.lngLat.lng.toFixed(6)), Number(e.lngLat.lat.toFixed(6))]);
            return;
          }
          const f = m.queryRenderedFeatures(e.point, { layers: CLICKABLE_LAYERS })[0];
          if (!f) {
            setSpot(null);
            return;
          }
          if (f.properties.cluster) {
            void openCluster(f);
            return;
          }
          const id = f.properties.id as string | undefined;
          if (id) live.current.onSelect(id);
        });
        setReady(true);
      });
    })().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : String(err));
    });
    return () => {
      cancelled = true;
      markerRef.current?.remove();
      markerRef.current = null;
      map?.remove();
      mapRef.current = null;
      setReady(false);
    };
  }, []);

  const features = useMemo(() => incidentFeatures(incidents), [incidents]);
  const selection = useMemo(() => selectedFeature(incidents, selectedId), [incidents, selectedId]);
  const spotItems = useMemo(() => (spot ? orderSpot(spot.ids, incidents) : []), [spot, incidents]);
  const missing = useMemo(() => incidents.filter((i) => i.location.lat == null).length, [incidents]);
  // Bản đồ khóa trong tỉnh: điểm ngoài khung không thể hiện ra, nên phải báo thay vì lặng lẽ giấu đi.
  const offMap = useMemo(
    () => incidents.filter(({ location: l }) => l.lat != null && l.lon != null && !inMapArea(l.lon, l.lat)).length,
    [incidents],
  );

  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource(INCIDENT_SOURCE) as GeoJSONSource | undefined)?.setData(features.points);
    (m.getSource("areas") as GeoJSONSource | undefined)?.setData(features.areas);
  }, [ready, features]);

  // Vòng chọn theo tọa độ thật của sự vụ đang chọn (không theo trọng tâm của dấu nhóm chứa nó, xem SELECT_MIN_ZOOM).
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource(SELECTED_SOURCE) as GeoJSONSource | undefined)?.setData(selection);
  }, [ready, selection]);

  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource("teams") as GeoJSONSource | undefined)?.setData(teamFeatures(teams));
  }, [ready, teams]);

  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !flood) return;
    (m.getSource("flood") as GeoJSONSource | undefined)?.setData(flood as GeoJSON.FeatureCollection);
  }, [ready, flood]);

  // Đưa sự vụ đang chọn vào khung nhìn (chỉ khi đổi lựa chọn).
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !selectedId) return;
    const inc = live.current.incidents.find((i) => i.incident_id === selectedId);
    if (inc?.location.lat != null && inc.location.lon != null && inMapArea(inc.location.lon, inc.location.lat)) {
      m.easeTo({ center: [inc.location.lon, inc.location.lat], zoom: Math.max(m.getZoom(), SELECT_MIN_ZOOM), duration: 450 });
    }
  }, [ready, selectedId]);

  // Điểm ghim chờ xác nhận: kéo được để chỉnh.
  useEffect(() => {
    const m = mapRef.current;
    const ml = libRef.current;
    if (!ready || !m || !ml) return;
    if (!pendingPin) {
      markerRef.current?.remove();
      markerRef.current = null;
      return;
    }
    if (!markerRef.current) {
      const el = document.createElement("div");
      el.className = "size-5 rounded-full border-[3px] border-ink bg-white shadow-[0_1px_3px_rgb(0_0_0/0.35)]";
      el.setAttribute("aria-label", "Vị trí đang ghim");
      markerRef.current = new ml.Marker({ element: el, draggable: true }).setLngLat(pendingPin).addTo(m);
      markerRef.current.on("dragend", () => {
        const ll = markerRef.current?.getLngLat();
        if (ll) live.current.onPick([Number(ll.lng.toFixed(6)), Number(ll.lat.toFixed(6))]);
      });
    } else {
      markerRef.current.setLngLat(pendingPin);
    }
  }, [ready, pendingPin]);

  return (
    <div className={cn("relative h-full w-full bg-[#eef0ea]", pinMode && "map-pin-mode")}>
      {/* Không dùng absolute: CSS của MapLibre (ngoài @layer) đặt .maplibregl-map { position: relative }. */}
      <div ref={container} className="h-full w-full" aria-label="Bản đồ sự vụ" role="region" />

      <div className="pointer-events-none absolute top-3 left-3 z-10 flex max-w-[min(26rem,calc(100%-4rem))] flex-col gap-1.5">
        {pinMode && (
          <p
            role="status"
            className="flex items-center gap-2 rounded-md border border-ink bg-panel px-3 py-1.5 text-[0.8125rem] font-medium text-ink shadow-[0_2px_8px_rgb(0_0_0/0.18)]"
          >
            <CrosshairIcon className="size-4 shrink-0" aria-hidden />
            Bấm vào bản đồ để ghim vị trí{pinTarget ? ` cho sự vụ ${pinTarget}` : ""} · Esc để hủy
          </p>
        )}
        {/* Khi đang ghim, ẩn các thông báo phụ để người trực chỉ thấy một chỉ dẫn. */}
        {!pinMode && basemap && !basemap.tiles && (
          <p
            className="pointer-events-auto rounded-md border border-rule-strong/70 bg-panel/95 px-2.5 py-1.5 text-xs text-ink-soft"
            title="Chạy: node scripts/fetch-tiles.mjs --run (cần CLI pmtiles), xem web/README.md"
          >
            Chưa có nền bản đồ ngoại tuyến (<span className="font-mono">public/tiles/vn-dak-lak.pmtiles</span>).
            Đang dùng nền trống có lưới 0,1°.
          </p>
        )}
        {!pinMode && missing > 0 && (
          <p className="pointer-events-auto flex items-center gap-1.5 rounded-md border border-review bg-review-soft px-2.5 py-1.5 text-xs text-review-ink">
            <MapPinOffIcon className="size-3.5 shrink-0" aria-hidden />
            {missing} sự vụ chưa có tọa độ nên không hiện trên bản đồ. Xem ở hàng đợi, nhãn “thiếu vị trí”.
          </p>
        )}
        {!pinMode && offMap > 0 && (
          <p className="pointer-events-auto flex items-center gap-1.5 rounded-md border border-review bg-review-soft px-2.5 py-1.5 text-xs text-review-ink">
            <MapPinOffIcon className="size-3.5 shrink-0" aria-hidden />
            {offMap} sự vụ có tọa độ ngoài vùng bản đồ Đắk Lắk nên không hiện trên bản đồ.
            Xem ở hàng đợi, nhãn “{OUT_OF_AREA_VI}”.
          </p>
        )}
        {error && (
          <p className="pointer-events-auto rounded-md border border-p1/40 bg-p1-soft px-2.5 py-1.5 text-xs text-p1-ink">
            Lỗi bản đồ: {error}
          </p>
        )}
      </div>

      {spot && spotItems.length > 0 && (
        <SpotList
          key={spot.key}
          items={spotItems}
          samePlace={spot.samePlace}
          selectedId={selectedId}
          onSelect={props.onSelect}
          onClose={() => {
            setSpot(null);
            mapRef.current?.getCanvas().focus();
          }}
        />
      )}

      <button
        type="button"
        onClick={() => mapRef.current?.fitBounds(DEFAULT_BOUNDS, { padding: 24, duration: 400 })}
        className="absolute top-[4.75rem] right-[10px] grid size-[29px] place-items-center rounded-md border border-rule bg-white text-ink shadow-[0_1px_2px_rgb(0_0_0/0.18)] hover:bg-secondary"
        aria-label="Xem toàn vùng"
        title="Xem toàn vùng"
      >
        <ExpandIcon className="size-4" aria-hidden />
      </button>

      <MapLegend />
    </div>
  );
}

/** Chấm mẫu trong chú giải: cùng viền trắng và viền mực ngoài như trên bản đồ. */
function Dot({ color, ring }: { color: string; ring?: string }) {
  const inner = ring ? 2.5 : 1.5;
  return (
    <span
      className="inline-block size-3 shrink-0 rounded-full"
      style={{
        background: color,
        boxShadow: `0 0 0 ${inner}px ${ring ?? "#fff"}, 0 0 0 ${inner + 1.25}px ${MAP_COLORS.ink}`,
      }}
      aria-hidden
    />
  );
}

function P1Tag() {
  return (
    <span
      className="inline-grid h-3.5 shrink-0 place-items-center rounded-[3px] px-1 text-[0.5625rem] leading-none font-bold text-white"
      style={{ background: MAP_COLORS.P1 }}
      aria-hidden
    >
      P1
    </span>
  );
}

function MapLegend() {
  return (
    <div className="absolute bottom-8 left-3 rounded-md border border-rule bg-panel/95 px-2.5 py-2 text-xs text-ink shadow-[0_1px_3px_rgb(0_0_0/0.12)]">
      <p className="mb-1 font-semibold">Chú giải</p>
      <ul className="grid grid-cols-2 gap-x-4 gap-y-1">
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P1} />
          <P1Tag /> P1 · gắn nhãn chữ
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.CHO_NGUOI_DUYET} /> Chờ người duyệt
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P2} /> P2
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} /> P3
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} ring={MAP_COLORS.primary} /> Đã giao đội
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 shrink-0 border-2 border-white bg-ink outline-1 outline-ink" aria-hidden />
          Đội cứu hộ (tổng hợp)
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span
            className="inline-grid size-[1.125rem] shrink-0 place-items-center rounded-full border-[3px] bg-white text-[0.625rem] leading-none font-bold text-ink"
            style={{ borderColor: MAP_COLORS.P2, boxShadow: `0 0 0 1px ${MAP_COLORS.ink}` }}
            aria-hidden
          >
            9
          </span>
          Nhóm: số sự vụ, vòng màu theo mức cao nhất. Bấm để phóng to hoặc xem danh sách
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span className="inline-block size-3.5 shrink-0 rounded-full border-[1.5px] border-dashed border-ink-soft" aria-hidden />
          Vòng nét đứt = vùng người cần cứu có thể đang ở (sai số vị trí; to cỡ xã khi tin chỉ nêu xã)
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span
            className="inline-block h-3 w-4 shrink-0 border"
            style={{ background: "rgb(59 124 184 / 0.25)", borderColor: MAP_COLORS.floodLine }}
            aria-hidden
          />
          Vùng ngập · dữ liệu tổng hợp, không phải ranh ngập thật
        </li>
        <li className="col-span-2 text-ink-soft">Cỡ chấm theo số người đã biết</li>
      </ul>
    </div>
  );
}
