"use client";

import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { MODE_VI, type OperatingMode } from "@/lib/api/mode";
import type { ResultSource } from "@/lib/api/types";
import { SOURCE_VI } from "@/lib/vocab";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

/**
 * Nhãn trung thực dùng chung (F41 T050, hợp đồng `shared-components.md` mục 1).
 * Mọi nhãn mang `data-design-component` để bộ kiểm và chế độ tương phản cưỡng bức nhận ra;
 * chỉ nhận `className` để đặt vị trí, màu lấy từ token.
 */

const SOURCE_STYLE: Record<ResultSource, string> = {
  live: "bg-ok-soft text-ok-ink border-ok-ink",
  cached: "border-ink-faint text-ink-soft",
  rules: "border-dashed border-primary text-primary",
};

/**
 * Nguồn kết quả (bất biến 7): live / cached / rules. Kiểu viền tách nguồn (đặc, liền, gạch);
 * chữ dài tiếng Việt chỉ hiện trong gợi ý để nhãn giữ một dòng.
 */
export function SourceLabel({
  source,
  className,
  focusable = true,
}: {
  source: ResultSource;
  className?: string;
  /** `false` khi nhãn nằm trong nút hoặc dòng của listbox. */
  focusable?: boolean;
}) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          data-design-component="source"
          tabIndex={focusable ? 0 : undefined}
          aria-label={`Nguồn kết quả: ${SOURCE_VI[source]}`}
          className={cn(
            "inline-flex h-5 items-center rounded-full border px-1.5 font-mono text-xs leading-none",
            SOURCE_STYLE[source],
            className,
          )}
        >
          {source}
        </span>
      </TooltipTrigger>
      <TooltipContent side="bottom" className="max-w-72">
        {SOURCE_VI[source]}
      </TooltipContent>
    </Tooltip>
  );
}

const MODE_DOT: Record<OperatingMode, string> = {
  ONLINE: "bg-ok",
  DEGRADED: "bg-ink-soft",
  OFFLINE: "bg-ink-faint",
};

/**
 * Chế độ vận hành (F19) tách khỏi trạng thái kết nối của trình duyệt: `lost` là không gọi được máy chủ,
 * không phải chế độ thứ tư. Giữ chữ đang dùng trên dải trạng thái ("Trực tuyến", "Suy giảm", "Offline",
 * "Mất kết nối"), không đổi sang mã chữ hoa.
 */
export function ModeBadge({
  mode,
  connection = "ok",
  note,
  className,
}: {
  mode: OperatingMode;
  connection?: "ok" | "lost";
  note?: string;
  className?: string;
}) {
  const lost = connection === "lost";
  return (
    <span
      data-design-component="mode"
      data-mode={lost ? undefined : mode}
      className={cn(
        "inline-flex h-5 items-center gap-1.5 rounded-full border bg-secondary px-2 text-xs font-semibold whitespace-nowrap",
        lost ? "border-destructive/60 text-destructive" : "border-rule-strong text-ink",
        className,
      )}
    >
      <span aria-hidden className={cn("size-1.5 shrink-0 rounded-full", lost ? "bg-destructive" : MODE_DOT[mode])} />
      {lost ? "Mất kết nối" : MODE_VI[mode]}
      {note && !lost && <span className="font-normal text-ink-soft">({note})</span>}
    </span>
  );
}

/** Nhãn dữ liệu tổng hợp hoặc kết nối giả lập: viền gạch, đứng ngay cạnh dữ liệu đó. */
export function SimulatedLabel({ children = "mô phỏng", className }: { children?: ReactNode; className?: string }) {
  return (
    <span
      data-design-component="simulated"
      className={cn(
        "inline-flex h-5 items-center rounded-full border border-dashed border-rule-strong px-2 text-xs leading-none text-ink-soft",
        className,
      )}
    >
      {children}
    </span>
  );
}

/** Nhãn cho con số chưa đo (bất biến 8): đứng sau số, không tô màu mức ưu tiên nào. */
export function TargetLabel({ className }: { className?: string }) {
  return (
    <span
      data-design-component="target"
      className={cn(
        "inline-flex h-5 items-center rounded-full border border-dashed border-ink-faint px-2 text-xs leading-none text-ink-soft",
        className,
      )}
    >
      mục tiêu
    </span>
  );
}
