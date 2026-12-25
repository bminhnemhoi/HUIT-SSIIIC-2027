import { cn } from "@/lib/utils";
import type { GeoSource } from "@/lib/api/types";
import { GEO_SOURCE_LONG_VI, GEO_SOURCE_VI } from "@/lib/address";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

const STYLE: Record<GeoSource, string> = {
  live: "bg-ink text-panel border-ink",
  cached: "border-ink-soft text-ink",
  local: "border-dashed border-ink-soft text-ink",
};

/** Nhãn nguồn của một kết quả vị trí (bất biến 7): trực tiếp / bộ đệm / cục bộ, cùng ngôn ngữ hình với live/cached/rules. */
export function GeoSourceBadge({ source, provider, className }: { source: GeoSource; provider?: string; className?: string }) {
  const who = provider && provider !== "local" ? ` (${provider === "goong" ? "Goong" : provider})` : "";
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            tabIndex={0}
            className={cn(
              "inline-flex h-5 shrink-0 items-center rounded-full border px-1.5 text-xs leading-none whitespace-nowrap",
              STYLE[source],
              className,
            )}
          >
            <span className="sr-only">Nguồn: </span>
            {GEO_SOURCE_VI[source]}
          </span>
        </TooltipTrigger>
        <TooltipContent>{GEO_SOURCE_LONG_VI[source] + who}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
