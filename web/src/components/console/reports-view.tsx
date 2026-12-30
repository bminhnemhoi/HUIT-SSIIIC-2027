"use client";

import { cn } from "@/lib/utils";
import {
  CheckIcon,
  ClipboardCopyIcon,
  FileDownIcon,
  Loader2Icon,
  LockIcon,
  RefreshCwIcon,
  ShieldCheckIcon,
  ShieldXIcon,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { DataState } from "@/components/design/data-state";
import { PrintMeta } from "@/components/design/print-meta";
import { Button } from "@/components/ui/button";
import { CAP_ROLES } from "@/lib/api/commands";
import { downloadCap, useDeliveryStatus, useIncidents, useLedger, useOutbox, useSitrep, useVerifyLedger } from "@/lib/api/queries";
import type { ReportFull } from "@/lib/api/queries-reports";
import type { Priority, SitrepNumbers } from "@/lib/api/types";
import { fmtDuration, fmtFull, fmtTime, shortHash } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { previewPrintAnchor, printAnchorOf } from "@/lib/report-state";
import { ACTOR_VI, CHANNEL_VI, PRIORITY_VI, TEMPLATE_VI, VULNERABLE_VI, describeLedger } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { capConfirmCopy } from "./confirm-copy";
import { ErrorNotice } from "./error-notice";
import { ReportApproval } from "./report-approval";

/** Báo cáo (F17, F16, F02): tờ sitrep từ số liệu kho + CAP 1.2; sổ nhật ký chuỗi băm và hộp thư tin tự động. */
export function ReportsView() {
  const [tab, setTab] = useState<"ledger" | "outbox">("ledger");
  return (
    // H-06: trang phẳng hai cột, ngăn bằng một đường kẻ, cao theo nội dung (không thẻ, không khung cao hết màn).
    <div className="grid items-start lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] lg:divide-x lg:divide-rule">
      <SitrepSection />
      <section className="flex min-w-0 flex-col border-t border-rule lg:border-t-0">
        <div role="tablist" aria-label="Nhật ký hoặc tin tự động" className="flex border-b border-rule px-3">
          {(
            [
              ["ledger", "Nhật ký quyết định"],
              ["outbox", "Tin tự động"],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={tab === k}
              onClick={() => setTab(k)}
              className={cn(
                "-mb-px h-11 border-b-2 px-4 text-ui-sm font-semibold transition-colors duration-150",
                tab === k ? "border-primary text-ink" : "border-transparent text-ink-soft hover:text-ink",
              )}
            >
              {label}
            </button>
          ))}
        </div>
        {tab === "ledger" ? <LedgerSection /> : <OutboxSection />}
      </section>
    </div>
  );
}

function NumRow({ k, v, strong }: { k: string; v: React.ReactNode; strong?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-b border-rule py-1 last:border-0">
      <dt className="text-ink-soft">{k}</dt>
      <dd className={cn("tabular", strong && "font-semibold text-p1-ink")}>{v}</dd>
    </div>
  );
}

/** Toàn bộ số liệu: gấp lại mặc định, mở khi cần đối chiếu. */
function Numbers({ n }: { n: SitrepNumbers }) {
  const pr: Priority[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3"];
  return (
    <details className="group">
      <summary className="cursor-pointer text-ui-sm font-medium text-ink-soft select-none hover:text-ink">
        Toàn bộ số liệu
      </summary>
      <div className="mt-2 grid gap-x-6 sm:grid-cols-2">
        <dl className="text-ui-sm">
          <NumRow k="Tin đã nhận" v={n.reports_total} />
          <NumRow k="Sự vụ (sau gộp)" v={n.incidents_total} />
          <NumRow k="Đang mở" v={n.incidents_open} />
          <NumRow k="Đã an toàn" v={n.resolved} />
          <NumRow k="Đã bác bỏ" v={n.rejected} />
          <NumRow k="Thiếu vị trí" v={n.need_location} />
          <NumRow k="Đề nghị cấp trên" v={n.escalated} />
        </dl>
        <dl className="text-ui-sm">
          {pr.map((p) => (
            <NumRow key={p} k={`Đang mở · ${PRIORITY_VI[p]}`} v={n.by_priority[p] ?? 0} />
          ))}
          <NumRow k="P1 chưa có đội" v={n.p1_unassigned} strong={n.p1_unassigned > 0} />
          <NumRow k="P1 chờ lâu nhất" v={fmtDuration(n.oldest_p1_wait_min)} />
          <NumRow k="Người đang chờ (đã biết số)" v={n.people_waiting_known} />
          <NumRow k="Đội đang làm nhiệm vụ" v={`${n.teams_busy}/${n.teams_total}`} />
        </dl>
        {Object.keys(n.vulnerable).length > 0 && (
          <p className="mt-2 text-xs text-ink-soft sm:col-span-2">
            Nhóm dễ tổn thương:{" "}
            {Object.entries(n.vulnerable)
              .map(([k, v]) => `${VULNERABLE_VI[k as keyof typeof VULNERABLE_VI] ?? k} ${v}`)
              .join(" · ")}
          </p>
        )}
      </div>
    </details>
  );
}

function SitrepSection() {
  const q = useSitrep();
  const identity = useIdentity();
  const canCap = CAP_ROLES.includes(identity.role);
  // F17 T016: bản báo cáo đã lưu (nháp hoặc đã duyệt). Chưa lưu thì màn hình đang xem bản xem nhanh từ kho.
  const [report, setReport] = useState<ReportFull | null>(null);
  // F41 T053: tải CAP mở hộp xác nhận trước khi tải; lỗi (403 của lá chắn chính sách) hiện ngay trong hộp.
  const [capOpen, setCapOpen] = useState(false);
  const copy = capConfirmCopy({ role: identity.role });
  const cap = async () => {
    await downloadCap(identity);
    toast.success("Đã tải tệp CAP 1.2 về máy");
  };
  const n = report?.numbers ?? q.data?.numbers;
  // Bản in lấy neo từ dữ liệu báo cáo lúc TẠO (F41 T047), không đọc lại nhật ký lúc in. Bản đã lưu giữ nguyên neo của
  // nó. Bản xem nhanh tự tải lại khi có tin mới, nên neo phải đi cùng lần tải đang hiện: chốt riêng neo thì tờ in mang
  // hai neo khác nhau và số liệu mới đứng cạnh neo cũ.
  const printAnchor = report
    ? printAnchorOf(report)
    : previewPrintAnchor((q.data as { anchor?: { seq: number; hash: string } | null } | undefined)?.anchor, q.data?.numbers.at);
  const big: [string, string, boolean][] = n
    ? [
        [String(n.reports_total), "tin đã nhận", false],
        [String(n.incidents_total), "sự vụ", false],
        [String(n.by_priority.P1 ?? 0), "P1 đang mở", (n.by_priority.P1 ?? 0) > 0],
        [String(n.resolved), "đã an toàn", false],
      ]
    : [];
  return (
    <section aria-labelledby="sitrep" className="flex min-w-0 flex-col">
      <div className="space-y-5 px-6 pt-6 pb-4 lg:px-8">
        <h1 id="sitrep" className="font-display text-ui-2xl leading-tight">
          Báo cáo nhanh <em className="text-primary">lúc {n ? fmtTime(n.at) : "…"}</em>
        </h1>
        <DataState
          status={q.isPending ? "loading" : q.isError && !q.data ? "error" : "ready"}
          skeleton={
            <>
              <div className="h-6 w-48 animate-pulse rounded-control bg-secondary" />
              <div className="h-20 animate-pulse rounded-control bg-secondary" />
              <div className="h-40 animate-pulse rounded-control bg-secondary" />
            </>
          }
          empty={{
            text: "Chưa có số liệu để lập báo cáo. Tin đầu tiên vào kho thì tờ báo cáo tự hiện ở đây; số liệu đếm từ kho, không do mô hình đếm.",
          }}
          error={q.error}
          onRetry={() => void q.refetch()}
          staleAt={q.isError && q.data ? (q.dataUpdatedAt ? new Date(q.dataUpdatedAt).toISOString() : null) : null}
        >
          <ReportApproval report={report} previewText={q.data?.text_vi ?? null} applyReport={setReport} />
          {n && (
            <dl className="mt-4 flex justify-between gap-4 border-y border-rule py-4">
              {big.map(([v, l, hot]) => (
                <div key={l}>
                  <dd className={cn("num text-ui-2xl", hot && "text-p1-ink")}>{v}</dd>
                  <dt className="mt-1.5 text-xs text-ink-soft">{l}</dt>
                </div>
              ))}
            </dl>
          )}
          {q.data && (
            <>
              <pre className="mt-4 font-sans text-ui-base leading-[1.75] whitespace-pre-wrap text-ink">
                {(report?.text_vi ?? q.data.text_vi)}
              </pre>
              <div className="mt-3">
                <Numbers n={n ?? q.data.numbers} />
              </div>
            </>
          )}
        </DataState>
      </div>
      <div className="space-y-2 border-t border-rule px-6 py-4 lg:px-8">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            className="h-10 px-5"
            onClick={() => setCapOpen(true)}
            disabled={!canCap}
            aria-describedby={canCap ? undefined : "cap-role"}
          >
            <FileDownIcon aria-hidden />
            Tải CAP 1.2
          </Button>
          <Button
            variant="outline"
            className="h-10"
            disabled={!q.data}
            onClick={() => {
              // Sao chép đúng bản đang hiện: bản đã lưu (nháp hoặc đã duyệt) chứ không phải số liệu vừa làm mới.
              const text = report?.text_vi ?? q.data?.text_vi;
              if (text) navigator.clipboard.writeText(text).then(() => toast.success("Đã sao chép báo cáo"));
            }}
          >
            <ClipboardCopyIcon aria-hidden /> Sao chép
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="size-10"
            onClick={() => q.refetch()}
            disabled={q.isFetching}
            aria-label="Làm mới số liệu"
          >
            <RefreshCwIcon className={cn(q.isFetching && "animate-spin")} aria-hidden />
          </Button>
        </div>
        {!canCap && (
          <p id="cap-role" className="text-xs text-ink-soft">
            <LockIcon className="mr-1 inline size-3.5 align-[-2px]" aria-hidden />
            Chỉ chỉ huy tải được CAP; bạn đang là {roleLabel(identity.role)}.{" "}
            <button
              type="button"
              className="font-medium text-primary underline underline-offset-2 disabled:opacity-50"
              onClick={() => setCapOpen(true)}
            >
              Gửi thử để xem lá chắn chính sách
            </button>
          </p>
        )}
        <p className="text-xs text-ink-soft">Tệp CAP chỉ tải về máy này; hệ thống không tự phát cảnh báo ra ngoài.</p>
      </div>
      <div className="px-6 lg:px-8">
        <PrintMeta anchor={printAnchor} />
      </div>
      <ConfirmDialog
        open={capOpen}
        onOpenChange={setCapOpen}
        title={copy.title}
        confirmLabel={copy.confirmLabel}
        tone={copy.destructive ? "destructive" : "default"}
        owner={copy.owner}
        entered={copy.entered}
        onConfirm={cap}
      >
        <p>{copy.consequence}</p>
      </ConfirmDialog>
    </section>
  );
}

const DELIVERY_LABEL = {
  cho_gui: "Chờ gửi", dang_gui: "Đang gửi", da_gui: "Đã gửi", chua_gui_duoc: "Chưa gửi được", da_thay: "Đã thay thế",
};

// Một phiếu có thể dùng lại cùng mẫu nhiều lần. Chỉ ghép theo item_id của hàng đợi gửi.
function DeliveryTable() {
  const [failedOnly, setFailedOnly] = useState(false);
  const delivery = useDeliveryStatus(failedOnly);
  const items = [...(delivery.data?.items ?? [])].reverse();
  return (
    <section className="mb-4 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">Trạng thái gửi</h3>
        <label className="flex min-h-10 cursor-pointer items-center gap-2 text-ui-sm">
          <input type="checkbox" checked={failedOnly} onChange={(e) => setFailedOnly(e.target.checked)} />
          Chỉ hiện tin chưa gửi được ({delivery.data?.counts.chua_gui_duoc ?? 0})
        </label>
      </div>
      <ErrorNotice error={delivery.error} />
      {delivery.isPending && <p role="status">Đang đọc hàng đợi gửi…</p>}
      {delivery.isSuccess && !items.length && (
        <p className="text-ui-sm text-ink-soft">{failedOnly ? "Không có tin chưa gửi được." : "Chưa có tin qua kênh nhắn tin."}</p>
      )}
      {items.length > 0 && (
        <div className="max-h-72 overflow-auto">
          <table aria-label="Trạng thái gửi" className="w-full text-left text-ui-sm">
            <thead className="sticky top-0 bg-panel text-xs text-ink-soft">
              <tr><th className="py-2">Phiếu và mẫu tin</th><th>Kênh</th><th>Trạng thái</th></tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {items.map((item) => (
                <tr key={item.item_id}>
                  <td className="py-2 pr-2"><span className="block font-mono">{item.ticket_code}</span>
                    {TEMPLATE_VI[item.template_id] ?? "Tin tự động"}</td>
                  <td className="pr-2">{CHANNEL_VI[item.channel] ?? item.channel}
                    {item.simulated && <span className="block text-xs text-ink-soft">mô phỏng</span>}
                    {item.fallback_used && <span className="block text-xs text-ink-soft">kênh dự phòng</span>}</td>
                  <td><span className={item.status === "chua_gui_duoc" ? "font-semibold text-p1-ink" : ""}>
                    {DELIVERY_LABEL[item.status] ?? "Chưa rõ"}</span>
                    <span className="block text-xs text-ink-soft">{item.attempts} lần thử</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function OutboxSection() {
  const q = useOutbox(100);
  const incidents = useIncidents();
  const rows = [...(q.data ?? [])].reverse();
  const known = new Set((incidents.data ?? []).map((i) => i.ticket_code));
  return (
    <div className="px-5 pt-3 pb-5">
      <DeliveryTable />
      <h3 className="mb-2 font-semibold">Nội dung tất cả tin</h3>
      <p className="px-1 text-xs text-ink-soft">
        {rows.length} tin, soạn từ mẫu đã duyệt và đều ghi là tin tự động. Không hứa giờ đến khi đội chưa lên đường.
      </p>
      <ErrorNotice error={q.error} />
      {q.data && rows.length === 0 && <p className="mt-3 px-1 text-ui-sm text-ink-soft">Chưa có tin nào được gửi.</p>}
      <ol className="mt-3 divide-y divide-rule border-y border-rule">
        {rows.map((m, i) => (
          <li key={`${m.ticket_code}-${m.template_id}-${i}`} className="px-1 py-3 text-ui-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono font-semibold tracking-wide">{m.ticket_code}</span>
              <span className="text-ink-soft">{TEMPLATE_VI[m.template_id] ?? m.template_id}</span>
              <span className="ml-auto text-xs text-ink-soft">{CHANNEL_VI[m.channel] ?? m.channel}</span>
            </div>
            <p className="mt-1.5 whitespace-pre-line text-ink">{m.body_vi}</p>
            {!m.contact_ref && (
              <p className="mt-1 text-xs text-ink-soft">Không có số liên lạc, người dân tra bằng mã phiếu.</p>
            )}
            {!known.has(m.ticket_code) && (
              <p className="text-xs text-ink-soft">Mã phiếu không còn trong hàng đợi hiện tại.</p>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Sổ nhật ký: lề đỏ đánh số dòng, mỗi dòng một quyết định. Kiểm tra chuỗi thì dấu tích chạy dọc theo từng dòng. */
function LedgerSection() {
  const q = useLedger(200);
  const verify = useVerifyLedger();
  const rows = [...(q.data ?? [])].reverse();
  const v = verify.data;
  return (
    <div className="flex flex-col">
      <div className="flex flex-wrap items-center justify-between gap-2 px-6 pt-4 pb-3">
        <p className="text-xs text-ink-soft">
          {v ? (
            v.valid ? (
              <span className="inline-flex items-center gap-1.5 text-ok-ink">
                <ShieldCheckIcon className="size-4" aria-hidden /> Chuỗi hợp lệ, {v.entries} dòng · đầu chuỗi{" "}
                <span className="font-mono">{shortHash(v.head, 10)}</span>
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 text-p1-ink">
                <ShieldXIcon className="size-4" aria-hidden /> Chuỗi KHÔNG hợp lệ{v.error ? `: ${v.error}` : ""}
              </span>
            )
          ) : (
            "Chỉ ghi thêm. Mỗi dòng chứa băm của dòng trước; sửa một dòng là đứt chuỗi."
          )}
        </p>
        <Button variant="outline" className="h-9" onClick={() => verify.mutate()} disabled={verify.isPending}>
          {verify.isPending && <Loader2Icon className="animate-spin" aria-hidden />}
          Kiểm tra chuỗi
        </Button>
      </div>
      <ErrorNotice error={verify.error ?? q.error} />
      <ol className="border-t border-rule">
        {rows.map((e, i) => {
          const d = describeLedger(e);
          const policy = e.action.startsWith("POLICY:");
          return (
            <li
              key={e.seq}
              className={cn(
                "grid grid-cols-[3.25rem_3.25rem_minmax(0,1fr)_auto] items-baseline gap-x-3 border-b border-rule/70 py-2 pr-5 text-ui-sm",
                policy && "bg-p1-soft/40",
                e.actor_kind === "human" && "bg-select/30",
              )}
            >
              <span className="border-r border-p1/40 pr-2 text-right font-mono text-[0.6875rem] text-ink-faint tabular">
                {e.seq}
              </span>
              <time className="font-mono text-xs text-ink-soft tabular">{fmtTime(e.at)}</time>
              <span className="min-w-0">
                <span className="font-medium">{d.title}</span>
                {d.detail && <span className="text-ink-soft"> · {d.detail}</span>}
                <span className="block break-words text-xs text-ink-faint">
                  {ACTOR_VI[e.actor_kind]} <span className="font-mono">{e.actor_id}</span>
                  {e.incident_id && <span className="font-mono"> · {e.incident_id}</span>}
                </span>
              </span>
              <span className="flex items-center gap-2 font-mono text-[0.6875rem] text-ink-faint">
                {shortHash(e.hash, 6)}
                <span className="grid size-4 place-items-center" aria-hidden>
                  {v?.valid && (
                    <CheckIcon
                      className="size-3.5 animate-[stamp-check_320ms_cubic-bezier(0.23,1,0.32,1)_both] text-ok"
                      style={{ animationDelay: `${Math.min(i, 40) * 35}ms` }}
                    />
                  )}
                </span>
              </span>
            </li>
          );
        })}
      </ol>
      {rows.length === 0 && !q.isPending && (
        <p className="px-6 py-4 text-ui-sm text-ink-soft">Chưa có dòng nhật ký nào.</p>
      )}
      <p className="px-6 py-2 text-xs text-ink-faint">200 dòng gần nhất · {fmtFull(rows[0]?.at)}</p>
    </div>
  );
}
