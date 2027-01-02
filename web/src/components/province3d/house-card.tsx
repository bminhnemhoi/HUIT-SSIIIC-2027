"use client";

/** Thẻ của căn nhà đang chọn: nước tới đâu trên người, ba ngày thay đổi ra sao, vào nhà bằng gì. */
import { MountainIcon, RouteIcon, XIcon } from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";
import { Button } from "@/components/ui/button";
import type { IncidentView } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { CLASS_LABEL, depthClassAt, type World3D } from "./data";
import { ACCESS_LABEL, PERSON_M, accessTo, bodyLine, depthRange, type DepthRange } from "./gauge";
import type { Path } from "./network";
import { DEPTH_TONE } from "./palette";
import { exactPlace, metres } from "./places";

/** Tuyến đang hiện cho căn nhà được chọn: đội tới cứu, hay đưa dân tới chỗ khô. */
export type Goal = "rescue" | "dry";
export type Plan = { goal: Goal; path: Path | null; from: string };
/** Hộ cần ưu tiên (sổ hộ). `off`: cách căn nhà gần nhất bao nhiêu mét; null khi quanh đó không có nhà. */
export type CareHome = { id: string; at: [number, number]; members: number; notes: string[]; state: string; off: number | null };
export type Picked = { house: number; lngLat: [number, number]; incident: IncidentView | null; home?: CareHome | null };

const num = new Intl.NumberFormat("vi-VN");
const km = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const metre = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const DAY = ["20/11", "22/11", "26/11"];

const toneOf = (hi: number) => (hi <= 1 ? DEPTH_TONE.shallow : hi <= 2 ? DEPTH_TONE.mid : DEPTH_TONE.deep);

export function rangeOf(world: World3D, house: number, t: number, extra: number): DepthRange {
  const h = world.houses;
  return depthRange(depthClassAt(h, house, t), h.free[Math.round(t) * h.n + house], extra);
}

/** Hình người 1,6 m đứng cạnh thước; dải màu là khoảng nước có thể tới. */
function FloodFigure({ range }: { range: DepthRange }) {
  const top = range.hi <= 2 ? 2 : range.hi <= 4 ? 4 : 6;
  const H = 88;
  const y = (m: number) => H - (m / top) * (H - 6);
  const k = (H - 6) / top / 100;
  return (
    <svg viewBox={`0 0 72 ${H}`} className="h-22 w-18 shrink-0" aria-hidden>
      {Array.from({ length: top + 1 }, (_, m) => (
        <g key={m}>
          <line x1={14} x2={20} y1={y(m) - 0.5} y2={y(m) - 0.5} stroke="var(--ink-faint)" />
          <text x={10} y={y(m) + (m === 0 ? -1 : 3)} textAnchor="end" fontSize={9} fill="var(--ink-soft)">
            {m}
          </text>
        </g>
      ))}
      <g transform={`translate(46 ${H}) scale(${k} ${-k})`} fill="var(--ink)">
        <circle cx={0} cy={PERSON_M * 100 - 13} r={13} />
        <rect x={-20} y={78} width={40} height={52} rx={12} />
        <rect x={-17} y={0} width={15} height={90} rx={6} />
        <rect x={2} y={0} width={15} height={90} rx={6} />
        <rect x={-32} y={70} width={10} height={58} rx={5} />
        <rect x={22} y={70} width={10} height={58} rx={5} />
      </g>
      {range.hi > 0 && (
        <g fill={toneOf(range.hi)}>
          <rect x={20} width={52} y={y(range.lo)} height={H - y(range.lo)} opacity={0.62} />
          <rect x={20} width={52} y={y(range.hi)} height={y(range.lo) - y(range.hi)} opacity={0.36} />
          <rect x={20} width={52} y={y(range.hi) - 1} height={2} />
        </g>
      )}
    </svg>
  );
}

/** Ba ngày cạnh nhau để thấy nước rút. */
function DayBars({ classes, now }: { classes: number[]; now: number }) {
  return (
    <ul className="grid grid-cols-3 gap-2" aria-label="Mức ngập ba ngày">
      {classes.map((c, i) => {
        const { hi } = depthRange(c, 0, 0);
        return (
          <li key={DAY[i]} className="grid gap-1 text-center text-ui-xs text-ink-soft tabular">
            <span className="flex h-7 items-end overflow-hidden rounded-control bg-secondary" aria-hidden>
              <span className="w-full" style={{ height: `${Math.min(hi / 4, 1) * 100}%`, background: toneOf(hi) }} />
            </span>
            <span className={cn(now === i && "font-semibold text-ink")}>{DAY[i]}</span>
            <span className="sr-only">{CLASS_LABEL[c]}</span>
          </li>
        );
      })}
    </ul>
  );
}

export function HouseCard({
  world,
  picked,
  t,
  extra,
  plan,
  onGoal,
  teams,
  sheet,
  onClose,
}: {
  world: World3D;
  picked: Picked;
  t: number;
  extra: number;
  plan: Plan | null;
  onGoal: (g: Goal) => void;
  teams: { name: string; lat: number; lon: number }[];
  /** Nằm trong tấm dưới của màn hẹp: không tự vẽ khung. */
  sheet: boolean;
  onClose: () => void;
}) {
  const h = world.houses;
  const { house } = picked;
  const day = Math.round(t);
  const range = house >= 0 ? rangeOf(world, house, t, extra) : null;
  const access = useMemo(() => (house < 0 ? null : accessTo(world.net, [h.x[house], h.y[house]], rangeOf(world, house, day, extra), day, extra)), [world, h, house, day, extra]);
  const inc = picked.incident;
  const rough = inc != null && !exactPlace(inc);
  const near = inc && !rough && teams.length ? teams.map((x) => ({ name: x.name, d: metres(picked.lngLat, [x.lon, x.lat]) })).sort((a, b) => a.d - b.d)[0] : null;
  const title = rough
    ? (inc.location.commune ?? "Chưa rõ xã")
    : !range
      ? picked.home
        ? "Hộ cần ưu tiên"
        : "Chưa rõ"
      : extra > 0 && range.hi > 0
        ? `${metre.format(range.lo)}–${metre.format(range.hi)} m`
        : CLASS_LABEL[depthClassAt(h, house, t)];
  return (
    <div
      role="dialog"
      aria-label={rough ? "Nơi cần cứu" : "Nhà đang chọn"}
      onClick={(e) => e.stopPropagation()}
      className={cn("grid gap-3 text-ink animate-[rise-in_200ms_ease-out] motion-reduce:animate-none", !sheet && "w-68 rounded-control border border-rule bg-panel p-3 shadow-float")}
    >
      <div className="flex items-start gap-3">
        {range && <FloodFigure range={range} />}
        <div className="min-w-0 flex-1">
          <p className="text-ui-xl leading-tight font-bold tabular">{title}</p>
          <p className="mt-1 text-ui-sm text-ink">{rough ? "Vị trí ước lượng" : range ? bodyLine(range) : picked.home ? "Điểm khai báo không trùng nhà nào trên bản đồ" : "Không có dữ liệu ngập"}</p>
          {range && range.hi > 0 && <p className="mt-1 text-ui-xs text-ink-soft">{extra > 0 ? `Giả định nước lên ${metre.format(extra)} m` : "Theo mô hình, không đo tại chỗ"}</p>}
        </div>
        <button type="button" onClick={onClose} aria-label="Đóng" className="-mt-1 -mr-1 grid size-8 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink">
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>

      {picked.home && (
        <div className="rounded-control bg-secondary p-3 text-ui-sm">
          <p className="font-semibold tabular">{picked.home.members} người trong hộ</p>
          {picked.home.notes.map((x) => (
            <p key={x}>{x}</p>
          ))}
          <p className="mt-1 text-ui-xs text-ink-soft">
            {picked.home.state}. Dữ liệu tổng hợp{picked.home.off ? `, điểm khai báo cách nhà ${picked.home.off} m` : ""}.
          </p>
        </div>
      )}

      {house >= 0 && (
        <>
          <DayBars classes={[0, 1, 2].map((d) => depthClassAt(h, house, d))} now={day} />
          {access && (
            <p className="text-ui-sm">
              <b className="font-semibold">{ACCESS_LABEL[access]}</b>
              <span className="text-ink-soft">, đội cần xác minh</span>
            </p>
          )}
          <div className="grid grid-cols-2 gap-2">
            {(
              [
                ["rescue", RouteIcon, "Đường cứu"],
                ["dry", MountainIcon, "Chỗ khô"],
              ] as const
            ).map(([g, Icon, label]) => (
              <button
                key={g}
                type="button"
                onClick={() => onGoal(g)}
                aria-pressed={plan?.goal === g}
                className="flex min-h-11 items-center justify-center gap-2 rounded-control border border-rule text-ui-sm font-semibold transition-colors hover:bg-secondary aria-pressed:border-primary aria-pressed:bg-secondary"
              >
                <Icon className="size-4" aria-hidden />
                {label}
              </button>
            ))}
          </div>
          {plan && (
            <p role="status" className="text-ui-sm text-ink-soft">
              {!plan.path ? (
                "Không tìm được đường. Gọi đội xác minh."
              ) : (
                <>
                  <b className="font-semibold text-ink tabular">{plan.path.km < 1 ? `${num.format(Math.round(plan.path.km * 100) * 10)} m` : `${km.format(plan.path.km)} km`}</b>
                  {plan.goal === "rescue" && ` từ ${plan.from}`}
                  {plan.path.floodedKm >= 0.05 ? `, ${km.format(plan.path.floodedKm)} km ngập từ 0,5 m` : ", không đoạn nào ngập 0,5 m"}
                  {plan.goal === "dry" && <span className="block text-ui-xs">Gợi ý theo dữ liệu, cần xác minh tại chỗ.</span>}
                </>
              )}
            </p>
          )}
        </>
      )}
      {inc && (
        <div className="grid gap-2 border-t border-rule pt-3 text-ui-sm">
          <p>
            <b className="font-semibold">{inc.people_count != null ? `${inc.people_count} người` : "Chưa rõ số người"}</b> cần cứu
          </p>
          {near && (
            <p className="text-ink-soft">
              {near.name}, cách {km.format(near.d / 1000)} km
            </p>
          )}
          <Button asChild size="lg" className="mt-1 w-full">
            <Link href={`/?id=${encodeURIComponent(inc.incident_id)}`}>Mở sự vụ</Link>
          </Button>
        </div>
      )}
    </div>
  );
}
