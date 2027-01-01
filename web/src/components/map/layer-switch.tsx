import { cn } from "@/lib/utils";

/** Công tắc lớp: cả hàng bấm được, cao 40 px; trạng thái nói bằng chữ và hình, không chỉ màu. */
export function LayerSwitch({
  label,
  on,
  note,
  onChange,
  children,
}: {
  label: string;
  on: boolean;
  note: string;
  onChange: (on: boolean) => void;
  children: React.ReactNode;
}) {
  return (
    <li>
      <button
        type="button"
        role="switch"
        aria-checked={on}
        onClick={() => onChange(!on)}
        className="flex min-h-10 w-full items-center gap-2 rounded-control px-2 py-1 text-left text-ink transition-colors hover:bg-secondary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
      >
        {children}
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">{label}</span>
          <span className="block text-xs text-ink-soft">{note}</span>
        </span>
        <span
          className={cn(
            "relative h-5 w-9 shrink-0 rounded-full border transition-colors",
            on ? "border-ink bg-ink" : "border-rule-strong bg-secondary",
          )}
          aria-hidden
        >
          <span
            className={cn(
              "absolute top-0.5 left-0.5 size-3.5 rounded-full transition-transform",
              on ? "translate-x-4 bg-panel" : "bg-ink-soft",
            )}
          />
        </span>
      </button>
    </li>
  );
}
