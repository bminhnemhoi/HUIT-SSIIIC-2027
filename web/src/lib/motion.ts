"use client";

import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { type RefObject, useEffect } from "react";

gsap.registerPlugin(useGSAP);

/** Đường cong chung: ra nhanh, đáp êm (khớp --ease-out của DESIGN.md). */
export const EASE_OUT = "power3.out";

/**
 * Nhịp vào cảnh dùng chung trong phạm vi `scope`:
 * - `[data-panel]`: tấm kính/giấy trượt nhẹ vào theo hướng `data-panel` (left | right | up), so le.
 * - `[data-reveal]`: dòng nội dung hiện lên từng dòng.
 * - `[data-bar]`: thanh chạy từ trái sang.
 * Người dùng bật "giảm chuyển động" thì mọi thứ hiện thẳng, không chạy hiệu ứng.
 */
export function useEntrance(scope: RefObject<HTMLElement | null>, deps: unknown[] = []) {
  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const tl = gsap.timeline({ defaults: { ease: EASE_OUT } });
        const panels = gsap.utils.toArray<HTMLElement>("[data-panel]");
        panels.forEach((el, i) => {
          const dir = el.dataset.panel;
          tl.from(
            el,
            {
              autoAlpha: 0,
              x: dir === "left" ? -24 : dir === "right" ? 24 : 0,
              y: dir === "up" ? 18 : 0,
              scale: 0.985,
              duration: 0.6,
              clearProps: "transform,opacity,visibility",
            },
            i * 0.07,
          );
        });
        const lines = gsap.utils.toArray<HTMLElement>("[data-reveal]");
        if (lines.length) {
          tl.from(
            lines,
            { autoAlpha: 0, y: 6, duration: 0.3, stagger: 0.025, clearProps: "transform,opacity,visibility" },
            panels.length ? 0.12 : 0,
          );
        }
        const bars = gsap.utils.toArray<HTMLElement>("[data-bar]");
        if (bars.length) {
          tl.from(bars, { scaleX: 0.02, transformOrigin: "left center", duration: 0.7, ease: "expo.out" }, 0.1);
        }
      });
      return () => mm.revert();
    },
    { scope, dependencies: deps, revertOnUpdate: true },
  );
}

/** Tấm cấp cao nhất trong trang (kính, giấy), không lấy tấm lồng nhau hay thẻ nằm trong bản đồ. */
const TOP_PANELS =
  ":is(.glass, .paper):not(:is(.glass, .paper, .map-inset) :is(.glass, .paper))";

/**
 * Mỗi lần đổi trang: các tấm kính/giấy trượt lên so le.
 * Dùng Web Animations API (không ghi thuộc tính style), nên không lệch với HTML máy chủ khi trang còn đang hydrate,
 * và chạy trên compositor nên vẫn mượt khi trang đang tải dữ liệu.
 */
export function usePageEntrance(scope: RefObject<HTMLElement | null>, key: string) {
  useEffect(() => {
    const root = scope.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const anims = Array.from(root.querySelectorAll<HTMLElement>(TOP_PANELS)).map((el, i) =>
      el.animate(
        [
          { opacity: 0, transform: "translateY(18px) scale(0.985)" },
          { opacity: 1, transform: "none" },
        ],
        { duration: 560, delay: i * 60, easing: "cubic-bezier(0.23, 1, 0.32, 1)", fill: "backwards" },
      ),
    );
    return () => anims.forEach((a) => a.cancel());
  }, [scope, key]);
}
