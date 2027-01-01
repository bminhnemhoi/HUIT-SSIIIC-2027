"use client";

import { RotateCcwIcon } from "lucide-react";
import { type Band, type Baseline, baselineText, signedCm, stageSpeech, zeroName } from "@/lib/sandbox";

/** Page Up, Page Down đổi năm bước một; trình duyệt tự lo mũi tên, Home và End. */
const PAGE_STEPS = 5;

/** Thanh mực nước (F40 T024, T049): bước 10 cm, dùng được bằng bàn phím và trình đọc màn hình. */
export function StageSlider({
  deltaCm,
  range,
  step,
  baseline,
  households,
  onChange,
}: {
  deltaCm: number;
  range: readonly [number, number];
  step: number;
  baseline: Baseline;
  households: Band | null;
  onChange: (deltaCm: number) => void;
}) {
  const [min, max] = range;
  const zero = zeroName(baseline);
  const note = baselineText(baseline);
  const marks = Array.from({ length: (max - min) / 100 + 1 }, (_, i) => min + i * 100);
  const set = (value: number) => onChange(Math.min(max, Math.max(min, value)));
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2">
        <label htmlFor="muc-nuoc" className="text-ui-sm text-ink-soft">
          Mực nước
        </label>
        <output htmlFor="muc-nuoc" className="text-right text-ui-sm text-ink-soft">
          <b className="text-ui-2xl leading-none font-semibold text-ink tabular">{signedCm(deltaCm)}</b> so với {zero}
        </output>
      </div>
      <input
        id="muc-nuoc"
        type="range"
        min={min}
        max={max}
        step={step}
        value={deltaCm}
        aria-valuetext={stageSpeech(deltaCm, households)}
        aria-describedby="muc-nen"
        onChange={(e) => set(Number(e.target.value))}
        onKeyDown={(e) => {
          if (e.key !== "PageUp" && e.key !== "PageDown") return;
          e.preventDefault();
          set(deltaCm + (e.key === "PageUp" ? 1 : -1) * PAGE_STEPS * step);
        }}
        className="mt-2 h-11 w-full cursor-pointer accent-primary"
      />
      <div className="flex justify-between text-ui-xs text-ink-faint tabular" aria-hidden>
        {marks.map((m) => (
          <span key={m}>{signedCm(m).replace(" cm", "")}</span>
        ))}
      </div>
      <p id="muc-nen" className="mt-2 text-ui-xs text-ink-soft">
        {note.text} {note.warn && <span className="font-medium text-ink">{note.warn}</span>}
      </p>
      <button
        type="button"
        onClick={() => onChange(0)}
        disabled={deltaCm === 0}
        className="mt-2 inline-flex min-h-10 items-center gap-2 rounded-control bg-secondary px-3 text-ui-sm font-semibold text-ink transition-colors hover:bg-select disabled:text-ink-faint max-[860px]:min-h-11"
      >
        <RotateCcwIcon className="size-4" aria-hidden />
        Về {zero}
      </button>
    </div>
  );
}
