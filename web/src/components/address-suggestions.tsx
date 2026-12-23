"use client";

import { MapPinIcon } from "lucide-react";
import { Popover as PopoverPrimitive } from "radix-ui";
import type { RefObject } from "react";
import type { GeoSuggestion } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { GeoSourceBadge } from "./geo-source-badge";

export interface SuggestionsProps {
  anchorRef: RefObject<HTMLDivElement | null>;
  listId: string;
  optionId: (i: number) => string;
  items: GeoSuggestion[];
  active: number;
  onActive: (i: number) => void;
  onPick: (s: GeoSuggestion) => void;
  onClose: () => void;
  lg: boolean;
  verbose: boolean;
  empty: boolean;
  note: string | null;
}

/**
 * Danh sách gợi ý của `AddressCombobox`, tải riêng khi cần. Nằm trong portal (Radix Popover, chỉ dùng phần định vị): không
 * bị khung cuộn cắt và tự lật lên trên khi phía dưới không đủ chỗ.
 */
export function AddressSuggestions({
  anchorRef,
  listId,
  optionId,
  items,
  active,
  onActive,
  onPick,
  onClose,
  lg,
  verbose,
  empty,
  note,
}: SuggestionsProps) {
  const fromGoong = items.some((s) => s.provider === "goong");
  return (
    <PopoverPrimitive.Root open onOpenChange={(o) => !o && onClose()} modal={false}>
      <PopoverPrimitive.Anchor virtualRef={anchorRef as RefObject<HTMLDivElement>} />
      <PopoverPrimitive.Portal>
        <PopoverPrimitive.Content
          role="presentation"
          side="bottom"
          align="start"
          sideOffset={4}
          collisionPadding={8}
          hideWhenDetached
          onOpenAutoFocus={(e) => e.preventDefault()}
          onCloseAutoFocus={(e) => e.preventDefault()}
          onInteractOutside={(e) => {
            if (anchorRef.current?.contains(e.target as Node)) e.preventDefault();
          }}
          style={{ width: "var(--radix-popover-trigger-width)" }}
          className={cn(
            "z-50 flex max-h-(--radix-popover-content-available-height) flex-col overflow-hidden rounded-md bg-popover text-popover-foreground shadow-lg",
            lg ? "border-2 border-ink/70" : "border border-rule-strong/70",
          )}
        >
          <ul
            id={listId}
            role="listbox"
            aria-label="Gợi ý địa chỉ"
            hidden={!items.length}
            className={cn("min-h-0 overflow-y-auto py-1", lg ? "max-h-80" : "max-h-64")}
          >
            {items.map((s, i) => (
              <li
                key={`${s.place_ref ?? s.label}-${i}`}
                id={optionId(i)}
                role="option"
                aria-selected={i === active}
                onMouseDown={(e) => e.preventDefault()}
                onMouseMove={() => {
                  if (i !== active) onActive(i);
                }}
                onClick={() => onPick(s)}
                className={cn(
                  "flex cursor-pointer items-start gap-2",
                  lg ? "min-h-12 px-3 py-2" : "px-2 py-1.5",
                  i === active ? "bg-select" : "hover:bg-secondary",
                )}
              >
                <MapPinIcon className={cn("shrink-0 text-ink-soft", lg ? "mt-0.5 size-5" : "mt-px size-3.5")} aria-hidden />
                <span className="min-w-0 flex-1">
                  <span className={cn("block font-medium text-ink", lg ? "text-ui-lg leading-snug" : "text-ui-sm")}>
                    {s.label}
                  </span>
                  {s.secondary && (
                    <span className={cn("block text-ink-soft", lg ? "text-ui-md leading-snug" : "text-xs")}>
                      {s.secondary}
                    </span>
                  )}
                </span>
                {verbose && <GeoSourceBadge source={s.source} provider={s.provider} />}
              </li>
            ))}
          </ul>
          {(empty || note || fromGoong) && (
            <div
              className={cn(
                "shrink-0 space-y-0.5 text-ink-soft",
                lg ? "px-3 py-2 text-sm" : "px-2 py-1.5 text-xs",
                items.length > 0 && "border-t border-rule",
              )}
            >
              {empty && <p>Không có gợi ý phù hợp.</p>}
              {note && <p>{note}</p>}
              {fromGoong && <p>Gợi ý địa chỉ: Goong</p>}
            </div>
          )}
        </PopoverPrimitive.Content>
      </PopoverPrimitive.Portal>
    </PopoverPrimitive.Root>
  );
}
