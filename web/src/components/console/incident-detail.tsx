"use client";

import { cn } from "@/lib/utils";
import { memo, useId, useState } from "react";
import { BatteryLowIcon, BotIcon, BoxIcon, CogIcon, CrosshairIcon, ImageIcon, MapPinOffIcon, MapPinXIcon, MicIcon, PhoneIcon, TriangleAlertIcon, UserRoundCheckIcon, XIcon } from "lucide-react";
import { SimulatedLabel } from "@/components/design/labels";
import { estimatedFromCommune, isOutOfArea, precisionVi } from "@/components/map/geo";
import { sandboxTargetOf } from "@/components/map3d/link";
import { ApiError } from "@/lib/api/client";
import { uncertaintyMetres } from "@/lib/api/guards";
import { useMeta, useIncident, useTeamNames } from "@/lib/api/queries";
import type { IncidentDetail as Detail, IncidentRequest, LedgerEntry, Meta } from "@/lib/api/types";
import { useIdentity } from "@/lib/identity";
import { canDecidePriority, type ActionTab } from "@/lib/permissions";
import { verificationMark } from "@/lib/callback";
import { CREDIBILITY_BAND_VI, credibilityBand, type CredibilityBand } from "@/lib/credibility";
import { fmtDuration, fmtMetres, fmtNum, fmtTime, minutesBetween, shortHash } from "@/lib/format";
import { imageNoticeVi, imagesOf } from "@/lib/media-evidence";
import { decisionProvenance, fieldOrigins, modelOnlyValues, readAsVi, requestTextVi } from "@/lib/provenance";
import {
  ACTOR_VI,
  CALLBACK_VI,
  CHANNEL_VI,
  EVIDENCE_VI,
  HAZARD_VI,
  MISSING_VI,
  PRIORITY_LONG_VI,
  RATIONALE_SOURCE_VI,
  SENDER_VI,
  STATE_VI,
  VULNERABLE_VI,
  WATER_VI,
  describeLedger,
  evidenceDetailVi,
  evidenceSourceVi,
  ruleLabel,
} from "@/lib/vocab";
import { BlindAssessment } from "./blind-assessment";
import { DuplicateFlags } from "./duplicate-flags";
import { HouseholdLink, type LinkedHousehold } from "./household-link";
import { ImageEvidence } from "./image-evidence";
import { IncidentActions, type PinControl } from "./incident-actions";
import { Chip, Meter, PriorityBadge, SourceLabel, SourceLabels } from "./marks";
import { SearchArea } from "./search-area";
import { VerificationChip } from "./verification-mark";
import { VoiceEvidence } from "./voice-evidence";

/** Tab xem (Lý do, Bằng chứng, Nhật ký). Cùng với `ActionTab` thành "phần đang mở" của khối chi tiết: mỗi lúc một. */
export type InfoTab = "ly-do" | "bang-chung" | "nhat-ky";
export type DetailPart = InfoTab | ActionTab;
const INFO_TABS: InfoTab[] = ["ly-do", "bang-chung", "nhat-ky"];
export const isInfoTab = (p: DetailPart | null): p is InfoTab => p != null && (INFO_TABS as string[]).includes(p);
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
  /** Phần đang mở (một tab hoặc một form), do Bàn trực giữ để Esc lùi từng bước và đổi sự vụ thì đóng hết. */
  part: DetailPart | null;
  onPart: (p: DetailPart | null) => void;
  onClose: () => void;
  /** Mở sự vụ khác từ phiếu này (mã phiếu ở cờ "có thể trùng", F09 T018). */
  onOpenIncident: (id: string) => void;
}

/** Khối chi tiết của Bàn trực (H-05). Không chọn sự vụ thì không vẽ gì: khối chỉ còn dải trạng thái. */
export const IncidentDetailPanel = memo(function IncidentDetailPanel({ id, now, pin, sandbox, overdue, part, onPart, onClose, onOpenIncident }: Props) {
  const q = useIncident(id);
  const meta = useMeta();

  if (!id) return null;
  if (q.isPending) {
    return (
      <div className="space-y-4 border-t border-rule px-5 py-5" aria-busy>
        <div className="h-5 w-24 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
        <div className="h-7 w-2/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
        <div className="h-12 w-1/2 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
      </div>
    );
  }
  // Máy chủ vẫn chạy và đã nói lý do (sự vụ của xã khác, không còn sự vụ): bỏ bản cũ, nói đúng lý do. Đọc lại hỏng vì lý do
  // khác (máy chủ khởi động lại, mất mạng) thì giữ bản đang có: form đang gõ dở nằm trong phiếu này.
  const refusal = q.error instanceof ApiError && [403, 404].includes(q.error.status) ? q.error.detail : null;
  if (!q.data || refusal) {
    return (
      <div className="flex items-start justify-between gap-3 border-t border-rule px-5 py-4 text-ui-sm text-ink-soft" role="status">
        <p>{refusal ?? "Không tải được chi tiết sự vụ. Kiểm tra máy chủ rồi chọn lại sự vụ."}</p>
        <CloseButton onClose={onClose} />
      </div>
    );
  }
  return <DetailBody d={q.data} readAt={q.isError ? q.dataUpdatedAt : null} meta={meta.data} now={now} pin={pin} sandbox={sandbox} overdue={overdue} part={part} onPart={onPart} onClose={onClose} onOpenIncident={onOpenIncident} />;
});

/** Điều người trực phải xử lý trước khi đọc tiếp phiếu, kèm một nút dẫn tới đúng chỗ xử lý. */
function Notice({ text, action }: { text: string; action?: { label: string; icon: typeof PhoneIcon; onClick: () => void } | false }) {
  return (
    <div className="mt-3 rounded-control border border-review bg-review-soft px-3 py-2.5 text-ui-sm text-review-ink">
      <p className="[text-wrap:pretty]">{text}</p>
      {action && (
        <button
          type="button"
          onClick={action.onClick}
          className="mt-1 inline-flex min-h-6 items-center gap-1.5 font-semibold underline underline-offset-4 hover:no-underline"
        >
          <action.icon className="size-4" aria-hidden /> {action.label}
        </button>
      )}
    </div>
  );
}

function CloseButton({ onClose }: { onClose: () => void }) {
  return (
    <button
      type="button"
      onClick={onClose}
      aria-label="Đóng chi tiết (Esc)"
      className="-my-1 grid size-8 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
    >
      <XIcon className="size-4" aria-hidden />
    </button>
  );
}

const TAB_LABEL: Record<InfoTab, string> = { "ly-do": "Lý do", "bang-chung": "Bằng chứng", "nhat-ky": "Nhật ký" };

function DetailBody({
  d,
  readAt,
  meta,
  now,
  pin,
  sandbox,
  overdue,
  part,
  onPart,
  onClose,
  onOpenIncident,
}: {
  d: Detail;
  /** Giờ của bản đang hiện khi lần đọc lại vừa hỏng; `null` khi bản này là mới nhất. */
  readAt: number | null;
  meta?: Meta;
  now?: string;
  pin: PinControl;
  sandbox: SandboxControl;
  overdue: boolean;
  part: DetailPart | null;
  onPart: (p: DetailPart | null) => void;
  onClose: () => void;
  onOpenIncident: (id: string) => void;
}) {
  // F09 T031: sự vụ chọn sẵn cho form gộp khi bấm từ cờ "có thể trùng"; mở form từ menu thì không chọn sẵn gì.
  const [mergeTarget, setMergeTarget] = useState<string | null>(null);
  const sandboxTarget = sandboxTargetOf(d.location);
  const sandboxWhy = useId();
  const desk = canDecidePriority(useIdentity().role);
  const closed = d.state === "RESOLVED" || d.state === "REJECTED";
  const imageNotice = desk ? imageNoticeVi(imagesOf(d)) : null; // vai khác không xem được ảnh (FR-021)
  const wait = minutesBetween(d.first_reported_at, now);
  const loc = d.location;
  const noLoc = loc.lat == null || loc.resolution === "khong_ro";
  const outOfArea = isOutOfArea(loc);
  const tab = isInfoTab(part) ? part : null;
  // F13 T030: đang chờ người trực đánh giá độc lập: không lộ hay gợi mức của máy (máy chủ đã che dữ liệu).
  const blindPending = d.blind_pending === true;
  // Đã chọn mức mà chưa chốt: huy hiệu vẫn là mức đang có hiệu lực, nên phải nói rõ đó chưa phải mức người xem chọn.
  const blindOpenVi =
    d.blind && d.blind.final === null
      ? d.priority === d.blind.system_proposal
        ? "mức của máy, chưa chốt"
        : "bạn chưa chốt mức"
      : null;
  const counts: Record<InfoTab, number | null> = {
    "ly-do": null,
    "bang-chung": d.evidence.length + d.requests.length,
    "nhat-ky": d.ledger.length,
  };
  const message = d.requests.map((r) => requestTextVi(r)).find(Boolean) ?? null;
  const need = [
    d.people_count ? "người cần cứu" : "chưa rõ số người",
    d.hazards.length ? (HAZARD_VI[d.hazards[0]] ?? d.hazards[0]).toLowerCase() : null,
    ...d.vulnerable.map((v) => (VULNERABLE_VI[v] ?? v).toLowerCase()),
  ]
    .filter(Boolean)
    .join(", ");
  // Nhãn nguồn lưu sẵn / trực tiếp luôn hiện (bất biến 7). Nguồn "bộ quy tắc" nói ở tab Lý do.
  const sources = d.result_sources.filter((s) => s !== "rules");
  const verified = verificationMark({ verification: d.verification, priority: d.priority, closed });
  const flags = [
    overdue && !closed && <Chip key="od" tone="danger">Quá hạn chưa có đội</Chip>,
    verified && <VerificationChip key="vf" mark={verified} />,
    d.pending_review && <Chip key="pr" tone="warn">Chờ người duyệt</Chip>,
    outOfArea && (
      <Chip key="oa" tone="warn">
        <MapPinXIcon className="size-3" aria-hidden /> Ngoài địa bàn, hỏi lại
      </Chip>
    ),
    locationFromCandidate(d) && <Chip key="vc" tone="quiet">Vị trí ứng viên</Chip>,
    noLoc && !outOfArea && (
      <Chip key="nl" tone="warn">
        <MapPinOffIcon className="size-3" aria-hidden /> Thiếu vị trí
      </Chip>
    ),
    d.last_seen?.low_battery && (
      <Chip key="lb" tone="warn">
        <BatteryLowIcon className="size-3" aria-hidden /> Pin yếu, còn {d.last_seen.battery_pct}%
      </Chip>
    ),
    d.arrived_at && <Chip key="ar" tone="info">Đội tới lúc {fmtTime(d.arrived_at)}</Chip>,
    d.reports > 1 && <Chip key="rp" tone="quiet">{d.reports} tin gộp</Chip>,
  ].filter(Boolean);

  return (
    <aside className="flex min-h-0 flex-auto flex-col border-t border-rule" aria-label={`Phiếu sự vụ ${d.ticket_code ?? d.incident_id}`}>
      <div className="min-h-0 flex-auto overflow-x-hidden overflow-y-auto overscroll-contain">
        <div className="flex items-center gap-3 pt-4 pr-3 pl-5 text-ui-sm text-ink-soft">
          {blindPending ? (
            <span className="inline-flex h-5 shrink-0 items-center rounded-full border border-rule-strong px-2 text-xs font-semibold whitespace-nowrap text-ink-soft">
              Chưa đánh giá
            </span>
          ) : (
            <PriorityBadge priority={d.priority} />
          )}
          <span className="truncate">{blindOpenVi ?? STATE_VI[d.state]}</span>
          {d.simulated && <SimulatedLabel className="shrink-0" />}
          {sources.length > 0 && <SourceLabels sources={sources} />}
          <span className={cn("ml-auto shrink-0 tabular", !closed && !blindPending && d.priority === "P1" && "text-p1-ink")}>
            {closed ? "đã đóng" : `chờ ${fmtDuration(wait)}`}
          </span>
          <CloseButton onClose={onClose} />
        </div>

        <div className="px-5 pt-3">
          <div className="flex items-start justify-between gap-3">
            <h2 className="font-display text-ui-3xl leading-tight [text-wrap:balance]">{loc.commune ?? "Chưa rõ xã"}</h2>
            <button
              type="button"
              disabled={!sandboxTarget.ok}
              aria-label="Mở sa bàn 3D"
              aria-describedby={sandboxTarget.ok ? undefined : sandboxWhy}
              onClick={() => {
                if (sandboxTarget.ok) sandbox.open(sandboxTarget.center);
              }}
              className="mt-1 inline-flex h-8 shrink-0 items-center gap-1.5 rounded-control border border-rule px-2.5 text-ui-sm font-medium text-ink transition-colors hover:bg-secondary disabled:opacity-50"
            >
              <BoxIcon className="size-4" aria-hidden /> 3D
            </button>
            {!sandboxTarget.ok && (
              <span id={sandboxWhy} className="sr-only">
                {sandboxTarget.reason}
              </span>
            )}
          </div>
          <p className="mt-1 text-ui-sm text-ink-soft [text-wrap:pretty]">
            {d.ticket_code ?? d.incident_id}
            {loc.old_admin ? `, tên cũ ${loc.old_admin}` : ""}
          </p>
          {d.last_seen && (
            <p className="text-ui-sm text-ink-soft">
              Lần cuối thấy lúc {fmtTime(d.last_seen.at)}
              {!d.last_seen.low_battery && `, pin còn ${d.last_seen.battery_pct}%`}
            </p>
          )}
          {readAt != null && (
            <p role="status" className="mt-1 text-ui-sm font-medium [text-wrap:pretty]">
              Chưa cập nhật được, đang hiện bản lúc {fmtTime(new Date(readAt).toISOString())}.
            </p>
          )}
          {d.citizen_danger_at && !closed && (
            <Notice
              text={`Người dân báo vẫn còn nguy hiểm lúc ${fmtTime(d.citizen_danger_at)}, chưa có ai liên lạc lại.`}
              action={desk && { label: "Ghi kết quả gọi lại", icon: PhoneIcon, onClick: () => onPart("goi-lai") }}
            />
          )}
          {imageNotice && !closed && (
            <Notice text={imageNotice} action={{ label: "Xem ảnh", icon: ImageIcon, onClick: () => onPart("bang-chung") }} />
          )}
          {loc.doubt_vi && !closed && (
            <Notice
              text={loc.doubt_vi}
              action={
                desk && {
                  label: "Ghim lại vị trí",
                  icon: CrosshairIcon,
                  onClick: () => {
                    onPart("ghim");
                    pin.start();
                  },
                }
              }
            />
          )}
        </div>

        <div className="flex items-center gap-4 px-5 pt-4 pb-4">
          <span className="num shrink-0 text-[2.875rem]">{d.people_count ?? "?"}</span>
          <div className="min-w-0 text-ui-base leading-snug">
            <p className="font-semibold">{need}</p>
            {message ? (
              <p className="mt-0.5 text-ink-soft [text-wrap:pretty]">{message}</p>
            ) : (
              <p className="mt-0.5 text-ink-faint">Tin không kèm nội dung chữ</p>
            )}
          </div>
        </div>
        {flags.length > 0 && <div className="flex flex-wrap gap-1.5 px-5 pb-4">{flags}</div>}
        <DuplicateFlags
          detail={d}
          onOpenIncident={onOpenIncident}
          onMerge={(id) => {
            setMergeTarget(id);
            onPart("gop");
          }}
        />
        <BlindAssessment detail={d} />
        <SearchArea incident={d} />

        <div role="tablist" aria-label="Chi tiết phiếu" className="grid grid-cols-3 border-t border-rule">
          {INFO_TABS.map((t, i) => {
            const on = tab === t;
            return (
              <button
                key={t}
                type="button"
                role="tab"
                id={`tab-${t}`}
                aria-selected={on}
                aria-controls={on ? `panel-${t}` : undefined}
                onClick={() => onPart(on ? null : t)}
                className={cn(
                  "h-11 text-ui-base transition-colors",
                  i > 0 && "border-l border-rule",
                  on ? "bg-secondary font-semibold text-ink" : "text-ink-soft hover:bg-secondary/60 hover:text-ink",
                )}
              >
                {TAB_LABEL[t]}
                {counts[t] ? <span className="ml-1.5 tabular">{counts[t]}</span> : null}
              </button>
            );
          })}
        </div>

        {tab && (
          <div id={`panel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`} className="space-y-5 bg-secondary px-5 pt-4 pb-5">
            {tab === "ly-do" && <ReasonTab d={d} meta={meta} blindPending={blindPending} />}
            {tab === "bang-chung" && <EvidenceTab d={d} noLoc={noLoc} outOfArea={outOfArea} blindPending={blindPending} />}
            {tab === "nhat-ky" && <LedgerTimeline entries={d.ledger} requests={d.requests} />}
          </div>
        )}
      </div>
      <IncidentActions
        detail={d}
        pin={pin}
        open={tab ? null : (part as ActionTab | null)}
        onOpen={(t) => {
          setMergeTarget(null);
          onPart(t);
        }}
        mergeTarget={mergeTarget}
      />
    </aside>
  );
}

/** Màu ba bậc độ tin cậy (F13 T031, AC-F13-20): không đỏ, không cam; luôn kèm chữ Cao / Vừa / Thấp. */
const CREDIBILITY_BAND_STYLE: Record<CredibilityBand, string> = {
  cao: "text-ok-ink",
  vua: "text-review-ink",
  thap: "text-ink-soft",
};

/** Tab Lý do: vì sao mức này, thanh khẩn cấp cạnh bảng điểm, luật đã kích hoạt (tên tiếng Việt) và nguồn quyết định. */
function ReasonTab({ d, meta, blindPending }: { d: Detail; meta?: Meta; blindPending?: boolean }) {
  // F13 T030: chưa chọn mức độc lập thì chưa hiện bảng điểm, lý do hay luật đã kích hoạt (có thể gợi mức của máy).
  if (blindPending) {
    return <p className="text-ui-base text-ink-soft">Hiện sau khi bạn chọn mức.</p>;
  }
  const why = splitRationale(d.rationale_vi);
  const reasons = reasonLines(why.main);
  // F13 T031: độ tin cậy C của đề xuất theo ba bậc; thiếu số hoặc không phải số thì không hiện dòng này.
  const band = credibilityBand(d.credibility);
  return (
    <>
      {band && (
        <section aria-label="Độ tin cậy của đề xuất">
          <p className="flex flex-wrap items-center gap-2 text-ui-base">
            <span className="text-ink-soft">Độ tin cậy:</span>
            <span
              className={cn(
                "inline-flex h-5 items-center rounded-full border border-rule bg-panel px-2 text-xs font-semibold",
                CREDIBILITY_BAND_STYLE[band],
              )}
            >
              {CREDIBILITY_BAND_VI[band]}
            </span>
          </p>
          <p className="mt-1 text-xs text-ink-soft">Ngưỡng tạm, chưa hiệu chỉnh.</p>
        </section>
      )}
      <section aria-labelledby="why-title">
        <h3 id="why-title" className="sr-only">
          Vì sao mức này
        </h3>
        {reasons.length > 0 ? (
          <ul className="space-y-1.5 text-ui-base leading-snug">
            {reasons.map((r) => (
              <li key={r} className="flex gap-2.5">
                <span className="mt-2 size-1.5 shrink-0 rounded-full bg-p1" aria-hidden />
                {r}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-ui-base text-ink-soft">Chưa xếp mức.</p>
        )}
        {reasons.length > 0 && d.rationale_source && (
          <p className="mt-2 text-xs text-ink-soft">Lời lý do {RATIONALE_SOURCE_VI[d.rationale_source]}.</p>
        )}
        {d.override_reason && (
          <p className="mt-2 text-ui-sm">
            <span className="font-semibold">Người duyệt ghi:</span> {d.override_reason}
          </p>
        )}
      </section>
      <Block title="Điểm theo tiêu chí">
        {d.urgency != null && (
          <div className="mb-3 flex items-center gap-3">
            <span className="text-ui-sm text-ink-soft">Khẩn cấp</span>
            <Meter value={Math.min(1, Math.max(0, d.urgency / 100))} tone="p1" label={`Điểm khẩn cấp ${fmtNum(d.urgency, 0)} trên 100`} />
            <span className="num text-ui-lg tabular">{fmtNum(d.urgency, 0)}</span>
          </div>
        )}
        <CriteriaSection d={d} meta={meta} />
      </Block>
      {d.rule_hits.length > 0 && (
        <Block title="Luật đã kích hoạt">
          <ul className="flex flex-wrap gap-1" aria-label="Luật đã kích hoạt">
            {d.rule_hits.map((r) => (
              <li key={r}>
                <Chip tone={r.startsWith("R_TINH_MANG") || r.startsWith("R-TINH-MANG") ? "danger" : "neutral"}>{ruleLabel(r)}</Chip>
              </li>
            ))}
          </ul>
          {d.priority && <p className="mt-2 text-ui-sm text-ink-soft">{PRIORITY_LONG_VI[d.priority]}</p>}
        </Block>
      )}
      <p className="flex flex-wrap items-center gap-2 text-ui-sm text-ink-soft">
        <SourceLabels sources={d.result_sources} />
        {d.decided_by === "human" ? "Mức do người quyết." : "Bộ luật xếp mức, máy không tự quyết."}
      </p>
    </>
  );
}

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="mb-2 text-ui-sm font-semibold text-ink-soft">{title}</h3>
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

/**
 * Vị trí hiện tại được đặt từ một ứng viên của dịch vụ địa chỉ (F12 T057): bản ghi `SET_LOCATION` gần nhất có nguồn
 * `goi_y_dia_chi`. Nhãn chỉ để người trực biết vị trí này là do người chọn, không phải máy tự áp.
 */
function locationFromCandidate(d: Detail): boolean {
  let latest: LedgerEntry | undefined;
  for (const e of d.ledger) if (e.action === "SET_LOCATION") latest = e;
  return latest?.payload.source === "goi_y_dia_chi";
}

/**
 * Liên kết hộ còn hiệu lực của sự vụ (F38 US7). Máy chủ trả `household_links` trong chi tiết nhưng `types.ts` chưa khai,
 * nên đọc phòng thủ: thiếu hoặc sai kiểu thì coi như chưa gắn.
 */
function householdLinksOf(d: Detail): LinkedHousehold[] {
  const raw = (d as Detail & { household_links?: unknown }).household_links;
  if (!Array.isArray(raw)) return [];
  return raw.flatMap((x) => {
    if (typeof x !== "object" || x === null) return [];
    const row = x as { household_id?: unknown; method?: unknown; distance_m?: unknown };
    if (typeof row.household_id !== "string") return [];
    return [
      {
        household_id: row.household_id,
        method: typeof row.method === "string" ? row.method : "",
        distance_m: typeof row.distance_m === "number" ? row.distance_m : null,
      },
    ];
  });
}

/** Các giá trị đọc được từ tin; giá trị chỉ do mô hình nêu mang dấu bằng chữ ngay cạnh (F07 T045, AC-F07-21). */
function Values<T extends string>({ codes, names, modelOnly }: { codes: T[]; names: Record<T, string>; modelOnly: ReadonlySet<string> }) {
  if (codes.length === 0) return <>không nêu</>;
  return codes.map((c, i) => (
    <span key={c}>
      {i > 0 && ", "}
      {names[c] ?? c}
      {modelOnly.has(c) && <span className="font-medium whitespace-nowrap text-review-ink"> (chỉ do mô hình)</span>}
    </span>
  ));
}

/** Nguồn từng trường của một tin, đóng sẵn: chỉ cần khi người trực muốn biết máy đọc trường đó bằng gì (F07 T045). */
function FieldOrigins({ rows }: { rows: IncidentRequest["provenance"] }) {
  const groups = fieldOrigins(rows);
  if (groups.length === 0) return null;
  return (
    <details className="mt-1.5 text-xs text-ink-soft">
      <summary className="min-h-6 cursor-pointer rounded-control py-1 hover:text-ink">Nguồn từng trường</summary>
      <dl className="mt-1 grid grid-cols-[8.5rem_1fr] gap-x-3 gap-y-1">
        {groups.map((g) => (
          <div key={g.label} className="contents">
            <dt>{g.label}</dt>
            <dd className="text-ink">{g.fields}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

function EvidenceTab({ d, noLoc, outOfArea, blindPending }: { d: Detail; noLoc: boolean; outOfArea: boolean; blindPending?: boolean }) {
  const loc = d.location;
  const uncertainty = uncertaintyMetres(loc);
  const provenance = decisionProvenance(d);
  return (
    <>
      <Block title="Vị trí">
        {outOfArea && (
          <p className="mb-2 flex items-start gap-1.5 rounded-control border border-review bg-review-soft px-2.5 py-2 text-ui-sm text-review-ink">
            <MapPinXIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
            Ngoài tỉnh Đắk Lắk. Gọi lại xác minh trước khi điều động, hoặc “Ghim vị trí”.
          </p>
        )}
        {noLoc ? (
          <p className="flex items-start gap-1.5 rounded-control border border-review bg-review-soft px-2.5 py-2 text-ui-sm text-review-ink">
            <MapPinOffIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
            Chưa có vị trí. Gọi lại rồi “Ghim vị trí” trên bản đồ.
          </p>
        ) : (
          <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-ui-sm">
            <dt className="text-ink-soft">Độ chính xác</dt>
            <dd>
              {precisionVi(loc)} · {fmtNum(loc.confidence)}
            </dd>
            {loc.plus_code && (
              <>
                <dt className="text-ink-soft">Plus Code</dt>
                <dd className="font-mono text-xs leading-5">{loc.plus_code}</dd>
              </>
            )}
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
            {estimatedFromCommune(loc) && (
              <>
                <dt className="text-ink-soft">Cách xác định</dt>
                <dd>
                  {loc.place_note_vi ?? "Vị trí ước lượng theo tâm xã."} Vòng nét đứt trên bản đồ là khoảng có thể đang ở.
                </dd>
              </>
            )}
          </dl>
        )}
      </Block>

      <Block title="Người và nguy hiểm">
        <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-ui-sm">
          <dt className="text-ink-soft">Dễ tổn thương</dt>
          <dd>
            <Values codes={d.vulnerable} names={VULNERABLE_VI} modelOnly={modelOnlyValues(d, "vulnerable")} />
          </dd>
          <dt className="text-ink-soft">Nguy hiểm</dt>
          <dd>
            <Values codes={d.hazards} names={HAZARD_VI} modelOnly={modelOnlyValues(d, "hazards")} />
          </dd>
          <dt className="text-ink-soft">Mực nước</dt>
          <dd>
            <Values codes={[d.water_trend]} names={WATER_VI} modelOnly={modelOnlyValues(d, "water_trend")} />
          </dd>
          {d.model_only?.includes("contact_lost:true") && (
            <>
              <dt className="text-ink-soft">Liên lạc</dt>
              <dd>
                <Values codes={["true"]} names={{ true: "mất liên lạc" }} modelOnly={new Set(["true"])} />
              </dd>
            </>
          )}
        </dl>
        {(d.model_only?.length ?? 0) > 0 && (
          <p className="mt-2 text-ui-sm text-review-ink">Chỉ do mô hình: quy tắc không thấy trong tin, hỏi lại khi gọi.</p>
        )}
      </Block>

      <VoiceEvidence detail={d} />
      <ImageEvidence detail={d} />

      {!blindPending && (provenance.rulesetVersion || provenance.modelVersion) && (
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
          <ol className="divide-y divide-rule overflow-hidden rounded-control border border-rule">
            {d.evidence.map((e) => (
              <li key={e.evidence_id} className="px-3 py-2 text-ui-sm">
                <div className="flex items-baseline gap-2">
                  <span className={cn("font-semibold", e.type === "mau_thuan" && "text-p1-ink")}>{EVIDENCE_VI[e.type] ?? e.type}</span>
                  {e.callback_result && <Chip tone={e.callback_result === "xac_nhan" ? "ok" : "warn"}>{CALLBACK_VI[e.callback_result]}</Chip>}
                  {!blindPending && provenance.cited.has(e.evidence_id) && <Chip tone="info">được trích trong lý do</Chip>}
                  <time className="ml-auto shrink-0 text-xs text-ink-soft">{fmtTime(e.at)}</time>
                </div>
                <p className="text-ink">{evidenceDetailVi(e)}</p>
                <p data-design-component="source" className="text-xs text-ink-faint">
                  {evidenceSourceVi(e.source)}
                  {/open-meteo\.com/i.test(e.detail ?? "") && (
                    <>
                      {" · "}
                      <a href="https://open-meteo.com/" target="_blank" rel="noreferrer" lang="en" className="underline underline-offset-2">
                        Weather data by Open-Meteo.com
                      </a>
                    </>
                  )}
                </p>
              </li>
            ))}
          </ol>
        </Block>
      )}
      {d.flood_note && (
        <p data-testid="flood-note" className="text-ui-sm text-ink-soft">
          {d.flood_note}
        </p>
      )}

      <HouseholdLink incidentId={d.incident_id} linked={householdLinksOf(d)} />

      <Block title={`Tin đã gộp · ${d.requests.length}`}>
        <ol className="space-y-1.5">
          {d.requests.map((r) => (
            <li key={r.report_id} className="rounded-control border border-rule px-3 py-2 text-ui-sm">
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                <span className="font-semibold">{CHANNEL_VI[r.channel] ?? r.channel}</span>
                <span className="text-ink-soft">{SENDER_VI[r.sender_kind] ?? r.sender_kind}</span>
                <SourceLabel source={r.source} />
                {r.simulated && (
                  <Chip tone="warn" title="Tin từ hộ giả, máy chủ bot hoặc cổng SMS giả lập, không phải người dân thật">
                    mô phỏng
                  </Chip>
                )}
                <time className="ml-auto text-xs text-ink-soft">{fmtTime(r.received_at)}</time>
              </div>
              {requestTextVi(r) && (
                <blockquote className="mt-1 border-l-2 border-rule-strong pl-2 text-ink" lang="vi">
                  {requestTextVi(r)}
                </blockquote>
              )}
              {readAsVi(r).length > 0 && (
                <p className="mt-1 text-xs text-ink-soft" lang="vi">
                  Máy đọc theo quy tắc: {readAsVi(r).map((k) => `“${k}”`).join(", ")}
                </p>
              )}
              <div className="mt-1 flex flex-wrap items-center gap-1">
                {r.missing_fields.length > 0 && <Chip tone="warn">thiếu: {r.missing_fields.map((m) => MISSING_VI[m] ?? m).join(", ")}</Chip>}
                {r.says_already_safe && (
                  <Chip tone="danger">
                    <TriangleAlertIcon className="size-3" aria-hidden /> báo đã an toàn
                  </Chip>
                )}
                {r.has_voice && (
                  <Chip tone="info">
                    <MicIcon className="size-3" aria-hidden /> có đính kèm thoại
                  </Chip>
                )}
                <Chip tone="quiet">
                  <PhoneIcon className="size-3" aria-hidden />
                  {r.has_contact ? "có liên lạc" : "không liên lạc"}
                </Chip>
              </div>
              <FieldOrigins rows={r.provenance} />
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
      <table className="w-full text-ui-sm">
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
        <span className="font-mono">{d.ruleset_version ?? meta?.ruleset_version ?? "…"}</span>, bảng điểm{" "}
        <span className="font-mono">{d.model_version ?? "…"}</span>. Mô hình ngôn ngữ không quyết mức ưu tiên.
      </p>
    </section>
  );
}

const ACTOR_ICON = { human: UserRoundCheckIcon, system: CogIcon, model: BotIcon } as const;

function LedgerTimeline({ entries, requests }: { entries: LedgerEntry[]; requests: IncidentRequest[] }) {
  const teamNames = useTeamNames();
  const mergeReasons = Object.fromEntries(
    requests.flatMap((r) => (r.merge_reasons?.length ? [[r.report_id, r.merge_reasons]] : [])),
  );
  return (
    <section>
      {entries.length === 0 ? (
        <p className="text-ui-sm text-ink-soft">Chưa có bản ghi.</p>
      ) : (
        <ol className="relative space-y-2 border-l border-rule-strong/50 pl-4">
          {entries.map((e) => {
            const { title, detail } = describeLedger(e, mergeReasons, teamNames);
            const Icon = ACTOR_ICON[e.actor_kind] ?? CogIcon;
            const human = e.actor_kind === "human";
            const policy = e.action.startsWith("POLICY:");
            return (
              <li key={e.seq} className="relative text-ui-sm">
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
