"use client";

import { cn } from "cn";
import { ClipboardCopyIcon, FileDownIcon, Loader2Icon, LockIcon, ShieldCheckIcon, ShieldXIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { CAP_ROLES } from "@/lib/api/commands";
import { downloadCap, useIncidents, useLedger, useOutbox, useSitrep, useVerifyLedger } from "@/lib/api/queries";
import type { Priority, SitrepNumbers } from "@/lib/api/types";
import { fmtDateTime, fmtDuration, fmtFull, shortHash } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { ACTOR_VI, CHANNEL_VI, PRIORITY_VI, TEMPLATE_VI, VULNERABLE_VI, describeLedger } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { Chip } from "./marks";

/** Báo cáo (F17, F16, F02): sitrep từ số liệu kho, CAP 1.2, hộp thư đi, nhật ký chuỗi băm. */
export function ReportsView() {
  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto grid max-w-[90rem] gap-6 px-5 py-5 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <SitrepSection />
        <OutboxSection />
        <div className="xl:col-span-2">
          <LedgerSection />
        </div>
      </div>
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

function Numbers({ n }: { n: SitrepNumbers }) {
  const pr: Priority[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3"];
  return (
    <div className="grid gap-x-6 sm:grid-cols-2">
      <dl className="text-[0.8125rem]">
        <NumRow k="Tin đã nhận" v={n.reports_total} />
        <NumRow k="Sự vụ (sau gộp)" v={n.incidents_total} />
        <NumRow k="Đang mở" v={n.incidents_open} />
        <NumRow k="Đã an toàn" v={n.resolved} />
        <NumRow k="Đã bác bỏ" v={n.rejected} />
        <NumRow k="Thiếu vị trí" v={n.need_location} />
        <NumRow k="Đề nghị cấp trên" v={n.escalated} />
      </dl>
      <dl className="text-[0.8125rem]">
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
  );
}

function SitrepSection() {
  const q = useSitrep();
  const identity = useIdentity();
  const canCap = CAP_ROLES.includes(identity.role);
  const [busy, setBusy] = useState(false);
  // Lỗi tải CAP (403 của lá chắn chính sách) hiện ngay dưới nút, không chỉ trong thông báo nổi rồi biến mất.
  const [capError, setCapError] = useState<unknown>(null);
  const cap = async () => {
    setBusy(true);
    setCapError(null);
    try {
      await downloadCap(identity);
      toast.success("Đã tải tệp CAP 1.2 về máy");
    } catch (err) {
      setCapError(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <section aria-labelledby="sitrep" className="min-w-0 space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 id="sitrep" className="text-lg font-semibold">
            Báo cáo nhanh tình hình
          </h1>
          <p className="text-xs text-ink-soft">
            Số liệu đếm từ kho dữ liệu, không do mô hình ngôn ngữ đếm. Thời điểm: <time className="tabular">{fmtFull(q.data?.numbers.at)}</time>
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => q.refetch()} disabled={q.isFetching}>
            {q.isFetching && <Loader2Icon className="animate-spin" aria-hidden />}
            Làm mới
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={!q.data}
            onClick={() => q.data && navigator.clipboard.writeText(q.data.text_vi).then(() => toast.success("Đã sao chép báo cáo"))}
          >
            <ClipboardCopyIcon aria-hidden /> Sao chép
          </Button>
          <Button size="sm" onClick={cap} disabled={busy || !canCap} aria-describedby={canCap ? undefined : "cap-role"}>
            {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <FileDownIcon aria-hidden />}
            Tải CAP 1.2 (XML)
          </Button>
        </div>
      </div>
      {!canCap && (
        <p id="cap-role" className="flex flex-wrap items-center gap-x-2 text-xs text-ink-soft">
          <span>
            <LockIcon className="mr-1 inline size-3.5 align-[-2px]" aria-hidden />
            Chỉ người chỉ huy được tải CAP. Bạn đang là {roleLabel(identity.role)}; đổi vai trò demo ở thanh trên. Backend
            vẫn là nơi quyết quyền:
          </span>
          <button
            type="button"
            className="font-medium text-primary underline underline-offset-2 disabled:opacity-50"
            disabled={busy}
            onClick={cap}
          >
            gửi thử với vai trò hiện tại để xem lá chắn chính sách
          </button>
        </p>
      )}
      <ErrorNotice error={capError} />
      <ErrorNotice error={q.error} />
      {q.isPending && <div className="h-64 animate-pulse rounded-md bg-secondary" />}
      {q.data && (
        <>
          <pre className="max-h-[22rem] overflow-auto rounded-md border border-rule bg-panel px-4 py-3 font-sans text-[0.8125rem] leading-relaxed whitespace-pre-wrap text-ink">
            {q.data.text_vi}
          </pre>
          <Numbers n={q.data.numbers} />
          <p className="text-xs text-ink-soft">
            Tệp CAP chỉ được tải về máy này; hệ thống không tự gửi cảnh báo ra ngoài. Việc phát hành do người có thẩm quyền.
          </p>
        </>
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
    <section aria-labelledby="outbox" className="min-w-0 space-y-3">
      <div>
        <h2 id="outbox" className="text-[0.9375rem] font-semibold">
          Hộp thư đi cho người dân <span className="font-normal text-ink-soft tabular">{rows.length}</span>
        </h2>
        <p className="text-xs text-ink-soft">
          Mọi tin dưới đây do hệ thống soạn từ mẫu đã duyệt và đều ghi rõ là tin tự động. Không hứa giờ đến khi đội chưa lên đường.
        </p>
      </div>
      <ErrorNotice error={q.error} />
      {q.data && rows.length === 0 && <p className="text-[0.8125rem] text-ink-soft">Chưa có tin nào được gửi.</p>}
      <ol className="max-h-[36rem] space-y-2 overflow-y-auto pr-1">
        {rows.map((m, i) => (
          <li key={`${m.ticket_code}-${m.template_id}-${i}`} className="rounded-md border border-rule bg-panel px-3 py-2 text-[0.8125rem]">
            <div className="flex flex-wrap items-center gap-1.5">
              <Chip tone="info">Tin tự động</Chip>
              <span className="font-mono font-semibold">{m.ticket_code}</span>
              <span className="text-ink-soft">{TEMPLATE_VI[m.template_id] ?? m.template_id}</span>
              <span className="ml-auto text-xs text-ink-soft">
                {CHANNEL_VI[m.channel] ?? m.channel}
                {m.contact_ref ? "" : " · không có liên lạc, chỉ tra cứu bằng mã phiếu"}
              </span>
            </div>
            <p className="mt-1 whitespace-pre-line text-ink">{m.body_vi}</p>
            {!known.has(m.ticket_code) && <p className="text-xs text-ink-soft">Mã phiếu không còn trong hàng đợi hiện tại.</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}

function LedgerSection() {
  const q = useLedger(200);
  const verify = useVerifyLedger();
  const rows = [...(q.data ?? [])].reverse();
  const v = verify.data;
  return (
    <section aria-labelledby="ledger" className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 id="ledger" className="text-[0.9375rem] font-semibold">
            Nhật ký quyết định <span className="font-normal text-ink-soft">(200 bản ghi gần nhất)</span>
          </h2>
          <p className="text-xs text-ink-soft">
            Chỉ ghi thêm; mỗi bản ghi chứa băm của bản ghi trước. Sửa một dòng bất kỳ sẽ làm đứt chuỗi.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {v &&
            (v.valid ? (
              <Chip tone="ok" className="h-7 px-2 text-[0.8125rem]">
                <ShieldCheckIcon className="size-4" aria-hidden /> Chuỗi băm hợp lệ · {v.entries} bản ghi · đầu chuỗi{" "}
                <span className="font-mono">{shortHash(v.head, 12)}</span>
              </Chip>
            ) : (
              <Chip tone="danger" className="h-7 px-2 text-[0.8125rem]">
                <ShieldXIcon className="size-4" aria-hidden /> Chuỗi băm KHÔNG hợp lệ{v.error ? `: ${v.error}` : ""}
              </Chip>
            ))}
          <Button size="sm" onClick={() => verify.mutate()} disabled={verify.isPending}>
            {verify.isPending && <Loader2Icon className="animate-spin" aria-hidden />}
            Kiểm tra chuỗi băm
          </Button>
        </div>
      </div>
      <ErrorNotice error={verify.error ?? q.error} />
      <div className="max-h-[32rem] overflow-auto rounded-md border border-rule bg-panel">
        <table className="w-full text-[0.8125rem]">
          <thead className="sticky top-0 bg-secondary text-left text-xs text-ink-soft">
            <tr>
              <th className="px-3 py-1.5 text-right font-medium">#</th>
              <th className="px-3 py-1.5 font-medium">Thời điểm</th>
              <th className="px-3 py-1.5 font-medium">Tác nhân</th>
              <th className="px-3 py-1.5 font-medium">Hành động</th>
              <th className="px-3 py-1.5 font-medium">Sự vụ</th>
              <th className="px-3 py-1.5 font-medium">Băm</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-rule">
            {rows.map((e) => {
              const d = describeLedger(e);
              return (
                <tr key={e.seq} className={cn(e.action.startsWith("POLICY:") && "bg-p1-soft/50", e.actor_kind === "human" && "bg-select/40")}>
                  <td className="px-3 py-1 text-right text-ink-soft tabular">{e.seq}</td>
                  <td className="px-3 py-1 whitespace-nowrap tabular">{fmtDateTime(e.at)}</td>
                  <td className="px-3 py-1 whitespace-nowrap">
                    {ACTOR_VI[e.actor_kind]} <span className="font-mono text-xs text-ink-soft">{e.actor_id}</span>
                  </td>
                  <td className="px-3 py-1">
                    <span className="font-medium">{d.title}</span>
                    {d.detail && <span className="text-ink-soft"> · {d.detail}</span>}
                  </td>
                  <td className="px-3 py-1 font-mono text-xs whitespace-nowrap">{e.incident_id ?? "—"}</td>
                  <td className="px-3 py-1 font-mono text-xs" title={`hash ${e.hash}\nprev ${e.prev_hash}`}>
                    {shortHash(e.hash)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
