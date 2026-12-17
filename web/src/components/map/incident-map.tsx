"use client";

import { cn } from "@/lib/utils";
import { CrosshairIcon, ExpandIcon, MapPinOffIcon, MaximizeIcon, MinusIcon, PanelsLeftRightIcon, PlusIcon } from "lucide-react";
import type { GeoJSONSource, MapGeoJSONFeature, Map as MLMap, Marker, Popup } from "maplibre-gl";
import { memo, useEffect, useMemo, useRef, useState } from "react";
import { TOKENS } from "@/design/tokens";
import type { FloodCollection } from "@/lib/api/queries";
import { useLightTheme } from "@/lib/console-theme";
import type { IncidentView, Team } from "@/lib/api/types";
import { DEFAULT_BOUNDS, DEFAULT_CENTER, E2E_HOOKS, MAP_MAX_BOUNDS, MAP_MAX_ZOOM, VN_MIN_ZOOM, VN_PROVINCES_URL, VN_VIEW_BOUNDS } from "@/lib/config";
import { attachTestHook, E2E_MAP_KEY } from "@/lib/test-hook";
import { DEPTH_VI, OUT_OF_AREA_VI, PRIORITY_VI } from "@/lib/vocab";
import { type BasemapFiles, basemapStyle } from "./basemap";
import {
  type LocationHintProps,
  MAP_COLORS,
  circlePolygon,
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
  CLICKABLE_LAYERS_DETACHED,
  HOVER_SOURCE,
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
import { LegendList, MapLegend } from "./map-legend";
import { SpotList } from "./spot-list";

/** Ranh xã cục bộ trong web/public (không gọi Internet). */
const COMMUNES_URL = "/geo/dak-lak-communes.geojson";

export type MapInset = { top: number; right: number; bottom: number; left: number };
const NO_INSET: MapInset = { top: 0, right: 0, bottom: 0, left: 0 };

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
  /** Phần bản đồ bị thẻ nổi che (px). Điều khiển, chú giải, thông báo và tâm khi chọn sự vụ tránh phần này. */
  inset?: MapInset;
  /** Tuyến đề xuất đội → sự vụ (màn Điều động). `on` = lệnh đang được chọn duyệt. */
  routes?: MapRoute[];
  /** Các điểm cần nằm trong khung nhìn (màn Thẻ đội): khi đổi thì bản đồ bay tới khung bao. */
  fitTo?: [number, number][];
  /**
   * Bàn trực (H-05): thanh nút dính góc dưới phải (phóng to, thu nhỏ, xem toàn vùng, mở rộng, chú giải), thước tỉ lệ
   * và dòng nguồn ở góc dưới trái, sự vụ đang chọn tách khỏi cụm, vòng sai số chỉ cho sự vụ đang chọn.
   */
  deskControls?: boolean;
  /** Bàn trực: các khối đang ẩn (phím M). */
  full?: boolean;
  onToggleFull?: () => void;
  /** Bàn trực: sự vụ đang được rê chuột ở hàng đợi hoặc trên bản đồ. */
  hoverId?: string | null;
  onHover?: (id: string | null) => void;
}

const DESK_CTL =
  "flex min-w-10 items-center justify-center gap-2 border-l border-rule transition-colors first:border-l-0 hover:bg-secondary aria-pressed:bg-secondary";

/** Vòng sai số chỉ vẽ khi vị trí là ước lượng (từ địa danh); ghim tay hoặc tọa độ đo thì không vẽ. */
const ESTIMATE_RING_MIN_M = 250;

export type MapRoute = { id: string; from: [number, number]; to: [number, number]; on: boolean; focus: boolean };

function routeFeatures(routes: MapRoute[]): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: routes.map((r) => {
      // Cung cong nhẹ giữa hai điểm để tuyến không trùng đường thẳng ranh giới.
      const [x1, y1] = r.from;
      const [x2, y2] = r.to;
      const mx = (x1 + x2) / 2 - (y2 - y1) * 0.18;
      const my = (y1 + y2) / 2 + (x2 - x1) * 0.18;
      const pts: [number, number][] = [];
      for (let i = 0; i <= 24; i++) {
        const t = i / 24;
        pts.push([
          (1 - t) * (1 - t) * x1 + 2 * (1 - t) * t * mx + t * t * x2,
          (1 - t) * (1 - t) * y1 + 2 * (1 - t) * t * my + t * t * y2,
        ]);
      }
      return {
        type: "Feature",
        properties: { id: r.id, on: r.on, focus: r.focus },
        geometry: { type: "LineString", coordinates: pts },
      };
    }),
  };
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
export const IncidentMap = memo(function IncidentMap(props: IncidentMapProps) {
  const { incidents, teams, flood, selectedId, pinMode, pendingPin, pinTarget } = props;
  const inset = props.inset ?? NO_INSET;
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const markerRef = useRef<Marker | null>(null);
  const libRef = useRef<typeof import("maplibre-gl") | null>(null);
  const [ready, setReady] = useState(false);
  const light = useLightTheme();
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
    const islandLabels: Marker[] = [];
    let detachTestHook: () => void = () => {};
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
      const style = basemapStyle({ tiles, labels }, window.location.origin, basemaps, light);
      setBasemap({ tiles, labels });

      map = new ml.Map({
        container: container.current,
        style,
        bounds: DEFAULT_BOUNDS,
        center: DEFAULT_CENTER,
        // Lùi xa nhất là cả nước (VN_VIEW_BOUNDS); nền chi tiết chỉ có trong Đắk Lắk, phần còn lại là ranh tỉnh OCHA.
        maxBounds: VN_VIEW_BOUNDS,
        renderWorldCopies: false,
        attributionControl: live.current.deskControls ? false : { compact: false },
        maxZoom: MAP_MAX_ZOOM,
        minZoom: VN_MIN_ZOOM,
        dragRotate: false,
        pitchWithRotate: false,
        cooperativeGestures: false,
      });
      map.touchZoomRotate.disableRotation();
      map.setPadding(live.current.inset ?? NO_INSET);
      if (live.current.deskControls) {
        // Thước và nguồn nằm chung góc dưới trái, không khối nào che (xem .desk-map trong globals.css).
        map.addControl(new ml.ScaleControl({ unit: "metric", maxWidth: 100 }), "bottom-left");
        map.addControl(new ml.AttributionControl({ compact: false }), "bottom-left");
      } else {
        map.addControl(new ml.NavigationControl({ showCompass: false }), "top-right");
        map.addControl(new ml.ScaleControl({ unit: "metric", maxWidth: 120 }), "bottom-right");
      }
      mapRef.current = map;
      detachTestHook = attachTestHook(window, E2E_MAP_KEY, map, E2E_HOOKS);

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
        m.fitBounds(DEFAULT_BOUNDS, { duration: 0 });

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
        // Tầm cả nước: biển phủ khung lùi xa nhất, đất 34 tỉnh và hai quần đảo của OCHA vẽ lên trên. Cả hai mờ dần khi
        // phóng vào Đắk Lắk (zoom 7 → 8) để nhường chỗ cho nền chi tiết.
        const fadeOut = ["interpolate", ["linear"], ["zoom"], 6.8, 1, 8, 0] as unknown as number;
        // Nền chi tiết chỉ hiện từ zoom 7: ô nền tầm xa phủ rộng ra ngoài Đắk Lắk và mang nhãn nước ngoài.
        const style = m.getStyle();
        for (const l of style.layers) {
          if ("source" in l && l.source && style.sources[l.source]?.type === "vector") m.setLayerZoomRange(l.id, 7, 24);
        }
        // Biển phủ rộng hơn khung lùi xa nhất để mép khung nhìn không lộ nền trống.
        const [[vw, vs], [ve, vn]] = [
          [VN_VIEW_BOUNDS[0][0] - 25, VN_VIEW_BOUNDS[0][1] - 15],
          [VN_VIEW_BOUNDS[1][0] + 25, VN_VIEW_BOUNDS[1][1] + 15],
        ];
        m.addSource("vn-sea", {
          type: "geojson",
          data: {
            type: "Feature",
            properties: {},
            geometry: { type: "Polygon", coordinates: [[[vw, vs], [ve, vs], [ve, vn], [vw, vn], [vw, vs]]] },
          },
        });
        m.addLayer({
          id: "vn-sea",
          type: "fill",
          source: "vn-sea",
          paint: { "fill-color": light ? TOKENS.light["map-sea"] : TOKENS.dark["map-sea"], "fill-opacity": fadeOut },
        });
        m.addSource("vn-provinces", {
          type: "geojson",
          data: VN_PROVINCES_URL,
          attribution: "Ranh tỉnh: OCHA, Cục Thống kê (CC BY-IGO 3.0)",
        });
        m.addLayer({
          id: "vn-provinces-land",
          type: "fill",
          source: "vn-provinces",
          paint: {
            "fill-color": light ? TOKENS.light["map-land"] : TOKENS.dark["map-land"],
            "fill-opacity": fadeOut,
          },
        });
        m.addLayer({
          id: "vn-provinces-line",
          type: "line",
          source: "vn-provinces",
          paint: {
            "line-color": light ? TOKENS.light["map-boundary-line"] : TOKENS.dark["map-boundary-line"],
            "line-opacity": ["interpolate", ["linear"], ["zoom"], 4, 0.25, 7, 0.16, 8, 0] as unknown as number,
            "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.5, 7, 0.9] as unknown as number,
          },
        });
        // Nhãn hai quần đảo bằng HTML (không cần phông glyph), chỉ hiện ở tầm cả nước.
        for (const [lng, lat, text] of [
          [112.25, 16.55, "Quần đảo Hoàng Sa"],
          [114.4, 9.6, "Quần đảo Trường Sa"],
        ] as const) {
          const el = document.createElement("span");
          el.className = "vn-isl-label";
          el.textContent = text;
          islandLabels.push(new ml.Marker({ element: el }).setLngLat([lng, lat]).addTo(m));
        }
        const syncIslands = () => {
          const show = m.getZoom() < 7;
          for (const mk of islandLabels) mk.getElement().dataset.show = String(show);
        };
        m.on("zoom", syncIslands);
        syncIslands();

        // Ranh 102 xã Đắk Lắk (sau sáp nhập) làm "nét mực" của sa bàn: có hình đất cả khi thiếu tệp nền.
        m.addSource("communes", {
          type: "geojson",
          data: COMMUNES_URL,
          attribution: '© <a href="https://openstreetmap.org/copyright">OpenStreetMap contributors</a>',
        });
        if (!tiles) {
          m.addLayer({
            id: "communes-land",
            type: "fill",
            source: "communes",
            paint: {
              "fill-color": light ? TOKENS.light["map-commune-land"] : TOKENS.dark["map-commune-land"],
              "fill-opacity": 1,
            },
          });
        }
        m.addLayer({
          id: "communes-line",
          type: "line",
          source: "communes",
          paint: {
            "line-color": light ? TOKENS.light["map-boundary-line"] : TOKENS.dark["map-boundary-line"],
            "line-opacity": ["interpolate", ["linear"], ["zoom"], 7, 0.08, 11, 0.18],
            "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.5, 12, 1.2],
          },
        });
        m.addSource("flood", {
          type: "geojson",
          data: empty,
          attribution: "Ngập: mô phỏng",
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
          paint: { "fill-color": ["get", "color"], "fill-opacity": 0.04 },
        });
        m.addLayer({
          id: "areas-line",
          type: "line",
          source: "areas",
          paint: live.current.deskControls
            ? { "line-color": MAP_COLORS.cream, "line-width": 2, "line-dasharray": [3, 2], "line-opacity": 1 }
            : { "line-color": ["get", "color"], "line-width": 1, "line-dasharray": [2, 3], "line-opacity": 0.4 },
        });
        m.addSource("routes", { type: "geojson", data: empty, lineMetrics: true });
        m.addLayer({
          id: "routes-glow",
          type: "line",
          source: "routes",
          layout: { "line-cap": "round" },
          paint: {
            "line-color": MAP_COLORS.route,
            "line-width": ["case", ["get", "focus"], 12, 7],
            "line-blur": 6,
            "line-opacity": ["case", ["get", "on"], 0.35, 0.08],
          },
        });
        m.addLayer({
          id: "routes",
          type: "line",
          source: "routes",
          layout: { "line-cap": "round" },
          paint: {
            "line-color": MAP_COLORS.route,
            "line-width": ["case", ["get", "focus"], 2.6, 1.6],
            "line-opacity": ["case", ["get", "on"], 0.95, 0.35],
            "line-dasharray": [1, 1.6],
          },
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
        m.addSource(HOVER_SOURCE, { type: "geojson", data: empty });
        for (const layer of incidentLayers({ detachSelected: Boolean(live.current.deskControls) })) m.addLayer(layer);
        const clickable = live.current.deskControls ? CLICKABLE_LAYERS_DETACHED : CLICKABLE_LAYERS;

        const popup: Popup = new ml.Popup({ closeButton: false, closeOnClick: false, offset: 12, maxWidth: "260px" });
        let hovered: string | null = null;
        const setHovered = (id: string | null) => {
          if (hovered === id) return;
          hovered = id;
          live.current.onHover?.(id);
        };
        m.on("mousemove", clickable, (e) => {
          if (live.current.pinMode) return;
          m.getCanvas().style.cursor = "pointer";
          const f = e.features?.[0];
          if (!f) return;
          setHovered(f.properties.cluster ? null : ((f.properties.id as string | undefined) ?? null));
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
        m.on("mouseleave", clickable, () => {
          m.getCanvas().style.cursor = "";
          setHovered(null);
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
          if (live.current.pinMode || m.queryRenderedFeatures(e.point, { layers: [...clickable, "teams"] }).length) {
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
          const f = m.queryRenderedFeatures(e.point, { layers: clickable })[0];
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
      detachTestHook();
      markerRef.current?.remove();
      markerRef.current = null;
      map?.remove();
      mapRef.current = null;
      setReady(false);
    };
    // Đổi sáng/tối thì dựng lại bản đồ; các lớp dữ liệu tự nạp lại khi "ready" bật trở lại.
  }, [light]);

  const deskControls = Boolean(props.deskControls);
  const all = useMemo(() => incidentFeatures(incidents), [incidents]);
  // Bàn trực: sự vụ đang chọn tách khỏi nguồn gom cụm (vẽ riêng ở SELECTED_SOURCE), và chỉ nó có vòng sai số.
  const features = useMemo(() => {
    if (!deskControls) return all;
    const sel = all.points.features.find((f) => f.id === selectedId);
    const radius = Number(sel?.properties?.radius_m ?? 0);
    const [lon, lat] = (sel?.geometry.coordinates ?? [0, 0]) as [number, number];
    return {
      points: { ...all.points, features: all.points.features.filter((f) => f.id !== selectedId) },
      areas: {
        type: "FeatureCollection" as const,
        features:
          sel && radius >= ESTIMATE_RING_MIN_M
            ? [{ type: "Feature" as const, geometry: circlePolygon(lon, lat, radius / 1000), properties: { id: selectedId } }]
            : [],
      },
    };
  }, [all, deskControls, selectedId]);
  const selection = useMemo(
    () =>
      deskControls
        ? { type: "FeatureCollection" as const, features: all.points.features.filter((f) => f.id === selectedId) }
        : selectedFeature(incidents, selectedId),
    [all, deskControls, incidents, selectedId],
  );
  const hoverId = props.hoverId ?? null;
  const hovering = useMemo(
    () => ({ type: "FeatureCollection" as const, features: all.points.features.filter((f) => f.id === hoverId && f.id !== selectedId) }),
    [all, hoverId, selectedId],
  );
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !deskControls) return;
    (m.getSource(HOVER_SOURCE) as GeoJSONSource | undefined)?.setData(hovering);
  }, [ready, deskControls, hovering]);
  const [legendOpen, setLegendOpen] = useState(false);
  // Thông báo nổi trên bản đồ: Bàn trực dùng nền phẳng (H-05, không kính mờ).
  const note = deskControls ? "border border-rule bg-panel" : "glass";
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

  const fitKey = (props.fitTo ?? []).map((p) => p.join(",")).join(";");
  useEffect(() => {
    const m = mapRef.current;
    const pts = props.fitTo;
    if (!ready || !m || !pts || pts.length === 0) return;
    const lons = pts.map((p) => p[0]);
    const lats = pts.map((p) => p[1]);
    m.fitBounds(
      [
        [Math.min(...lons), Math.min(...lats)],
        [Math.max(...lons), Math.max(...lats)],
      ],
      { padding: 80, maxZoom: 11.5, duration: 700 },
    );
    // fitKey đại diện cho nội dung của fitTo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, fitKey]);

  const routes = props.routes;
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource("routes") as GeoJSONSource | undefined)?.setData(routeFeatures(routes ?? []));
  }, [ready, routes]);

  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !flood) return;
    (m.getSource("flood") as GeoJSONSource | undefined)?.setData(flood as GeoJSON.FeatureCollection);
  }, [ready, flood]);

  // Vùng bị thẻ nổi che thay đổi (đổi cỡ màn hình): giữ tâm bản đồ trong phần còn nhìn thấy.
  const insetKey = `${inset.top},${inset.right},${inset.bottom},${inset.left}`;
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    const [top, right, bottom, left] = insetKey.split(",").map(Number);
    m.setPadding({ top, right, bottom, left });
  }, [ready, insetKey]);

  // Đưa sự vụ đang chọn vào khung nhìn (chỉ khi đổi lựa chọn).
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !selectedId) return;
    const inc = live.current.incidents.find((i) => i.incident_id === selectedId);
    if (inc?.location.lat != null && inc.location.lon != null && inMapArea(inc.location.lon, inc.location.lat)) {
      // Bàn trực: vị trí ước lượng thì phóng đủ gần để vòng sai số (bán kính thật) rộng khoảng 32px, tối đa mức 15.
      const f = incidentFeatures([inc]).points.features[0];
      const r = Number(f?.properties?.radius_m ?? 0);
      const ringZoom =
        live.current.deskControls && r >= ESTIMATE_RING_MIN_M
          ? Math.min(15, Math.log2((156543 * Math.cos((inc.location.lat * Math.PI) / 180) * 32) / r))
          : 0;
      const zoom = Math.max(m.getZoom(), SELECT_MIN_ZOOM, ringZoom);
      m.easeTo({ center: [inc.location.lon, inc.location.lat], zoom, duration: 450 });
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
      el.className = "size-5 rounded-full border-[3px] border-background bg-primary shadow-[var(--shadow-pin)]";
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
    <div
      className={cn(
        "map-inset relative h-full w-full bg-[var(--map-paper)] [[data-theme=light]_&]:bg-[var(--map-paper-light)]",
        deskControls && "desk-map",
        pinMode && "map-pin-mode",
      )}
      style={
        {
          "--mi-t": `${inset.top}px`,
          "--mi-r": `${inset.right}px`,
          "--mi-b": `${inset.bottom}px`,
          "--mi-l": `${inset.left}px`,
        } as React.CSSProperties
      }
    >
      {/* Không dùng absolute: CSS của MapLibre (ngoài @layer) đặt .maplibregl-map { position: relative }. */}
      <div ref={container} className="h-full w-full" aria-label="Bản đồ sự vụ" role="region" />

      <div className="pointer-events-none absolute top-[calc(var(--mi-t)+12px)] left-[calc(var(--mi-l)+12px)] z-10 flex max-w-[min(26rem,calc(100%-var(--mi-l)-var(--mi-r)-4rem))] flex-col gap-1.5">
        {pinMode && (
          <p
            role="status"
            className={cn(note, "flex items-center gap-2 rounded-full px-4 py-2 text-ui-sm font-medium text-ink")}
          >
            <CrosshairIcon className="size-4 shrink-0" aria-hidden />
            Bấm vào bản đồ để ghim vị trí{pinTarget ? ` cho sự vụ ${pinTarget}` : ""} · Esc để hủy
          </p>
        )}
        {/* Khi đang ghim, ẩn các thông báo phụ để người trực chỉ thấy một chỉ dẫn. */}
        {!pinMode && basemap && !basemap.tiles && (
          <p
            className={cn(note, "pointer-events-auto rounded-control px-3 py-2 text-xs text-ink-soft")}
          >
            Chưa có nền bản đồ offline, đang dùng ranh xã và lưới 0,1°.
          </p>
        )}
        {!pinMode && missing > 0 && (
          <p className={cn(note, "pointer-events-auto flex items-center gap-1.5 rounded-control px-3 py-2 text-xs text-review-ink")}>
            <MapPinOffIcon className="size-3.5 shrink-0" aria-hidden />
            {missing} sự vụ chưa có tọa độ, chỉ xem được ở hàng đợi.
          </p>
        )}
        {!pinMode && offMap > 0 && (
          <p className={cn(note, "pointer-events-auto flex items-center gap-1.5 rounded-control px-3 py-2 text-xs text-review-ink")}>
            <MapPinOffIcon className="size-3.5 shrink-0" aria-hidden />
            {offMap} sự vụ có tọa độ ngoài vùng bản đồ Đắk Lắk nên không hiện trên bản đồ.
            Xem ở hàng đợi, nhãn “{OUT_OF_AREA_VI}”.
          </p>
        )}
        {error && (
          <p className={cn(note, "pointer-events-auto rounded-control px-3 py-2 text-xs text-p1-ink")}>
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

      {deskControls ? (
        <>
          {legendOpen && (
            <div
              id="desk-legend"
              className="legend-pop absolute right-0 bottom-10 z-10 max-h-[calc(100%-3rem)] w-[400px] max-w-full overflow-y-auto rounded-tl-frame border-t border-l border-rule bg-panel px-5 py-4 text-xs text-ink max-[860px]:top-10 max-[860px]:bottom-auto max-[860px]:rounded-tl-none max-[860px]:rounded-bl-frame max-[860px]:border-t-0 max-[860px]:border-b"
            >
              <LegendList />
            </div>
          )}
          <div
            role="toolbar"
            aria-label="Điều khiển bản đồ"
            className={cn(
              "absolute right-0 bottom-0 z-10 flex h-10 overflow-hidden border-t border-l border-rule bg-panel text-ui-sm text-ink",
              "max-[860px]:top-0 max-[860px]:bottom-auto max-[860px]:border-t-0 max-[860px]:border-b",
              legendOpen ? "max-[860px]:rounded-bl-none" : "rounded-tl-frame max-[860px]:rounded-tl-none max-[860px]:rounded-bl-frame",
            )}
          >
            {[
              { label: "Phóng to", icon: PlusIcon, run: () => mapRef.current?.zoomIn({ duration: 250 }) },
              { label: "Thu nhỏ", icon: MinusIcon, run: () => mapRef.current?.zoomOut({ duration: 250 }) },
              {
                label: "Xem toàn vùng",
                icon: ExpandIcon,
                run: () => mapRef.current?.fitBounds(DEFAULT_BOUNDS, { padding: 24, duration: 400 }),
              },
            ].map(({ label, icon: Icon, run }) => (
              <button key={label} type="button" aria-label={label} onClick={run} className={DESK_CTL}>
                <Icon className="size-4" aria-hidden />
              </button>
            ))}
            {props.onToggleFull && (
              <button
                type="button"
                aria-pressed={Boolean(props.full)}
                onClick={props.onToggleFull}
                className={cn(DESK_CTL, "px-3.5 max-[860px]:hidden")}
              >
                {props.full ? <PanelsLeftRightIcon className="size-4" aria-hidden /> : <MaximizeIcon className="size-4" aria-hidden />}
                {props.full ? "Hiện các khối" : "Mở rộng"}
                <kbd className="font-sans text-xs font-semibold text-ink-soft">M</kbd>
              </button>
            )}
            <button
              type="button"
              aria-expanded={legendOpen}
              aria-controls="desk-legend"
              onClick={() => setLegendOpen((v) => !v)}
              className={cn(DESK_CTL, "px-3.5", legendOpen && "bg-secondary")}
            >
              Chú giải
            </button>
          </div>
        </>
      ) : (
        <>
          <button
            type="button"
            onClick={() => mapRef.current?.fitBounds(DEFAULT_BOUNDS, { padding: 24, duration: 400 })}
            className="chrome-surface absolute top-[calc(var(--mi-t)+88px)] right-[calc(var(--mi-r)+10px)] z-10 grid size-[34px] place-items-center rounded-full text-ink transition-colors hover:bg-secondary"
            aria-label="Xem toàn vùng"
          >
            <ExpandIcon className="size-4" aria-hidden />
          </button>
          <MapLegend mapBox={container} ready={ready} />
        </>
      )}
    </div>
  );
});
