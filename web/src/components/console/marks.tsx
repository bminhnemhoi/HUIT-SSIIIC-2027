import { cn } from "@/lib/utils";
import type { CSSProperties, ReactNode } from "react";
import type { Priority, ResultSource } from "@/lib/api/types";
import { PRIORITY_LONG_VI, PRIORITY_VI } from "@/lib/vocab";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { SourceLabel } from "@/components/design/labels";

/** Nhãn trung thực dùng chung (F41 T050): xuất lại để các màn không phải đổi import. */
export { SourceLabel };

const PRIORITY_STYLE: Record<Priority, string> = {
  P1: "bg-p1-solid text-on-solid border-p1-solid",
  CHO_NGUOI_DUYET: "bg-review-soft text-review-ink border-review",
  P2: "bg-p2-solid text-on-solid border-p2-solid",
  P3: "bg-p3-soft text-p3-ink border-p3",
};

/**
 * Ký hiệu mức, khác nhau bằng HÌNH chứ không chỉ màu (F41): P1 tam giác, Chờ duyệt thoi, P2 tròn đặc,
 * P3 tròn rỗng, chưa xếp gạch ngang. Ô vuông dành riêng cho đội.
 */
export function PriorityGlyph({ priority, size = 12, className }: { priority: Priority | null; size?: number; className?: string }) {
  const s = size;
  const common = { width: s, height: s, viewBox: "0 0 12 12", className: cn("shrink-0", className), "aria-hidden": true } as const;
  switch (priority) {
    case "P1":
      return (
        <svg {...common}>
          <path d="M6 0.8L11.4 11H0.6Z" fill="var(--p1)" />
        </svg>
      );
    case "CHO_NGUOI_DUYET":
      return (
        <svg {...common}>
          <path d="M6 0.6L11.4 6L6 11.4L0.6 6Z" fill="var(--review)" />
        </svg>
      );
    case "P2":
      return (
        <svg {...common}>
          <circle cx="6" cy="6" r="5" fill="var(--p2)" />
        </svg>
      );
    case "P3":
      return (
        <svg {...common}>
          <circle cx="6" cy="6" r="4.2" fill="none" stroke="var(--p3)" strokeWidth="1.8" />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <path d="M1.5 6H10.5" stroke="var(--ink-faint)" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      );
  }
}

/** Trên ô đặc, ký hiệu lấy màu chữ của ô: cùng màu với nền thì không thấy hình. */
const SOLID_GLYPH: Record<string, CSSProperties | undefined> = {
  P1: { "--p1": "currentColor" } as CSSProperties,
  P2: { "--p2": "currentColor" } as CSSProperties,
};

/** Ô mức đầu dòng: hình và chữ đủ to để đọc từ xa. Chờ người trực tự đánh giá thì ô trống, không lộ mức máy đề xuất. */
export function LevelTile({ priority, blind }: { priority: Priority | null; blind: boolean }) {
  if (blind) {
    return (
      <span aria-hidden className="grid size-11 place-items-center rounded-control border border-dashed border-rule-strong text-ui-md font-semibold text-ink">
        ?
      </span>
    );
  }
  const short = priority === "P1" || priority === "P2" || priority === "P3";
  return (
    <span className={cn("grid size-11 content-center justify-items-center gap-1 rounded-control border", priority ? PRIORITY_STYLE[priority] : "border-rule-strong text-ink-soft")} style={SOLID_GLYPH[priority ?? "none"]}>
      <PriorityGlyph priority={priority} size={short ? 13 : 16} />
      {short && (
        <span aria-hidden className="text-xs leading-none font-bold">
          {PRIORITY_VI[priority]}
        </span>
      )}
      <span className="sr-only">{priority ? `Mức ${PRIORITY_VI[priority]}` : "Chưa xếp mức"}, </span>
    </span>
  );
}

/** Nhãn mức ưu tiên dạng viên: ký hiệu hình + chữ. Màu chỉ dùng cho mức, không dùng trang trí. */
export function PriorityBadge({
  priority,
  size = "sm",
  className,
  focusable = true,
}: {
  /** `false` khi nhãn nằm trong nút hoặc liên kết: không tạo thêm điểm dừng bàn phím lồng bên trong. */
  focusable?: boolean;
  priority: Priority | null;
  size?: "sm" | "lg";
  className?: string;
}) {
  const text = priority ? PRIORITY_VI[priority] : "Chưa xếp";
  const hint = priority ? PRIORITY_LONG_VI[priority] : "Chưa xếp mức";
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        {/* span nhận tiêu điểm, không phải nút: nhãn nằm trong listbox hàng đợi nên không được lồng nút. Esc đóng gợi ý. */}
        <span
          data-design-component="priority"
          data-level={priority ?? "NONE"}
          tabIndex={focusable ? 0 : undefined}
          aria-label={hint}
          className={cn(
            "inline-flex shrink-0 items-center justify-center gap-1 rounded-full border font-semibold whitespace-nowrap",
            size === "sm" ? "h-5 px-2 text-xs" : "h-7 px-2.5 text-ui-sm",
            priority ? PRIORITY_STYLE[priority] : "border-rule-strong text-ink-soft",
            className,
          )}
        >
          {priority === "P1" && (
            <svg width="9" height="9" viewBox="0 0 12 12" aria-hidden>
              <path d="M6 0.8L11.4 11H0.6Z" fill="currentColor" />
            </svg>
          )}
          {text}
        </span>
      </TooltipTrigger>
      <TooltipContent side="bottom" className="max-w-64">
        {hint}
      </TooltipContent>
    </Tooltip>
  );
}

export function SourceLabels({ sources, focusable }: { sources: ResultSource[]; focusable?: boolean }) {
  if (!sources.length) return null;
  return (
    <span className="inline-flex gap-1">
      {sources.map((s) => (
        <SourceLabel key={s} source={s} focusable={focusable} />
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
  ok: "border-ok/40 bg-ok-soft text-ok-ink",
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
      className={cn(
        "inline-flex h-5 items-center gap-1 rounded-full border px-2 text-xs leading-none whitespace-nowrap",
        CHIP_STYLE[tone],
        className,
      )}
    >
      {children}
      {title && <span className="sr-only">. {title}</span>}
    </span>
  );
}

/** Tiêu đề mục trong bảng chi tiết: chữ đậm, có số đếm, không nhãn phụ phía trên. */
export function SectionTitle({ children, count, aside }: { children: ReactNode; count?: number; aside?: ReactNode }) {
  return (
    <div className="mb-2 flex items-baseline justify-between gap-2">
      <h3 className="text-ui-sm font-semibold text-ink">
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
      className="relative block h-1.5 w-full overflow-hidden rounded-full bg-rule-strong/60"
    >
      <span
        className={cn(
          "absolute inset-y-0 left-0",
          tone === "primary" ? "bg-primary" : tone === "p1" ? "bg-p1-solid" : "bg-ink",
        )}
        style={{ width: `${pct}%` }}
      />
    </span>
  );
}
