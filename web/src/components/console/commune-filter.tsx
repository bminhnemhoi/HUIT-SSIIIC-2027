"use client";

import { XIcon } from "lucide-react";
import { useCallback, useEffect, useId, useMemo, useState, type KeyboardEvent } from "react";
import { communeKey } from "@/lib/address";
import { useCommunes } from "@/lib/api/gd1-queries";
import type { CommuneEntry } from "@/lib/api/gd1-types";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./error-notice";

/** Gõ từ chừng này ký tự mới hỏi danh mục xã. */
const MIN_CHARS = 2;
/** Số gợi ý tối đa hiện một lúc. */
const MAX_SUGGESTIONS = 6;
/** Trễ trước khi hỏi danh mục: không gửi một yêu cầu cho mỗi phím gõ. */
const DEBOUNCE_MS = 300;

interface Props {
  /** Tên xã MỚI đang lọc, ví dụ "Xã Hòa Thịnh". */
  value: string[];
  /** Số sự vụ đang mở của từng xã (khóa `communeKey`); chip xã đang lọc ghi kèm, ví dụ "Xã Hòa Mỹ 3". */
  counts?: Record<string, number>;
  onChange: (next: string[]) => void;
}

/**
 * Ô chọn nhiều xã cho hàng đợi (F12 T042, AC-F12-17): gõ tên mới hoặc tên cũ không dấu, gợi ý tối đa 6 xã mới kèm
 * tên cũ; chọn xong thành chip tròn có nút bỏ. Bàn phím: mũi tên chọn gợi ý, Enter chọn, Esc đóng gợi ý mà không
 * lùi bước ở bàn trực. Danh mục chỉ được hỏi khi đã gõ đủ 2 ký tự, sau khi hoãn.
 */
export function CommuneFilter({ value, counts, onChange }: Props) {
  const listId = useId();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [items, setItems] = useState<CommuneEntry[]>([]);
  const debounced = useDebouncedValue(text, DEBOUNCE_MS);
  const typed = text.trim();
  const term = debounced.trim();
  // Chỉ hỏi danh mục khi giá trị đã hoãn khớp chữ đang gõ: không hiện gợi ý cũ của lần gõ trước.
  const ready = term.length >= MIN_CHARS && term === typed;
  const selected = useMemo(() => new Set(value.map(communeKey)), [value]);
  const listOpen = open && ready && items.length > 0;
  const act = active >= 0 && active < items.length ? active : -1;
  const optionId = (i: number) => `${listId}-${i}`;
  const onItems = useCallback((next: CommuneEntry[]) => setItems(next), []);

  const close = () => {
    setOpen(false);
    setActive(-1);
    setItems([]);
  };

  const pick = (entry: CommuneEntry) => {
    const key = communeKey(entry.name);
    if (!value.some((name) => communeKey(name) === key)) onChange([...value, entry.name]);
    setText("");
    setItems([]);
    setOpen(false);
    setActive(-1);
  };

  const remove = (name: string) => onChange(value.filter((n) => n !== name));

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.nativeEvent.isComposing) return; // đang gõ bộ gõ tiếng Việt (IME)
    switch (e.key) {
      case "ArrowDown":
        if (!listOpen) {
          if (ready) {
            e.preventDefault();
            setOpen(true);
          }
          return;
        }
        e.preventDefault();
        setActive((i) => (i + 1) % items.length);
        break;
      case "ArrowUp":
        if (!listOpen) return;
        e.preventDefault();
        setActive((i) => (i <= 0 ? items.length - 1 : i - 1));
        break;
      case "Enter":
        if (!listOpen) return;
        e.preventDefault();
        pick(items[act >= 0 ? act : 0]);
        break;
      case "Escape":
        if (open) {
          // Đóng gợi ý ngay tại đây để bàn trực không lùi thêm một bước (đóng ô tìm).
          e.preventDefault();
          close();
        }
        break;
    }
  };

  return (
    <div className="shrink-0 px-3 py-2">
      {value.length > 0 && (
        <ul aria-label="Xã đang lọc" className="mb-2 flex flex-wrap gap-1">
          {value.map((name) => (
            <li
              key={name}
              className="inline-flex h-10 items-center gap-1 rounded-full bg-select pr-0 pl-3 text-ui-sm text-ink"
            >
              <span className="whitespace-nowrap">{name}</span>
              <span className="tabular text-ink-soft">
                <span className="sr-only">, </span>
                {counts?.[communeKey(name)] ?? 0}
                <span className="sr-only"> sự vụ đang mở</span>
              </span>
              <button
                type="button"
                aria-label={`Bỏ lọc ${name}`}
                onClick={() => remove(name)}
                className="grid size-10 shrink-0 place-items-center rounded-full text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
              >
                <XIcon className="size-4" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="relative">
        <input
          type="text"
          role="combobox"
          aria-label="Lọc theo xã"
          aria-autocomplete="list"
          aria-expanded={listOpen}
          aria-controls={listOpen ? listId : undefined}
          aria-activedescendant={listOpen && act >= 0 ? optionId(act) : undefined}
          placeholder="Lọc theo xã, gõ tên cũ cũng được"
          autoComplete="off"
          spellCheck={false}
          value={text}
          onChange={(e) => {
            const next = e.target.value;
            setText(next);
            setItems([]);
            setActive(-1);
            setOpen(next.trim().length >= MIN_CHARS);
          }}
          onFocus={() => {
            if (ready) setOpen(true);
          }}
          onKeyDown={onKeyDown}
          onBlur={close}
          className="h-10 w-full rounded-control border border-rule-strong bg-panel px-3 text-ui-sm text-ink placeholder:text-ink-faint focus-visible:border-primary"
        />
        {open && ready && (
          <CommuneSuggestions
            id={listId}
            term={term}
            selected={selected}
            active={act}
            onActive={setActive}
            onItems={onItems}
            onPick={pick}
          />
        )}
      </div>
    </div>
  );
}

/** Phần gọi danh mục xã: chỉ gắn khi đã gõ đủ 2 ký tự, nên chưa gõ thì không có yêu cầu nào. */
function CommuneSuggestions({
  id,
  term,
  selected,
  active,
  onActive,
  onItems,
  onPick,
}: {
  id: string;
  term: string;
  selected: Set<string>;
  active: number;
  onActive: (i: number) => void;
  onItems: (items: CommuneEntry[]) => void;
  onPick: (entry: CommuneEntry) => void;
}) {
  const q = useCommunes(term);
  const items = useMemo(() => {
    const out: CommuneEntry[] = [];
    const seen = new Set<string>();
    for (const e of q.data ?? []) {
      const key = communeKey(e.name);
      if (selected.has(key) || seen.has(key)) continue;
      seen.add(key);
      out.push(e);
      if (out.length >= MAX_SUGGESTIONS) break;
    }
    return out;
  }, [q.data, selected]);

  useEffect(() => {
    onItems(items);
  }, [items, onItems]);

  if (q.isError) return <ErrorNotice error={q.error} />;
  if (items.length === 0) {
    return q.isPending || q.isFetching ? (
      <p className="mt-1 px-3 py-2 text-ui-sm text-ink-soft" role="status">
        Đang tìm xã…
      </p>
    ) : (
      <p className="mt-1 px-3 py-2 text-ui-sm text-ink-soft">Không thấy xã nào khớp.</p>
    );
  }
  return (
    <ul
      id={id}
      role="listbox"
      aria-label="Gợi ý xã"
      className="mt-1 max-h-64 overflow-y-auto rounded-control border border-rule bg-panel py-1"
    >
      {items.map((e, i) => (
        <li
          key={e.commune_code}
          id={`${id}-${i}`}
          role="option"
          aria-selected={i === active}
          onMouseDown={(ev) => ev.preventDefault()}
          onMouseMove={() => {
            if (i !== active) onActive(i);
          }}
          onClick={() => onPick(e)}
          className={cn(
            "flex min-h-10 cursor-pointer flex-wrap items-baseline gap-x-1 px-3 py-2 text-ui-sm",
            i === active ? "bg-select" : "hover:bg-secondary",
          )}
        >
          <span className="font-medium text-ink">{e.name}</span>
          {e.old_names.length > 0 && <span className="text-ink-soft">(tên cũ: {e.old_names.join(", ")})</span>}
        </li>
      ))}
    </ul>
  );
}
