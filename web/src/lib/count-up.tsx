"use client";

import gsap from "gsap";
import { useEffect, useRef, useState } from "react";

/** Số chạy từ giá trị cũ tới giá trị mới (lần đầu từ 0). Giảm chuyển động thì nhảy thẳng tới số đích. */
export function CountUp({ value }: { value: number }) {
  const [shown, setShown] = useState(0);
  const from = useRef(0);
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const obj = { v: from.current };
    const tween = gsap.to(obj, {
      v: value,
      duration: reduce ? 0 : 0.9,
      ease: "power2.out",
      onUpdate: () => setShown(Math.round(obj.v)),
    });
    from.current = value;
    return () => {
      tween.kill();
    };
  }, [value]);
  return <span className="tabular">{shown}</span>;
}
