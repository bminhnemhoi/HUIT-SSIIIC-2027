"use client";

/**
 * Sa bàn 3D trên bản đồ: nhấn một điểm → camera bay tới (nghiêng 55°, 0,6 giây) → lấy mẫu dữ liệu nền quanh 200 m →
 * nhận diện kiểu → sinh cảnh → khối mọc lên từ tâm ra rìa. Không sửa các tệp bản đồ sẵn có: bản đồ nào muốn dùng thì
 * gọi `useSaBan3D` với đối tượng MapLibre của mình và đặt `SaBanPanel` lên trên.
 */
import { cn } from "cn";
import { BoxIcon, InfoIcon, XIcon } from "lucide-react";
import type { Map as MLMap, MapMouseEvent } from "maplibre-gl";
import { useCallback, useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { buildScene } from "./build-scene";
import { FLIGHT_MS, flightOptions } from "./camera";
import { type AreaKind, type AreaResult, classifyArea, KIND_LABEL_VI } from "./classify";
import { confidenceVi, describeSaBan, realShareVi } from "./describe";
import { generateScene, hashSeed, type Scene } from "./generate";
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
    };

export type SaBanOptions = {
  /** Nguồn vector của tệp nền (Protomaps) để lấy nhà và vùng đất; không có thì toàn cảnh là mô phỏng. */
  sourceId?: string;
  /** Bật thì mọi cú nhấn bản đồ mở sa bàn; bản đồ nào đã dùng cú nhấn cho việc khác thì tự gọi `open`. */
  openOnClick?: boolean;
};

const prefersReducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function querySource(map: MLMap, sourceId: string | undefined, sourceLayer: string): GeoFeature[] {
  if (!sourceId || !map.getSource(sourceId)) return [];
  return map.querySourceFeatures(sourceId, { sourceLayer }) as unknown as GeoFeature[];
}

export function useSaBan3D(map: MLMap | null, lib: typeof import("maplibre-gl") | null, { sourceId, openOnClick = false }: SaBanOptions = {}) {
  const [state, setState] = useState<SaBanState>({ status: "tat" });
  const layerRef = useRef<SaBanLayer | null>(null);
  const tokenRef = useRef(0);
  const timersRef = useRef<number[]>([]);
  const qualityRef = useRef<QualityLevel>(0);
  const textOnlyRef = useRef(false);
  const lastRef = useRef<{ center: [number, number]; kind: AreaKind | null } | null>(null);
  const rerenderRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!map || !lib) return;
    // Giữ chính đối tượng ref (không phải giá trị) để lúc dọn dẹp vô hiệu hóa mọi chuyến bay đang chờ.
    const token = tokenRef;
    const timers = timersRef;
    const layer = createSaBanLayer(lib.MercatorCoordinate, {
      // Hoạt cảnh chạy chậm hơn 30 khung/giây thì hạ một mức và dựng lại cảnh đang xem ngay (không chạy lại hoạt cảnh).
      onRevealFrames: (frameMs) => {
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
      if (textOnly) layer.clear();
      else layer.show({ center, built: buildScene(scene, { quality }), animate: animate && !prefersReducedMotion() });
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
      if (!map || !layerRef.current) return;
      const token = ++tokenRef.current;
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

  const close = useCallback(() => {
    tokenRef.current++;
    lastRef.current = null;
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

  return { state, open, changeKind, close };
}

export function SaBanPanel({
  state,
  onChangeKind,
  onClose,
  className,
}: {
  state: SaBanState;
  onChangeKind: (kind: AreaKind) => void;
  onClose: () => void;
  className?: string;
}) {
  if (state.status === "tat") return null;
  const ready = state.status === "san_sang" ? state : null;
  const confidence = ready && !ready.override && ready.auto.kind !== null ? ready.auto.confidence : null;
  return (
    <section
      aria-label="Sa bàn 3D"
      className={cn(
        "w-72 rounded-xl border border-border/70 bg-background/95 p-3 text-sm shadow-lg shadow-black/5 backdrop-blur",
        "motion-safe:animate-in motion-safe:fade-in motion-safe:slide-in-from-left-2 motion-safe:duration-300",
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
                className="h-full rounded-full bg-primary/70 transition-[width] duration-500"
                style={{ width: `${Math.round(confidence * 100)}%` }}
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
          <p className="mt-3 text-xs leading-relaxed text-muted-foreground">{realShareVi(ready.scene)}.</p>
          {ready.quality > 0 && !ready.textOnly && (
            <p className="mt-1 text-xs text-muted-foreground">
              Chất lượng {QUALITY_LEVELS[ready.quality].label}: tự giảm chi tiết để máy chạy mượt.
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
    </section>
  );
}
