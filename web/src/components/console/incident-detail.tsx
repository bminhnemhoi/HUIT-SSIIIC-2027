"use client";

import { cn } from "cn";
import { BotIcon, ChevronRightIcon, CogIcon, MapPinOffIcon, MapPinXIcon, PhoneIcon, TriangleAlertIcon, UserRoundCheckIcon } from "lucide-react";
import { isOutOfArea } from "@/components/map/geo";
import { uncertaintyMetres } from "@/lib/api/guards";
import { useMeta, useIncident } from "@/lib/api/queries";
import type { IncidentDetail as Detail, LedgerEntry, Meta } from "@/lib/api/types";
import { fmtDateTime, fmtDuration, fmtMetres, fmtNum, fmtTime, minutesBetween, shortHash } from "@/lib/format";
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
import { Chip, Meter, PriorityBadge, SourceLabel, SourceLabels } from "./marks";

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
      <aside className="paper flex h-full min-h-[22rem] flex-col justify-end gap-3 rounded-3xl p-6 text-[0.8125rem] text-ink-soft">
        <h2 className="font-display text-[1.75rem] leading-tight text-ink">
          Chọn một sự vụ
          <br />
          <em className="text-primary">để xem phiếu</em>
        </h2>
        <p className="max-w-[38ch]">
          Bấm một dòng ở hàng đợi hoặc một ghim trên bản đồ. Phím <Kbd>J</Kbd>
          <Kbd>K</Kbd> để chuyển nhanh.
        </p>
        <p className="max-w-[38ch] border-t border-rule pt-3 text-xs">
          Máy chỉ đề xuất. Đổi mức, bác bỏ và duyệt điều động do người làm, ghi nhật ký kèm danh tính.
        </p>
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
  return <DetailBody d={q.data} meta={meta.data} now={now} pin={pin} overdue={overdue} />;
}

function DetailBody({ d, meta, now, pin, overdue }: { d: Detail; meta?: Meta; now?: string; pin: PinControl; overdue: boolean }) {
  const closed = d.state === "RESOLVED" || d.state === "REJECTED";
  const wait = minutesBetween(d.first_reported_at, now);
  const loc = d.location;
  const noLoc = loc.lat == null || loc.resolution === "khong_ro";
  const outOfArea = isOutOfArea(loc);
  const uncertainty = uncertaintyMetres(loc);
  const why = splitRationale(d.rationale_vi);

  return (
    <aside className="paper flex h-full min-h-0 flex-col overflow-hidden rounded-3xl" aria-label={`Phiếu sự vụ ${d.ticket_code ?? d.incident_id}`}>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <header className="px-6 pt-5 pb-5">
          <div className="flex items-center gap-2">
            <PriorityBadge priority={d.priority} />
            <span className="truncate text-xs text-ink-soft">{STATE_VI[d.state]}</span>
            <span className={cn("ml-auto shrink-0 text-xs tabular", !closed && d.priority === "P1" ? "text-p1-ink" : "text-ink-soft")}>
              {closed ? "đã đóng" : `chờ ${fmtDuration(wait)}`}
            </span>
          </div>
          <h2 className="mt-3 font-display text-[1.625rem] leading-tight">
            {loc.commune ?? "Chưa rõ xã"}
          </h2>
          {loc.old_admin && <p className="mt-0.5 text-xs text-ink-soft">Người dân gọi theo tên cũ: {loc.old_admin}</p>}
          <div className="mt-4 flex items-center gap-4">
            <span className="num text-[3.5rem] tracking-tight">{d.people_count ?? "?"}</span>
            <span className="min-w-0 text-[0.8125rem] leading-snug">
              <span className="block font-semibold">
                {d.people_count ? "người cần cứu" : "chưa rõ số người"}
                {d.hazards.length ? `, ${(HAZARD_VI[d.hazards[0]] ?? d.hazards[0]).toLowerCase()}` : ""}
              </span>
              <span className="block text-ink-soft">
                {d.vulnerable.length ? `Có ${d.vulnerable.map((v) => (VULNERABLE_VI[v] ?? v).toLowerCase()).join(", ")}` : "Không nêu người dễ tổn thương"}
              </span>
            </span>
          </div>
          <div className="mt-4 flex items-center gap-2 text-xs text-ink-soft">
            <span>{d.reports > 1 ? `Gộp từ ${d.reports} tin, ${d.independent_sources} nguồn độc lập` : "Một tin"}</span>
            <span className="ml-auto">
              <SourceLabels sources={d.result_sources} />
            </span>
          </div>
          {(overdue && !closed) || outOfArea || noLoc || d.pending_review ? (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {overdue && !closed && <Chip tone="danger">P1 quá hạn chưa có đội</Chip>}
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
            </div>
          ) : null}
        </header>

        <div className="tear mx-6" aria-hidden />

        <section className="px-6 pt-5" aria-labelledby="why-title">
          <h3 id="why-title" className="sr-only">
            Vì sao mức này
          </h3>
          <p className="text-[0.875rem] leading-relaxed text-ink">{why.main || "Chưa xếp mức."}</p>
          {d.override_reason && (
            <p className="mt-2 text-[0.8125rem] text-ink">
              <span className="font-semibold">Người duyệt ghi:</span> {d.override_reason}
            </p>
          )}
          <p className="mt-2 text-xs text-ink-soft">
            {d.decided_by === "human" ? "Mức do người quyết." : d.priority ? "Mức do bộ luật và điểm đa tiêu chí, máy không tự quyết." : ""}
            {d.urgency != null && <span className="tabular"> Điểm khẩn cấp {fmtNum(d.urgency, 1)}/100.</span>}
          </p>
        </section>

        <div className="space-y-1 px-4 pt-4 pb-4">
          <Fold title="Luật đã kích hoạt" count={d.rule_hits.length} hidden={d.rule_hits.length === 0}>
            {d.priority && <p className="mb-2 text-xs text-ink-soft">{PRIORITY_LONG_VI[d.priority]}</p>}
            {d.rule_hits.length > 0 && (
              <ul className="flex flex-wrap gap-1" aria-label="Luật đã kích hoạt">
                {d.rule_hits.map((r) => (
                  <li key={r}>
                    <Chip tone={r.startsWith("R_TINH_MANG") ? "danger" : "neutral"} title={ruleLabel(r)}>
                      <span className="font-mono">{r}</span>
                    </Chip>
                  </li>
                ))}
              </ul>
            )}
          </Fold>

          <Fold title="Điểm khẩn cấp theo tiêu chí">
            {why.score && <p className="mb-3 text-xs leading-relaxed text-ink-soft">{why.score}</p>}
            <CriteriaSection d={d} meta={meta} />
          </Fold>

          <Fold title="Vị trí">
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
          </Fold>

          <Fold title="Người và nguy hiểm">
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
          </Fold>

          <Fold title="Bằng chứng" count={d.evidence.length}>
            {d.evidence.length === 0 ? (
              <p className="text-[0.8125rem] text-ink-soft">Chưa có bằng chứng.</p>
            ) : (
              <ol className="divide-y divide-rule rounded-md border border-rule">
                {d.evidence.map((e) => (
                  <li key={e.evidence_id} className="px-2.5 py-1.5 text-[0.8125rem]">
                    <div className="flex items-baseline gap-2">
                      <span className={cn("font-semibold", e.type === "mau_thuan" && "text-p1-ink")}>{EVIDENCE_VI[e.type] ?? e.type}</span>
                      {e.callback_result && <Chip tone={e.callback_result === "xac_nhan" ? "ok" : "warn"}>{CALLBACK_VI[e.callback_result]}</Chip>}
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
          </Fold>

          <Fold title="Tin đã gộp" count={d.requests.length}>
            <ol className="space-y-1.5">
              {d.requests.map((r) => (
                <li key={r.report_id} className="rounded-md border border-rule px-2.5 py-1.5 text-[0.8125rem]">
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-semibold">{CHANNEL_VI[r.channel] ?? r.channel}</span>
                    <span className="text-ink-soft">{SENDER_VI[r.sender_kind] ?? r.sender_kind}</span>
                    <SourceLabel source={r.source} />
                    <time className="ml-auto text-xs text-ink-soft">{fmtDateTime(r.received_at)}</time>
                  </div>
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
          </Fold>

          <Fold title="Nhật ký quyết định" count={d.ledger.length}>
            <LedgerTimeline entries={d.ledger} />
          </Fold>
        </div>
      </div>
      <IncidentActions detail={d} pin={pin} />
    </aside>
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

/** Mục gập được: mặc định đóng để phiếu ít chữ; mở bằng chuột hoặc bàn phím (thẻ details gốc). */
function Fold({ title, count, hidden, children }: { title: string; count?: number; hidden?: boolean; children: React.ReactNode }) {
  if (hidden) return null;
  return (
    <details className="group rounded-2xl px-2 open:bg-background/25">
      <summary className="flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-xl px-2 text-[0.8125rem] font-semibold transition-colors hover:bg-secondary/60 [&::-webkit-details-marker]:hidden">
        <ChevronRightIcon className="size-4 text-ink-soft transition-transform duration-150 group-open:rotate-90" aria-hidden />
        {title}
        {count != null && <span className="font-normal text-ink-soft tabular">{count}</span>}
      </summary>
      <div className="px-2 pt-1 pb-3">{children}</div>
    </details>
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
