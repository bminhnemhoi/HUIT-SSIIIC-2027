"use client";

/**
 * Trang xem thử sa bàn 3D: bản đồ nền tối giản (lưới tọa độ, không cần tệp nền) để kiểm hoạt cảnh, ánh sáng, bảng
 * điều khiển và nút Đổi kiểu. Không có dữ liệu nhà nên kiểu mặc định ghi "chưa đủ dữ liệu", đúng như bản đồ thật khi trống.
 */
import { MousePointerClickIcon } from "lucide-react";
import type { Map as MLMap } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { MAP_COLORS, graticule } from "@/components/map/geo";
import { api } from "@/lib/api/client";
import { MAP_MAX_BOUNDS } from "@/lib/config";
import type { ZoneCollection } from "./flood-link";
import { parseCenterParam } from "./preview-params";
import { SaBanPanel, useSaBan3D } from "./sa-ban-3d";
import { SaBanDebug } from "./sa-ban-debug";

/** Trung tâm Buôn Ma Thuột. */
const PREVIEW_CENTER: [number, number] = [108.0383, 12.6667];

export function SaBanPreview() {
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<MLMap | null>(null);
  const [lib, setLib] = useState<typeof import("maplibre-gl") | null>(null);
  const [zones, setZones] = useState<ZoneCollection | null>(null);

  // Lớp vùng ngập tham chiếu từ máy chủ; không có máy chủ thì sa bàn vẫn chạy, chỉ là không tự đặt mực nước.
  useEffect(() => {
    const ctrl = new AbortController();
    api<ZoneCollection>("/api/reference/flood-zones", { signal: ctrl.signal })
      .then(setZones)
      .catch(() => undefined);
    return () => ctrl.abort();
  }, []);

  useEffect(() => {
    let cancelled = false;
    let created: MLMap | undefined;
    void import("maplibre-gl").then((ml) => {
      if (cancelled || !container.current) return;
      ml.setWorkerUrl("/vendor/maplibre-gl-worker.mjs");
      const m = new ml.Map({
        container: container.current,
        style: {
          version: 8,
          sources: { graticule: { type: "geojson", data: graticule(MAP_MAX_BOUNDS) } },
          layers: [
            { id: "nen", type: "background", paint: { "background-color": MAP_COLORS.paper } },
            { id: "graticule", type: "line", source: "graticule", paint: { "line-color": "#d3d8cc", "line-width": 1 } },
          ],
        },
        center: parseCenterParam(window.location.search) ?? PREVIEW_CENTER,
        zoom: 14,
        maxZoom: 19,
        maxPitch: 70,
        canvasContextAttributes: { antialias: true },
        attributionControl: false,
      });
      created = m;
      m.on("load", () => {
        if (cancelled) return;
        setLib(ml);
        setMap(m);
      });
    });
    return () => {
      cancelled = true;
      created?.remove();
    };
  }, []);

  const { state, changeKind, changeHazard, changeEvent, close, readDebug } = useSaBan3D(map, lib, { openOnClick: true, floodZones: zones });

  return (
    <main className="relative h-dvh w-full overflow-hidden bg-[#eef0ea]">
      {/* MapLibre tự đặt position: relative cho khung, nên khung phải tự có chiều cao thay vì dựa vào inset-0. */}
      <div ref={container} className="h-full w-full" />
      <div className="pointer-events-none absolute inset-x-0 top-0 flex justify-between p-3">
        <div className="pointer-events-auto">
          <SaBanPanel state={state} onChangeKind={changeKind} onChangeHazard={changeHazard} onChangeEvent={changeEvent} onClose={close} />
        </div>
      </div>
      <SaBanDebug read={readDebug} />
      {state.status === "tat" && (
        <p className="pointer-events-none absolute bottom-6 left-1/2 flex -translate-x-1/2 items-center gap-2 rounded-full border border-border/70 bg-background/95 px-4 py-2 text-sm shadow-sm">
          <MousePointerClickIcon className="size-4 text-muted-foreground" aria-hidden />
          Nhấn một điểm trên bản đồ để mở sa bàn 3D (bản xem thử, chưa có tệp nền)
        </p>
      )}
    </main>
  );
}
