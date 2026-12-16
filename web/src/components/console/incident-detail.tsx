"use client";

import { cn } from "cn";
import { useId, useRef, useState } from "react";
import { CountUp } from "@/lib/count-up";
import { useEntrance } from "@/lib/motion";
import { BotIcon, BoxIcon, CogIcon, MapPinOffIcon, MapPinXIcon, PhoneIcon, TriangleAlertIcon, UserRoundCheckIcon } from "lucide-react";
import { isOutOfArea } from "@/components/map/geo";
import { sandboxTargetOf } from "@/components/map3d/link";
import { Button } from "@/components/ui/button";
import { uncertaintyMetres } from "@/lib/api/guards";
import { useMeta, useIncident } from "@/lib/api/queries";
import type { IncidentDetail as Detail, LedgerEntry, Meta } from "@/lib/api/types";
import { fmtDuration, fmtMetres, fmtNum, fmtTime, minutesBetween, shortHash } from "@/lib/format";
import { decisionProvenance, requestTextVi } from "@/lib/provenance";
import {
  ACTOR_VI,
  CALLBACK_VI,
  CHANNEL_VI,
  EVIDENCE_VI,
  HAZARD_VI,
  MISSING_VI,
  OUT_OF_AREA_VI,
  PRIORITY_LONG_VI,
  RESOLUTION_VI,
  SENDER_VI,
  STATE_VI,
  VULNERABLE_VI,
  WATER_VI,
  describeLedger,
  evidenceDetailVi,
  evidenceSourceVi,
  label,
  ruleLabel,
} from "@/lib/vocab";
import { IncidentActions, type PinControl } from "./incident-actions";
import { Chip, Meter, PriorityBadge, SourceLabel, SourceLabels } from "./marks";

/** Mở sa bàn 3D mô phỏng tại một điểm (#41). Chỉ để xem nên không gắn với vai nào. */
export interface SandboxControl {
  open: (center: [number, number]) => void;
}

interface Props {
  id: string | null;
  now: string | undefined;
  pin: PinControl;
  sandbox: SandboxControl;
  overdue: boolean;
}

export function IncidentDetailPanel({ id, now, pin, sandbox, overdue }: Props) {
  const q = useIncident(id);
  const meta = useMeta();

  if (!id) {
    return (
      <aside className="paper flex h-full min-h-[22rem] flex-col justify-end gap-6 rounded-3xl p-6 text-[0.8125rem] text-ink-soft">
        <h2 className="font-display text-[1.75rem] leading-tight text-ink [text-wrap:balance]">Duyệt một sự vụ trong ba bước</h2>
        <ol className="space-y-3">
          {[
            ["Chọn nơi cần cứu", "Bấm một dòng ở hàng đợi hoặc một ghim trên bản đồ."],
            ["Xem lý do", "Phiếu ghi vì sao máy xếp mức này, kèm bằng chứng."],
            ["Bấm Duyệt", "Bạn quyết định. Mọi thao tác được ghi nhật ký."],
          ].map(([t, d], i) => (
            <li key={t} className="flex gap-3">
              <span className="grid size-7 shrink-0 place-items-center rounded-full border border-rule-strong font-display text-[0.9375rem] text-ink tabular">
                {i + 1}
              </span>
              <span>
                <span className="block font-semibold text-ink">{t}</span>
                <span className="block text-ink-soft [text-wrap:pretty]">{d}</span>
              </span>
            </li>
          ))}
        </ol>
      </aside>
    );
  }

  if (q.isPending) {
    return (
      <aside className="paper h-full space-y-4 rounded-3xl p-6" aria-busy>
        <div className="h-5 w-24 animate-pulse rounded-full bg-secondary" />
        <div className="h-8 w-2/3 animate-pulse rounded-lg bg-secondary" />
        <div className="h-16 w-1/2 animate-pulse rounded-lg bg-secondary" />
        <div className="h-24 animate-pulse rounded-lg bg-secondary" />
      </aside>
    );
  }
  if (q.isError || !q.data) {
    return (
      <aside className="paper h-full rounded-3xl p-6 text-[0.8125rem] text-ink-soft" role="status">
        Không tải được chi tiết sự vụ {id}. Kiểm tra backend rồi chọn lại.
      </aside>
    );
  }
  return <DetailBody d={q.data} meta={meta.data} now={now} pin={pin} sandbox={sandbox} overdue={overdue} />;
}

type Tab = "ly-do" | "bang-chung" | "nhat-ky";

function DetailBody({
  d,
  meta,
  now,
  pin,
  sandbox,
  overdue,
}: {
  d: Detail;
  meta?: Meta;
  now?: string;
  pin: PinControl;
  sandbox: SandboxControl;
  overdue: boolean;
}) {
  const [tab, setTab] = useState<Tab>("ly-do");
  const sandboxTarget = sandboxTargetOf(d.location);
  const sandboxWhy = useId();
  const root = useRef<HTMLElement>(null);
  useEntrance(root, [d.incident_id]);
  const closed = d.state === "RESOLVED" || d.state === "REJECTED";
  const wait = minutesBetween(d.first_reported_at, now);
  const loc = d.location;
  const noLoc = loc.lat == null || loc.resolution === "khong_ro";
  const outOfArea = isOutOfArea(loc);
  const why = splitRationale(d.rationale_vi);
  const reasons = reasonLines(why.main);
  const tabs: { id: Tab; label: string; count?: number }[] = [
    { id: "ly-do", label: "Lý do" },
    { id: "bang-chung", label: "Bằng chứng", count: d.evidence.length + d.requests.length },
    { id: "nhat-ky", label: "Nhật ký", count: d.ledger.length },
  ];

  return (
    <aside
      ref={root}
      className="paper paper-stack flex h-full min-h-0 flex-col overflow-hidden rounded-3xl"
      aria-label={`Phiếu sự vụ ${d.ticket_code ?? d.incident_id}`}
    >
      <div className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto">
        <header className="px-6 pt-5 pb-4">
          <div data-reveal className="flex items-center gap-2">
            <PriorityBadge priority={d.priority} />
            <span className="truncate text-xs text-ink-soft">{STATE_VI[d.state]}</span>
            <span className={cn("ml-auto shrink-0 text-xs tabular", !closed && d.priority === "P1" ? "text-p1-ink" : "text-ink-soft")}>
              {closed ? "đã đóng" : `chờ ${fmtDuration(wait)}`}
            </span>
          </div>
          <h2 data-reveal className="mt-3 font-display text-[1.625rem] leading-tight">
            {loc.commune ?? "Chưa rõ xã"}
          </h2>
          {loc.old_admin && (
            <p data-reveal className="mt-0.5 truncate text-xs text-ink-faint">
              tên cũ: {loc.old_admin}
            </p>
          )}
          {loc.plus_code && (
            <p data-reveal className="mt-0.5 text-xs whitespace-nowrap text-ink-faint">
              Plus Code <span className="font-mono">{loc.plus_code}</span>
            </p>
          )}
          <div data-reveal className="mt-3">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={!sandboxTarget.ok}
              aria-describedby={sandboxTarget.ok ? undefined : sandboxWhy}
              title="Cảnh 3D mô phỏng quanh điểm này, chỉ để xem"
              onClick={() => {
                if (sandboxTarget.ok) sandbox.open(sandboxTarget.center);
              }}
            >
              <BoxIcon aria-hidden /> Mở sa bàn 3D
            </Button>
            {!sandboxTarget.ok && (
              <p id={sandboxWhy} className="mt-1 text-xs text-ink-faint">
                {sandboxTarget.reason}
              </p>
            )}
          </div>
          <div data-reveal className="mt-4 flex items-center gap-4">
            <span className="num text-[3.5rem] tracking-tight">
              {d.people_count != null ? <CountUp value={d.people_count} /> : "?"}
            </span>
            <span className="min-w-0 text-[0.8125rem] leading-snug">
              <span className="block font-semibold">
                {d.people_count ? "người cần cứu" : "chưa rõ số người"}
                {d.hazards.length ? `, ${(HAZARD_VI[d.hazards[0]] ?? d.hazards[0]).toLowerCase()}` : ""}
              </span>
              {d.vulnerable.length > 0 && (
                <span className="block truncate text-ink-soft">
                  {d.vulnerable.map((v) => (VULNERABLE_VI[v] ?? v).toLowerCase()).join(", ")}
                </span>
              )}
            </span>
          </div>
          <div data-reveal className="mt-4 flex flex-wrap items-center gap-1.5">
            {overdue && !closed && <Chip tone="danger">Quá hạn chưa có đội</Chip>}
            {d.pending_review && <Chip tone="warn">Chờ người duyệt</Chip>}
            {outOfArea && (
              <Chip tone="warn">
                <MapPinXIcon className="size-3" aria-hidden /> {OUT_OF_AREA_VI}
              </Chip>
            )}
            {noLoc && !outOfArea && (
              <Chip tone="warn">
                <MapPinOffIcon className="size-3" aria-hidden /> Thiếu vị trí
              </Chip>
            )}
            {d.arrived_at && <Chip tone="info">Đội tới lúc {fmtTime(d.arrived_at)}</Chip>}
            <span className="ml-auto flex items-center gap-2 text-xs text-ink-soft tabular">
              {d.reports > 1 ? `${d.reports} tin gộp` : "1 tin"}
              <SourceLabels sources={d.result_sources} />
            </span>
          </div>
        </header>

        <div className="tear mx-6" aria-hidden />

        <section data-reveal className="px-6 pt-4" aria-labelledby="why-title">
          <h3 id="why-title" className="sr-only">
            Vì sao mức này
          </h3>
          {reasons.length > 0 ? (
            <ul className="space-y-1.5 text-[0.875rem] leading-snug">
              {reasons.map((r) => (
                <li key={r} className="flex gap-2.5">
                  <span className="mt-[0.45rem] size-1.5 shrink-0 rounded-full bg-p1" aria-hidden />
                  {r}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-[0.875rem] text-ink-soft">Chưa xếp mức.</p>
          )}
          {d.override_reason && (
            <p className="mt-2 text-[0.8125rem]">
              <span className="font-semibold">Người duyệt ghi:</span> {d.override_reason}
            </p>
          )}
          {d.urgency != null && (
            <div className="mt-4 flex items-center gap-3">
              <span className="text-xs text-ink-soft">Khẩn cấp</span>
              <span className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-secondary" aria-hidden>
                <span
                  data-bar
                  className="absolute inset-y-0 left-0 origin-left rounded-full bg-gradient-to-r from-p2 to-p1"
                  style={{ width: `${Math.min(100, Math.max(0, d.urgency))}%` }}
                />
              </span>
              <span className="num text-[1.125rem] tabular" aria-label={`Điểm khẩn cấp ${fmtNum(d.urgency, 0)} trên 100`}>
                {fmtNum(d.urgency, 0)}
              </span>
            </div>
          )}
          <p className="mt-1.5 text-[0.6875rem] text-ink-faint">
            {d.decided_by === "human" ? "Mức do người quyết." : "Bộ luật xếp mức, máy không tự quyết."}
          </p>
        </section>

        <div data-reveal className="sticky top-0 z-10 mt-4 bg-sheet/95 px-5 pt-1 pb-2 backdrop-blur-sm" role="tablist" aria-label="Chi tiết phiếu">
          <div className="flex gap-1 rounded-full bg-background/40 p-1">
            {tabs.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                id={`tab-${t.id}`}
                aria-selected={tab === t.id}
                aria-controls={`panel-${t.id}`}
                onClick={() => setTab(t.id)}
                className={cn(
                  "flex min-h-8 flex-1 items-center justify-center gap-1.5 rounded-full text-[0.8125rem] font-medium whitespace-nowrap transition-[background-color,color,box-shadow] duration-200 active:scale-[0.97]",
                  tab === t.id ? "bg-panel text-ink shadow-sm" : "text-ink-soft hover:text-ink",
                )}
              >
                {t.label}
                {t.count != null && t.count > 0 && <span className="text-xs text-ink-faint tabular">{t.count}</span>}
              </button>
            ))}
          </div>
        </div>

        <div key={tab} id={`panel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`} className="tab-panel space-y-5 px-6 pt-2 pb-6">
          {tab === "ly-do" && (
            <>
              {d.rule_hits.length > 0 && (
                <Block title="Luật đã kích hoạt">
                  <ul className="flex flex-wrap gap-1" aria-label="Luật đã kích hoạt">
                    {d.rule_hits.map((r) => (
                      <li key={r}>
                        <Chip tone={r.startsWith("R_TINH_MANG") ? "danger" : "neutral"} title={ruleLabel(r)}>
                          <span className="font-mono">{r}</span>
                        </Chip>
                      </li>
                    ))}
                  </ul>
                  {d.priority && <p className="mt-2 text-xs text-ink-soft">{PRIORITY_LONG_VI[d.priority]}</p>}
                </Block>
              )}
              <Block title="Điểm theo tiêu chí">
                <CriteriaSection d={d} meta={meta} />
              </Block>
            </>
          )}
          {tab === "bang-chung" && <EvidenceTab d={d} noLoc={noLoc} outOfArea={outOfArea} />}
          {tab === "nhat-ky" && <LedgerTimeline entries={d.ledger} />}
        </div>
      </div>
      <IncidentActions detail={d} pin={pin} />
    </aside>
  );
}

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="mb-2 text-xs font-semibold text-ink-soft">{title}</h3>
      {children}
    </section>
  );
}

/** Câu lý do của backend nối các vế bằng dấu chấm phẩy: tách thành tối đa ba dòng ngắn, bỏ tiền tố "P1 vì". */
function reasonLines(main: string): string[] {
  const body = main.replace(/^P[123]\s+vì\s+/i, "").replace(/\.$/, "");
  return body
    .split(/;\s*/)
    .map((x) => x.trim())
    .filter(Boolean)
    .slice(0, 3)
    .map((x) => x.charAt(0).toUpperCase() + x.slice(1));
}

function EvidenceTab({ d, noLoc, outOfArea }: { d: Detail; noLoc: boolean; outOfArea: boolean }) {
  const loc = d.location;
  const uncertainty = uncertaintyMetres(loc);
  const provenance = decisionProvenance(d);
  return (
    <>
      <Block title="Vị trí">
        {outOfArea && (
          <p className="mb-2 flex items-start gap-1.5 rounded-lg border border-review bg-review-soft px-2.5 py-2 text-[0.8125rem] text-review-ink">
            <MapPinXIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
            Ngoài tỉnh Đắk Lắk. Gọi lại xác minh trước khi điều động, hoặc “Ghim vị trí”.
          </p>
        )}
        {noLoc ? (
          <p className="flex items-start gap-1.5 rounded-lg border border-review bg-review-soft px-2.5 py-2 text-[0.8125rem] text-review-ink">
            <MapPinOffIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
            Chưa có vị trí. Gọi lại rồi “Ghim vị trí” trên bản đồ.
          </p>
        ) : (
          <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-[0.8125rem]">
            <dt className="text-ink-soft">Độ chính xác</dt>
            <dd>
              {RESOLUTION_VI[loc.resolution]} · {fmtNum(loc.confidence)}
            </dd>
            <dt className="text-ink-soft">Tọa độ</dt>
            <dd className="font-mono text-xs leading-5">
              {loc.lat?.toFixed(5)}, {loc.lon?.toFixed(5)}
            </dd>
            {uncertainty != null && uncertainty > 0 && (
              <>
                <dt className="text-ink-soft">Sai số</dt>
                <dd>khoảng {fmtMetres(uncertainty)}</dd>
              </>
            )}
          </dl>
        )}
      </Block>

      <Block title="Người và nguy hiểm">
        <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-[0.8125rem]">
          <dt className="text-ink-soft">Dễ tổn thương</dt>
          <dd>{d.vulnerable.length ? d.vulnerable.map((v) => VULNERABLE_VI[v] ?? v).join(", ") : "không nêu"}</dd>
          <dt className="text-ink-soft">Nguy hiểm</dt>
          <dd>{d.hazards.length ? d.hazards.map((h) => HAZARD_VI[h] ?? h).join(", ") : "không nêu"}</dd>
          <dt className="text-ink-soft">Mực nước</dt>
          <dd>{label(WATER_VI, d.water_trend)}</dd>
        </dl>
      </Block>

      {(provenance.rulesetVersion || provenance.modelVersion) && (
        <p className="text-xs text-ink-soft">
          Quyết định xếp mức theo bộ luật <span className="font-mono">{provenance.rulesetVersion ?? "chưa rõ"}</span>
          {provenance.modelVersion && (
            <>
              {" "}· mô hình <span className="font-mono">{provenance.modelVersion}</span>
            </>
          )}
        </p>
      )}

      {d.evidence.length > 0 && (
        <Block title={`Bằng chứng · ${d.evidence.length}`}>
          <ol className="divide-y divide-rule overflow-hidden rounded-xl border border-rule">
            {d.evidence.map((e) => (
              <li key={e.evidence_id} className="px-3 py-2 text-[0.8125rem]">
                <div className="flex items-baseline gap-2">
                  <span className={cn("font-semibold", e.type === "mau_thuan" && "text-p1-ink")}>{EVIDENCE_VI[e.type] ?? e.type}</span>
                  {e.callback_result && <Chip tone={e.callback_result === "xac_nhan" ? "ok" : "warn"}>{CALLBACK_VI[e.callback_result]}</Chip>}
                  {provenance.cited.has(e.evidence_id) && <Chip tone="info">được trích trong lý do</Chip>}
                  <time className="ml-auto shrink-0 text-xs text-ink-soft">{fmtTime(e.at)}</time>
                </div>
                <p className="text-ink">{evidenceDetailVi(e)}</p>
                <p className="text-xs text-ink-faint">{evidenceSourceVi(e.source)}</p>
              </li>
            ))}
          </ol>
        </Block>
      )}

      <Block title={`Tin đã gộp · ${d.requests.length}`}>
        <ol className="space-y-1.5">
          {d.requests.map((r) => (
            <li key={r.report_id} className="rounded-xl border border-rule px-3 py-2 text-[0.8125rem]">
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                <span className="font-semibold">{CHANNEL_VI[r.channel] ?? r.channel}</span>
                <span className="text-ink-soft">{SENDER_VI[r.sender_kind] ?? r.sender_kind}</span>
                <SourceLabel source={r.source} />
                <time className="ml-auto text-xs text-ink-soft">{fmtTime(r.received_at)}</time>
              </div>
              {requestTextVi(r) && (
                <blockquote className="mt-1 border-l-2 border-rule-strong pl-2 text-ink" lang="vi">
                  {requestTextVi(r)}
                </blockquote>
              )}
              <div className="mt-1 flex flex-wrap items-center gap-1">
                {r.missing_fields.length > 0 && <Chip tone="warn">thiếu: {r.missing_fields.map((m) => MISSING_VI[m] ?? m).join(", ")}</Chip>}
                {r.says_already_safe && (
                  <Chip tone="danger">
                    <TriangleAlertIcon className="size-3" aria-hidden /> báo đã an toàn
                  </Chip>
                )}
                <Chip tone="quiet">
                  <PhoneIcon className="size-3" aria-hidden />
                  {r.has_contact ? "có liên lạc" : "không liên lạc"}
                </Chip>
              </div>
            </li>
          ))}
        </ol>
      </Block>
    </>
  );
}

/**
 * Lý do của backend gồm câu giải thích rồi tới công thức điểm ("U=95/100 (...). C=0.65. ..."). Phiếu chỉ hiện câu
 * giải thích; phần điểm chuyển xuống mục "Điểm khẩn cấp" để phiếu ít chữ mà không mất thông tin.
 */
function splitRationale(text: string | null): { main: string; score: string | null } {
  if (!text) return { main: "", score: null };
  const i = text.search(/\s*U\s*=\s*\d/);
  if (i <= 0) return { main: text, score: null };
  return { main: text.slice(0, i).trim(), score: text.slice(i).trim() };
}

function CriteriaSection({ d, meta }: { d: Detail; meta?: Meta }) {
  const weights = meta?.urgency_weights ?? {};
  const names = meta?.criteria_vi ?? {};
  const keys = Object.keys(weights).length ? Object.keys(weights) : Object.keys(d.criteria);
  if (!keys.length) return null;
  const total = keys.reduce((s, k) => s + (weights[k] ?? 0) * (d.criteria[k] ?? 0) * 100, 0);
  return (
    <section>
      <p className="mb-2 text-xs text-ink-soft tabular">U = {fmtNum(d.urgency ?? total, 1)} / 100</p>
      <table className="w-full text-[0.8125rem]">
        <caption className="sr-only">Đóng góp của từng tiêu chí vào điểm khẩn cấp U</caption>
        <thead className="text-xs text-ink-soft">
          <tr>
            <th scope="col" className="pb-1 text-left font-normal">Tiêu chí</th>
            <th scope="col" className="pb-1 text-right font-normal">Trọng số</th>
            <th scope="col" className="w-[34%] pb-1 pl-2 text-left font-normal">Giá trị</th>
            <th scope="col" className="pb-1 text-right font-normal">Điểm</th>
          </tr>
        </thead>
        <tbody>
          {keys.map((k) => {
            const v = d.criteria[k] ?? 0;
            const w = weights[k] ?? 0;
            return (
              <tr key={k}>
                <th scope="row" className="py-0.5 text-left font-normal">
                  <span className="mr-1.5 font-mono text-xs text-ink-soft">{k}</span>
                  {names[k] ?? k}
                </th>
                <td className="py-0.5 text-right text-ink-soft tabular">×{fmtNum(w)}</td>
                <td className="py-0.5 pl-2">
                  <span className="flex items-center gap-1.5">
                    <Meter value={v} label={`${names[k] ?? k}: ${fmtNum(v)}`} tone={k === "L" && v > 0 ? "p1" : "ink"} />
                    <span className="w-8 text-right text-xs tabular">{fmtNum(v)}</span>
                  </span>
                </td>
                <td className="py-0.5 text-right font-medium tabular">{fmtNum(w * v * 100, 1)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mt-1.5 text-xs text-ink-soft">
        U = Σ trọng số × giá trị × 100. Trọng số công khai, bộ luật{" "}
        <span className="font-mono">{meta?.ruleset_version ?? "…"}</span>. Mô hình ngôn ngữ không quyết mức ưu tiên.
      </p>
    </section>
  );
}

const ACTOR_ICON = { human: UserRoundCheckIcon, system: CogIcon, model: BotIcon } as const;

function LedgerTimeline({ entries }: { entries: LedgerEntry[] }) {
  return (
    <section>
      {entries.length === 0 ? (
        <p className="text-[0.8125rem] text-ink-soft">Chưa có bản ghi.</p>
      ) : (
        <ol className="relative space-y-2 border-l border-rule-strong/50 pl-4">
          {entries.map((e) => {
            const { title, detail } = describeLedger(e);
            const Icon = ACTOR_ICON[e.actor_kind] ?? CogIcon;
            const human = e.actor_kind === "human";
            const policy = e.action.startsWith("POLICY:");
            return (
              <li key={e.seq} className="relative text-[0.8125rem]">
                <span
                  className={cn(
                    "absolute top-0.5 -left-[1.4rem] grid size-4 place-items-center rounded-full border bg-panel",
                    human ? "border-primary text-primary" : policy ? "border-p1 text-p1-ink" : "border-rule-strong text-ink-soft",
                  )}
                  aria-hidden
                >
                  <Icon className="size-2.5" />
                </span>
                <div className="flex items-baseline gap-2">
                  <span className={cn("font-medium", policy && "text-p1-ink")}>{title}</span>
                  <time className="ml-auto shrink-0 text-xs text-ink-soft" dateTime={e.at}>
                    {fmtTime(e.at)}
                  </time>
                </div>
                {detail && <p className="text-ink">{detail}</p>}
                <p className="text-xs text-ink-soft">
                  {ACTOR_VI[e.actor_kind]} <span className="font-mono">{e.actor_id}</span> · #{e.seq} ·{" "}
                  <span className="font-mono" aria-label={`Mã băm ${e.hash}, bản ghi trước ${e.prev_hash}`}>
                    {shortHash(e.hash)}
                  </span>
                </p>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
