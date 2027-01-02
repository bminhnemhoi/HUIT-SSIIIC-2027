"use client";

import { cn } from "@/lib/utils";
import { useMemo, useState } from "react";
import { DataState } from "@/components/design/data-state";
import { Chip } from "@/components/console/marks";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { OVERVIEW_ROLES, useProvinceOverview, type CommuneCounts, type ProvinceOverview } from "@/lib/api/queries-admin";
import { fmtTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { useMedia } from "@/lib/use-media";
import { DAK_LAK_COMMUNES } from "./shapes";

/** Màu tải: một sắc cam đậm dần theo số sự vụ đang mở (thang tuần tự, không dùng màu ưu tiên). */
function loadFill(n: number, max: number): { fill: string; opacity: number } {
  if (n === 0) return { fill: "transparent", opacity: 0 };
  return { fill: "var(--color-risk-3)", opacity: 0.18 + 0.72 * Math.min(1, n / Math.max(1, max)) };
}

/** Tên trong tệp hình (SVG) còn mã ký tự của dấu nháy: "Xã Cư M&#x27;gar". */
const SHAPES = DAK_LAK_COMMUNES.map((c) => ({ ...c, name: c.name.replaceAll("&#x27;", "'") }));
const SHAPE_NAMES = new Set(SHAPES.map((s) => s.name));

/**
 * Tổng quan theo xã (F33, `GET /api/province/overview`), chỉ đọc: mỗi xã một hàng, xã quá tải lên đầu. Mọi con số do máy
 * chủ đếm bằng đúng phép đếm của báo cáo nhanh, bản đồ và bảng dùng chung một câu trả lời.
 */
export function ProvinceView() {
  const allowed = OVERVIEW_ROLES.includes(useIdentity().role);
  const overview = useProvinceOverview(allowed);
  const [hover, setHover] = useState<string | null>(null);
  const narrow = useMedia(NARROW_QUERY);
  const data = overview.data;
  const byName = useMemo(() => new Map((data?.communes ?? []).map((c) => [c.commune_name, c])), [data]);
  const max = Math.max(1, ...(data?.communes ?? []).map((c) => c.open));
  const hovered = hover ? byName.get(hover) : undefined;

  return (
    <>
      <figure className={cn("fixed z-0 m-0", narrow ? "inset-x-0 top-11 bottom-[calc(46dvh+52px)]" : "inset-y-0 right-0 left-14")}>
        <svg
          viewBox="-300 20 1270 960"
          className={cn("h-full w-full", !narrow && "pl-87")}
          role="img"
          aria-label="Bản đồ các xã Đắk Lắk tô theo số sự vụ đang mở. Số của từng xã nằm trong bảng."
        >
          {SHAPES.map((c, i) => {
            const row = byName.get(c.name);
            const f = loadFill(row?.open ?? 0, max);
            const over = row?.overload?.overloaded ?? false;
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
                  fill: hover === c.name && !row?.open ? "var(--ink)" : f.fill,
                  fillOpacity: hover === c.name ? Math.max(0.12, f.opacity + 0.1) : f.opacity,
                  stroke: over ? "var(--destructive)" : "var(--ink-soft)",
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
              narrow ? "left-3" : "left-91",
            )}
          >
            <span className="block text-ui-base font-semibold">{hovered.commune_name}</span>
            {hovered.open} sự vụ đang mở, {hovered.p1_unassigned} P1 chưa có đội
          </figcaption>
        )}
        <div className={cn("absolute right-3 flex items-center gap-3 text-xs text-ink-soft", narrow ? "top-3" : "bottom-3")}>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-12 rounded-full bg-gradient-to-r from-risk-3/20 to-risk-3" aria-hidden /> ít → nhiều sự vụ
          </span>
          <span className="flex items-center gap-1.5">
            <span className="size-3 border-2 border-destructive" aria-hidden /> quá tải
          </span>
        </div>
        <p className={cn("absolute bottom-3 text-xs text-ink-faint", narrow ? "left-3" : "left-90")}>
          Ranh xã: © OpenStreetMap contributors (ODbL).
        </p>
      </figure>

      <div className={cn(DOCK_RIGHT, narrow ? "left-0" : DOCK_RIGHT_WIDE)}>
        <StatusCluster strip />
      </div>

      <div className={cn(DOCK_LEFT, narrow ? DOCK_SHEET : DOCK_LEFT_WIDE)}>
        <div className="min-h-0 overflow-y-auto overscroll-contain px-5 py-4">
          {!allowed ? (
            <p className="text-ui-md text-ink-soft">Cán bộ trực, người chỉ huy và quản trị viên mới xem được tổng quan theo xã.</p>
          ) : (
            <DataState
              status={overview.isPending ? "loading" : overview.isError && !data ? "error" : "ready"}
              skeleton={<div className="h-64 animate-pulse rounded-control bg-secondary" />}
              empty={{ text: "" }}
              error={overview.error}
              onRetry={() => void overview.refetch()}
              staleAt={overview.isError && data ? data.at : null}
            >
              {data && <OverviewTable data={data} hover={hover} onHover={setHover} />}
            </DataState>
          )}
        </div>
      </div>
    </>
  );
}

const TH = "sticky top-0 bg-panel pb-2 align-bottom text-xs leading-tight font-medium text-ink-soft";
const TD = "py-2.5 text-right text-ui-base";

function OverviewTable({ data, hover, onHover }: { data: ProvinceOverview; hover: string | null; onHover: (name: string | null) => void }) {
  const [all, setAll] = useState(false);
  const overloaded = data.communes.filter((c) => c.overload?.overloaded).length;
  const busy = data.communes.filter((c) => c.open > 0);
  const quiet = data.communes.length - busy.length;
  const rows = all ? data.communes : busy;
  const noShape = data.communes.filter((c) => !SHAPE_NAMES.has(c.commune_name)).length;
  const row = (c: CommuneCounts, strong = false) => (
    <tr
      key={c.commune_code ?? c.commune_name}
      onMouseEnter={() => onHover(c.commune_name)}
      onMouseLeave={() => onHover(null)}
      className={cn("border-t border-rule transition-colors", hover === c.commune_name && "bg-secondary", strong && "font-semibold")}
    >
      <th scope="row" className={cn("py-2.5 pr-2 text-left text-ui-base", strong ? "font-semibold" : "font-medium")}>
        <span className="block">{c.commune_name}</span>
        {c.overload?.overloaded && (
          <Chip tone="danger" title={c.overload.text_vi} className="mt-1">
            Quá tải
          </Chip>
        )}
      </th>
      <td className={TD}>{c.open}</td>
      <td className={TD}>{c.by_priority.P1}</td>
      <td className={cn(TD, c.p1_unassigned > 0 && "font-semibold")}>{c.p1_unassigned}</td>
    </tr>
  );
  return (
    <>
      <h1 className="font-display text-ui-xl leading-tight [text-wrap:balance]">
        {overloaded > 0 ? (
          <>
            {overloaded} xã <em className="text-primary">quá tải</em>
          </>
        ) : (
          <>
            Chưa xã nào <em className="text-primary">quá tải</em>
          </>
        )}
      </h1>
      <p className="mt-1 text-ui-sm text-ink-soft [text-wrap:pretty]">
        Số lấy từ một bàn trực lúc {fmtTime(data.at)}, chưa phải nhiều xã gửi về.
      </p>
      {data.simulated && (
        <Chip tone="info" className="mt-2">
          Dữ liệu diễn tập
        </Chip>
      )}
      {busy.length === 0 && data.unknown.open === 0 && <p className="mt-4 text-ui-md">Không xã nào có sự vụ đang mở.</p>}
      {(rows.length > 0 || data.unknown.open > 0) && (
        <table className="tabular mt-4 w-full border-collapse">
          <caption className="sr-only">Sự vụ đang mở theo xã, xã quá tải đứng đầu</caption>
          <thead>
            <tr>
              <th scope="col" className={cn(TH, "text-left")}>
                Xã
              </th>
              <th scope="col" className={cn(TH, "w-13 text-right")}>
                Đang mở
              </th>
              <th scope="col" className={cn(TH, "w-9 text-right")}>
                P1
              </th>
              <th scope="col" className={cn(TH, "w-18 pl-3 text-right")}>
                P1 chưa có đội
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => row(c))}
            {data.unknown.open > 0 && row(data.unknown)}
          </tbody>
          <tfoot>{row(data.totals, true)}</tfoot>
        </table>
      )}
      {quiet > 0 && (
        <button
          type="button"
          onClick={() => setAll((v) => !v)}
          aria-expanded={all}
          className="mt-3 min-h-8 text-ui-sm font-medium text-primary underline-offset-2 hover:underline"
        >
          {all ? "Chỉ hiện xã đang có sự vụ" : `Hiện cả ${quiet} xã không có sự vụ`}
        </button>
      )}
      {data.totals.level_hidden > 0 && (
        <p className="mt-2 text-ui-sm text-ink-soft">
          {data.totals.level_hidden} sự vụ chỉ tính vào cột Đang mở, vì bạn chưa đánh giá độc lập mức của chúng.
        </p>
      )}
      <details className="mt-3 text-ui-sm text-ink-soft">
        <summary className="cursor-pointer">Cách đếm và ngưỡng quá tải</summary>
        <p className="mt-2">{data.overload_rule.text_vi}</p>
        <p className="mt-2">Các con số khớp với báo cáo nhanh cùng lúc. Bảng chỉ để xem, không điều đội từ đây.</p>
        {noShape > 0 && <p className="mt-2">{noShape} xã chưa có hình trên bản đồ; số của các xã đó vẫn nằm trong bảng.</p>}
      </details>
    </>
  );
}
