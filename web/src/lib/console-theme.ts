"use client";

import { useSyncExternalStore } from "react";

function subscribeTheme(cb: () => void) {
  const obs = new MutationObserver(cb);
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  return () => obs.disconnect();
}

/** true khi bàn trực đang ở chế độ sáng "sổ sách"; mặc định tối như Folio. */
export function useLightTheme(): boolean {
  return useSyncExternalStore(
    subscribeTheme,
    () => document.documentElement.dataset.theme === "light",
    () => false,
  );
}
