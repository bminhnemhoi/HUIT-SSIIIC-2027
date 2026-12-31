"use client";

import { useEffect, useState } from "react";
import type { Map as MLMap } from "maplibre-gl";
import type { components } from "@/lib/api/schema";
import { Button } from "@/components/ui/button";

type Point = [number, number];
export type AreaDrawing = { points: Point[]; closed: boolean; editing?: number };
export const emptyDrawing: AreaDrawing = { points: [], closed: false };

export function pickVertex(drawing: AreaDrawing, point: Point): AreaDrawing {
  const { points, editing, closed } = drawing;
  if (points.some(([x,y]) => x === point[0] && y === point[1])) return drawing;
  if (editing !== undefined) return { points: points.map((p, i) => i === editing ? point : p), closed };
  if (closed || points.length >= 499) return drawing;
  return { points: [...points, point], closed: false };
}

export function polygonArea(drawing: AreaDrawing): components["schemas"]["AreaSpec"] | null {
  const { points, closed, editing } = drawing;
  if (!closed || editing !== undefined || points.length < 3) return null;
  return { kind: "polygon", polygon: [...points, points[0]] };
}

/** Dùng phép chiếu của chính bản đồ cả khi xoay, thu phóng hoặc đổi kích thước. */
export function AreaOverlay({ map, drawing }: { map: MLMap; drawing: AreaDrawing }) {
  const [, update] = useState(0);
  useEffect(() => {
    const repaint = () => update((n) => n + 1);
    map.on("move", repaint);
    map.on("resize", repaint);
    return () => {
      map.off("move", repaint);
      map.off("resize", repaint);
    };
  }, [map]);
  const points = drawing.points.map((point) => map.project(point));
  const line = points.map(({ x, y }) => x + "," + y).join(" ");
  return (
    <svg aria-hidden="true" className="pointer-events-none absolute inset-0 z-10 h-full w-full text-primary">
      {drawing.closed
        ? <polygon points={line} fill="currentColor" fillOpacity={0.22} stroke="currentColor" strokeWidth={3} />
        : <polyline points={line} fill="none" stroke="currentColor" strokeWidth={3} strokeDasharray="6 4" />}
      {points.map(({ x, y }, i) => (
        <g key={i} transform={`translate(${x},${y})`}>
          <circle r={drawing.editing === i ? 15 : 11} fill="currentColor" />
          <text textAnchor="middle" dy="0.34em" className="fill-primary-foreground text-xs font-bold">{i + 1}</text>
        </g>
      ))}
    </svg>
  );
}

export function AreaDraw({ drawing, onChange }: { drawing: AreaDrawing; onChange: (v: AreaDrawing) => void }) {
  const { points, closed, editing } = drawing;
  return (
    <div className="space-y-2">
      <p role="status" className="text-xs text-ink-soft">
        {editing !== undefined ? `Chọn vị trí mới cho đỉnh ${editing + 1} trên bản đồ.`
          : closed ? "Vùng đã khép. Chọn số đỉnh để sửa."
          : "Chạm bản đồ để đặt ít nhất ba đỉnh, theo thứ tự quanh vùng."}
      </p>
      <div className="flex max-h-24 flex-wrap gap-1 overflow-y-auto">
        {points.map((_, i) => (
          <Button key={i} size="sm" variant="outline" aria-pressed={editing === i} aria-label={`Sửa đỉnh ${i + 1}`}
            onClick={() => onChange({ ...drawing, editing: i === editing ? undefined : i })}>{i + 1}</Button>
        ))}
      </div>
      <div className="flex flex-wrap gap-1">
        <Button variant="outline" size="sm" disabled={points.length < 3 || editing !== undefined}
          onClick={() => onChange({ points, closed: !closed })}>{closed ? "Mở lại vùng" : "Khép vùng"}</Button>
        <Button size="sm" variant="ghost" disabled={!points.length} onClick={() => onChange({ points: points.slice(0, -1), closed: false })}>Lùi</Button>
        <Button size="sm" variant="ghost" disabled={!points.length} onClick={() => onChange(emptyDrawing)}>Xóa vùng</Button>
      </div>
    </div>
  );
}
