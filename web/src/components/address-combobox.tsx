"use client";

import { classList } from "@/lib/class-list";
import { Loader2Icon } from "lucide-react";
import { useId, useRef, useState, type ComponentType, type KeyboardEvent } from "react";
import { GEO_SUGGEST_MIN_CHARS, useGeoSuggest } from "@/lib/api/queries";
import type { GeoSuggestion } from "@/lib/api/types";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import type { SuggestionsProps } from "./address-suggestions";

// Danh sách nổi cần thư viện định vị (khoảng 60 KB nén): chỉ tải khi người dùng chạm vào ô, để form của người dân mở nhanh
// trên mạng yếu (F05 T039). Chưa tải được thì ô nhập vẫn gõ và gửi bình thường, lần chạm sau thử lại. Không dùng
// `next/dynamic`: tải hỏng thì nó ném lỗi khi vẽ và làm mất cả form.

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
 * Danh sách nổi ở `address-suggestions.tsx`. Tiêu điểm luôn ở ô nhập.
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
  const [Suggestions, setSuggestions] = useState<ComponentType<SuggestionsProps> | null>(null);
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
  const lg = size === "lg";
  const optionId = (i: number) => `${listId}-${i}`;

  const loadSuggestions = () => {
    if (Suggestions) return;
    void import("./address-suggestions").then(
      (m) => setSuggestions(() => m.AddressSuggestions),
      () => undefined,
    );
  };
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
    <>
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
          onFocus={loadSuggestions}
          onKeyDown={onKeyDown}
          onBlur={close}
          className={classList(
            "w-full min-w-0 rounded-md bg-panel text-ink placeholder:text-ink-soft/80 focus-visible:border-ring",
            lg
              ? "h-12 border-2 border-input pr-10 pl-3 text-ui-lg"
              : "h-8 border border-input pr-8 pl-2 text-ui-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
          )}
        />
        {open && ready && q.isFetching && (
          <Loader2Icon
            className={classList("absolute top-1/2 -translate-y-1/2 animate-spin text-ink-soft", lg ? "right-3 size-5" : "right-2 size-4")}
            aria-hidden
          />
        )}
      </div>
      {popupOpen && Suggestions && (
        <Suggestions
          anchorRef={anchorRef}
          listId={listId}
          optionId={optionId}
          items={listOpen ? items : []}
          active={act}
          onActive={setActive}
          onPick={pick}
          onClose={close}
          lg={lg}
          verbose={verbose}
          empty={empty}
          note={note}
        />
      )}
      <p className="sr-only" aria-live="polite">
        {listOpen ? `${items.length} gợi ý. Dùng phím mũi tên lên, xuống để chọn, Enter để dùng.` : ""}
      </p>
    </>
  );
}
