"use client";

import { cn } from "@/lib/utils";
import { XIcon } from "lucide-react";
import { useEffect, useRef } from "react";
import { PriorityBadge } from "@/components/console/marks";
import type { IncidentView } from "@/lib/api/types";
import { CLOSED_STATES, HAZARD_VI, STATE_VI } from "@/lib/vocab";

function line(i: IncidentView): string {
  const parts = [i.location.commune ?? "Chưa rõ xã"];
  if (i.hazards.length) parts.push(i.hazards.map((h) => HAZARD_VI[h] ?? h).join(", "));
  parts.push(i.people_count ? `${i.people_count} người` : "chưa rõ số người");
  return parts.join(" · ");
}

/**
 * Danh sách sự vụ tại một điểm trên bản đồ: mở khi bấm một nhóm trùng tọa độ (thường là tâm xã ước lượng) hoặc
 * không tách được ở mức phóng to tối đa. Mỗi dòng là một nút chọn sự vụ; Esc hoặc nút X để đóng.
 */
export function SpotList({
  items,
  samePlace,
  selectedId,
  onSelect,
  onClose,
}: {
  items: IncidentView[];
  samePlace: boolean;
  selectedId: string | null;
  onSelect: (id: string) => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  // Mở bằng chuột trên bản đồ: đưa tiêu điểm vào danh sách để đọc và chọn tiếp bằng bàn phím (Tab, Enter).
  useEffect(() => {
    ref.current?.focus({ preventScroll: true });
  }, []);

  return (
    <div
      ref={ref}
      role="dialog"
      aria-labelledby="spot-title"
      aria-describedby="spot-hint"
      tabIndex={-1}
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          e.stopPropagation();
          onClose();
        }
      }}
      className="absolute top-[calc(var(--mi-t,0px)+12px)] right-[calc(var(--mi-r,0px)+56px)] z-20 flex max-h-[calc(100%-var(--mi-t,0px)-var(--mi-b,0px)-1.5rem)] w-[min(20rem,calc(100%-var(--mi-l,0px)-var(--mi-r,0px)-4.5rem))] flex-col rounded-control glass spot-pop outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      <div className="flex items-start gap-2 border-b border-rule px-3 pt-2 pb-2">
        <div className="min-w-0 flex-1">
          <h3 id="spot-title" className="text-ui-sm font-semibold text-ink">
            {items.length} sự vụ {samePlace ? "cùng một vị trí" : "ở rất gần nhau"}
          </h3>
          <p id="spot-hint" className="mt-0.5 text-xs text-ink-soft">
            {samePlace
              ? "Trùng tọa độ, thường là tâm xã hoặc tâm thôn ước lượng."
              : "Không tách được trên bản đồ ở mức phóng to tối đa."}{" "}
            Chọn từng sự vụ để xem chi tiết.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Đóng danh sách (Esc)"
          className="-mr-1 grid size-7 shrink-0 place-items-center rounded-control text-ink-soft hover:bg-secondary hover:text-ink"
        >
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>
      <ul aria-label="Sự vụ tại vị trí này" className="min-h-0 flex-1 overflow-y-auto">
        {items.map((i) => {
          const selected = i.incident_id === selectedId;
          const closed = CLOSED_STATES.includes(i.state);
          return (
            <li key={i.incident_id}>
              <button
                type="button"
                aria-current={selected || undefined}
                onClick={() => onSelect(i.incident_id)}
                className={cn(
                  "block w-full border-b border-rule px-3 py-1.5 text-left outline-offset-[-2px] last:border-b-0",
                  selected ? "bg-select ring-1 ring-primary ring-inset" : "hover:bg-secondary/70",
                )}
              >
                <span className="flex items-center gap-2">
                  <PriorityBadge priority={i.priority} focusable={false} />
                  <span className="font-mono text-ui-sm font-semibold tracking-wide text-ink">{i.ticket_code ?? "—"}</span>
                  <span className={cn("min-w-0 flex-1 truncate text-right text-xs", closed ? "text-ink-soft" : "text-ink")}>
                    {STATE_VI[i.state]}
                  </span>
                </span>
                <span className="mt-0.5 block truncate text-xs text-ink-soft">{line(i)}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
