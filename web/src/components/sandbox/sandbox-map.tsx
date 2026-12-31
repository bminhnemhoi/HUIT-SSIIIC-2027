"use client";

import type { GeoJSONSource, Map as MLMap, StyleSpecification } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import type { BasemapFiles } from "@/components/map/basemap";
import { TOKENS } from "@/design/tokens";
import { E2E_HOOKS } from "@/lib/config";
import type { SandboxHomes, SandboxMeta } from "@/lib/sandbox";
import { attachTestHook, E2E_MAP_KEY } from "@/lib/test-hook";
import {
  COMMUNES_SOURCE,
  DOT_LAYER,
  FLAT_LAYER,
  HOMES_SOURCE,
  HOUSES_SOURCE,
  NAMES_SOURCE,
  PICKED_LAYER,
  SOLID_LAYER,
  TERRAIN_SOURCE,
  WATER_LAYER,
  communeNames,
  dotSize,
  homeColor,
  homeFeatures,
  ringColor,
  sandboxStyle,
  solidColor,
  waterRamp,
} from "./map-style";

const COMMUNES_URL = "/geo/dak-lak-communes.geojson";
const RISE_MS = 260;
const TILT = { pitch: 58, bearing: -24 };

interface Props {
  meta: SandboxMeta;
  homes: SandboxHomes;
  stageCm: number;
  mode: "3d" | "2d";
  exaggeration: number;
  pickedId: string | null;
  /** Yêu cầu phóng tới một hộ; `key` đổi mỗi lần bấm. */
  focus: { id: string; key: number } | null;
  onPick: (id: string | null) => void;
  /** Bản đồ đã vẽ xong lượt đầu (để đo nhịp khung hình và báo với người dùng). */
  onReady: () => void;
  /** Máy không dựng được bản đồ: màn hình bỏ khung vẽ, giữ thanh trượt và bảng số. */
  onFail: () => void;
  reduced: boolean;
  /** Bảng bên che bao nhiêu điểm ảnh ở mép trái. */
  insetLeft: number;
}

async function basemapStatus(): Promise<BasemapFiles> {
  try {
    const res = await fetch("/basemap-status", { cache: "no-store" });
    const body = (await res.json()) as Partial<BasemapFiles>;
    return { tiles: Boolean(body.tiles), labels: Boolean(body.tiles && body.labels) };
  } catch {
    return { tiles: false, labels: false };
  }
}

type Bounds = [[number, number], [number, number]];

/** Khung chứa phần lớn hộ (bỏ 5% ở mỗi đầu để một hộ ở xa không đẩy lùi góc nhìn); chưa có hộ thì cả khu vực. */
function homeBounds(homes: SandboxHomes, bbox: SandboxMeta["dataset"]["bbox"]): Bounds {
  const points = homes.features.flatMap((f) => (f.geometry && f.properties.hand_cm !== null ? [f.geometry.coordinates] : []));
  if (points.length === 0) return [[bbox[0], bbox[1]], [bbox[2], bbox[3]]];
  const cut = Math.floor(points.length * 0.05);
  const span = (axis: 0 | 1) => {
    const v = points.map((p) => p[axis]).sort((a, b) => a - b);
    return [v[cut], v[v.length - 1 - cut]];
  };
  const [[w, e], [s, n]] = [span(0), span(1)];
  return [[w - 0.01, s - 0.01], [e + 0.01, n + 0.01]];
}

/** Bản đồ sa bàn: 3D và 2D là cùng một bản đồ, chỉ khác địa hình nổi, góc nghiêng và khối nhà. */
export function SandboxMap(props: Props) {
  const { meta, homes, stageCm, mode, exaggeration, pickedId, focus, reduced } = props;
  const box = useRef<HTMLDivElement>(null);
  const live = useRef(props);
  const shown = useRef(stageCm);
  const [map, setMap] = useState<MLMap | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    live.current = props;
  });

  // Dựng bản đồ một lần. Đổi mực, đổi bản vẽ hay đổi dữ liệu hộ chỉ sửa thuộc tính ở các hiệu ứng dưới.
  useEffect(() => {
    let cancelled = false;
    let made: MLMap | null = null;
    let detach = () => {};
    (async () => {
      const [ml, pm, basemaps, files] = await Promise.all([
        import("maplibre-gl"),
        import("pmtiles"),
        import("@protomaps/basemaps"),
        basemapStatus(),
      ]);
      if (cancelled || !box.current) return;
      const { meta: m, homes: h, insetLeft } = live.current;
      const narrow = insetLeft === 0;
      const [w, s, e, n] = m.dataset.bbox;
      ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
      ml.addProtocol("pmtiles", new pm.Protocol().tile);
      const style: StyleSpecification = sandboxStyle(
        files,
        window.location.origin,
        basemaps,
        getComputedStyle(box.current).fontFamily,
      );
      made = new ml.Map({
        container: box.current,
        style,
        bounds: homeBounds(h, m.dataset.bbox),
        fitBoundsOptions: { padding: { top: 48, bottom: 48, right: 48, left: insetLeft + 48 } },
        maxBounds: [[w - 0.6, s - 0.6], [e + 0.6, n + 0.6]],
        renderWorldCopies: false,
        minZoom: 7.5,
        maxZoom: 19,
        maxPitch: 75,
        attributionControl: false,
        fadeDuration: 0,
      });
      made.addControl(new ml.ScaleControl({ unit: "metric", maxWidth: 100 }), "bottom-right");
      made.addControl(new ml.AttributionControl({ compact: narrow, customAttribution: m.dataset.attribution }), "bottom-right");
      detach = attachTestHook(window, E2E_MAP_KEY, made, E2E_HOOKS);
      made.on("error", (event) => {
        // Thiếu tệp ô trên máy: báo một dòng, các con số không phụ thuộc bản đồ
        if (/^sb-/.test(String((event as { sourceId?: string }).sourceId ?? ""))) setMissing(true);
      });
      const layers = [DOT_LAYER, SOLID_LAYER, FLAT_LAYER];
      const current = made;
      current.on("click", (event) => {
        const hit = current.queryRenderedFeatures(event.point, { layers })[0];
        live.current.onPick(hit ? String(hit.properties.id) : null);
      });
      current.on("mousemove", (event) => {
        current.getCanvas().style.cursor = current.queryRenderedFeatures(event.point, { layers }).length ? "pointer" : "";
      });
      current.once("load", () => {
        if (cancelled) return;
        setMap(current);
        live.current.onReady();
        // Màn hẹp: câu ghi công thu vào nút ⓘ để không che bản đồ; bảng số vẫn in nguyên văn câu đó
        current.getContainer().querySelector(".maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
        fetch(COMMUNES_URL)
          .then((r) => r.json())
          .then((communes: GeoJSON.FeatureCollection) => {
            if (cancelled) return;
            (current.getSource(COMMUNES_SOURCE) as GeoJSONSource).setData(communes);
            (current.getSource(NAMES_SOURCE) as GeoJSONSource).setData(communeNames(communes));
          })
          .catch(() => {}); // ranh xã chỉ để dễ định hướng, thiếu cũng không sao
      });
    })().catch(() => {
      if (!cancelled) live.current.onFail();
    });
    return () => {
      cancelled = true;
      detach();
      made?.remove();
    };
  }, []);

  useEffect(() => {
    if (!map) return;
    const { dots, houses } = homeFeatures(homes);
    (map.getSource(HOMES_SOURCE) as GeoJSONSource).setData(dots);
    (map.getSource(HOUSES_SOURCE) as GeoJSONSource).setData(houses);
  }, [map, homes]);

  // Màu nhà theo mực mới ngay lập tức; mặt nước dâng tới nơi trong một phần tư giây, hoặc nhảy thẳng khi giảm chuyển động.
  const roof = meta.roof_risk_depth_cm;
  useEffect(() => {
    if (!map) return;
    const size = dotSize(stageCm);
    map.setPaintProperty(DOT_LAYER, "circle-radius", size.radius);
    map.setPaintProperty(DOT_LAYER, "circle-stroke-width", size.ring);
    map.setPaintProperty(DOT_LAYER, "circle-color", homeColor(stageCm));
    map.setPaintProperty(DOT_LAYER, "circle-stroke-color", ringColor(stageCm, roof));
    map.setPaintProperty(FLAT_LAYER, "fill-color", solidColor(stageCm, roof));
    map.setPaintProperty(SOLID_LAYER, "fill-extrusion-color", solidColor(stageCm, roof));
    const from = shown.current;
    const paint = (cm: number) => {
      shown.current = cm;
      map.setPaintProperty(WATER_LAYER, "color-relief-color", waterRamp(cm));
    };
    if (reduced || from === stageCm) {
      paint(stageCm);
      return;
    }
    let frame = 0;
    const start = performance.now();
    const step = (now: number) => {
      const k = Math.min(1, (now - start) / RISE_MS);
      paint(from + (stageCm - from) * (1 - (1 - k) ** 3));
      if (k < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [map, stageCm, roof, reduced]);

  useEffect(() => {
    if (!map) return;
    const solid = mode === "3d";
    map.setLayoutProperty(SOLID_LAYER, "visibility", solid ? "visible" : "none");
    map.setLayoutProperty(FLAT_LAYER, "visibility", solid ? "none" : "visible");
    if (solid) {
      map.dragRotate.enable();
      map.touchPitch.enable();
      map.touchZoomRotate.enableRotation();
    } else {
      map.dragRotate.disable();
      map.touchPitch.disable();
      map.touchZoomRotate.disableRotation();
    }
    map.easeTo({ ...(solid ? TILT : { pitch: 0, bearing: 0 }), duration: live.current.reduced ? 0 : 700 });
  }, [map, mode]);

  useEffect(() => {
    if (!map) return;
    map.setTerrain(mode === "3d" ? { source: TERRAIN_SOURCE, exaggeration } : null);
  }, [map, mode, exaggeration]);

  useEffect(() => {
    if (!map) return;
    map.setFilter(PICKED_LAYER, ["==", ["get", "id"], pickedId ?? ""]);
  }, [map, pickedId]);

  useEffect(() => {
    const { homes: h, reduced: still, insetLeft } = live.current;
    const at = focus && h.features.find((f) => f.properties.household_id === focus.id)?.geometry;
    if (!map || !at) return;
    const zoom = Math.max(map.getZoom(), 17);
    const offset: [number, number] = [insetLeft / 2, 0];
    if (still) map.jumpTo({ center: at.coordinates, zoom });
    else map.flyTo({ center: at.coordinates, zoom, offset, duration: 1600 });
  }, [map, focus]);

  return (
    <>
      <div
        ref={box}
        role="region"
        aria-label={mode === "3d" ? "Sa bàn nước dâng, bản 3D" : "Sa bàn nước dâng, bản 2D"}
        className="toan-canh sa-ban-nuoc size-full"
        style={{ "--ghi-cong": TOKENS.dark["map-label"] } as React.CSSProperties}
      />
      {missing && (
        <p role="status" className="absolute inset-x-4 top-4 z-10 mx-auto w-fit rounded-control bg-panel px-3 py-2 text-ui-sm text-ink shadow-float">
          Máy này thiếu tệp địa hình hoặc mặt nước; các con số vẫn đúng.
        </p>
      )}
    </>
  );
}
