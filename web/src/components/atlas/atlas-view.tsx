"use client";

import { CountUp } from "@/lib/count-up";
import { cn } from "@/lib/utils";
import { ArrowRightIcon } from "lucide-react";
import Link from "next/link";
import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { useRef, useState } from "react";
import { EASE_OUT, useEntrance } from "@/lib/motion";
import { PROVINCES } from "./shapes";
import { SimulatedLabel } from "./simulated";

/** Cấp rủi ro lũ MÔ PHỎNG theo kịch bản S1 (11/2025). Không phải bản tin chính thức. */
const RISK: Record<string, { level: 1 | 2 | 3 | 4 | 5; note: string }> = {
  "66": { level: 4, note: "Lũ lớn trên sông Ba, Kỳ Lộ; 24 nơi cần cứu" },
  "56": { level: 3, note: "Mưa rất to vùng ven biển" },
  "52": { level: 3, note: "Lũ quét, sạt lở vùng núi" },
  "68": { level: 2, note: "Mưa to, nguy cơ sạt lở" },
  "51": { level: 2, note: "Mưa to diện rộng" },
  "48": { level: 1, note: "Mưa vừa" },
};
const RISK_FILL = [
  "",
  "var(--color-risk-1)",
  "var(--color-risk-2)",
  "var(--color-risk-3)",
  "var(--color-risk-4)",
  "var(--color-risk-5)",
];
const RISK_VI = ["", "Cấp 1", "Cấp 2", "Cấp 3", "Cấp 4", "Cấp 5"];

/** Tâm Đắk Lắk trên khung chiếu 420×700 (đo từ đường bao). */
const DL = { x: 177, y: 409 };

/** Atlas cả nước (S21, mô phỏng): 34 tỉnh nét mực tự vẽ, tô cấp rủi ro; bấm Đắk Lắk để vào bàn trực. */
export function AtlasView() {
  const [hover, setHover] = useState<string | null>(null);
  const ranked = PROVINCES.filter((p) => RISK[p.code]).sort(
    (a, b) => RISK[b.code].level - RISK[a.code].level,
  );
  const hovered = PROVINCES.find((p) => p.code === hover);
  const root = useRef<HTMLDivElement>(null);
  const figure = useRef<HTMLElement>(null);
  useEntrance(root);
  // Vào cảnh: nét các tỉnh tự vẽ so le, màu cấp rủi ro loang dần, rồi vòng định vị Đắk Lắk đập nhịp mãi.
  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const tl = gsap.timeline({ defaults: { ease: EASE_OUT } });
        tl.from("[data-prov]", { strokeDashoffset: 1, duration: 1.2, stagger: { each: 0.012, from: "start" }, ease: "power2.inOut" })
          .from("[data-land]", { fillOpacity: 0, duration: 0.6 }, 0.6)
          .from("[data-risk]", { fillOpacity: 0, duration: 0.7, stagger: 0.08 }, 0.9)
          .from("[data-dl-glow]", { scale: 0.3, opacity: 0, transformOrigin: "50% 50%", duration: 0.9, ease: "expo.out" }, 1.2)
          .from("[data-dl-dot]", { scale: 0.4, opacity: 0, transformOrigin: "50% 50%", duration: 0.5, ease: "back.out(3)" }, 1.3);
        gsap.fromTo(
          "[data-dl-ring]",
          { scale: 0.4, opacity: 0.9, transformOrigin: "50% 50%" },
          { scale: 1.6, opacity: 0, duration: 2.2, ease: "power1.out", stagger: { each: 1.1, repeat: -1 }, delay: 1.4 },
        );
      });
      return () => mm.revert();
    },
    { scope: figure },
  );

  return (
    <div ref={root} className="relative px-3 pb-24 lg:h-[calc(100dvh-88px)] lg:overflow-hidden lg:pr-4 lg:pb-0 lg:pl-0">
      <div className="grid gap-4 lg:h-full lg:grid-cols-[22rem_minmax(0,1fr)]">
        <div className="flex flex-col gap-3 lg:min-h-0">
          <section className="glass rounded-frame p-5">
            <p className="flex items-center gap-2 text-xs text-ink-soft">
              Toàn quốc, 21/11/2025 <SimulatedLabel />
            </p>
            <h1 className="mt-1.5 font-display text-ui-3xl leading-[1.1]">
              {ranked.length} tỉnh
              <br />
              <em className="text-primary">đang có cảnh báo lũ</em>
            </h1>
            <dl className="mt-4 flex justify-between gap-3 border-t border-rule pt-4">
              {(
                [
                  [
                    String(
                      ranked.filter((p) => RISK[p.code].level >= 4).length,
                    ),
                    "tỉnh cấp 4+",
                  ],
                  [
                    String(
                      ranked.filter((p) => RISK[p.code].level === 3).length,
                    ),
                    "tỉnh cấp 3",
                  ],
                  [
                    String(PROVINCES.filter((p) => p.code.length <= 2).length),
                    "tỉnh theo dõi",
                  ],
                ] as const
              ).map(([v, l]) => (
                <div key={l}>
                  <dd className="num text-ui-2xl">{/^\d+$/.test(v) ? <CountUp value={Number(v)} /> : v}</dd>
                  <dt className="mt-1.5 text-xs text-ink-soft">{l}</dt>
                </div>
              ))}
            </dl>
            <div className="mt-4 border-t border-rule pt-3">
              <ul
                className="flex gap-1"
                aria-label="Thang cấp độ rủi ro theo QĐ 18/2021, từ nhỏ tới thảm họa"
              >
                {[1, 2, 3, 4, 5].map((l) => (
                  <li
                    key={l}
                    className="grid h-6 flex-1 place-items-center rounded-control text-xs font-semibold text-atlas-risk-ink"
                    style={{ background: RISK_FILL[l] }}
                  >
                    {l}
                  </li>
                ))}
              </ul>
              <p className="mt-1.5 flex justify-between text-xs text-ink-soft">
                <span>rủi ro nhỏ</span>
                <span>thảm họa</span>
              </p>
            </div>
          </section>

          <section className="paper rounded-frame p-5">
            <p className="flex items-center justify-between">
              <span
                className="rounded-full px-2.5 py-0.5 text-xs font-semibold text-atlas-badge-white"
                style={{ background: "var(--color-risk-4)" }}
              >
                Cấp 4
              </span>
              <span className="text-xs text-ink-soft">Lũ, ngập lụt</span>
            </p>
            <h2 className="mt-2 font-display text-ui-3xl leading-none">
              Đắk Lắk
            </h2>
            <div className="mt-3 flex items-end gap-3">
              <span className="num text-[2.75rem]">24</span>
              <p className="pb-1.5 text-ui-base leading-snug">
                nơi cần cứu
                <span className="block text-xs text-ink-soft">
                  từ bàn trực xã, dữ liệu tổng hợp
                </span>
              </p>
            </div>
            <Link
              href="/"
              className="mt-4 flex h-11 items-center justify-center gap-2 rounded-full bg-primary text-ui-md font-semibold text-primary-foreground transition-transform duration-(--duration-base) hover:bg-primary/90 active:scale-[0.98]"
            >
              Mở bàn trực <ArrowRightIcon className="size-4" aria-hidden />
            </Link>
          </section>
          <section
            className="glass min-h-0 flex-1 overflow-y-auto rounded-frame p-2"
            aria-label="Tỉnh có cảnh báo"
          >
            <ul>
              {ranked.map((p) => (
                <li
                  key={p.code}
                  onMouseEnter={() => setHover(p.code)}
                  onMouseLeave={() => setHover(null)}
                  className={cn(
                    "flex items-center gap-3 rounded-control px-3 py-2.5 transition-colors duration-(--duration-base)",
                    hover === p.code && "bg-secondary",
                  )}
                >
                  <span
                    className="grid size-7 shrink-0 place-items-center rounded-control text-ui-xs font-semibold text-atlas-risk-ink"
                    style={{ background: RISK_FILL[RISK[p.code].level] }}
                  >
                    {RISK[p.code].level}
                  </span>
                  <span className="min-w-0">
                    <span className="block text-ui-base font-medium">
                      {p.name}
                    </span>
                    <span className="block truncate text-xs text-ink-soft">
                      {RISK[p.code].note}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <figure ref={figure} className="relative min-h-[34rem] lg:min-h-0">
          <svg
            viewBox="8 128 404 448"
            className="h-full w-full"
            role="img"
            aria-label="Sơ đồ 34 tỉnh, thành Việt Nam tô theo cấp rủi ro lũ mô phỏng"
          >
            <defs>
              <radialGradient id="atlas-glow">
                <stop
                  offset="0"
                  stopColor="var(--color-risk-4)"
                  stopOpacity="0.45"
                />
                <stop
                  offset="1"
                  stopColor="var(--color-risk-4)"
                  stopOpacity="0"
                />
              </radialGradient>
            </defs>
            <circle data-dl-glow cx={DL.x} cy={DL.y} r="40" fill="url(#atlas-glow)" />
            {PROVINCES.map((p) => {
              const r = RISK[p.code];
              const isDL = p.code === "66";
              const island = p.code.length > 2;
              const path = (
                <path
                  d={p.d}
                  pathLength={1}
                  vectorEffect="non-scaling-stroke"
                  data-prov
                  data-risk={r ? "" : undefined}
                  data-land={!r && !island ? "" : undefined}
                  onMouseEnter={() => setHover(p.code)}
                  onMouseLeave={() => setHover(null)}
                  className={cn("transition-[fill-opacity] duration-(--duration-base) [stroke-dasharray:1]", isDL && "cursor-pointer")}
                  style={{
                    fill: r ? RISK_FILL[r.level] : "var(--ink)",
                    fillOpacity: r ? (hover === p.code ? 0.95 : 0.8) : island ? 0.55 : hover === p.code ? 0.16 : 0.07,
                    stroke: isDL ? "var(--ink)" : "var(--ink-soft)",
                    strokeOpacity: isDL ? 0.95 : r ? 0.5 : 0.35,
                    strokeWidth: isDL ? 1.4 : 0.6,
                  }}
                />
              );
              return isDL ? (
                <Link key={p.code} href="/" aria-label="Mở bàn trực Đắk Lắk">
                  {path}
                </Link>
              ) : (
                <g key={p.code}>{path}</g>
              );
            })}
            <g className="pointer-events-none" aria-hidden>
              <circle data-dl-ring cx={DL.x} cy={DL.y} r="22" fill="none" stroke="var(--ink)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
              <circle data-dl-ring cx={DL.x} cy={DL.y} r="22" fill="none" stroke="var(--ink)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
              <circle data-dl-dot cx={DL.x} cy={DL.y} r="3" fill="var(--ink)" />
              <text
                x="292"
                y="318"
                className="fill-ink-soft font-mono text-[8px]"
              >
                Quần đảo Hoàng Sa
              </text>
              <text
                x="300"
                y="571"
                className="fill-ink-soft font-mono text-[8px]"
              >
                Quần đảo Trường Sa
              </text>
              <text
                x="262"
                y="440"
                className="fill-ink-soft font-display text-ui-md italic"
                opacity="0.5"
              >
                Biển Đông
              </text>
            </g>
          </svg>
          {hovered && (
            <figcaption className="chrome-surface pointer-events-none absolute top-3 left-3 rounded-full px-3 py-1.5 text-xs">
              {hovered.name}
              {RISK[hovered.code] && ` · ${RISK_VI[RISK[hovered.code].level]}`}
            </figcaption>
          )}
          <p className="absolute bottom-2 left-0 text-xs text-ink-faint">
            Sơ đồ minh họa, không phải bản đồ chính thức. Ranh giới: OCHA, Cục
            Thống kê Việt Nam (CC BY-IGO 3.0).
          </p>
        </figure>
      </div>
    </div>
  );
}
