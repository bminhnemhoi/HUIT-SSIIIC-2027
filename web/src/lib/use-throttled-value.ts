"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Giữ lại giá trị mới nhất nhưng chỉ đẩy ra tối đa một lần mỗi `ms`: lần đổi đầu tiên sau khoảng lặng ≥ `ms` cập
 * nhật ngay trong effect; các lần đổi tiếp trong `ms` chỉ giữ bản mới nhất và cập nhật một lần khi hết `ms`. Bản
 * cuối cùng không bao giờ mất; timer được dọn khi unmount.
 */
export function useThrottledValue<T>(value: T, ms: number): T {
  const [throttled, setThrottled] = useState(value);
  const latest = useRef(value);
  const lastAt = useRef(Number.NEGATIVE_INFINITY);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    latest.current = value;
    const now = Date.now();
    const elapsed = now - lastAt.current;
    if (elapsed >= ms) {
      if (timer.current) {
        clearTimeout(timer.current);
        timer.current = null;
      }
      lastAt.current = now;
      setThrottled(value);
      return;
    }
    if (timer.current) return;
    timer.current = setTimeout(() => {
      timer.current = null;
      lastAt.current = Date.now();
      setThrottled(latest.current);
    }, ms - elapsed);
  }, [value, ms]);

  useEffect(
    () => () => {
      if (timer.current) {
        clearTimeout(timer.current);
        timer.current = null;
      }
    },
    [],
  );

  return throttled;
}
