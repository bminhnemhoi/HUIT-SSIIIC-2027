"use client";

import { cn } from "@/lib/utils";
import { BoxIcon, ConstructionIcon, CrosshairIcon, ExpandIcon, MapPinOffIcon, MaximizeIcon, MinusIcon, PanelsLeftRightIcon, PlusIcon } from "lucide-react";
import type { GeoJSONSource, MapGeoJSONFeature, MapLayerMouseEvent, Map as MLMap, Marker, Popup } from "maplibre-gl";
import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { TOKENS } from "@/design/tokens";
import { HOUSEHOLD_ROLES } from "@/lib/api/gd1";
import type { FloodCollection } from "@/lib/api/queries";
import {
  useHouseholdMap,
  useSilenceCells,
  useSurveySilenceCell,
  type SilenceCellProps,
} from "@/lib/api/queries-households";
import { useClosures, useCommuneRisk, useSearchArea } from "@/lib/api/queries-ban-do";
import { useLightTheme } from "@/lib/console-theme";
import { householdStateVi } from "@/lib/household-state";
import { useIdentity } from "@/lib/identity";
import type { IncidentView, Team } from "@/lib/api/types";
import { DEFAULT_BOUNDS, DEFAULT_CENTER, E2E_HOOKS, MAP_MAX_BOUNDS, MAP_MAX_ZOOM, VN_MIN_ZOOM, VN_PROVINCES_URL, VN_VIEW_BOUNDS } from "@/lib/config";
import { attachTestHook, E2E_MAP_KEY } from "@/lib/test-hook";
import { CLOSED_STATES, DEPTH_VI, PRIORITY_VI, depthVi } from "@/lib/vocab";
import { riskRejectedVi } from "@/lib/vocab-ban-do";
import type { ZoneCollection } from "@/components/map3d/flood-link";
import { type MapHit, mapClickAction, maxZoomFor, sandboxTargetOf } from "@/components/map3d/link";
import { SaBanPanel, useSaBan3D } from "@/components/map3d/sa-ban-3d";
import { SaBanDebug } from "@/components/map3d/sa-ban-debug";
import { AreaDrawLayer, type AreaDraw } from "./area-draw";
import { type BasemapFiles, basemapStyle } from "./basemap";
import {
  type LocationHintProps,
  MAP_COLORS,
  TEAM_MODES,
  circlePolygon,
  clusterIcon,
  depthLabelIcon,
  depthLabelWidth,
  graticule,
  inMapArea,
  incidentFeatures,
  locationHintVi,
  p1TagIcon,
  pinIcon,
  selectedFeature,
  teamFeatures,
  teamIcon,
} from "./geo";
import { placeFloodLabels, type Zone } from "./flood-labels";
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
  floodSourceVi,
  floodSourcesVi,
  incidentLayers,
  orderSpot,
  parseClusterImage,
  parsePinImage,
} from "./incident-layers";
import { LegendList, MapLegend, type OverlayLegend } from "./map-legend";
import { ClosureLegend, ClosureOverlay, drawnClosures, type MapFocus } from "./closure-layer";
import { RiskLegend, RiskOverlay } from "./risk-overlay";
import { RouteKeyItems } from "./route-key";
import { ROUTE_CROSS_IMAGE, ROUTE_SOURCE, type MapRoute, routeCrossIcon, routeFeatures, routeLayers } from "./route-layers";
import { SearchLegend, SearchOverlay } from "./search-overlay";
import {
  HH_ALONE_LAYER,
  HH_ALONE_SOURCE,
  HH_CLUSTER_LAYER,
  HH_CLUSTER_SOURCE,
  HH_ICON_PREFIX,
  HH_POINT_LAYER,
  HOUSEHOLD_CLUSTER,
  HOUSEHOLD_STATES,
  SILENCE_FILL_LAYER,
  SILENCE_HATCH_IMAGE,
  SILENCE_LINE_LAYER,
  SILENCE_SOURCE,
  householdClusterIcon,
  householdIcon,
  householdLayers,
  householdsNoteVi,
  parseHouseholdClusterImage,
  silenceHatch,
  silenceLayers,
  silenceSourceVi,
  splitHouseholds,
} from "./silence-layers";
import { SpotList } from "./spot-list";

/** Thứ nằm trên lớp nguy cơ: bấm trúng chúng thì không mở cửa sổ chi tiết của xã. */
const ABOVE_RISK = [
  ...CLICKABLE_LAYERS_DETACHED,
  "teams",
  HH_CLUSTER_LAYER,
  HH_POINT_LAYER,
  HH_ALONE_LAYER,
  SILENCE_FILL_LAYER,
] as const;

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
  /** Bật chế độ 3D và sa bàn (#41). Mặc định tắt: Tiến chỉ giao cho bàn trực, màn Điều động và Thẻ đội giữ như cũ. */
  sandbox3d?: boolean;
  /** Yêu cầu mở sa bàn 3D từ ngoài (nút trong phiếu sự vụ). `key` đổi mỗi lần bấm để bấm lại cùng một chỗ vẫn mở. */
  sandboxRequest?: { center: [number, number]; key: number } | null;
  /** Đang vẽ một vùng (`useAreaDraw`, F32 T045): cú bấm bản đồ đặt đỉnh, không chọn sự vụ hay mở sa bàn. */
  areaDraw?: AreaDraw | null;
  /** Có hàm này thì thanh nút bàn trực có nút mở công cụ vẽ vùng chặn đường (F23 T027). */
  onDrawClosure?: () => void;
  /** Chỗ cần nhìn khi mở công cụ vẽ vùng chặn; có thì không tự đưa bản đồ về sự vụ đang chọn. */
  focus?: MapFocus | null;
  /** Báo khi sa bàn mở hoặc đóng, để bàn trực thu hai bảng bên cho sa bàn có chỗ. */
  onSandboxActive?: (active: boolean) => void;
}

const DESK_CTL =
  "flex min-w-10 items-center justify-center gap-2 border-l border-rule transition-colors first:border-l-0 hover:bg-secondary aria-pressed:bg-secondary";

/** Vòng sai số chỉ vẽ khi vị trí là ước lượng (từ địa danh); ghim tay hoặc tọa độ đo thì không vẽ. */
const ESTIMATE_RING_MIN_M = 250;

export type { MapRoute } from "./route-layers";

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
  const builtOnce = useRef(false);
  const [basemap, setBasemap] = useState<BasemapFiles | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [spot, setSpot] = useState<Spot | null>(null);
  const spotSeq = useRef(0);

  // Hai lớp F38 trong bảng Chú giải (T037, T038): mặc định tắt và tắt thì hook không gọi API.
  const [showHouseholds, setShowHouseholds] = useState(false);
  const [showSilence, setShowSilence] = useState(false);
  const households = useHouseholdMap(showHouseholds);
  const silence = useSilenceCells(showSilence);
  const survey = useSurveySilenceCell();
  // Lớp nguy cơ theo xã (F22): chỉ ở bàn trực, mặc định bật (specs/022 FR-002). Tắt thì không đọc lại nữa.
  const [showRisk, setShowRisk] = useState(true);
  const risk = useCommuneRisk(Boolean(props.deskControls) && showRisk);
  // Vùng nên tìm trước của sự vụ đang mở (F08 T048). Phiếu sự vụ dùng cùng khóa truy vấn nên chỉ một lượt gọi.
  const [showSearch, setShowSearch] = useState(true);
  const opened = useMemo(
    () => (props.deskControls ? (incidents.find((i) => i.incident_id === selectedId) ?? null) : null),
    [props.deskControls, incidents, selectedId],
  );
  const search = useSearchArea(opened && !CLOSED_STATES.includes(opened.state) ? opened : null);
  const hasSearch = search.data?.available === true;
  // Vùng chặn đường do người vẽ (F23): hiện ở bàn trực và màn Điều động.
  const [showClosures, setShowClosures] = useState(true);
  const closures = useClosures(Boolean(props.deskControls));
  const closureCount = drawnClosures(closures.data).length;
  /** Cửa sổ chi tiết của một xã đang mở: chú thích vùng ngập khi rê chuột không được đè lên nó. */
  const detailOpen = useRef(false);
  const identity = useIdentity();
  // Trình xử lý bản đồ đăng ký một lần nên đọc vai và hàm gửi qua ref.
  const surveyRef = useRef(survey);
  const identityRef = useRef(identity);
  useEffect(() => {
    surveyRef.current = survey;
    identityRef.current = identity;
  });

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

  // Sa bàn 3D (#41). Hook cần đối tượng bản đồ ở dạng state (không phải ref) để gắn lớp khi bản đồ đã sẵn sàng.
  const [mapObj, setMapObj] = useState<MLMap | null>(null);
  const [libObj, setLibObj] = useState<typeof import("maplibre-gl") | null>(null);
  const [mode3d, setMode3d] = useState(false);
  const sandbox3d = props.sandbox3d ?? false;
  // Không bật thì truyền null: hook không gắn lớp và không nạp dữ liệu độ cao, nên các màn khác không tốn gì.
  const sandbox = useSaBan3D(sandbox3d ? mapObj : null, sandbox3d ? libObj : null, {
    sourceId: "protomaps",
    floodZones: (flood as ZoneCollection | undefined) ?? null,
  });
  const sandboxOpen = sandbox.state.status !== "tat";
  // Bản mới nhất của các hàm cho trình xử lý sự kiện bản đồ (đăng ký một lần, nên không thấy được state mới).
  const mode3dRef = useRef(false);
  const sandboxOpenRef = useRef(false);
  const floodRef = useRef<GeoJSON.Feature[]>([]);
  const closeSandboxRef = useRef(sandbox.close);
  const flySandboxRef = useRef(sandbox.open);
  const popupRef = useRef<Popup | null>(null);
  const openSandboxRef = useRef<(center: [number, number]) => void>(() => {});
  const [openReq, setOpenReq] = useState<{ center: [number, number]; n: number } | null>(null);
  const openSeq = useRef(0);
  // Trả trần thu phóng, khóa xoay và báo bàn trực hiện lại hai bảng bên. Chỉ dùng ref nên hàm ổn định.
  const releaseSandbox = useCallback(() => {
    if (sandboxOpenRef.current) return; // mở lại giữa chừng thì không trả
    const m = mapRef.current;
    if (m) {
      m.setMaxZoom(maxZoomFor(false));
      m.dragRotate.disable();
    }
    live.current.onSandboxActive?.(false);
  }, []);
  useEffect(() => {
    mode3dRef.current = mode3d;
    sandboxOpenRef.current = sandboxOpen;
    closeSandboxRef.current = sandbox.close;
    flySandboxRef.current = sandbox.open;
    openSandboxRef.current = (center) => {
      const m = mapRef.current;
      // Cùng điều kiện hook dùng để gắn lớp 3D. Chưa đủ thì không mở: nếu đã thu hai bảng bên mà sa bàn không lên thì
      // bàn trực kẹt ở chế độ thu.
      if (!m || !mapObj || !libObj) return;
      // Chuyến bay tính mức thu phóng theo trần của bản đồ, nên nâng trần trước khi mở. Bật xoay và nghiêng bằng chuột
      // (Ctrl hoặc chuột phải kéo) cho tới khi đóng; ở 2D bản đồ vẫn khóa xoay như trước.
      m.setMaxZoom(maxZoomFor(true));
      m.dragRotate.enable();
      // Báo bàn trực thu hai bảng bên TRƯỚC khi bay, rồi bay ở effect sau effect đặt vùng nhìn thấy (bên dưới). Lý do:
      // `map.setPadding` chạy `jumpTo`, mà `jumpTo` luôn dừng hoạt cảnh đang chạy. Bay trước thì khi hai bảng thu lại,
      // `setPadding` cắt chuyến bay ngay lúc mới bắt đầu và camera kẹt ở góc nhìn phẳng.
      live.current.onSandboxActive?.(true);
      // Danh sách điểm (nhóm vừa mở) và chú thích di chuột là lớp phủ của bản đồ 2D, không được còn nằm đè lên cảnh 3D.
      // Người trực thường rê chuột lên dấu rồi mới nhấn nên chú thích đã hiện sẵn; `quiet()` chỉ chặn cái mới.
      setSpot(null);
      popupRef.current?.remove();
      setOpenReq({ center, n: ++openSeq.current });
    };
  });
  // Đóng sa bàn: để chuyến bay về góc nhìn phẳng chạy hết rồi mới trả trần thu phóng, khóa xoay và hai bảng bên. Trả
  // sớm thì `setMaxZoom`/`setPadding` (đều qua `jumpTo`) cắt chuyến bay về giữa chừng. Mở lại giữa lúc đó thì hủy việc trả.
  useEffect(() => {
    if (sandboxOpen) return;
    const m = mapRef.current;
    if (m?.isMoving()) {
      m.once("moveend", releaseSandbox);
      return () => {
        m.off("moveend", releaseSandbox);
      };
    }
    releaseSandbox();
  }, [sandboxOpen, releaseSandbox]);
  // Bản đồ bị gỡ khi sa bàn đang mở (đổi cỡ cửa sổ qua mốc 1024 px thì bố cục khác, bản đồ dựng lại): cảnh mất theo,
  // nên phải báo bàn trực, nếu không hai bảng bên kẹt ở trạng thái thu và không còn nút nào để mở lại.
  useEffect(
    () => () => {
      live.current.onSandboxActive?.(false);
    },
    [],
  );
  // Bản đồ bị dựng lại (đổi sáng/tối) thì cảnh cũ không còn gắn vào đâu: đóng để bảng không treo.
  useEffect(() => {
    if (!mapObj && sandboxOpenRef.current) closeSandboxRef.current();
  }, [mapObj]);
  // Yêu cầu mở từ phiếu sự vụ. Nhớ khóa đã xử lý để bản đồ dựng lại không tự mở lại sa bàn cũ.
  const handledRequest = useRef<number | null>(null);
  const requestKey = props.sandboxRequest?.key;
  useEffect(() => {
    const req = live.current.sandboxRequest;
    if (!ready || !req || handledRequest.current === req.key) return;
    handledRequest.current = req.key;
    openSandboxRef.current(req.center);
  }, [ready, requestKey]);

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
        // Khóa xoay ở 2D. Chỉ khi sa bàn 3D mở mới bật `dragRotate` (xem openSandboxRef), và lúc đó cần kéo nghiêng được.
        dragRotate: false,
        pitchWithRotate: true,
        cooperativeGestures: false,
        // Đổi sáng/tối dựng lại bản đồ: bỏ hiệu ứng hiện dần để người trực thấy lại các điểm ngay.
        fadeDuration: builtOnce.current ? 0 : 300,
      });
      builtOnce.current = true;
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
        for (const [code, text] of Object.entries(DEPTH_VI)) {
          m.addImage(`depth:${code}`, depthLabelIcon(`Ngập ${text}`), { pixelRatio: 2 });
        }
        for (const mode of TEAM_MODES) {
          m.addImage(`team:${mode}:0`, teamIcon(mode, false), { pixelRatio: 2 });
          m.addImage(`team:${mode}:1`, teamIcon(mode, true), { pixelRatio: 2 });
        }
        m.addImage(P1_TAG_IMAGE, p1TagIcon(), { pixelRatio: 2 });
        for (const state of HOUSEHOLD_STATES) {
          m.addImage(`${HH_ICON_PREFIX}${state}`, householdIcon(state), { pixelRatio: 2 });
        }
        m.addImage(SILENCE_HATCH_IMAGE, silenceHatch(), { pixelRatio: 2 });
        // Dấu nhóm (số sự vụ hoặc số hộ) vẽ khi lần đầu cần tới, không cần phông glyph.
        m.setMissingStyleImageResolver((id) => {
          const c = parseClusterImage(id);
          if (c && !m.hasImage(id)) m.addImage(id, clusterIcon(c.count, c.top), { pixelRatio: 2 });
          const pin = parsePinImage(id);
          if (pin && !m.hasImage(id)) m.addImage(id, pinIcon(pin.key, pin.assigned), { pixelRatio: 2 });
          const hc = parseHouseholdClusterImage(id);
          if (hc !== null && !m.hasImage(id)) m.addImage(id, householdClusterIcon(hc), { pixelRatio: 2 });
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
        // Hoàng Sa, Trường Sa hiện ở mọi mức phóng: hình tỉnh ở trên mờ hết từ mức 8, hai lớp này thì không (F12 T032).
        const islands: ["==", ["get", string], boolean] = ["==", ["get", "isArchipelago"], true];
        m.addLayer({
          id: "vn-islands-land",
          type: "fill",
          source: "vn-provinces",
          filter: islands,
          paint: { "fill-color": light ? TOKENS.light["map-land"] : TOKENS.dark["map-land"], "fill-opacity": 1 },
        });
        m.addLayer({
          id: "vn-islands-line",
          type: "line",
          source: "vn-provinces",
          filter: islands,
          paint: {
            "line-color": light ? TOKENS.light["map-boundary-line"] : TOKENS.dark["map-boundary-line"],
            "line-opacity": 0.6,
            "line-width": 0.9,
          },
        });
        // Nhãn hai quần đảo bằng HTML (không cần phông glyph), hiện ở mọi mức phóng.
        for (const [lng, lat, text] of [
          [112.25, 16.55, "Quần đảo Hoàng Sa"],
          [114.4, 9.6, "Quần đảo Trường Sa"],
        ] as const) {
          const el = document.createElement("span");
          el.className = "vn-isl-label";
          el.textContent = text;
          islandLabels.push(new ml.Marker({ element: el }).setLngLat([lng, lat]).addTo(m));
        }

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
          // Đặt theo nguồn thật của các vùng ở effect nạp vùng ngập (F12 T058).
          attribution: "",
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
          paint: { "line-color": MAP_COLORS.floodLine, "line-width": 1, "line-opacity": 0.25 },
        });
        // Độ sâu ghi cạnh vùng ngập; mã lạ thì không có nhãn (chú thích khi rê chuột nói "chưa rõ độ sâu").
        m.addSource("flood-labels", { type: "geojson", data: empty });
        m.addLayer({
          id: "flood-depth",
          type: "symbol",
          source: "flood-labels",
          minzoom: 9,
          layout: { "icon-image": ["concat", "depth:", ["get", "code"]], "icon-allow-overlap": true, "icon-ignore-placement": true },
        });
        let placed = "";
        m.on("idle", () => {
          const zones: Zone[] = floodRef.current.flatMap((f, id) => {
            const code = String(f.properties?.depth_class ?? "");
            if (!(code in DEPTH_VI) || (f.geometry.type !== "Polygon" && f.geometry.type !== "MultiPolygon")) return [];
            const rings = f.geometry.type === "Polygon" ? [f.geometry.coordinates[0]] : f.geometry.coordinates.map((p) => p[0]);
            const pts = rings.flat().map(([lon, lat]) => m.project([lon, lat]));
            const [xs, ys] = [pts.map((p) => p.x), pts.map((p) => p.y)];
            const box = { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
            return [{ id, code, box, w: depthLabelWidth(`Ngập ${DEPTH_VI[code as keyof typeof DEPTH_VI]}`) }];
          });
          const taken = m.queryRenderedFeatures({ layers: [...clickable, "teams"] }).flatMap((f) => {
            if (f.geometry.type !== "Point") return [];
            const p = m.project(f.geometry.coordinates as [number, number]);
            // Nhãn P1 nhô lên góc phải trên của dấu nên chừa rộng hơn về phía đó.
            return [{ x0: p.x - 18, y0: p.y - 24, x1: p.x + 30, y1: p.y + 18 }];
          });
          const pad = m.getPadding();
          const { clientWidth: w, clientHeight: h } = m.getContainer();
          const view = { x0: pad.left ?? 0, y0: pad.top ?? 0, x1: w - (pad.right ?? 0), y1: h - (pad.bottom ?? 0) };
          const features = placeFloodLabels(zones, taken, view).map(({ code, x, y }) => {
            const at = m.unproject([x, y]);
            return { type: "Feature" as const, properties: { code }, geometry: { type: "Point" as const, coordinates: [+at.lng.toFixed(5), +at.lat.toFixed(5)] } };
          });
          // Đặt dữ liệu lại gây thêm một lượt "idle": không đổi gì thì dừng.
          const next = JSON.stringify(features);
          if (next === placed) return;
          placed = next;
          (m.getSource("flood-labels") as GeoJSONSource | undefined)?.setData({ type: "FeatureCollection", features });
        });
        m.addSource("areas", { type: "geojson", data: empty });
        m.addLayer({
          id: "areas-fill",
          type: "fill",
          source: "areas",
          // Sự vụ chưa xếp mức không có màu riêng: thiếu màu thì lấy màu "chưa rõ", không để thành đen.
          paint: { "fill-color": ["coalesce", ["get", "color"], MAP_COLORS.none], "fill-opacity": 0.04 },
        });
        m.addLayer({
          id: "areas-line",
          type: "line",
          source: "areas",
          paint: live.current.deskControls
            ? { "line-color": light ? MAP_COLORS.ink : MAP_COLORS.cream, "line-width": 2, "line-dasharray": [3, 2], "line-opacity": 1 }
            : { "line-color": ["get", "color"], "line-width": 1, "line-dasharray": [2, 3], "line-opacity": 0.4 },
        });
        m.addImage(ROUTE_CROSS_IMAGE, routeCrossIcon(), { pixelRatio: 2 });
        m.addSource(ROUTE_SOURCE, { type: "geojson", data: empty });
        for (const layer of routeLayers()) m.addLayer(layer);
        // Hai lớp F38 (T037, T038) nằm dưới điểm sự vụ và dưới đội, mặc định ẩn; tắt thì không có dữ liệu.
        m.addSource(SILENCE_SOURCE, { type: "geojson", data: empty });
        for (const layer of silenceLayers()) m.addLayer(layer);
        m.addSource(HH_CLUSTER_SOURCE, { type: "geojson", data: empty, ...HOUSEHOLD_CLUSTER });
        m.addSource(HH_ALONE_SOURCE, { type: "geojson", data: empty });
        for (const layer of householdLayers()) m.addLayer(layer);
        for (const id of [SILENCE_FILL_LAYER, SILENCE_LINE_LAYER, HH_CLUSTER_LAYER, HH_POINT_LAYER, HH_ALONE_LAYER]) {
          m.setLayoutProperty(id, "visibility", "none");
        }
        m.addSource("teams", { type: "geojson", data: empty });
        m.addLayer({
          id: "teams",
          type: "symbol",
          source: "teams",
          layout: {
            "icon-image": ["concat", "team:", ["get", "mode"], ":", ["case", ["get", "busy"], "1", "0"]],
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
        // Ô vùng im lặng có nút bấm nên cần ô riêng: ô chú thích rê chuột ở trên đổi nội dung theo con trỏ.
        const surveyPopup: Popup = new ml.Popup({ closeButton: false, closeOnClick: true, offset: 12, maxWidth: "280px" });
        let hovered: string | null = null;
        const setHovered = (id: string | null) => {
          if (hovered === id) return;
          hovered = id;
          live.current.onHover?.(id);
        };
        popupRef.current = popup;
        // Sa bàn 3D mở thì các đối tượng 2D nằm dưới cảnh 3D: không hiện chú thích hay con trỏ "bấm được" cho thứ người
        // trực không còn thấy.
        const quiet = () => {
          if (live.current.areaDraw) {
            popup.remove(); // Đang vẽ vùng: con trỏ và cú bấm là của công cụ vẽ.
            return true;
          }
          if (!sandboxOpenRef.current) return false;
          popup.remove();
          m.getCanvas().style.cursor = "";
          return true;
        };
        m.on("mousemove", clickable, (e) => {
          if (live.current.pinMode || quiet()) return;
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
          if (live.current.pinMode || quiet()) return;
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
          if (live.current.pinMode || quiet() || m.queryRenderedFeatures(e.point, { layers: [...clickable, "teams"] }).length) {
            return;
          }
          if (detailOpen.current) return;
          const f = e.features?.[0];
          if (!f) return;
          const p = f.properties as { depth_class: string; source?: unknown };
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          // T058: nguồn ghi theo từng vùng, không gộp mọi vùng vào một nhãn.
          el.textContent = `Vùng ngập · ${depthVi(p.depth_class)} · ${floodSourceVi(p.source)}`;
          popup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        });
        m.on("mouseleave", "flood-fill", () => popup.remove());

        // Hộ dân: rê chuột xem mã hộ, thôn, trạng thái và số người; không tên, không số điện thoại.
        const householdHover = (e: MapLayerMouseEvent) => {
          if (live.current.pinMode || quiet()) return;
          if (m.queryRenderedFeatures(e.point, { layers: clickable }).length) return;
          const f = e.features?.[0];
          const p = f?.properties as
            | { household_id?: string; thon?: string; state?: string; members?: number; cannot_self_move?: boolean; outside_image?: boolean }
            | undefined;
          if (!p?.household_id) return;
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          const strong = document.createElement("strong");
          strong.textContent = `Hộ ${p.household_id} · ${p.thon ?? "chưa rõ thôn"}`;
          el.appendChild(strong);
          const state = document.createElement("div");
          state.textContent = `${householdStateVi(String(p.state ?? ""))} · ${Number(p.members ?? 0)} người${
            p.cannot_self_move ? " · không tự di chuyển được" : ""
          }`;
          el.appendChild(state);
          if (p.outside_image) {
            const unseen = document.createElement("div");
            unseen.textContent = "Ngoài ảnh vệ tinh, chưa biết có ngập";
            el.appendChild(unseen);
          }
          popup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        };
        m.on("mousemove", HH_POINT_LAYER, householdHover);
        m.on("mousemove", HH_ALONE_LAYER, householdHover);
        m.on("mouseleave", HH_POINT_LAYER, () => popup.remove());
        m.on("mouseleave", HH_ALONE_LAYER, () => popup.remove());

        // Ô vùng im lặng: bấm ô hiện nút "Đề nghị khảo sát vùng"; chỉ gửi khi người trực bấm nút.
        m.on("click", SILENCE_FILL_LAYER, (e) => {
          if (live.current.pinMode || quiet()) return;
          // Điểm sự vụ, đội hay hộ nằm trên ô thì bấm thuộc về lớp trên.
          if (
            m.queryRenderedFeatures(e.point, {
              layers: [...clickable, "teams", HH_CLUSTER_LAYER, HH_POINT_LAYER, HH_ALONE_LAYER],
            }).length
          ) {
            return;
          }
          const f = e.features?.[0];
          const p = f?.properties as SilenceCellProps | undefined;
          if (!p) return;
          const el = document.createElement("div");
          el.className = "text-xs text-ink";
          const strong = document.createElement("strong");
          strong.textContent = `Vùng im lặng · ${Number(p.buildings_in_flood)} nhà trong vùng ngập`;
          el.appendChild(strong);
          const meta = document.createElement("div");
          meta.textContent = `${Number(p.located_messages)} tin có vị trí trong ${Number(p.window_hours)} giờ · nguồn số nhà: ${silenceSourceVi(
            p.buildings_source,
          )}`;
          el.appendChild(meta);
          if (p.open_check_incident_id) {
            const note = document.createElement("div");
            note.className = "mt-1 text-ink-soft";
            note.textContent = "Đã có sự vụ khảo sát vùng đang mở.";
            el.appendChild(note);
          } else if (HOUSEHOLD_ROLES.includes(identityRef.current.role)) {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className =
              "mt-2 inline-flex h-10 items-center rounded-control bg-secondary px-3 font-semibold text-ink transition-colors hover:bg-select focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring";
            btn.textContent = "Đề nghị khảo sát vùng";
            btn.addEventListener("click", () => {
              surveyPopup.remove();
              const cellId = String(p.cell_id);
              surveyRef.current.mutate(cellId, {
                onSuccess: (r) =>
                  r.created ? toast.success("Đã đề nghị khảo sát vùng") : toast.success("Vùng đã có sự vụ khảo sát"),
                onError: (err) =>
                  toast.error("Không gửi được đề nghị khảo sát", {
                    description: err instanceof Error ? err.message : "",
                  }),
              });
            });
            el.appendChild(btn);
          }
          popup.remove();
          surveyPopup.setLngLat(e.lngLat).setDOMContent(el).addTo(m);
        });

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
          if (live.current.areaDraw) return;
          const pinMode = live.current.pinMode;
          const f = pinMode ? undefined : m.queryRenderedFeatures(e.point, { layers: clickable })[0];
          // Một đối tượng không phải nhóm mà cũng không có mã sự vụ thì bỏ qua, như trước.
          if (f && !f.properties.cluster && !f.properties.id) return;
          const hit: MapHit = !f ? null : f.properties.cluster ? { kind: "cluster" } : { kind: "incident", id: String(f.properties.id) };
          const action = mapClickAction({ pinMode, mode3d: mode3dRef.current, sandboxOpen: sandboxOpenRef.current, hit });
          switch (action.kind) {
            case "pick":
              live.current.onPick([Number(e.lngLat.lng.toFixed(6)), Number(e.lngLat.lat.toFixed(6))]);
              return;
            case "ignore":
              return;
            case "close_spot":
              setSpot(null);
              return;
            case "open_cluster":
              if (f) void openCluster(f);
              return;
            case "open_sandbox_at_cluster":
              if (f) {
                setSpot(null);
                openSandboxRef.current((f.geometry as GeoJSON.Point).coordinates as [number, number]);
              }
              return;
            case "select": {
              live.current.onSelect(action.id);
              if (!action.openSandbox) return;
              const inc = live.current.incidents.find((i) => i.incident_id === action.id);
              const target = inc ? sandboxTargetOf(inc.location) : null;
              if (target?.ok) {
                setSpot(null);
                openSandboxRef.current(target.center);
              }
              return;
            }
            case "open_sandbox_here":
              setSpot(null);
              openSandboxRef.current([e.lngLat.lng, e.lngLat.lat]);
              return;
          }
        });
        setReady(true);
        setMapObj(m);
        setLibObj(ml);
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
      popupRef.current = null;
      setReady(false);
      setMapObj(null);
      setLibObj(null);
    };
    // Đổi sáng/tối thì dựng lại bản đồ; các lớp dữ liệu tự nạp lại khi "ready" bật trở lại.
  }, [light]);

  const deskControls = Boolean(props.deskControls);
  const floodSource = useMemo(() => floodSourcesVi(flood), [flood]);
  // Không có tệp lớp thì chú giải không có mục này, và cũng không phải lỗi.
  const hasRisk = risk.isError || (risk.data !== undefined && risk.data.layer.status !== "khong_co");
  const riskBusy = useCallback(
    () => live.current.pinMode || Boolean(live.current.areaDraw) || mode3dRef.current || sandboxOpenRef.current,
    [],
  );
  const onRiskDetail = useCallback((open: boolean) => {
    detailOpen.current = open;
    if (open) popupRef.current?.remove();
  }, []);
  const all = useMemo(() => incidentFeatures(incidents), [incidents]);
  // Bàn trực: sự vụ đang chọn tách khỏi nguồn gom cụm (vẽ riêng ở SELECTED_SOURCE), và chỉ nó có vòng sai số.
  // Gom cụm lại 2 000 điểm tốn thời gian: bấm J/K liên tiếp thì chờ người trực dừng rồi mới tách sự vụ ra khỏi cụm.
  // Vòng chọn và vòng sai số vẫn theo `selectedId` ngay.
  const [splitId, setSplitId] = useState(selectedId);
  useEffect(() => {
    const timer = setTimeout(() => setSplitId(selectedId), 250);
    return () => clearTimeout(timer);
  }, [selectedId]);
  const points = useMemo(
    () => (deskControls ? { ...all.points, features: all.points.features.filter((f) => f.id !== splitId) } : all.points),
    [all, deskControls, splitId],
  );
  const areas = useMemo(() => {
    if (!deskControls) return all.areas;
    const sel = all.points.features.find((f) => f.id === selectedId);
    const radius = Number(sel?.properties?.radius_m ?? 0);
    const [lon, lat] = (sel?.geometry.coordinates ?? [0, 0]) as [number, number];
    return {
      type: "FeatureCollection" as const,
      features:
        sel && radius >= ESTIMATE_RING_MIN_M
          ? [{ type: "Feature" as const, geometry: circlePolygon(lon, lat, radius / 1000), properties: { id: selectedId } }]
          : [],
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
  // Thiếu tọa độ, hoặc tọa độ ngoài khung khóa của bản đồ: không vẽ được, nên phải báo thay vì lặng lẽ giấu đi (F12 T038).
  const unplaced = useMemo(
    () =>
      incidents.filter(({ location: l }) => l.lat == null || l.lon == null || !inMapArea(l.lon, l.lat)).length,
    [incidents],
  );

  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource(INCIDENT_SOURCE) as GeoJSONSource | undefined)?.setData(points);
  }, [ready, points]);
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    (m.getSource("areas") as GeoJSONSource | undefined)?.setData(areas);
  }, [ready, areas]);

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
    floodRef.current = (flood as GeoJSON.FeatureCollection).features;
    const src = m.getSource("flood") as GeoJSONSource | undefined;
    if (!src) return;
    // Dòng nguồn đọc lại `attribution` mỗi khi nguồn nạp dữ liệu, nên đặt trước `setData`.
    src.attribution = floodSource ? `Ngập: ${floodSource}` : "";
    src.setData(flood as GeoJSON.FeatureCollection);
  }, [ready, flood, floodSource]);

  // Tầng hộ (T037): hộ mất liên lạc có người không tự di chuyển được đi nguồn riêng, không gom cụm.
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    const { cluster, alone } =
      showHouseholds && households.data
        ? splitHouseholds(households.data.features)
        : { cluster: [], alone: [] };
    (m.getSource(HH_CLUSTER_SOURCE) as GeoJSONSource | undefined)?.setData({
      type: "FeatureCollection",
      features: cluster,
    });
    (m.getSource(HH_ALONE_SOURCE) as GeoJSONSource | undefined)?.setData({
      type: "FeatureCollection",
      features: alone,
    });
    const visibility = showHouseholds ? "visible" : "none";
    for (const id of [HH_CLUSTER_LAYER, HH_POINT_LAYER, HH_ALONE_LAYER]) m.setLayoutProperty(id, "visibility", visibility);
  }, [ready, showHouseholds, households.data]);

  // Tầng vùng im lặng (T038): chỉ vẽ ô thật sự im lặng; tắt lớp thì xoá dữ liệu.
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    const features = showSilence && silence.data ? silence.data.features.filter((f) => f.properties.is_silent) : [];
    (m.getSource(SILENCE_SOURCE) as GeoJSONSource | undefined)?.setData({ type: "FeatureCollection", features });
    const visibility = showSilence ? "visible" : "none";
    for (const id of [SILENCE_FILL_LAYER, SILENCE_LINE_LAYER]) m.setLayoutProperty(id, "visibility", visibility);
  }, [ready, showSilence, silence.data]);

  // Vùng bị thẻ nổi che thay đổi (đổi cỡ màn hình): giữ tâm bản đồ trong phần còn nhìn thấy.
  const insetKey = `${inset.top},${inset.right},${inset.bottom},${inset.left}`;
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m) return;
    const [top, right, bottom, left] = insetKey.split(",").map(Number);
    m.setPadding({ top, right, bottom, left });
  }, [ready, insetKey]);
  // Bay tới điểm sa bàn. PHẢI khai báo sau effect `insetKey` ở trên: cùng một lần cập nhật, `setPadding` chạy trước
  // (nó dừng hoạt cảnh), rồi mới bắt đầu chuyến bay.
  const flightStartedRef = useRef(false);
  useEffect(() => {
    if (!openReq) return;
    // Hook không mở được (lớp 3D chưa gắn) thì trả lại hai bảng bên và trần thu phóng ngay, không để bàn trực kẹt.
    if (!flySandboxRef.current(openReq.center)) {
      releaseSandbox();
      return;
    }
    flightStartedRef.current = true;
  }, [openReq, releaseSandbox]);

  // Đưa sự vụ đang chọn vào khung nhìn (chỉ khi đổi lựa chọn).
  useEffect(() => {
    const m = mapRef.current;
    if (!ready || !m || !selectedId) return;
    // Đang vẽ vùng, hoặc vừa mở từ liên kết tới một điểm: camera là của người đang vẽ.
    if (live.current.areaDraw || live.current.focus) return;
    // Sa bàn đang bay tới hoặc đang mở thì camera là của sa bàn: easeTo ở đây sẽ đè lên chuyến bay nghiêng 55° của nó.
    // `sandboxOpenRef` chỉ đúng từ lần kết xuất sau; còn nhấn một sự vụ ở chế độ 3D vừa chọn vừa mở sa bàn trong CÙNG
    // một lần cập nhật, ngay sau effect bay ở trên, nên cần thêm cờ `flightStartedRef` cho đúng lần đó.
    if (sandboxOpenRef.current || flightStartedRef.current) return;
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
  // Gỡ cờ sau mỗi lần cập nhật. PHẢI khai báo sau hai effect trên để cờ chỉ có hiệu lực trong đúng lần mở sa bàn.
  useEffect(() => {
    flightStartedRef.current = false;
  });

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
      el.className = "size-5 rounded-full border-3 border-background bg-primary shadow-[var(--shadow-pin)]";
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

  // Hai lớp F38: chú giải nói rõ đang bật/tắt, số hộ hoặc số ô và nguồn dữ liệu. Vai không có quyền xem hộ thì không
  // hiện mục này (máy chủ vẫn chặn thật).
  const silentCount = (silence.data?.features ?? []).filter((f) => f.properties.is_silent).length;
  const errorText = (err: unknown) => (err instanceof Error ? err.message : "Không tải được lớp dữ liệu");
  const overlay: OverlayLegend | undefined = HOUSEHOLD_ROLES.includes(identity.role)
    ? {
        households: showHouseholds,
        silence: showSilence,
        onToggleHouseholds: setShowHouseholds,
        onToggleSilence: setShowSilence,
        householdsNote: !showHouseholds
          ? "Đang tắt"
          : households.isPending
            ? "Đang tải…"
            : households.isError
              ? errorText(households.error)
              : householdsNoteVi(households.data?.features ?? []),
        silenceNote: !showSilence
          ? "Đang tắt"
          : silence.isPending
            ? "Đang tải…"
            : silence.isError
              ? errorText(silence.error)
              : `${silentCount} ô im lặng · nguồn số nhà: ${silenceSourceVi(silence.data?.buildings_source ?? "tong_hop")}`,
      }
    : undefined;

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

      <div
        className={cn(
          "pointer-events-none absolute top-[calc(var(--mi-t)+12px)] left-[calc(var(--mi-l)+12px)] z-10 flex max-w-[min(26rem,calc(100%-var(--mi-l)-var(--mi-r)-4rem))] flex-col gap-1.5",
          // Màn hẹp: góc trên là dòng nguồn bản đồ, nên chỉ dẫn nằm ngay trên tấm hàng đợi.
          deskControls && "max-[860px]:top-auto max-[860px]:bottom-[calc(var(--mi-b)+12px)]",
        )}
      >
        {pinMode && (
          <p
            role="status"
            className={cn(note, "flex items-center gap-2 rounded-full px-4 py-2 text-ui-sm font-medium text-ink")}
          >
            <CrosshairIcon className="size-4 shrink-0" aria-hidden />
            Bấm vào bản đồ để ghim vị trí{pinTarget ? ` cho sự vụ ${pinTarget}` : ""} · Esc để hủy
          </p>
        )}
        {mode3d && !sandboxOpen && !pinMode && (
          <p
            role="status"
            className="glass flex items-center gap-2 rounded-full px-4 py-2 text-ui-sm font-medium text-ink"
          >
            <BoxIcon className="size-4 shrink-0" aria-hidden />
            Chế độ 3D: bấm một sự vụ hoặc một điểm trên bản đồ để mở sa bàn
          </p>
        )}
        {/* Khi đang ghim hoặc xem sa bàn, ẩn các thông báo phụ để người trực chỉ thấy một chỉ dẫn. */}
        {!pinMode && !sandboxOpen && basemap && !basemap.tiles && (
          <p
            className={cn(note, "pointer-events-auto rounded-control px-3 py-2 text-xs text-ink-soft")}
          >
            Chưa có nền bản đồ offline, đang dùng ranh xã và lưới 0,1°.
          </p>
        )}
        {!pinMode && !sandboxOpen && unplaced > 0 && (
          <p className={cn(note, "pointer-events-auto flex items-center gap-1.5 rounded-control px-3 py-2 text-xs text-review-ink")}>
            <MapPinOffIcon className="size-3.5 shrink-0" aria-hidden />
            {unplaced} sự vụ chưa có vị trí dùng được, chỉ xem ở hàng đợi.
          </p>
        )}
        {!pinMode && !sandboxOpen && risk.data?.layer.status === "tu_choi" && (
          <p className={cn(note, "pointer-events-auto rounded-control px-3 py-2 text-xs text-ink")}>
            {riskRejectedVi(risk.data.layer)}
          </p>
        )}
        {error && (
          <p className={cn(note, "pointer-events-auto rounded-control px-3 py-2 text-xs text-p1-ink")}>
            Lỗi bản đồ: {error}
          </p>
        )}
      </div>

      {deskControls && (
        <RiskOverlay
          map={mapObj}
          lib={libObj}
          data={risk.data}
          on={showRisk}
          covered={ABOVE_RISK}
          busy={riskBusy}
          onDetail={onRiskDetail}
        />
      )}
      {deskControls && <SearchOverlay map={mapObj} area={search.data} on={showSearch} light={light} />}
      {deskControls && (
        <ClosureOverlay map={mapObj} lib={libObj} data={closures.data} on={showClosures} light={light} focus={props.focus ?? null} />
      )}
      {props.areaDraw && <AreaDrawLayer map={mapObj} lib={libObj} draw={props.areaDraw} />}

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
              // Khối chi tiết đang mở ở bên phải thì chú giải đứng cạnh nó, không chui xuống dưới (mất công tắc lớp).
              style={inset.right > 100 ? { right: inset.right } : undefined}
              className="legend-pop absolute right-0 bottom-10 z-10 max-h-[calc(100%-3rem)] w-[400px] max-w-full overflow-y-auto rounded-tl-frame border-t border-l border-rule bg-panel px-5 py-4 text-xs text-ink shadow-float max-[860px]:top-10 max-[860px]:bottom-auto max-[860px]:rounded-tl-none max-[860px]:rounded-bl-frame max-[860px]:border-t-0 max-[860px]:border-b"
            >
              <LegendList
                overlay={overlay}
                floodSource={floodSource}
                layers={
                  (hasRisk || hasSearch || closureCount > 0 || Boolean(routes?.length)) && (
                    <>
                      {routes && routes.length > 0 && (
                        <li className="px-2 py-1">
                          <p className="mb-1 font-semibold">Tuyến của phương án</p>
                          <ul className="space-y-1">
                            <RouteKeyItems routes={routes} />
                          </ul>
                        </li>
                      )}
                      {closureCount > 0 && <ClosureLegend count={closureCount} on={showClosures} onToggle={setShowClosures} />}
                      {hasSearch && <SearchLegend on={showSearch} onToggle={setShowSearch} />}
                      {hasRisk && (
                        <RiskLegend data={risk.data} failed={risk.isError} on={showRisk} onToggle={setShowRisk} />
                      )}
                    </>
                  )
                }
              />
            </div>
          )}
          <div
            role="toolbar"
            aria-label="Điều khiển bản đồ"
            className={cn(
              "absolute right-0 bottom-0 z-10 flex h-10 overflow-hidden border-t border-l border-rule bg-panel text-ui-sm text-ink shadow-float",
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
            {sandbox3d && (
              <button
                type="button"
                aria-pressed={mode3d}
                aria-label={mode3d ? "Tắt chế độ 3D" : "Bật chế độ 3D: bấm bản đồ để mở sa bàn"}
                onClick={() => {
                  if (mode3d && sandboxOpen) sandbox.close();
                  setMode3d((v) => !v);
                }}
                className={cn(DESK_CTL, "px-3", mode3d && "font-semibold text-primary")}
              >
                <BoxIcon className="size-4" aria-hidden /> 3D
              </button>
            )}
            {props.onDrawClosure && !sandboxOpen && (
              <button
                type="button"
                aria-pressed={Boolean(props.areaDraw)}
                aria-label="Vẽ vùng chặn đường"
                onClick={props.onDrawClosure}
                className={cn(DESK_CTL, "px-3", props.areaDraw && "font-semibold")}
              >
                <ConstructionIcon className="size-4" aria-hidden /> <span className="max-[860px]:hidden">Chặn đường</span>
              </button>
            )}
            {props.onToggleFull && !sandboxOpen && (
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
          <MapLegend mapBox={container} ready={ready} overlay={overlay} floodSource={floodSource} />
        </>
      )}

      {sandboxOpen && (
        <div className="pointer-events-none absolute top-[calc(var(--mi-t)+12px)] left-[calc(var(--mi-l)+12px)] z-20 max-h-[calc(100%-var(--mi-t)-var(--mi-b)-24px)] overflow-y-auto">
          <SaBanPanel
            state={sandbox.state}
            onChangeKind={sandbox.changeKind}
            onChangeHazard={sandbox.changeHazard}
            onChangeEvent={sandbox.changeEvent}
            onClose={sandbox.close}
            className="pointer-events-auto"
          />
        </div>
      )}
      <SaBanDebug read={sandbox.readDebug} />
    </div>
  );
});
