import type { ReactNode } from "react";
import type { DeskMapMode } from "./use-desk-map";

/** Nút đổi 3D và 2D ở góc bản đồ, dùng chung cho Bàn trực và Điều động. */
export function MapSwitch({ mode, onChoose, left, children }: { mode: DeskMapMode; onChoose: (m: DeskMapMode) => void; left: number; children?: ReactNode }) {
  return (
    <div
      role="group"
      aria-label="Kiểu bản đồ"
      className="absolute top-3 z-10 flex h-8 overflow-hidden rounded-control border border-rule bg-panel text-ui-sm font-semibold text-ink-soft shadow-float"
      style={{ left }}
    >
      {(["3d", "2d"] as const).map((m) => (
        <button
          key={m}
          type="button"
          aria-pressed={mode === m}
          onClick={() => onChoose(m)}
          className="min-w-11 px-3 transition-colors hover:text-ink aria-pressed:bg-primary aria-pressed:text-primary-foreground"
        >
          {m === "3d" ? "3D" : "2D"}
        </button>
      ))}
      {children}
    </div>
  );
}
