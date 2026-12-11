"use client";

import { useSyncExternalStore } from "react";

/** Đọc một media query; trên máy chủ trả `fallback` để bản dựng tĩnh khớp bố cục máy tính. */
export function useMedia(query: string, fallback = true): boolean {
  return useSyncExternalStore(
    (cb) => {
      const mq = window.matchMedia(query);
      mq.addEventListener("change", cb);
      return () => mq.removeEventListener("change", cb);
    },
    () => window.matchMedia(query).matches,
    () => fallback,
  );
}
