"use client";

import { cn } from "@/lib/utils";
import { CheckIcon, CrosshairIcon, PlusIcon, Trash2Icon, Undo2Icon, XIcon } from "lucide-react";
import type { GeoJSONSource, Map as MLMap, MapMouseEvent, Marker } from "maplibre-gl";
import { useEffect, useId, useMemo, useReducer, useRef, useState } from "react";
import { TOKENS } from "@/design/tokens";
import { useLightTheme } from "@/lib/console-theme";
import { fmtNum } from "@/lib/format";
import {
  EMPTY_DRAW,
  MIN_VERTICES,
  areaKm2,
  areaProblem,
  drawReducer,
  formatLatLon,
  fromAreaSpec,
  nudge,
  parseLatLon,
  toAreaSpec,
  type AreaProblem,
  type AreaSpec,
  type DrawAction,
  type LonLat,
} from "./area-geometry";
import { mapAlive, removeOverlay } from "./map-overlay";

/**
 * Công cụ vẽ vùng đa giác dùng chung (F32 T045; F23 T027 vẽ vùng chặn đường). Ba phần rời nhau:
 *
 * ```tsx
 * const draw = useAreaDraw();                       // trạng thái: draw.area là AreaSpec hoặc null
 * <IncidentMap areaDraw={draw} … />                 // vẽ và sửa trên bản đồ
 * <AreaDrawPanel draw={draw} />                     // nút Đóng vòng, Hoàn tác, Xóa hết và cách nhập bằng tọa độ
 * ```
 *
 * Không có chuột vẫn vẽ được: (1) bản đồ đang có tiêu điểm thì phím mũi tên dời bản đồ, Enter đặt đỉnh ở dấu cộng giữa
 * màn, Backspace hoàn tác; (2) mỗi đỉnh là một nút: mũi tên dời đỉnh, Delete xóa; (3) gõ hoặc dán tọa độ trong bảng.
 */
export interface AreaDraw {
  points: LonLat[];
  closed: boolean;
  canUndo: boolean;
  /** Vùng đúng hợp đồng `AreaSpec`, hoặc `null` khi hình chưa dùng được. */
  area: AreaSpec | null;
  problem: AreaProblem | null;
  km2: number;
  dispatch: (action: DrawAction) => void;
  /** Tâm phần bản đồ đang nhìn thấy; `null` khi chưa có bản đồ. */
  center: LonLat | null;
  setCenter: (at: LonLat | null) => void;
  /** Hiện dấu cộng giữa bản đồ (đang ở nút "Đặt đỉnh ở giữa bản đồ" hoặc đang dùng bàn phím trên bản đồ). */
  aiming: boolean;
  setAiming: (on: boolean) => void;
}

export function useAreaDraw(initial?: AreaSpec | null): AreaDraw {
  const [state, dispatch] = useReducer(drawReducer, EMPTY_DRAW, (empty) =>
    initial ? drawReducer(empty, { type: "load", points: fromAreaSpec(initial) }) : empty,
  );
  const [center, setCenter] = useState<LonLat | null>(null);
  const [aiming, setAiming] = useState(false);
  const { points, closed, past } = state;
  return useMemo(
    () => ({
      points,
      closed,
      canUndo: past.length > 0,
      area: toAreaSpec(points, closed),
      problem: areaProblem(points, closed),
      km2: areaKm2(points),
      dispatch,
      center,
      setCenter,
      aiming,
      setAiming,
    }),
    [points, closed, past, center, aiming],
  );
}

const PROBLEM_VI: Record<AreaProblem, string> = {
  it_dinh: "",
  chua_dong: "Bấm đỉnh đầu tiên hoặc nút Đóng vòng để khép vùng.",
  ngoai_viet_nam: "Có đỉnh nằm ngoài Việt Nam. Dời hoặc xóa đỉnh đó.",
  tu_cat: "Các cạnh đang cắt nhau. Dời hoặc xóa đỉnh để vùng không tự cắt.",
  qua_nhieu_dinh: "Vùng có quá nhiều đỉnh. Xóa bớt.",
  khong_co_dien_tich: "Các đỉnh đang thẳng hàng. Dời một đỉnh để thành vùng.",
};

/** Một câu cho biết đang ở bước nào và phải làm gì tiếp. */
export function drawStatusVi(draw: Pick<AreaDraw, "points" | "problem" | "km2">): string {
  const n = draw.points.length;
  if (n === 0) return "Bấm lên bản đồ để đặt từng đỉnh của vùng.";
  if (draw.problem === "it_dinh") return `Đã đặt ${n} đỉnh, cần ít nhất ${MIN_VERTICES}.`;
  if (draw.problem) return PROBLEM_VI[draw.problem];
  return `Vùng ${fmtNum(draw.km2, draw.km2 < 1 ? 3 : 1)} km², ${n} đỉnh. Kéo đỉnh để sửa, bấm lên cạnh để thêm đỉnh.`;
}

// ---- Phần trên bản đồ

const SOURCE = "area-draw";
const LAYERS = ["area-draw-fill", "area-draw-line", "area-draw-open"] as const;
/** Bấm cách cạnh tối đa chừng này thì chèn đỉnh vào cạnh đó. */
const EDGE_HIT_PX = 12;
const ARROWS: Record<string, [number, number]> = {
  ArrowUp: [0, 1],
  ArrowDown: [0, -1],
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
};

function drawFeatures(points: LonLat[], closed: boolean): GeoJSON.FeatureCollection {
  const features: GeoJSON.Feature[] = [];
  const line = (part: string, coordinates: LonLat[]) =>
    features.push({ type: "Feature", properties: { part }, geometry: { type: "LineString", coordinates } });
  if (points.length >= MIN_VERTICES) {
    features.push({
      type: "Feature",
      properties: { part: "vung" },
      geometry: { type: "Polygon", coordinates: [[...points, points[0]]] },
    });
  }
  if (points.length >= 2) line("canh", closed ? [...points, points[0]] : points);
  // Cạnh khép còn thiếu vẽ nét đứt, để thấy vùng sẽ thành hình gì trước khi đóng.
  if (!closed && points.length >= MIN_VERTICES) line("chua_dong", [points[points.length - 1], points[0]]);
  return { type: "FeatureCollection", features };
}

/** Khoảng cách trên màn hình từ một điểm tới cạnh gần nhất của vùng. */
function pxToEdge(m: MLMap, points: LonLat[], at: { x: number; y: number }): number {
  const p = points.map((pt) => m.project(pt));
  let best = Infinity;
  for (let i = 0; i < p.length; i += 1) {
    const [a, b] = [p[i], p[(i + 1) % p.length]];
    const [dx, dy] = [b.x - a.x, b.y - a.y];
    const len = dx * dx + dy * dy;
    const t = len === 0 ? 0 : Math.max(0, Math.min(1, ((at.x - a.x) * dx + (at.y - a.y) * dy) / len));
    best = Math.min(best, Math.hypot(at.x - a.x - t * dx, at.y - a.y - t * dy));
  }
  return best;
}

const VERTEX_CLASS =
  "grid size-6 cursor-grab place-items-center rounded-full outline-none focus-visible:ring-2 focus-visible:ring-ring active:cursor-grabbing max-[860px]:size-11";
const DOT_CLASS = "block rounded-full border-2 border-background bg-primary shadow-[var(--shadow-pin)]";

/**
 * Lớp vẽ gắn vào một bản đồ có sẵn; `IncidentMap` dựng nó khi có `areaDraw`. `map` là `null` thì không làm gì. Bản đồ dựng
 * lại (đổi sáng/tối) thì hình đang vẽ vẫn còn, vì trạng thái ở `useAreaDraw`, không ở bản đồ.
 */
export function AreaDrawLayer({
  map,
  lib,
  draw,
}: {
  map: MLMap | null;
  lib: typeof import("maplibre-gl") | null;
  draw: AreaDraw;
}) {
  const light = useLightTheme();
  // Trình xử lý đăng ký một lần trên bản đồ nên đọc bản mới nhất qua ref.
  const live = useRef(draw);
  const lightRef = useRef(light);
  useEffect(() => {
    live.current = draw;
    lightRef.current = light;
  });
  const markers = useRef<Marker[]>([]);

  // Đổi sáng/tối thì `IncidentMap` dựng bản đồ mới, nên màu chỉ cần đọc lúc gắn lớp.
  useEffect(() => {
    if (!mapAlive(map)) return;
    const vertices = markers.current;
    const color = lightRef.current ? TOKENS.light["map-ink"] : TOKENS.dark["map-primary"];
    map.addSource(SOURCE, { type: "geojson", data: drawFeatures(live.current.points, live.current.closed) });
    map.addLayer({
      id: LAYERS[0],
      type: "fill",
      source: SOURCE,
      filter: ["==", ["get", "part"], "vung"],
      paint: { "fill-color": color, "fill-opacity": 0.16 },
    });
    map.addLayer({
      id: LAYERS[1],
      type: "line",
      source: SOURCE,
      filter: ["==", ["get", "part"], "canh"],
      layout: { "line-join": "round", "line-cap": "round" },
      paint: { "line-color": color, "line-width": 2.5 },
    });
    map.addLayer({
      id: LAYERS[2],
      type: "line",
      source: SOURCE,
      filter: ["==", ["get", "part"], "chua_dong"],
      paint: { "line-color": color, "line-width": 1.5, "line-dasharray": [2, 2] },
    });

    const canvas = map.getCanvas();
    const publishCenter = () => {
      const c = map.getCenter();
      live.current.setCenter([c.lng, c.lat]);
    };
    const onClick = (e: MapMouseEvent) => {
      const d = live.current;
      // Cú bấm thứ hai của một lần nhấp đúp: `dblclick` lo việc đóng vòng, không đặt thêm đỉnh.
      if (e.originalEvent.detail > 1) return;
      if (d.closed && pxToEdge(map, d.points, e.point) > EDGE_HIT_PX) return;
      d.dispatch({ type: "add", at: [e.lngLat.lng, e.lngLat.lat] });
    };
    const onDblClick = (e: MapMouseEvent) => {
      e.preventDefault();
      live.current.dispatch({ type: "close" });
    };
    const onMove = (e: MapMouseEvent) => {
      const d = live.current;
      canvas.style.cursor = !d.closed ? "crosshair" : pxToEdge(map, d.points, e.point) <= EDGE_HIT_PX ? "copy" : "";
    };
    const onKey = (e: KeyboardEvent) => {
      const d = live.current;
      if (e.key === "Enter") {
        const c = map.getCenter();
        d.dispatch({ type: "add", at: [c.lng, c.lat] });
      } else if (e.key === "Backspace" || e.key === "Delete") {
        d.dispatch({ type: "undo" });
      } else return;
      e.preventDefault();
      e.stopPropagation();
    };
    const onFocus = () => live.current.setAiming(canvas.matches(":focus-visible"));
    const onBlur = () => live.current.setAiming(false);
    map.on("click", onClick);
    map.on("dblclick", onDblClick);
    map.on("mousemove", onMove);
    map.on("moveend", publishCenter);
    canvas.addEventListener("keydown", onKey);
    canvas.addEventListener("focus", onFocus);
    canvas.addEventListener("blur", onBlur);
    publishCenter();

    return () => {
      canvas.removeEventListener("keydown", onKey);
      canvas.removeEventListener("focus", onFocus);
      canvas.removeEventListener("blur", onBlur);
      canvas.style.cursor = "";
      for (const mk of vertices.splice(0)) mk.remove();
      live.current.setCenter(null);
      live.current.setAiming(false);
      map.off("click", onClick);
      map.off("dblclick", onDblClick);
      map.off("mousemove", onMove);
      map.off("moveend", publishCenter);
      removeOverlay(map, LAYERS, [SOURCE]);
    };
  }, [map]);

  const { points, closed } = draw;
  useEffect(() => {
    if (!mapAlive(map) || !lib) return;
    (map.getSource(SOURCE) as GeoJSONSource | undefined)?.setData(drawFeatures(points, closed));

    const list = markers.current;
    while (list.length > points.length) list.pop()?.remove();
    points.forEach((at, i) => {
      let mk = list[i];
      if (!mk) {
        const el = document.createElement("button");
        el.type = "button";
        el.className = VERTEX_CLASS;
        el.appendChild(document.createElement("span"));
        mk = new lib.Marker({ element: el, draggable: true }).setLngLat(at).addTo(map);
        const marker = mk;
        let dragged = false;
        marker.on("dragstart", () => {
          dragged = true;
          live.current.dispatch({ type: "mark" });
        });
        marker.on("drag", () => {
          const ll = marker.getLngLat();
          live.current.dispatch({ type: "move", index: i, to: [ll.lng, ll.lat], step: false });
        });
        el.addEventListener("click", (e) => {
          // Bấm đỉnh không được thành bấm bản đồ. Nhả chuột sau khi kéo cũng sinh "click": bỏ qua.
          e.stopPropagation();
          if (dragged) {
            dragged = false;
            return;
          }
          if (i === 0 && !live.current.closed) live.current.dispatch({ type: "close" });
        });
        el.addEventListener("dblclick", (e) => e.stopPropagation());
        el.addEventListener("keydown", (e) => {
          const d = live.current;
          const arrow = ARROWS[e.key];
          if (arrow) {
            // Bước theo mức phóng: 8 px mỗi lần bấm, giữ Shift thì 1 px để chỉnh nhỏ.
            const px = e.shiftKey ? 1 : 8;
            const mpp = (156543.03 * Math.cos((d.points[i][1] * Math.PI) / 180)) / 2 ** (map.getZoom() + 1);
            d.dispatch({ type: "move", index: i, to: nudge(d.points[i], arrow[0] * px * mpp, arrow[1] * px * mpp) });
          } else if (e.key === "Delete" || e.key === "Backspace") {
            d.dispatch({ type: "remove", index: i });
            // Đỉnh cuối danh sách biến mất: đưa tiêu điểm về đỉnh trước nó, không để rơi về đầu trang.
            if (i === d.points.length - 1) (markers.current[i - 1]?.getElement() ?? map.getCanvas()).focus();
          } else return;
          e.preventDefault();
          e.stopPropagation();
        });
        list[i] = mk;
      }
      const cur = mk.getLngLat();
      if (cur.lng !== at[0] || cur.lat !== at[1]) mk.setLngLat(at);
      const el = mk.getElement();
      const closes = i === 0 && !closed && points.length >= MIN_VERTICES;
      el.setAttribute(
        "aria-label",
        closes
          ? "Đỉnh 1. Bấm để đóng vòng. Phím mũi tên để dời, Delete để xóa."
          : `Đỉnh ${i + 1} trên ${points.length}. Phím mũi tên để dời, Delete để xóa.`,
      );
      if (el.firstElementChild) el.firstElementChild.className = cn(DOT_CLASS, closes ? "size-5" : "size-3.5");
    });
  }, [map, lib, points, closed]);

  if (!map || !draw.aiming) return null;
  return (
    <CrosshairIcon
      aria-hidden
      className="pointer-events-none absolute top-[calc(50%+(var(--mi-t,0px)-var(--mi-b,0px))/2)] left-[calc(50%+(var(--mi-l,0px)-var(--mi-r,0px))/2)] z-10 size-8 -translate-1/2 text-primary"
    />
  );
}

// ---- Phần điều khiển

const TOOL =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control border border-rule px-3 text-ui-sm font-medium text-ink transition-colors hover:bg-secondary disabled:pointer-events-none disabled:opacity-50";
const INPUT =
  "h-10 w-full min-w-0 rounded-control border border-input bg-background px-3 text-ui-sm text-ink tabular outline-none placeholder:text-ink-faint focus-visible:border-primary";

/** Bảng điều khiển của công cụ vẽ. Không có nút gửi: màn dùng nó tự đặt nút chính và đọc `draw.area`. */
export function AreaDrawPanel({ draw, className }: { draw: AreaDraw; className?: string }) {
  const { points, closed, dispatch, center } = draw;
  const [typing, setTyping] = useState(false);
  const listId = useId();
  return (
    <section aria-label="Vẽ vùng" className={cn("space-y-3", className)}>
      <p role="status" className="text-ui-sm text-ink-soft [text-wrap:pretty]">
        {drawStatusVi(draw)}
      </p>
      <div className="flex flex-wrap gap-2">
        {!closed && (
          <button
            type="button"
            className={TOOL}
            disabled={points.length < MIN_VERTICES}
            onClick={() => dispatch({ type: "close" })}
          >
            <CheckIcon className="size-4" aria-hidden /> Đóng vòng
          </button>
        )}
        <button type="button" className={TOOL} disabled={!draw.canUndo} onClick={() => dispatch({ type: "undo" })}>
          <Undo2Icon className="size-4" aria-hidden /> Hoàn tác
        </button>
        <button type="button" className={TOOL} disabled={points.length === 0} onClick={() => dispatch({ type: "clear" })}>
          <Trash2Icon className="size-4" aria-hidden /> Xóa hết
        </button>
      </div>
      <button
        type="button"
        aria-expanded={typing}
        aria-controls={typing ? listId : undefined}
        onClick={() => setTyping((v) => !v)}
        className="text-ui-sm font-medium text-primary underline-offset-4 hover:underline"
      >
        {typing ? "Ẩn tọa độ" : "Nhập bằng tọa độ"}
      </button>
      {typing && (
        <div id={listId} className="space-y-3">
          {points.length > 0 && (
            <ol aria-label="Các đỉnh của vùng" className="max-h-48 space-y-2 overflow-y-auto">
              {points.map((p, i) => (
                // Sửa hoặc dời thì tọa độ đổi: dựng lại ô để ô luôn ghi đúng vị trí hiện tại của đỉnh.
                <VertexRow key={`${i}:${p.join()}`} index={i} at={p} dispatch={dispatch} />
              ))}
            </ol>
          )}
          <AddByText dispatch={dispatch} />
          <button
            type="button"
            className={cn(TOOL, "w-full")}
            disabled={!center}
            onFocus={() => draw.setAiming(true)}
            onBlur={() => draw.setAiming(false)}
            onPointerEnter={() => draw.setAiming(true)}
            onPointerLeave={() => draw.setAiming(false)}
            onClick={() => center && dispatch({ type: "add", at: center })}
          >
            <CrosshairIcon className="size-4" aria-hidden /> Đặt đỉnh ở giữa bản đồ
          </button>
        </div>
      )}
    </section>
  );
}

const BAD_COORD_VI = "Gõ vĩ độ rồi kinh độ trong Việt Nam, ví dụ 13,05123 109,18234.";

function VertexRow({ index, at, dispatch }: { index: number; at: LonLat; dispatch: AreaDraw["dispatch"] }) {
  const [text, setText] = useState(() => formatLatLon(at));
  const parsed = parseLatLon(text);
  const errorId = useId();
  const save = () => {
    if (parsed && formatLatLon(parsed) !== formatLatLon(at)) dispatch({ type: "move", index, to: parsed });
  };
  return (
    <li className="flex flex-wrap items-center gap-2">
      <span className="w-6 shrink-0 text-right text-ui-sm text-ink-soft tabular">{index + 1}</span>
      <input
        value={text}
        aria-label={`Tọa độ đỉnh ${index + 1}`}
        aria-invalid={!parsed}
        aria-describedby={parsed ? undefined : errorId}
        autoComplete="off"
        onChange={(e) => setText(e.target.value)}
        onBlur={save}
        onKeyDown={(e) => {
          if (e.key !== "Enter") return;
          e.preventDefault();
          save();
        }}
        className={cn(INPUT, "flex-1", !parsed && "border-destructive")}
      />
      <button
        type="button"
        aria-label={`Xóa đỉnh ${index + 1}`}
        onClick={() => dispatch({ type: "remove", index })}
        className="grid size-10 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
      >
        <XIcon className="size-4" aria-hidden />
      </button>
      {!parsed && (
        <p id={errorId} className="w-full pl-8 text-ui-sm text-destructive">
          {BAD_COORD_VI}
        </p>
      )}
    </li>
  );
}

function AddByText({ dispatch }: { dispatch: AreaDraw["dispatch"] }) {
  const [text, setText] = useState("");
  const [bad, setBad] = useState(false);
  const id = useId();
  const add = () => {
    const at = parseLatLon(text);
    setBad(!at);
    if (!at) return;
    dispatch({ type: "add", at });
    setText("");
  };
  return (
    // Không dùng <form>: bảng có thể nằm trong biểu mẫu của màn khác, và Enter ở đây chỉ thêm đỉnh.
    <div>
      <label htmlFor={id} className="mb-2 block text-ui-sm font-medium text-ink-soft">
        Thêm đỉnh
      </label>
      <div className="flex gap-2">
        <input
          id={id}
          value={text}
          placeholder="13,05123 109,18234"
          autoComplete="off"
          aria-invalid={bad}
          aria-describedby={bad ? `${id}-loi` : undefined}
          onChange={(e) => {
            setText(e.target.value);
            setBad(false);
          }}
          onKeyDown={(e) => {
            if (e.key !== "Enter") return;
            e.preventDefault();
            add();
          }}
          className={cn(INPUT, bad && "border-destructive")}
        />
        <button type="button" aria-label="Thêm đỉnh" disabled={!text.trim()} onClick={add} className={cn(TOOL, "w-10 shrink-0 px-0")}>
          <PlusIcon className="size-4" aria-hidden />
        </button>
      </div>
      {bad && (
        <p id={`${id}-loi`} role="alert" className="mt-2 text-ui-sm text-destructive">
          {BAD_COORD_VI}
        </p>
      )}
    </div>
  );
}
