"use client";

import type { GeoJSONSource, Map as MLMap, MapLayerMouseEvent, Popup } from "maplibre-gl";
import { useEffect, useRef } from "react";
import type { CommuneRiskCollection } from "@/lib/api/queries-ban-do";
import {
  RISK_BANDS,
  RISK_BAND_VI,
  RISK_BY_CENTRE_VI,
  RISK_COMPUTED_VI,
  RISK_ILLUSTRATIVE_VI,
  RISK_TITLE_VI,
  riskExpiredVi,
  riskRejectedVi,
} from "@/lib/vocab-ban-do";
import { LayerSwitch } from "./layer-switch";
import { beneath, mapAlive, removeOverlay } from "./map-overlay";
import {
  RISK_CLICK_LAYERS,
  RISK_COLOR,
  RISK_FILL_LAYER,
  RISK_LAYERS,
  RISK_LINE_LAYER,
  RISK_OPACITY,
  RISK_POINT_LAYER,
  RISK_SOURCE,
  readRiskProps,
  riskAttribution,
  riskDetail,
  riskLayers,
  riskPaint,
  riskPopup,
} from "./risk-layer";

/**
 * Vẽ lớp nguy cơ theo xã vào bản đồ bàn trực (F22 T008, T023, T025), dưới vùng ngập, đội và sự vụ. Bấm một xã mở cửa sổ
 * chi tiết, trừ khi cú bấm trúng thứ nằm trên (`covered`) hoặc bản đồ đang bận việc khác (`busy`).
 */
export function RiskOverlay({
  map,
  lib,
  data,
  on,
  covered,
  busy,
  onDetail,
}: {
  map: MLMap | null;
  lib: typeof import("maplibre-gl") | null;
  data: CommuneRiskCollection | undefined;
  on: boolean;
  /** Các lớp nằm trên: trúng chúng thì cú bấm không phải của lớp này. */
  covered: readonly string[];
  busy: () => boolean;
  /** Báo cửa sổ chi tiết mở hoặc đóng, để chú thích rê chuột không đè lên. */
  onDetail: (open: boolean) => void;
}) {
  const live = useRef({ data, on, covered, busy, onDetail });
  useEffect(() => {
    live.current = { data, on, covered, busy, onDetail };
  });
  const popup = useRef<Popup | null>(null);
  const kind = data?.layer.status === "ok" ? (data.layer.kind ?? "minh_hoa") : null;

  useEffect(() => {
    if (!mapAlive(map) || !lib || !kind) return;
    map.addSource(RISK_SOURCE, {
      type: "geojson",
      data: { type: "FeatureCollection", features: [] },
      attribution: riskAttribution(kind),
    });
    const above = beneath(map, "flood-fill");
    for (const layer of riskLayers(true)) map.addLayer(layer, above);

    const onClick = (e: MapLayerMouseEvent) => {
      const { data: current, busy: isBusy, covered: top, onDetail: report } = live.current;
      if (!current || isBusy()) return;
      if (map.queryRenderedFeatures(e.point, { layers: top.filter((id) => map.getLayer(id)) }).length) return;
      const raw = e.features?.[0]?.properties;
      if (!raw) return;
      popup.current?.remove();
      const next = new lib.Popup({ closeButton: false, closeOnClick: true, offset: 8, maxWidth: "320px" })
        .setLngLat(e.lngLat)
        .setDOMContent(riskPopup(riskDetail(readRiskProps(raw), current.layer)))
        .addTo(map);
      next.on("close", () => {
        if (popup.current !== next) return;
        popup.current = null;
        live.current.onDetail(false);
      });
      popup.current = next;
      report(true);
    };
    for (const id of RISK_CLICK_LAYERS) map.on("click", id, onClick);
    return () => {
      for (const id of RISK_CLICK_LAYERS) map.off("click", id, onClick);
      popup.current?.remove();
      removeOverlay(map, RISK_LAYERS, [RISK_SOURCE]);
    };
  }, [map, lib, kind]);

  useEffect(() => {
    if (!mapAlive(map) || !kind || !map.getSource(RISK_SOURCE)) return;
    const features = on && data ? data.features : [];
    (map.getSource(RISK_SOURCE) as GeoJSONSource).setData({ type: "FeatureCollection", features });
    const paint = riskPaint(data?.layer.in_validity !== false);
    map.setPaintProperty(RISK_FILL_LAYER, "fill-opacity", paint.fill);
    map.setPaintProperty(RISK_LINE_LAYER, "line-opacity", paint.line);
    map.setPaintProperty(RISK_POINT_LAYER, "circle-opacity", paint.point);
    for (const id of RISK_LAYERS) map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
    if (!on) popup.current?.remove();
  }, [map, lib, kind, data, on]);

  return null;
}

/** Mục của lớp nguy cơ trong bảng Chú giải (F22 T009): công tắc, thang bậc, hạn dữ liệu, hoặc lý do lớp bị từ chối. */
export function RiskLegend({
  data,
  failed,
  on,
  onToggle,
}: {
  data: CommuneRiskCollection | undefined;
  failed: boolean;
  on: boolean;
  onToggle: (on: boolean) => void;
}) {
  const layer = data?.layer;
  if (failed && !data) return <li className="px-2 py-1 text-ink-soft">Không tải được lớp nguy cơ theo xã.</li>;
  // Không có tệp lớp: không vẽ gì và cũng không báo lỗi (contracts/commune-risk-api.md).
  if (!layer || layer.status === "khong_co") return null;
  if (layer.status === "tu_choi") return <li className="px-2 py-1">{riskRejectedVi(layer)}</li>;
  const noData = data.features.some((f) => f.properties.band === "chua_co_du_lieu");
  return (
    <>
      <LayerSwitch
        label={RISK_TITLE_VI}
        on={on}
        note={layer.kind === "da_tinh" ? RISK_COMPUTED_VI : RISK_ILLUSTRATIVE_VI}
        onChange={onToggle}
      >
        <span
          className="size-4 shrink-0 border"
          style={{ borderColor: RISK_COLOR, background: swatch(RISK_OPACITY.cao) }}
          aria-hidden
        />
      </LayerSwitch>
      {on && (
        <li className="space-y-2 px-2 pb-1">
          <ul className="flex flex-wrap gap-x-4 gap-y-1" aria-label="Bậc nguy cơ">
            {RISK_BANDS.map((band) => (
              <li key={band} className="flex items-center gap-2">
                <span
                  className="size-4 shrink-0 border"
                  style={{ borderColor: RISK_COLOR, background: swatch(RISK_OPACITY[band]) }}
                  aria-hidden
                />
                {RISK_BAND_VI[band]}
              </li>
            ))}
            {noData && (
              <li className="flex items-center gap-2">
                <span className="size-4 shrink-0 border border-dashed border-ink-soft" aria-hidden />
                {RISK_BAND_VI.chua_co_du_lieu}
              </li>
            )}
          </ul>
          {layer.in_validity === false && <p>{riskExpiredVi(layer)}</p>}
          {layer.geometry === "tam_xa" && <p>{RISK_BY_CENTRE_VI}</p>}
          <p className="text-ink-soft">Bấm một xã để xem chi tiết.</p>
        </li>
      )}
    </>
  );
}

const swatch = (opacity: number) => `color-mix(in srgb, ${RISK_COLOR} ${Math.round(opacity * 100)}%, transparent)`;
