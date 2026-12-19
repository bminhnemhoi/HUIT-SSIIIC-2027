"use client";

import { cn } from "@/lib/utils";
import { Loader2Icon, MapPinIcon } from "lucide-react";
import { Popover as PopoverPrimitive } from "radix-ui";
import { useId, useRef, useState, type KeyboardEvent } from "react";
import { GEO_SUGGEST_MIN_CHARS, useGeoSuggest } from "@/lib/api/queries";
import type { GeoSuggestion } from "@/lib/api/types";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { GeoSourceBadge } from "./geo-source-badge";

/** Trễ trước khi hỏi gợi ý: đủ để không gửi một yêu cầu cho mỗi phím gõ. */
export const SUGGEST_DEBOUNCE_MS = 350;

interface Props {
  id: string;
  value: string;
  onChange: (text: string) => void;
  /** Người dùng chọn một gợi ý (chuột, chạm hoặc Enter). Nơi gọi quyết định làm gì với gợi ý. */
  onPick: (s: GeoSuggestion) => void;
  /** `false`: chỉ danh bạ cục bộ, backend không gọi Goong. */
  live: boolean;
  size?: "lg" | "sm";
  placeholder?: string;
  describedBy?: string;
  maxLength?: number;
  limit?: number;
  /**
   * Bàn trực: hiện nhãn nguồn từng gợi ý và lý do khi không có gợi ý trực tuyến.
   * Cổng người dân: im lặng (lỗi hay không có gợi ý thì người dân vẫn gõ và gửi bình thường).
   */
  verbose?: boolean;
}

/**
 * Ô địa chỉ có gợi ý theo mẫu combobox của WAI-ARIA APG (danh sách `listbox`):
 * ↓/↑ chọn gợi ý, Enter dùng gợi ý đang chọn, Esc đóng danh sách. Không bao giờ chặn việc gửi biểu mẫu.
 * Danh sách nổi nằm trong portal (Radix Popover, chỉ dùng phần định vị): không bị khung cuộn cắt và tự lật
 * lên trên khi phía dưới không đủ chỗ. Tiêu điểm luôn ở ô nhập.
 */
export function AddressCombobox({
  id,
  value,
  onChange,
  onPick,
  live,
  size = "lg",
  placeholder,
  describedBy,
  maxLength = 200,
  limit = 8,
  verbose = false,
}: Props) {
  const listId = `${useId()}-goi-y`;
  const anchorRef = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const debounced = useDebouncedValue(value, SUGGEST_DEBOUNCE_MS);
  const q = useGeoSuggest(open ? debounced : "", { live, limit });

  const text = value.trim();
  const ready = text.length >= GEO_SUGGEST_MIN_CHARS;
  const items = ready && !q.isError ? (q.data?.items ?? []) : [];
  const note = verbose && ready && !q.isError ? (q.data?.note_vi ?? null) : null;
  const settled = ready && !q.isFetching && q.data != null && debounced.trim() === text;
  const empty = verbose && settled && items.length === 0;
  const listOpen = open && items.length > 0;
  const popupOpen = open && (listOpen || empty || Boolean(note));
  const act = active < items.length ? active : -1;
  const fromGoong = items.some((s) => s.provider === "goong");
  const lg = size === "lg";
  const optionId = (i: number) => `${listId}-${i}`;

  const close = () => {
    setOpen(false);
    setActive(-1);
  };
  const pick = (s: GeoSuggestion) => {
    onPick(s);
    close();
  };

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.nativeEvent.isComposing) return; // đang gõ bộ gõ tiếng Việt (IME)
    switch (e.key) {
      case "ArrowDown":
        e.preventDefault();
        if (!open) setOpen(true);
        else if (items.length) setActive((act + 1) % items.length);
        break;
      case "ArrowUp":
        if (!items.length) return;
        e.preventDefault();
        setOpen(true);
        setActive(act <= 0 ? items.length - 1 : act - 1);
        break;
      case "Enter":
        if (listOpen && act >= 0) {
          e.preventDefault();
          pick(items[act]);
        }
        break;
      case "Escape":
        // Đóng cả khi gợi ý chưa về, để kết quả đến muộn không bật danh sách lên lại.
        if (open) {
          if (popupOpen) {
            e.preventDefault();
            e.stopPropagation();
          }
          close();
        }
        break;
    }
  };

  return (
    <PopoverPrimitive.Root open={popupOpen} onOpenChange={(o) => !o && close()} modal={false}>
      <PopoverPrimitive.Anchor asChild>
        <div ref={anchorRef} className="relative">
          <input
            id={id}
            type="text"
            role="combobox"
            aria-autocomplete="list"
            aria-expanded={listOpen}
            aria-controls={listOpen ? listId : undefined}
            aria-activedescendant={listOpen && act >= 0 ? optionId(act) : undefined}
            aria-describedby={describedBy}
            autoComplete="off"
            spellCheck={false}
            maxLength={maxLength}
            value={value}
            placeholder={placeholder}
            onChange={(e) => {
              onChange(e.target.value);
              setOpen(true);
              setActive(-1);
            }}
            onKeyDown={onKeyDown}
            onBlur={close}
            className={cn(
              "w-full min-w-0 rounded-md bg-panel text-ink placeholder:text-ink-soft/80 focus-visible:border-ring",
              lg
                ? "h-12 border-2 border-input pr-10 pl-3 text-[1.0625rem]"
                : "h-8 border border-input pr-8 pl-2 text-[0.8125rem] outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
            )}
          />
          {open && ready && q.isFetching && (
            <Loader2Icon
              className={cn("absolute top-1/2 -translate-y-1/2 animate-spin text-ink-soft", lg ? "right-3 size-5" : "right-2 size-4")}
              aria-hidden
            />
          )}
        </div>
      </PopoverPrimitive.Anchor>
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
            hidden={!listOpen}
            className={cn("min-h-0 overflow-y-auto py-1", lg ? "max-h-80" : "max-h-64")}
          >
            {items.map((s, i) => (
              <li
                key={`${s.place_ref ?? s.label}-${i}`}
                id={optionId(i)}
                role="option"
                aria-selected={i === act}
                onMouseDown={(e) => e.preventDefault()}
                onMouseMove={() => {
                  if (i !== act) setActive(i);
                }}
                onClick={() => pick(s)}
                className={cn(
                  "flex cursor-pointer items-start gap-2",
                  lg ? "min-h-12 px-3 py-2" : "px-2 py-1.5",
                  i === act ? "bg-select" : "hover:bg-secondary",
                )}
              >
                <MapPinIcon className={cn("shrink-0 text-ink-soft", lg ? "mt-0.5 size-5" : "mt-px size-3.5")} aria-hidden />
                <span className="min-w-0 flex-1">
                  <span className={cn("block font-medium text-ink", lg ? "text-[1.0625rem] leading-snug" : "text-[0.8125rem]")}>
                    {s.label}
                  </span>
                  {s.secondary && (
                    <span className={cn("block text-ink-soft", lg ? "text-[0.9375rem] leading-snug" : "text-xs")}>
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
                listOpen && "border-t border-rule",
              )}
            >
              {empty && <p>Không có gợi ý phù hợp.</p>}
              {note && <p>{note}</p>}
              {fromGoong && <p>Gợi ý địa chỉ: Goong</p>}
            </div>
          )}
        </PopoverPrimitive.Content>
      </PopoverPrimitive.Portal>
      <p className="sr-only" aria-live="polite">
        {listOpen ? `${items.length} gợi ý. Dùng phím mũi tên lên, xuống để chọn, Enter để dùng.` : ""}
      </p>
    </PopoverPrimitive.Root>
  );
}
