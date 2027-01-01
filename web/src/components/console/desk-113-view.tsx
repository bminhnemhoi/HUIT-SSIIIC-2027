"use client";

import { CheckIcon } from "lucide-react";
import Link from "next/link";
import { useId } from "react";
import { toast } from "sonner";
import { DataState } from "@/components/design/data-state";
import {
  INTEROP_ROLES,
  useDesk113,
  useHandoffs,
  useSetDeskMode,
  type DeskEntry,
  type DeskMode,
  type Handoff,
} from "@/lib/api/queries-admin";
import { fmtDateTime, fmtTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./error-notice";
import { HandoffFields } from "./handoff-113";
import { FIELD, LABEL } from "./incident-actions";

const MODES: { value: DeskMode; label: string }[] = [
  { value: "binh_thuong", label: "Bàn nhận chạy bình thường" },
  { value: "het_gio", label: "Không trả lời kịp" },
  { value: "mat_ket_noi", label: "Mất kết nối" },
  { value: "tu_choi", label: "Từ chối mọi thẻ" },
  { value: "sai_khuon", label: "Trả lời không đọc được" },
  { value: "trung", label: "Báo đã nhận từ trước" },
];

/**
 * Bàn 113 mô phỏng, nhìn từ phía bên nhận (F36): đúng những gói đã rời bàn trực, và bàn kia trả lời gì. Không có 113 thật
 * nào ở đây; dòng "mô phỏng" dính ở đầu màn, cuộn tới đâu cũng thấy.
 */
export function Desk113View() {
  const role = useIdentity().role;
  const allowed = INTEROP_ROLES.includes(role);
  const desk = useDesk113(allowed);
  const cards = useHandoffs(allowed);
  const received = [...(desk.data?.received ?? [])].reverse();
  const cardOf = (entry: DeskEntry) => cards.data?.find((c) => c.acceptance_code === entry.acceptance_code);
  const onTheWay = (cards.data ?? []).filter((c) => !c.replaced_by && c.state !== "da_gui");

  return (
    <div className="mx-auto w-full max-w-2xl px-5 pt-4 pb-16">
      <p className="sticky top-[calc(var(--bar-h,44px)+4px)] z-10 rounded-control border border-dashed border-rule-strong bg-panel px-4 py-2 text-ui-sm font-semibold">
        Mô phỏng. Không có 113 thật ở đây, không gói nào rời khỏi máy này.
      </p>
      <h1 className="mt-6 font-display text-ui-2xl leading-tight">
        Bàn 113 <em className="text-primary">(mô phỏng)</em>
      </h1>
      {!allowed ? (
        <p className="mt-3 text-ui-md text-ink-soft">Cán bộ trực và người chỉ huy mới xem được các gói chuyển.</p>
      ) : (
        <>
          <p className="mt-1 text-ui-md text-ink-soft [text-wrap:pretty]">
            Màn này cho thấy bên nhận đọc được gì khi bàn trực chuyển một vụ an ninh.
          </p>
          <DataState
            status={desk.isPending ? "loading" : desk.isError && !desk.data ? "error" : received.length ? "ready" : "empty"}
            skeleton={<div className="h-56 animate-pulse rounded-frame bg-secondary" />}
            empty={{
              text: "Chưa nhận gói nào. Mở một sự vụ, chọn Chuyển 113, 114, 115, rồi Gửi kèm thẻ điện tử. Người chỉ huy duyệt thì gói mới tới đây.",
              action: (
                <Link href="/" className="font-medium text-primary underline underline-offset-2">
                  Về bàn trực
                </Link>
              ),
            }}
            error={desk.error}
            onRetry={() => void desk.refetch()}
            staleAt={desk.isError && desk.data ? new Date(desk.dataUpdatedAt).toISOString() : null}
            className="mt-6"
          >
            <ol aria-label="Các gói đã nhận" className="space-y-4">
              {received.map((entry, i) => (
                <li key={entry.acceptance_code}>
                  <Package entry={entry} card={cardOf(entry)} open={i === 0} />
                </li>
              ))}
            </ol>
          </DataState>
          {onTheWay.length > 0 && (
            <section aria-label="Chưa tới bàn này" className="mt-8">
              <h2 className="mb-2 text-ui-md font-semibold">Chưa tới bàn này</h2>
              <ul className="divide-y divide-rule border-t border-rule">
                {[...onTheWay].reverse().map((c) => (
                  <li key={c.handoff_id} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-3 text-ui-sm">
                    <span>
                      <span className="font-medium">{titleOf(c)}</span>
                      <span className="block text-ink-soft">{c.state === "dang_gui" ? c.call_hint_vi : c.state_vi}</span>
                    </span>
                    <span className="text-ink-soft">Đề nghị lúc {fmtTime(c.proposed_at)}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {role === "chi_huy" && desk.data && <Rehearse mode={desk.data.mode} />}
        </>
      )}
    </div>
  );
}

const valueOf = (card: Handoff, name: string) => card.fields.find((f) => f.name === name)?.value_vi;

function titleOf(card: Handoff | undefined): string {
  if (!card) return "Vụ an ninh";
  return `${valueOf(card, "security_kind") ?? "Vụ an ninh"}, ${valueOf(card, "commune_name") ?? "chưa rõ xã"}`;
}

/** Một gói: bên nhận đọc được gì, rồi bàn kia trả lời gì. */
function Package({ entry, card, open }: { entry: DeskEntry; card: Handoff | undefined; open: boolean }) {
  return (
    <details open={open} className="group rounded-frame border border-rule bg-panel">
      <summary className="flex cursor-pointer items-baseline justify-between gap-4 rounded-frame px-5 py-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring">
        <span className="text-ui-lg font-semibold">{titleOf(card)}</span>
        <span className="shrink-0 text-ui-sm text-ink-soft">{fmtDateTime(entry.received_at)}</span>
      </summary>
      <div className="grid gap-6 border-t border-rule px-5 py-4 sm:grid-cols-2">
        <section aria-label="Bên nhận đọc được">
          <h2 className="mb-3 text-ui-sm font-semibold">Bên nhận đọc được</h2>
          {card ? (
            <HandoffFields fields={card.fields} />
          ) : (
            <p className="text-ui-sm text-ink-soft">{entry.body ? "Gói này không còn ở phía bàn trực." : "Nội dung đã xóa theo hạn lưu, chỉ còn mã tiếp nhận."}</p>
          )}
        </section>
        <section aria-label="Bàn 113 mô phỏng trả lời">
          <h2 className="mb-3 text-ui-sm font-semibold">Trả lời (mô phỏng)</h2>
          <ol className="space-y-3 text-ui-sm">
            <Reply at={entry.received_at}>
              Nhận gói, cấp mã <span className="font-semibold whitespace-nowrap tabular">{entry.acceptance_code}</span>
            </Reply>
            {card?.statuses.map((s) => (
              <Reply key={s.status} at={s.at}>
                {s.status_vi}
              </Reply>
            ))}
          </ol>
          {entry.deliveries > 1 && <p className="mt-3 text-ui-sm text-ink-soft">Gói này tới {entry.deliveries} lần, bàn nhận chỉ giữ một.</p>}
          {card && (
            <p className="mt-4 text-ui-sm">
              <Link href={`/?id=${encodeURIComponent(card.incident_id)}`} className="font-medium text-primary underline underline-offset-2">
                Mở sự vụ ở bàn trực
              </Link>
            </p>
          )}
        </section>
      </div>
    </details>
  );
}

function Reply({ at, children }: { at: string; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-2">
      <CheckIcon className="mt-0.5 size-4 shrink-0 text-ok-ink" aria-hidden />
      <span className="min-w-0 flex-1">{children}</span>
      <time className="shrink-0 text-ink-soft tabular">{fmtTime(at)}</time>
    </li>
  );
}

/** Diễn tập lúc bàn kia hỏng: gói phải báo "chưa gửi được, hãy gọi 113" chứ không im lặng. */
function Rehearse({ mode }: { mode: DeskMode }) {
  const set = useSetDeskMode();
  const id = useId();
  return (
    <details className="mt-10 border-t border-rule pt-4 text-ui-sm" open={mode !== "binh_thuong"}>
      <summary className="cursor-pointer text-ink-soft">Diễn tập lúc bàn nhận trục trặc</summary>
      <div className="mt-3 max-w-sm">
        <label htmlFor={id} className={LABEL}>
          Bàn nhận mô phỏng đang
        </label>
        <select
          id={id}
          value={set.isPending ? set.variables : mode}
          disabled={set.isPending}
          onChange={(e) =>
            set.mutate(e.target.value as DeskMode, {
              onSuccess: () => toast.success("Đã đổi cách bàn nhận mô phỏng trả lời"),
            })
          }
          className={cn(FIELD, "h-10")}
        >
          {MODES.map((m) => (
            <option key={m.value} value={m.value}>
              {m.label}
            </option>
          ))}
        </select>
        <ErrorNotice error={set.error} />
      </div>
    </details>
  );
}
