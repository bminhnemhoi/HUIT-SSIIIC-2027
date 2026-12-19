"use client";

import { CountUp } from "@/lib/count-up";
import { cn } from "@/lib/utils";
import { ArrowRightIcon } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { useIncidents } from "@/lib/api/queries";
import { useMedia } from "@/lib/use-media";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { CLOSED_STATES } from "@/lib/vocab";
import { DAK_LAK_COMMUNES } from "./shapes";
import { SimulatedLabel } from "./simulated";

type Load = { open: number; p1: number; p1NoTeam: number };
const EMPTY: Load = { open: 0, p1: 0, p1NoTeam: 0 };
/** Xã "quá tải": từ 3 sự vụ P1 chưa có đội trở lên (ngưỡng minh họa cho GĐ2+, chưa phải quy định). */
const OVERLOAD_P1 = 3;

/** Màu tải: một sắc cam đậm dần theo số sự vụ đang mở (thang tuần tự, không dùng màu ưu tiên). */
function loadFill(n: number, max: number): { fill: string; opacity: number } {
  if (n === 0) return { fill: "transparent", opacity: 0 };
  return { fill: "var(--color-risk-3)", opacity: 0.18 + 0.72 * Math.min(1, n / Math.max(1, max)) };
}

/** Trung tâm tỉnh (S18): bản đồ xã tô theo tải thật của bàn trực xã; luồng tỉnh hỗ trợ là GĐ2+ (mô phỏng). */
export function ProvinceView() {
  const incidents = useIncidents();
  const [hover, setHover] = useState<string | null>(null);
  const narrow = useMedia(NARROW_QUERY);

  const load = useMemo(() => {
    const m = new Map<string, Load>();
    for (const i of incidents.data ?? []) {
      if (CLOSED_STATES.includes(i.state) || !i.location.commune) continue;
      const l = m.get(i.location.commune) ?? { ...EMPTY };
      l.open += 1;
      if (i.priority === "P1") {
        l.p1 += 1;
        if (!i.assigned_team_id) l.p1NoTeam += 1;
      }
      m.set(i.location.commune, l);
    }
    return m;
  }, [incidents.data]);

  const ranked = [...load.entries()].sort((a, b) => b[1].p1NoTeam - a[1].p1NoTeam || b[1].open - a[1].open);
  const max = Math.max(1, ...[...load.values()].map((l) => l.open));
  const overloaded = ranked.filter(([, l]) => l.p1NoTeam >= OVERLOAD_P1);
  const totalOpen = [...load.values()].reduce((s, l) => s + l.open, 0);
  const noCommune = (incidents.data ?? []).filter((i) => !CLOSED_STATES.includes(i.state) && !i.location.commune).length;
  const hovered = hover ? { name: hover, ...(load.get(hover) ?? EMPTY) } : null;

  return (
    <>
      <figure className={cn("fixed z-0 m-0", narrow ? "inset-x-0 top-11 bottom-[calc(46dvh+52px)]" : "inset-y-0 right-0 left-14")}>
        <svg
          viewBox="-300 20 1270 960"
          className={cn("h-full w-full", !narrow && "pl-[348px]")}
          role="img"
          aria-label="Bản đồ các xã Đắk Lắk tô theo số sự vụ đang mở"
        >
          {DAK_LAK_COMMUNES.map((c, i) => {
            const l = load.get(c.name);
            const f = loadFill(l?.open ?? 0, max);
            const over = (l?.p1NoTeam ?? 0) >= OVERLOAD_P1;
            return (
              <path
                key={c.name}
                d={c.d}
                pathLength={1}
                vectorEffect="non-scaling-stroke"
                onMouseEnter={() => setHover(c.name)}
                onMouseLeave={() => setHover(null)}
                className="[stroke-dasharray:1] transition-[fill-opacity] duration-(--duration-base) motion-safe:animate-[draw-in_1.4s_cubic-bezier(0.77,0,0.175,1)_both]"
                style={{
                  animationDelay: `${(i % 16) * 40}ms`,
                  fill: hover === c.name && !l ? "var(--ink)" : f.fill,
                  fillOpacity: hover === c.name ? Math.max(0.12, f.opacity + 0.1) : f.opacity,
                  stroke: over ? "var(--color-p1)" : "var(--ink-soft)",
                  strokeOpacity: over ? 1 : 0.45,
                  strokeWidth: over ? 2 : 0.7,
                }}
              />
            );
          })}
        </svg>
        {hovered && (
          <figcaption
            className={cn(
              "pointer-events-none absolute top-14 rounded-control border border-rule bg-panel px-4 py-2.5 text-xs",
              narrow ? "left-3" : "left-[364px]",
            )}
          >
            <span className="block text-ui-base font-semibold">{hovered.name}</span>
            {hovered.open} sự vụ mở · {hovered.p1} P1 · {hovered.p1NoTeam} chưa có đội
          </figcaption>
        )}
        <div className={cn("absolute right-3 flex items-center gap-3 text-xs text-ink-soft", narrow ? "top-3" : "bottom-3")}>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-12 rounded-full bg-gradient-to-r from-risk-3/20 to-risk-3" aria-hidden /> ít → nhiều sự vụ
          </span>
          <span className="flex items-center gap-1.5">
            <span className="size-3 border-2 border-p1" aria-hidden /> quá tải
          </span>
        </div>
        <p className={cn("absolute bottom-3 text-xs text-ink-faint", narrow ? "left-3" : "left-[360px]")}>
          Ranh xã: © OpenStreetMap contributors (ODbL).
        </p>
      </figure>

      <div className={cn(DOCK_RIGHT, narrow ? "left-0" : DOCK_RIGHT_WIDE)}>
        <StatusCluster strip />
      </div>

      <div className={cn(DOCK_LEFT, narrow ? DOCK_SHEET : DOCK_LEFT_WIDE)}>
        <section className="shrink-0 px-5 pt-4 pb-4">
          <p className="flex items-center gap-2 text-xs text-ink-soft">
            Trung tâm tỉnh Đắk Lắk <SimulatedLabel phase="GĐ2+" />
          </p>
          <h1 className="mt-1 font-display text-ui-xl leading-tight">
            {overloaded.length} xã <em className="text-primary">cần tỉnh hỗ trợ</em>
          </h1>
          <dl className="mt-3 flex justify-between gap-3 border-t border-rule pt-3">
            {(
              [
                [String(load.size), "xã có sự vụ"],
                [String(totalOpen), "sự vụ mở"],
                [String(noCommune), "chưa rõ xã"],
              ] as const
            ).map(([v, l]) => (
              <div key={l}>
                <dd className="num text-ui-2xl">{/^\d+$/.test(v) ? <CountUp value={Number(v)} /> : v}</dd>
                <dt className="mt-1 text-xs text-ink-soft">{l}</dt>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-xs text-ink-soft">Số liệu đếm thật từ bàn trực xã. Luồng tỉnh nhận hỗ trợ là bản mô phỏng.</p>
        </section>

        {ranked.length > 0 && (
          <section className="min-h-0 overflow-y-auto overscroll-contain border-t border-rule p-2" aria-label="Xã theo tải">
            <ul>
              {ranked.map(([name, l]) => (
                <li
                  key={name}
                  onMouseEnter={() => setHover(name)}
                  onMouseLeave={() => setHover(null)}
                  className={cn("rounded-control px-3 py-2.5 transition-colors duration-(--duration-base)", hover === name && "bg-secondary")}
                >
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="truncate text-ui-base font-medium">{name}</span>
                    <span className="num text-ui-xl">{l.open}</span>
                  </div>
                  <div className="mt-1.5 flex items-center gap-2">
                    <span className="h-1 flex-1 overflow-hidden rounded-full bg-rule">
                      <span className="block h-full rounded-full bg-risk-3" style={{ width: `${(l.open / max) * 100}%` }} />
                    </span>
                    <span className={cn("text-xs", l.p1NoTeam >= OVERLOAD_P1 ? "font-semibold text-p1-ink" : "text-ink-soft")}>
                      {l.p1NoTeam} P1 chưa có đội
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        <Link
          href="/"
          className="flex shrink-0 items-center justify-between gap-2 border-t border-rule px-5 py-3 text-ui-sm font-medium hover:bg-secondary"
        >
          Về bàn trực xã <ArrowRightIcon className="size-4" aria-hidden />
        </Link>
      </div>
    </>
  );
}
