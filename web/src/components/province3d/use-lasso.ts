import type { Map as MLMap } from "maplibre-gl";
import { useEffect, useRef, type RefObject } from "react";
import { thin, type Pt } from "./analysis";

/**
 * Vẽ tay một vùng trên bản đồ. Khi đang bật thì kéo chuột trái là vẽ; lăn chuột và kéo chuột phải vẫn phóng và xoay.
 * `line`: đường SVG hiện nét đang vẽ. Trả các điểm theo điểm ảnh của khung bản đồ khi nhấc tay.
 */
export function useLasso(on: boolean, mapRef: RefObject<MLMap | null>, line: RefObject<SVGPolygonElement | null>, onDone: (pts: Pt[]) => void) {
  const done = useRef(onDone);
  useEffect(() => {
    done.current = onDone;
  });
  useEffect(() => {
    const m = mapRef.current;
    if (!on || !m) return;
    const el = m.getCanvasContainer();
    const { touchAction, cursor } = el.style;
    let pts: Pt[] | null = null;
    let id = -1;
    const show = () => line.current?.setAttribute("points", (pts ?? []).map((p) => p.join(",")).join(" "));
    const at = (e: PointerEvent): Pt => {
      const r = el.getBoundingClientRect();
      return [Math.round(e.clientX - r.left), Math.round(e.clientY - r.top)];
    };
    const down = (e: PointerEvent) => {
      if (e.button !== 0 || !e.isPrimary || (e.target as HTMLElement).closest("button")) return;
      id = e.pointerId;
      pts = [at(e)];
      el.setPointerCapture(id);
      show();
    };
    const move = (e: PointerEvent) => {
      if (!pts || e.pointerId !== id) return;
      pts = thin([...pts, at(e)], 8);
      show();
    };
    const end = (e: PointerEvent) => {
      if (!pts || e.pointerId !== id) return;
      const all = pts;
      pts = null;
      show();
      const w = Math.max(...all.map((p) => p[0])) - Math.min(...all.map((p) => p[0]));
      const h = Math.max(...all.map((p) => p[1])) - Math.min(...all.map((p) => p[1]));
      // Một cú chạm hay nét quá ngắn thì coi như chưa khoanh.
      if (e.type === "pointerup" && all.length > 3 && w > 16 && h > 16) done.current(all);
    };
    m.dragPan.disable();
    el.style.touchAction = "none";
    el.style.cursor = "crosshair";
    el.addEventListener("pointerdown", down);
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", end);
      el.removeEventListener("pointercancel", end);
      el.style.touchAction = touchAction;
      el.style.cursor = cursor;
      m.dragPan.enable();
    };
  }, [on, mapRef, line]);
}
