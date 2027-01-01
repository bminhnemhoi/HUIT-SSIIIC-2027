"use client";

import { useQuery } from "@tanstack/react-query";
import { CircleAlertIcon, CircleCheckIcon, ClockIcon, MonitorIcon } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { SimulatedLabel } from "@/components/design/labels";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { qk } from "@/lib/api/keys";
import { useIncidents, useOutbox } from "@/lib/api/queries";
import {
  deliveryLabel,
  failedRows,
  joinDelivery,
  type DeliveryLabel,
  type DeliveryList,
  type OutboxRow,
} from "@/lib/outbox-delivery";
import { cn } from "@/lib/utils";
import { CHANNEL_VI, TEMPLATE_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";

const TONE: Record<DeliveryLabel["tone"], string> = {
  ok: "text-ok-ink",
  warn: "text-review-ink",
  danger: "text-p1-ink",
  quiet: "text-ink-soft",
};
const TONE_ICON = { ok: CircleCheckIcon, warn: CircleAlertIcon, danger: CircleAlertIcon, quiet: ClockIcon };

/**
 * Hộp thư đi (F16 T042): mỗi tin kèm trạng thái gửi và lọc "chưa gửi được", để người trực biết phải gọi điện cho ai. Hàng
 * đợi gửi đổi theo thời gian (thử lại) chứ không chỉ khi có tin mới, nên đọc lại mỗi 10 giây.
 */
export function OutboxSection() {
  const q = useOutbox(200);
  const delivery = useQuery({
    queryKey: [...qk.outbox, "delivery"],
    queryFn: ({ signal }) => api<DeliveryList>("/api/outbox/delivery?limit=1000", { signal }),
    refetchInterval: 10_000,
  });
  const incidents = useIncidents();
  const [onlyFailed, setOnlyFailed] = useState(false);
  const items = delivery.data?.items ?? [];
  const all = joinDelivery(q.data ?? [], items);
  const failed = failedRows(all, items);
  const stuck = delivery.data?.counts.chua_gui_duoc ?? 0;
  const rows = onlyFailed ? failed : all;
  const known = new Set((incidents.data ?? []).map((i) => i.ticket_code));
  const loading = q.isPending || delivery.isPending;

  return (
    <div className="px-5 pt-3 pb-5">
      <p className="px-1 text-ui-sm text-ink-soft">
        Soạn từ mẫu đã duyệt và đều ghi là tin tự động. Không hứa giờ đến khi đội chưa lên đường.
      </p>
      <div role="group" aria-label="Lọc theo trạng thái gửi" className="mt-3 flex flex-wrap gap-2 px-1">
        <FilterButton on={!onlyFailed} onClick={() => setOnlyFailed(false)}>
          Tất cả ({all.length})
        </FilterButton>
        <FilterButton on={onlyFailed} onClick={() => setOnlyFailed(true)} alert={stuck > 0}>
          Chưa gửi được{delivery.data && ` (${stuck})`}
        </FilterButton>
      </div>
      <ErrorNotice error={q.error ?? delivery.error} />
      {loading && !q.error && !delivery.error && (
        <div className="mt-3 h-24 animate-pulse rounded-control bg-secondary" role="status" aria-label="Đang đọc hộp thư đi" />
      )}
      {!loading && rows.length === 0 && (
        <p className="mt-3 px-1 text-ui-sm text-ink-soft">
          {!onlyFailed
            ? "Chưa có tin nào cho người dân."
            : delivery.data
              ? "Không có tin nào chưa gửi được."
              : "Chưa đọc được trạng thái gửi, nên chưa biết tin nào chưa tới người dân."}
        </p>
      )}
      {rows.length > 0 && (
        <ol aria-label="Tin tự động cho người dân" className="mt-3 divide-y divide-rule border-y border-rule">
          {rows.map((r) => (
            <OutboxItem key={r.key} row={r} listed={known.has(r.ticket_code)} statusKnown={Boolean(delivery.data)} />
          ))}
        </ol>
      )}
    </div>
  );
}

function FilterButton({ on, alert, onClick, children }: { on: boolean; alert?: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <Button
      type="button"
      variant="outline"
      aria-pressed={on}
      onClick={onClick}
      className={cn("h-10", on && "border-primary bg-select dark:bg-select", alert && !on && "text-p1-ink")}
    >
      {children}
    </Button>
  );
}

function OutboxItem({ row, listed, statusKnown }: { row: OutboxRow; listed: boolean; statusKnown: boolean }) {
  const label = deliveryLabel(row.channel, row.delivery);
  const Icon = row.delivery || row.channel === "replay" ? TONE_ICON[label.tone] : MonitorIcon;
  return (
    <li className="grid gap-x-4 gap-y-1 px-1 py-3 text-ui-sm sm:grid-cols-[minmax(0,1fr)_11rem]">
      <div className="min-w-0">
        <p className="flex flex-wrap items-baseline gap-x-2">
          <span className="font-mono font-semibold tracking-wide">{row.ticket_code}</span>
          <span className="text-ink-soft">{TEMPLATE_VI[row.template_id] ?? row.template_id}</span>
        </p>
        <p className={cn("mt-1 whitespace-pre-line", row.message ? "text-ink" : "text-ink-soft")}>
          {row.message?.body_vi ?? "Lời tin nằm ngoài 200 tin gần nhất."}
        </p>
        {!listed && <p className="mt-1 text-xs text-ink-soft">Mã phiếu không còn trong hàng đợi hiện tại.</p>}
      </div>
      {statusKnown && (
        <div className="min-w-0" data-delivery={row.delivery?.status ?? "khong_co_kenh"}>
          <p className={cn("flex items-start gap-1.5 font-semibold", TONE[label.tone])}>
            <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
            {label.text}
          </p>
          {label.note && <p className="mt-0.5 text-xs text-ink-soft">{label.note}</p>}
          {row.delivery?.status === "chua_gui_duoc" && row.delivery.incident_id && (
            <Link
              href={`/?id=${encodeURIComponent(row.delivery.incident_id)}`}
              className="mt-1 inline-flex min-h-10 items-center font-semibold text-primary underline underline-offset-2"
            >
              Mở phiếu để gọi lại
            </Link>
          )}
          <p className="mt-0.5 text-xs text-ink-soft">
            Kênh {CHANNEL_VI[row.channel] ?? row.channel}
            {row.delivery?.fallback_used ? ", chuyển sang SMS vì kênh đầu không nhận" : ""}
            {row.delivery && row.delivery.attempts > 1 ? `, đã thử ${row.delivery.attempts} lần` : ""}
          </p>
          {row.delivery?.simulated && <SimulatedLabel className="mt-1 border-review text-review-ink">gửi mô phỏng</SimulatedLabel>}
        </div>
      )}
    </li>
  );
}
