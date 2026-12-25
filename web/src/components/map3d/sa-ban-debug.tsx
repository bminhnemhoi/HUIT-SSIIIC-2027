"use client";

/**
 * Hộp đo hiệu năng cho máy demo. Chỉ hiện khi trang mở với `?debug=1`; không có tham số đó thì không vẽ gì và không
 * đặt đồng hồ nào, nên không ảnh hưởng buổi demo.
 */
import { useEffect, useState, useSyncExternalStore } from "react";
import { type DebugReading, debugLinesVi, isDebugOn } from "./debug";

const never = () => () => undefined;

export function SaBanDebug({ read }: { read: () => DebugReading | null }) {
  // Địa chỉ trang không đổi trong phiên; trên máy chủ luôn tắt để lần vẽ đầu khớp với trình duyệt.
  const on = useSyncExternalStore(never, () => isDebugOn(window.location.search), () => false);
  const [lines, setLines] = useState<string[]>([]);
  useEffect(() => {
    if (!on) return;
    const tick = () => {
      const r = read();
      setLines(r ? debugLinesVi(r) : ["chưa có cảnh"]);
    };
    tick();
    const id = window.setInterval(tick, 500);
    return () => window.clearInterval(id);
  }, [on, read]);
  if (!on) return null;
  return (
    <aside
      aria-label="Đo hiệu năng"
      className="pointer-events-none absolute bottom-3 left-3 rounded-control border border-rule bg-panel/95 px-2.5 py-1.5 font-mono text-xs leading-snug text-ink"
    >
      {lines.map((l) => (
        <p key={l}>{l}</p>
      ))}
    </aside>
  );
}
