"use client";

import { useCallback, useState, useSyncExternalStore } from "react";
import { drawsOnCpu } from "@/components/province3d/gpu";

export type DeskMapMode = "3d" | "2d";

const KEY = "desk.map";
const never = () => () => {};

/** Máy vẽ được 3D bằng card đồ họa không. Hỏi một lần cho cả phiên. */
let strong: boolean | null = null;
const readStrong = () => (strong ??= document.createElement("canvas").getContext("webgl2") !== null && !drawsOnCpu());

function readSaved(): DeskMapMode | null {
  try {
    const v = window.localStorage.getItem(KEY);
    return v === "2d" || v === "3d" ? v : null;
  } catch {
    return null;
  }
}

/**
 * Bản đồ của Bàn trực: mặc định 3D. Máy không có card đồ họa và màn hẹp thì mở ở 2D; dựng 3D hỏng thì về 2D cho hết phiên.
 * `mode` là `null` trong lúc dựng tĩnh, khi chưa biết máy.
 */
export function useDeskMap(narrow: boolean) {
  const machine = useSyncExternalStore<boolean | null>(never, readStrong, () => null);
  const saved = useSyncExternalStore<DeskMapMode | null>(never, readSaved, () => null);
  const [choice, setChoice] = useState<DeskMapMode | null>(null);
  const [broken, setBroken] = useState(false);
  const choose = useCallback((next: DeskMapMode) => {
    setChoice(next);
    setBroken(false);
    try {
      window.localStorage.setItem(KEY, next);
    } catch {
      /* trình duyệt chặn bộ nhớ: chỉ đổi trong phiên này */
    }
  }, []);
  const fail = useCallback(() => setBroken(true), []);
  const mode: DeskMapMode | null = machine === null ? null : narrow || broken ? "2d" : (choice ?? saved ?? (machine ? "3d" : "2d"));
  return { mode, choose, fail, broken };
}
