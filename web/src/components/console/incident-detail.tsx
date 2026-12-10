"use client";

import { cn } from "cn";
import { BotIcon, CogIcon, MapPinOffIcon, MapPinXIcon, PhoneIcon, TriangleAlertIcon, UserRoundCheckIcon } from "lucide-react";
import { isOutOfArea } from "@/components/map/geo";
import { uncertaintyMetres } from "@/lib/api/guards";
import { useMeta, useIncident } from "@/lib/api/queries";
import type { IncidentDetail as Detail, LedgerEntry, Meta } from "@/lib/api/types";
import { fmtDateTime, fmtDuration, fmtMetres, fmtNum, fmtTime, minutesBetween, shortHash } from "@/lib/format";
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
import { Kbd } from "./queue";
import { Chip, Meter, PriorityBadge, SectionTitle, SourceLabel, SourceLabels } from "./marks";

interface Props {
  id: string | null;
  now: string | undefined;
  pin: PinControl;
  overdue: boolean;
}

export function IncidentDetailPanel({ id, now, pin, overdue }: Props) {
  const q = useIncident(id);
  const meta = useMeta();

  if (!id) {
    return (
      <aside className="flex h-full flex-col justify-center gap-3 border-l border-rule bg-panel px-6 text-[0.8125rem] text-ink-soft">
        <p className="text-[0.9375rem] font-semibold text-ink">Chưa chọn sự vụ</p>
        <p className="max-w-[42ch]">
          Chọn một sự vụ ở hàng đợi hoặc bấm vào chấm trên bản đồ để xem lý do xếp mức, bằng chứng, các tin đã gộp và nhật
          ký quyết định.
        </p>
        <p>
          Phím <Kbd>J</Kbd> và <Kbd>K</Kbd> để chuyển nhanh trong hàng đợi.
        </p>
        <p className="max-w-[42ch] border-t border-rule pt-3">
          Hệ thống chỉ đề xuất. Mọi thay đổi mức, bác bỏ và phê duyệt điều động do người thực hiện và được ghi nhật ký với
          danh tính của bạn.
        </p>
      </aside>
    );
  }

  if (q.isPending) {
    return (
      <aside className="h-full space-y-3 border-l border-rule bg-panel p-4" aria-busy>
        <div className="h-7 w-1/2 animate-pulse rounded-sm bg-secondary" />
        <div className="h-16 animate-pulse rounded-sm bg-secondary" />
        <div className="h-32 animate-pulse rounded-sm bg-secondary" />
      </aside>
    );
  }
  if (q.isError || !q.data) {
    return (
      <aside className="h-full border-l border-rule bg-panel p-4 text-[0.8125rem] text-ink-soft">
        Không tải được chi tiết sự vụ {id}.
      </aside>
    );
  }
  return <DetailBody d={q.data} meta={meta.data} now={now} pin={pin} overdue={overdue} />;
}

function DetailBody({ d, meta, now, pin, overdue }: { d: Detail; meta?: Meta; now?: string; pin: PinControl; overdue: boolean }) {
  const closed = d.state === "RESOLVED" || d.state === "REJECTED";
  const wait = minutesBetween(d.first_reported_at, now);
  const loc = d.location;
  const noLoc = loc.lat == null || loc.resolution === "khong_ro";
  const outOfArea = isOutOfArea(loc);
  const uncertainty = uncertaintyMetres(loc);
  const provenance = decisionProvenance(d);

  return (
    <aside className="flex h-full min-h-0 flex-col border-l border-rule bg-panel" aria-label={`Chi tiết sự vụ ${d.ticket_code ?? d.incident_id}`}>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {/* Đầu mục */}
        <header className="border-b border-rule px-4 pt-3.5 pb-3">
          <div className="flex items-start gap-2.5">
            <PriorityBadge priority={d.priority} size="lg" />
            <div className="min-w-0 flex-1">
              <h2 className="flex flex-wrap items-baseline gap-x-2 text-base leading-tight font-semibold">
                <span>
                  Mã <span className="font-mono tracking-wide">{d.ticket_code ?? "—"}</span>
                </span>
                <span className="text-[0.8125rem] font-normal text-ink-soft">{STATE_VI[d.state]}</span>
              </h2>
              <p className="mt-0.5 text-[0.8125rem] text-ink">
                {loc.commune ?? "Chưa rõ xã"}
                {loc.province ? `, ${loc.province}` : ""}
                {loc.plus_code && (
                  <span className="text-ink-soft">
                    {" · "}
                    <span className="whitespace-nowrap">
                      Plus Code <span className="font-mono tracking-wide text-ink">{loc.plus_code}</span>
                    </span>
                  </span>
                )}
              </p>
              {loc.old_admin && <p className="text-xs text-ink-soft">Tên cũ người dân dùng: {loc.old_admin}</p>}
            </div>
            <SourceLabels sources={d.result_sources} />
          </div>
          <dl className="mt-3 grid grid-cols-4 gap-px overflow-hidden rounded-md border border-rule bg-rule text-center">
            <Stat term="Khẩn cấp U" value={d.urgency != null ? fmtNum(d.urgency, 1) : "—"} />
            <Stat term="Tin cậy C" value={fmtNum(d.credibility)} />
            <Stat term="Hành động A" value={d.actionability != null ? fmtNum(d.actionability) : "—"} />
            <Stat term={closed ? "Đã đóng" : "Đã chờ"} value={closed ? "—" : fmtDuration(wait)} emphasis={!closed && d.priority === "P1"} />
          </dl>
          <div className="mt-2 flex flex-wrap gap-1">
            <Chip tone="quiet" title="Mã sự vụ nội bộ">
              <span className="font-mono">{d.incident_id}</span>
            </Chip>
            {d.pending_review && <Chip tone="warn">chờ người duyệt</Chip>}
            {outOfArea && (
              <Chip tone="warn">
                <MapPinXIcon className="size-3" aria-hidden /> {OUT_OF_AREA_VI}
              </Chip>
            )}
            {overdue && !closed && <Chip tone="danger">P1 quá hạn chưa có đội</Chip>}
            {d.decided_by === "human" ? (
              <Chip tone="info" title={d.override_reason ?? undefined}>
                mức do người quyết
              </Chip>
            ) : (
              d.priority && <Chip tone="quiet">mức do quy tắc + điểm đa tiêu chí</Chip>
            )}
            {d.reports > 1 && <Chip tone="info">đã gộp {d.reports} tin</Chip>}
          </div>
        </header>

        <div className="space-y-5 px-4 py-4">
          <section>
            <SectionTitle>Vì sao mức này</SectionTitle>
            {d.priority && <p className="mb-1 text-xs text-ink-soft">{PRIORITY_LONG_VI[d.priority]}</p>}
            <p className="max-w-[70ch] text-[0.8125rem] leading-relaxed text-ink">{d.rationale_vi ?? "Chưa xếp mức."}</p>
            {d.override_reason && (
              <p className="mt-1.5 text-[0.8125rem] text-ink">
                <span className="font-semibold">Lý do của người duyệt:</span> {d.override_reason}
              </p>
            )}
            {d.rule_hits.length > 0 && (
              <ul className="mt-2 flex flex-wrap gap-1" aria-label="Luật đã kích hoạt">
                {d.rule_hits.map((r) => (
                  <li key={r}>
                    <Chip tone={r.startsWith("R_TINH_MANG") ? "danger" : "neutral"} title={ruleLabel(r)}>
                      <span className="font-mono">{r}</span>
                    </Chip>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <CriteriaSection d={d} meta={meta} />

          <section>
            <SectionTitle>Vị trí</SectionTitle>
            {outOfArea && (
              <p className="mb-2 flex items-start gap-1.5 rounded-sm border border-review bg-review-soft px-2.5 py-2 text-[0.8125rem] text-review-ink">
                <MapPinXIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
                Vị trí nằm ngoài tỉnh Đắk Lắk. Gọi lại người báo để xác minh trước khi điều động; nếu vị trí sai, dùng “Ghim
                vị trí” để đặt lại.
              </p>
            )}
            {noLoc ? (
              <p className="flex items-start gap-1.5 rounded-sm border border-review bg-review-soft px-2.5 py-2 text-[0.8125rem] text-review-ink">
                <MapPinOffIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
                Chưa có vị trí dùng được. Gọi lại người báo, rồi dùng “Ghim vị trí” để đặt điểm trên bản đồ.
              </p>
            ) : (
              <dl className="grid grid-cols-[8.5rem_1fr] gap-x-3 gap-y-1 text-[0.8125rem]">
                <dt className="text-ink-soft">Độ phân giải</dt>
                <dd>
                  {RESOLUTION_VI[loc.resolution]} · tin cậy {fmtNum(loc.confidence)}
                </dd>
                <dt className="text-ink-soft">Tọa độ</dt>
                <dd className="font-mono text-xs leading-5">
                  {loc.lat?.toFixed(5)}, {loc.lon?.toFixed(5)}
                </dd>
                {uncertainty != null && uncertainty > 0 && (
                  <>
                    <dt className="text-ink-soft">Sai số</dt>
                    <dd>khoảng {fmtMetres(uncertainty)} quanh tọa độ</dd>
                  </>
                )}
                {loc.commune_code && (
                  <>
                    <dt className="text-ink-soft">Mã xã mới</dt>
                    <dd className="font-mono text-xs leading-5">{loc.commune_code}</dd>
                  </>
                )}
              </dl>
            )}
          </section>

          <section>
            <SectionTitle>Người và nguy hiểm</SectionTitle>
            <dl className="grid grid-cols-[8.5rem_1fr] gap-x-3 gap-y-1 text-[0.8125rem]">
              <dt className="text-ink-soft">Số người</dt>
              <dd>{d.people_count ?? "chưa rõ"}</dd>
              <dt className="text-ink-soft">Dễ tổn thương</dt>
              <dd>{d.vulnerable.length ? d.vulnerable.map((v) => VULNERABLE_VI[v] ?? v).join(", ") : "không nêu"}</dd>
              <dt className="text-ink-soft">Nguy hiểm</dt>
              <dd>{d.hazards.length ? d.hazards.map((h) => HAZARD_VI[h] ?? h).join(", ") : "không nêu"}</dd>
              <dt className="text-ink-soft">Mực nước</dt>
              <dd>{label(WATER_VI, d.water_trend)}</dd>
              <dt className="text-ink-soft">Nguồn độc lập</dt>
              <dd className="tabular">{d.independent_sources}</dd>
            </dl>
          </section>

          <section>
            <SectionTitle count={d.evidence.length}>Bằng chứng</SectionTitle>
            {(provenance.rulesetVersion || provenance.modelVersion) && (
              <p className="mb-1.5 text-xs text-ink-soft">
                Quyết định xếp mức theo bộ luật{" "}
                <span className="font-mono">{provenance.rulesetVersion ?? "chưa rõ"}</span>
                {provenance.modelVersion && (
                  <>
                    {" "}
                    · mô hình <span className="font-mono">{provenance.modelVersion}</span>
                  </>
                )}
              </p>
            )}
            {d.evidence.length === 0 ? (
              <p className="text-[0.8125rem] text-ink-soft">Chưa có bằng chứng.</p>
            ) : (
              <ol className="divide-y divide-rule rounded-md border border-rule">
                {d.evidence.map((e) => (
                  <li key={e.evidence_id} className="px-2.5 py-1.5 text-[0.8125rem]">
                    <div className="flex items-baseline gap-2">
                      <span className={cn("font-semibold", e.type === "mau_thuan" && "text-p1-ink")}>{EVIDENCE_VI[e.type] ?? e.type}</span>
                      {e.callback_result && <Chip tone={e.callback_result === "xac_nhan" ? "ok" : "warn"}>{CALLBACK_VI[e.callback_result]}</Chip>}
                      {provenance.cited.has(e.evidence_id) && <Chip tone="info">được trích trong lý do</Chip>}
                      <time className="ml-auto text-xs text-ink-soft">{fmtDateTime(e.at)}</time>
                    </div>
                    <p className="text-ink">{evidenceDetailVi(e)}</p>
                    <p className="text-xs text-ink-soft">
                      Nguồn: {evidenceSourceVi(e.source)}
                      {e.weight !== 0 && <span className="tabular"> · trọng số {e.weight > 0 ? "+" : ""}{fmtNum(e.weight)}</span>}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <section>
            <SectionTitle count={d.requests.length}>Tin đã gộp</SectionTitle>
            <ol className="space-y-1.5">
              {d.requests.map((r) => (
                <li key={r.report_id} className="rounded-md border border-rule px-2.5 py-1.5 text-[0.8125rem]">
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-semibold">{CHANNEL_VI[r.channel] ?? r.channel}</span>
                    <span className="text-ink-soft">{SENDER_VI[r.sender_kind] ?? r.sender_kind}</span>
                    <SourceLabel source={r.source} />
                    <time className="ml-auto text-xs text-ink-soft">{fmtDateTime(r.received_at)}</time>
                  </div>
                  {requestTextVi(r) && (
                    <blockquote className="mt-1 border-l-2 border-rule-strong pl-2 text-ink" lang="vi">
                      {requestTextVi(r)}
                    </blockquote>
                  )}
                  <p className="mt-0.5 text-ink">
                    {[
                      r.hazards.map((h) => HAZARD_VI[h] ?? h).join(", "),
                      r.vulnerable.map((v) => VULNERABLE_VI[v] ?? v).join(", "),
                      r.people_count ? `${r.people_count} người` : null,
                    ]
                      .filter(Boolean)
                      .join(" · ") || "không trích được chi tiết"}
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-1">
                    {r.missing_fields.length > 0 && (
                      <Chip tone="warn">thiếu: {r.missing_fields.map((m) => MISSING_VI[m] ?? m).join(", ")}</Chip>
                    )}
                    {r.says_already_safe && (
                      <Chip tone="danger">
                        <TriangleAlertIcon className="size-3" aria-hidden /> báo đã an toàn
                      </Chip>
                    )}
                    <Chip tone="quiet">
                      <PhoneIcon className="size-3" aria-hidden />
                      {r.has_contact ? "có liên lạc" : "không có liên lạc"}
                    </Chip>
                    <span className="text-xs text-ink-soft">
                      {r.model_version} · tin cậy trích xuất {fmtNum(r.extraction_confidence)}
                    </span>
                  </div>
                </li>
              ))}
            </ol>
          </section>

          <LedgerTimeline entries={d.ledger} />
        </div>
      </div>
      <IncidentActions detail={d} pin={pin} />
    </aside>
  );
}

function Stat({ term, value, emphasis }: { term: string; value: string; emphasis?: boolean }) {
  return (
    <div className="bg-panel px-1.5 py-1.5">
      <dt className="text-xs text-ink-soft">{term}</dt>
      <dd className={cn("text-[0.9375rem] font-semibold tabular", emphasis && "text-p1-ink")}>{value}</dd>
    </div>
  );
}

function CriteriaSection({ d, meta }: { d: Detail; meta?: Meta }) {
  const weights = meta?.urgency_weights ?? {};
  const names = meta?.criteria_vi ?? {};
  const keys = Object.keys(weights).length ? Object.keys(weights) : Object.keys(d.criteria);
  if (!keys.length) return null;
  const total = keys.reduce((s, k) => s + (weights[k] ?? 0) * (d.criteria[k] ?? 0) * 100, 0);
  return (
    <section>
      <SectionTitle aside={<span className="text-xs text-ink-soft tabular">U = {fmtNum(d.urgency ?? total, 1)} / 100</span>}>
        Điểm khẩn cấp theo tiêu chí
      </SectionTitle>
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
      <SectionTitle count={entries.length}>Nhật ký quyết định</SectionTitle>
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
                  <span className="font-mono" title={`hash ${e.hash}\nprev ${e.prev_hash}`}>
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
