"use client";

import { useCallback, useState, useSyncExternalStore } from "react";
import { drawsOnCpu } from "@/components/province3d/gpu";
import { useMedia } from "@/lib/use-media";

export type RenderMode = "3d" | "2d" | "none";
type Choice = "3d" | "2d";

const KEY = "sandbox.mode";
/** Dưới 768 px chỉ có bản 2D: màn hình điện thoại không đủ chỗ cho góc nghiêng và bảng số (AC-F40-24). */
const PHONE = "(max-width: 767px)";

type Gpu = "manh" | "cpu" | "khong";
let gpu: Gpu | null = null;

/** Máy có vẽ được bản đồ không, và vẽ bằng card hay bằng CPU. Hỏi một lần cho cả phiên. */
function readGpu(): Gpu {
  gpu ??= document.createElement("canvas").getContext("webgl2") === null ? "khong" : drawsOnCpu() ? "cpu" : "manh";
  return gpu;
}

function readSaved(): Choice | null {
  try {
    const saved = window.localStorage.getItem(KEY);
    return saved === "2d" || saved === "3d" ? saved : null;
  } catch {
    return null;
  }
}

const never = () => () => {};

/**
 * Chọn bản vẽ (F40 T047): không có WebGL thì "none" (thanh trượt và bảng số vẫn dùng được); màn hẹp luôn 2D; giảm chuyển động,
 * máy vẽ bằng CPU hay lần trước đã chọn 2D thì mở ở 2D. Người dùng đổi được, máy nhớ lựa chọn.
 */
export function useRenderMode() {
  const phone = useMedia(PHONE, false);
  const reduced = useMedia("(prefers-reduced-motion: reduce)", false);
  const machine = useSyncExternalStore<Gpu | null>(never, readGpu, () => null);
  const saved = useSyncExternalStore<Choice | null>(never, readSaved, () => null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const [broken, setBroken] = useState(false);

  const choose = useCallback((next: Choice) => {
    setChoice(next);
    try {
      window.localStorage.setItem(KEY, next);
    } catch {
      /* trình duyệt chặn bộ nhớ: chỉ đổi trong phiên này */
    }
  }, []);
  const fail = useCallback(() => setBroken(true), []);

  let mode: RenderMode | null = null; // null: đang dựng tĩnh, chưa biết máy
  if (machine !== null) {
    if (broken || machine === "khong") mode = "none";
    else if (phone) mode = "2d";
    else mode = choice ?? (reduced || machine === "cpu" ? "2d" : (saved ?? "3d"));
  }
  return { mode, choose, fail, phone, reduced, decided: choice !== null || saved !== null };
}
