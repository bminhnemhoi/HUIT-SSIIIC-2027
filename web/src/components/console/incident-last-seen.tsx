import { BatteryLowIcon } from "lucide-react";
import type { IncidentDetail } from "@/lib/api/types";
import { fmtDateTime } from "@/lib/format";
import { Chip } from "./marks";

interface LastSeen {
  at: string;
  battery_pct: number;
  low_battery: boolean;
  source: "tra_loi_pin";
}

/** F16 T048. Chỉ đọc cờ do máy chủ tính từ câu trả lời gần nhất của người báo. */
export function IncidentLastSeen({ detail }: { detail: IncidentDetail & { last_seen?: LastSeen | null } }) {
  const seen = detail.last_seen;
  if (!seen) return null;

  return (
    <p className="flex flex-wrap items-center gap-2 px-5 pb-4 text-ui-sm text-ink-soft">
      <span>
        Lần cuối thấy <time className="tabular" dateTime={seen.at}>{fmtDateTime(seen.at)}</time>
      </span>
      {seen.low_battery ? (
        <Chip tone="warn">
          <BatteryLowIcon className="size-3.5" aria-hidden />
          Pin yếu {seen.battery_pct}%
        </Chip>
      ) : (
        <span className="tabular">Pin {seen.battery_pct}%</span>
      )}
    </p>
  );
}
