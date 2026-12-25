"use client";

import { useEffect, useState } from "react";

/** Giá trị trễ `ms` mili giây sau lần đổi cuối (dùng cho ô gợi ý địa chỉ: không hỏi backend mỗi phím gõ). */
export function useDebouncedValue<T>(value: T, ms: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setDebounced(value), ms);
    return () => window.clearTimeout(t);
  }, [value, ms]);
  return debounced;
}
