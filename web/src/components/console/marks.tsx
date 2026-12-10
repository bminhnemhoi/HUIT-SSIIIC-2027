import { cn } from "cn";
import type { ReactNode } from "react";
import type { Priority, ResultSource } from "@/lib/api/types";
import { PRIORITY_LONG_VI, PRIORITY_VI, SOURCE_VI } from "@/lib/vocab";

const PRIORITY_STYLE: Record<Priority, string> = {
  P1: "bg-p1-ink text-white border-p1-ink",
  CHO_NGUOI_DUYET: "bg-review-soft text-review-ink border-review",
  P2: "bg-p2-ink text-white border-p2-ink",
  P3: "bg-p3-ink text-white border-p3-ink",
};

/** Nhãn mức ưu tiên. Màu chỉ dùng cho mức, không dùng trang trí. */
export function PriorityBadge({
  priority,
  size = "sm",
  className,
}: {
  priority: Priority | null;
  size?: "sm" | "lg";
  className?: string;
}) {
  const text = priority ? PRIORITY_VI[priority] : "Chưa xếp";
  return (
    <span
      title={priority ? PRIORITY_LONG_VI[priority] : "Chưa xếp mức"}
      className={cn(
        "inline-flex shrink-0 items-center justify-center rounded-sm border font-semibold tracking-tight whitespace-nowrap",
        size === "sm" ? "h-5 min-w-7 px-1.5 text-xs" : "h-7 min-w-10 px-2 text-sm",
        priority ? PRIORITY_STYLE[priority] : "border-rule-strong text-ink-soft",
        className,
      )}
    >
      {text}
    </span>
  );
}

const SOURCE_STYLE: Record<ResultSource, string> = {
  live: "bg-ink text-panel border-ink",
  cached: "border-ink-soft text-ink",
  rules: "border-dashed border-ink-soft text-ink",
};

/** Nhãn trung thực về nguồn kết quả (bất biến 7): live / cached / rules. */
export function SourceLabel({ source }: { source: ResultSource }) {
  return (
    <span
      title={SOURCE_VI[source]}
      aria-label={`Nguồn kết quả: ${SOURCE_VI[source]}`}
      className={cn(
        "inline-flex h-5 items-center rounded-sm border px-1 font-mono text-xs leading-none",
        SOURCE_STYLE[source],
      )}
    >
      {source}
    </span>
  );
}

export function SourceLabels({ sources }: { sources: ResultSource[] }) {
  if (!sources.length) return null;
  return (
    <span className="inline-flex gap-1">
      {sources.map((s) => (
        <SourceLabel key={s} source={s} />
      ))}
    </span>
  );
}

type ChipTone = "neutral" | "warn" | "danger" | "info" | "ok" | "quiet";
const CHIP_STYLE: Record<ChipTone, string> = {
  neutral: "border-rule-strong/60 bg-panel text-ink",
  quiet: "border-transparent bg-secondary text-ink-soft",
  warn: "border-review bg-review-soft text-review-ink",
  danger: "border-p1/50 bg-p1-soft text-p1-ink",
  info: "border-primary/40 bg-select text-primary",
  ok: "border-ok/40 bg-ok-soft text-ok",
};

export function Chip({
  tone = "neutral",
  children,
  title,
  className,
}: {
  tone?: ChipTone;
  children: ReactNode;
  title?: string;
  className?: string;
}) {
  return (
    <span
      title={title}
      className={cn(
        "inline-flex h-5 items-center gap-1 rounded-sm border px-1.5 text-xs leading-none whitespace-nowrap",
        CHIP_STYLE[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

/** Tiêu đề mục trong bảng chi tiết: chữ đậm, có số đếm, không nhãn phụ phía trên. */
export function SectionTitle({ children, count, aside }: { children: ReactNode; count?: number; aside?: ReactNode }) {
  return (
    <div className="mb-2 flex items-baseline justify-between gap-2">
      <h3 className="text-[0.8125rem] font-semibold text-ink">
        {children}
        {count != null && <span className="ml-1.5 font-normal text-ink-soft tabular">{count}</span>}
      </h3>
      {aside}
    </div>
  );
}

/** Thanh tỷ lệ 0–1 dùng cho tiêu chí và độ tin cậy. */
export function Meter({ value, tone = "ink", label }: { value: number; tone?: "ink" | "primary" | "p1"; label: string }) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  return (
    <span
      role="meter"
      aria-valuemin={0}
      aria-valuemax={1}
      aria-valuenow={Number(value.toFixed(2))}
      aria-label={label}
      className="relative block h-2 w-full overflow-hidden rounded-[2px] bg-secondary ring-1 ring-rule ring-inset"
    >
      <span
        className={cn(
          "absolute inset-y-0 left-0",
          tone === "primary" ? "bg-primary" : tone === "p1" ? "bg-p1-ink" : "bg-ink",
        )}
        style={{ width: `${pct}%` }}
      />
    </span>
  );
}
