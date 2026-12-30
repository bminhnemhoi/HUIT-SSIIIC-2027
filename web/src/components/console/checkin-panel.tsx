"use client";

import { ArrowLeftIcon, Loader2Icon, PlusIcon } from "lucide-react";
import Link from "next/link";
import { useMemo, useState, type ReactNode, type SubmitEvent } from "react";
import { toast } from "sonner";
import { DataState } from "@/components/design/data-state";
import { AreaDrawPanel, type AreaDraw } from "@/components/map/area-draw";
import {
  useCheckInAreas,
  useCheckInCommand,
  useCheckInPreview,
  useCheckInSummary,
  useDraftCheckIn,
  type CheckInArea,
  type CheckInCounts,
  type CheckInDetail,
  type CheckInRound,
} from "@/lib/api/queries-checkin";
import { fmtDateTime, fmtTime, shortHash } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, QUIET, ReasonField, SOLID, Segmented, Submit } from "./incident-actions";
import { Chip } from "./marks";

/**
 * Khung điểm danh an toàn (F32 T044): soạn đợt, xem trước, người chỉ huy duyệt, theo dõi câu trả lời, tổng kết. Hệ thống
 * không tự mở hay tự gửi đợt nào; mỗi lúc màn này chỉ nói về một đợt.
 */

const EVENTS = [
  { value: "mua_lu", label: "Mưa lũ" },
  { value: "ngap", label: "Ngập" },
  { value: "bao", label: "Bão" },
  { value: "sat_lo", label: "Sạt lở" },
  { value: "trieu_cuong", label: "Triều cường" },
] as const;
const eventVi = (kind: string) => EVENTS.find((e) => e.value === kind)?.label ?? "Thiên tai";
const DEADLINES = ["30", "60", "120"].map((m) => ({ value: m, label: `${m} phút` }));
/** Hạt giống cố định: hai lần diễn tập với cùng sổ hộ cho cùng câu trả lời (R-08). */
const SIMULATOR_SEED = 1;

function areaVi(round: CheckInRound): string {
  const names = round.area.thon;
  return names?.length ? names.join(", ") : "Vùng vẽ trên bản đồ";
}

function useCommuneName(): (code: string) => string {
  const areas = useCheckInAreas();
  return (code) => areas.data?.find((a) => a.commune_code === code)?.commune_name ?? "Xã";
}

function Title({ main, em, children }: { main: ReactNode; em: string; children?: ReactNode }) {
  return (
    <>
      <h1 className="font-display text-ui-xl leading-tight [text-wrap:balance]">
        {main} <em className="text-primary">{em}</em>
      </h1>
      {children && <p className="mt-1 text-ui-sm text-ink-soft [text-wrap:pretty]">{children}</p>}
    </>
  );
}

/* ------------------------------------------------------------------ danh sách đợt */

export function RoundList({ rounds, onOpen, onNew }: { rounds: CheckInDetail[]; onOpen: (id: string) => void; onNew: () => void }) {
  const name = useCommuneName();
  const newest = [...rounds].reverse();
  return (
    <section aria-label="Các đợt điểm danh" className="px-5 py-4">
      <Title main="Điểm danh" em="an toàn">
        Nhắn các hộ trong vùng nguy hiểm một câu hỏi, rồi đếm hộ ổn, hộ cần giúp và hộ im lặng.
      </Title>
      <button type="button" className={cn(SOLID, "mt-4 w-full")} onClick={onNew}>
        <PlusIcon className="size-4" aria-hidden />
        Soạn đợt mới
      </button>
      {newest.length > 0 && (
        <ul className="mt-4 divide-y divide-rule border-t border-rule">
          {newest.map(({ round, status_vi, counts }) => (
            <li key={round.round_id}>
              <button
                type="button"
                onClick={() => onOpen(round.round_id)}
                className="flex w-full items-baseline justify-between gap-3 py-3 text-left transition-colors hover:text-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                <span className="min-w-0">
                  <span className="block truncate text-ui-base font-semibold">{name(round.commune_code)}</span>
                  <span className="block truncate text-ui-sm text-ink-soft">{areaVi(round)}</span>
                </span>
                <span className="shrink-0 text-right text-ui-sm text-ink-soft">
                  <span className="block font-medium text-ink">{status_vi}</span>
                  {round.state === "dang_cho" ? `${counts.chua_tra_loi} hộ chưa trả lời` : fmtDateTime(round.created_at)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ soạn */

export type AreaKind = "thon" | "ve";

/** Chọn nơi hỏi, loại sự kiện và hạn trả lời. Nút cuối chỉ lưu nháp và mở bản xem trước, chưa gửi gì. */
export function ComposeRound({
  kind,
  onKind,
  draw,
  onDrafted,
  onBack,
}: {
  kind: AreaKind;
  onKind: (kind: AreaKind) => void;
  draw: AreaDraw;
  onDrafted: (roundId: string) => void;
  onBack?: () => void;
}) {
  const areas = useCheckInAreas();
  const draft = useDraftCheckIn();
  const [commune, setCommune] = useState("");
  const [picked, setPicked] = useState<ReadonlySet<string>>(new Set());
  const [event, setEvent] = useState<string>(EVENTS[0].value);
  const [deadline, setDeadline] = useState("60");

  const communes = useMemo(() => {
    const seen = new Map<string, CheckInArea[]>();
    for (const a of areas.data ?? []) seen.set(a.commune_code, [...(seen.get(a.commune_code) ?? []), a]);
    return [...seen.values()];
  }, [areas.data]);
  const rows = communes.find((c) => c[0].commune_code === commune) ?? (communes.length === 1 ? communes[0] : undefined);
  const chosen = rows?.filter((r) => picked.has(r.thon)) ?? [];
  const area =
    kind === "ve" ? draw.area : chosen.length ? { kind: "thon", polygon: null, thon: chosen.map((r) => r.thon) } : null;

  const submit = (e: SubmitEvent) => {
    e.preventDefault();
    if (!area || draft.isPending) return;
    draft.mutate(
      {
        area: { ...area },
        event_kind: event,
        deadline_minutes: Number(deadline),
        commune_code: kind === "thon" ? rows?.[0].commune_code : null,
      },
      { onSuccess: (round) => onDrafted(round.round_id) },
    );
  };
  const toggle = (thon: string) => {
    const next = new Set(picked);
    if (!next.delete(thon)) next.add(thon);
    setPicked(next);
  };

  return (
    <section aria-label="Soạn đợt điểm danh" className="px-5 py-4">
      {onBack && <Back onClick={onBack}>Các đợt</Back>}
      <Title main="Soạn đợt" em="điểm danh">
        Chưa gửi gì ở bước này. Người chỉ huy xem trước rồi mới gửi.
      </Title>
      <DataState
        status={areas.isPending ? "loading" : areas.isError ? "error" : communes.length === 0 ? "empty" : "ready"}
        skeleton={<div className="h-40 animate-pulse rounded-control bg-secondary" />}
        empty={{ text: "Chưa có sổ hộ của xã, nên chưa biết nhắn cho ai. Nhờ quản trị viên nạp sổ hộ trước." }}
        error={areas.error}
        onRetry={() => void areas.refetch()}
        className="mt-4"
      >
        <form onSubmit={submit} className="space-y-5">
          <Segmented
            name="noi-hoi"
            legend="Hỏi những hộ nào"
            options={[
              { value: "thon", label: "Theo thôn" },
              { value: "ve", label: "Vẽ vùng" },
            ]}
            value={kind}
            onChange={onKind}
          />
          {kind === "ve" ? (
            <AreaDrawPanel draw={draw} />
          ) : (
            <>
              {communes.length > 1 && (
                <div>
                  <label htmlFor="dd-xa" className={LABEL}>
                    Xã
                  </label>
                  <select
                    id="dd-xa"
                    required
                    value={commune}
                    onChange={(e) => {
                      setCommune(e.target.value);
                      setPicked(new Set());
                    }}
                    className={cn(FIELD, "h-10")}
                  >
                    <option value="">Chọn xã</option>
                    {communes.map(([c]) => (
                      <option key={c.commune_code} value={c.commune_code}>
                        {c.commune_name}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              {rows && (
                <fieldset>
                  <legend className={LABEL}>Thôn</legend>
                  <div className="max-h-60 divide-y divide-rule overflow-y-auto rounded-control border border-rule">
                    <HamletBox
                      label="Cả xã"
                      count={rows.reduce((n, r) => n + r.households, 0)}
                      checked={chosen.length === rows.length}
                      onChange={(on) => setPicked(new Set(on ? rows.map((r) => r.thon) : []))}
                    />
                    {rows.map((r) => (
                      <HamletBox key={r.thon} label={r.thon} count={r.households} checked={picked.has(r.thon)} onChange={() => toggle(r.thon)} />
                    ))}
                  </div>
                </fieldset>
              )}
            </>
          )}
          <div>
            <label htmlFor="dd-su-kien" className={LABEL}>
              Vì sao hỏi
            </label>
            <select id="dd-su-kien" value={event} onChange={(e) => setEvent(e.target.value)} className={cn(FIELD, "h-10")}>
              {EVENTS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
          <Segmented name="han" legend="Chờ trả lời trong" options={DEADLINES} value={deadline} onChange={setDeadline} />
          <div className="[&>button]:w-full">
            <Submit pending={draft.isPending} disabled={!area}>
              Xem trước người nhận
            </Submit>
          </div>
          <ErrorNotice error={draft.error} />
        </form>
      </DataState>
    </section>
  );
}

function HamletBox({ label, count, checked, onChange }: { label: string; count: number; checked: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="flex min-h-10 cursor-pointer items-center gap-3 px-3 py-2 text-ui-base transition-colors hover:bg-secondary">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="size-4 shrink-0 accent-primary" />
      <span className="min-w-0 flex-1 break-words">{label}</span>
      <span className="shrink-0 text-ui-sm text-ink-soft tabular">{count} hộ</span>
    </label>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="mb-3 -ml-1 inline-flex h-8 items-center gap-1 rounded-control px-1 text-ui-sm font-medium text-ink-soft transition-colors hover:text-ink"
    >
      <ArrowLeftIcon className="size-4" aria-hidden />
      {children}
    </button>
  );
}

/* ------------------------------------------------------------------ một đợt */

export function RoundSheet({ detail, onBack }: { detail: CheckInDetail; onBack: () => void }) {
  const { round } = detail;
  const name = useCommuneName();
  return (
    <section aria-label={`Đợt điểm danh ${round.round_id}`} className="px-5 py-4">
      <div className="flex items-start justify-between gap-3">
        <Back onClick={onBack}>Các đợt</Back>
        <Chip tone={round.simulated ? "info" : "warn"}>{round.simulated ? "Mô phỏng" : "Gửi tin thật"}</Chip>
      </div>
      {round.state === "nhap" && <PreviewBody detail={detail} communeName={name(round.commune_code)} />}
      {(round.state === "da_duyet" || round.state === "dang_cho") && <ProgressBody detail={detail} />}
      {round.state === "da_dong" && <SummaryBody detail={detail} />}
      {round.state === "da_huy" && (
        <Title main="Đợt này" em="đã hủy">
          Không tin nào đã đi ra. Cần hỏi lại thì soạn đợt mới.
        </Title>
      )}
      <dl className="mt-5 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 border-t border-rule pt-4 text-ui-sm">
        <Fact label="Nơi hỏi">
          {name(round.commune_code)}: {areaVi(round)}
        </Fact>
        <Fact label="Vì">{eventVi(round.event_kind)}</Fact>
        <Fact label="Soạn lúc">{fmtDateTime(round.created_at)}</Fact>
        {round.approved_at && <Fact label="Duyệt lúc">{fmtDateTime(round.approved_at)}</Fact>}
        <Fact label="Mã đợt">{round.round_id}</Fact>
      </dl>
    </section>
  );
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <dt className="text-ink-soft">{label}</dt>
      <dd className="min-w-0 break-words">{children}</dd>
    </>
  );
}

function PreviewBody({ detail, communeName }: { detail: CheckInDetail; communeName: string }) {
  const { round } = detail;
  const preview = useCheckInPreview(round.round_id);
  const command = useCheckInCommand(round.round_id);
  const isChief = useIdentity().role === "chi_huy";
  const p = preview.data;
  const n = p?.recipients.length ?? 0;
  return (
    <DataState
      status={preview.isPending ? "loading" : preview.isError ? "error" : "ready"}
      skeleton={<div className="h-56 animate-pulse rounded-control bg-secondary" />}
      empty={{ text: "" }}
      error={preview.error}
      onRetry={() => void preview.refetch()}
    >
      {p && (
        <>
          <Title main={`${n} hộ`} em="sẽ nhận tin">
            {n < p.in_area
              ? `Trong vùng có ${p.in_area} hộ. ${p.in_area - n} hộ không nhắn được, phải có người tới hỏi.`
              : `Đủ cả ${p.in_area} hộ trong vùng.`}
            {p.other_commune > 0 && ` Vùng vẽ còn ${p.other_commune} hộ của xã khác, cần mở đợt riêng.`}
          </Title>
          <div className="mt-4 space-y-1">
            <Homes label="Chưa có số liên hệ" ids={p.no_contact} />
            <Homes label="Dùng chung một số" ids={p.shared_contact} />
            <Homes label="Đang có sự vụ" ids={p.open_incident} />
            <Homes label="Đang ở đợt điểm danh khác" ids={p.other_round} />
            <Homes label="Sẽ nhận tin" ids={p.recipients} />
          </div>
          <h2 className="mt-4 mb-2 text-ui-sm font-semibold">Tin gửi đi</h2>
          <p className="rounded-control bg-secondary px-3 py-2 text-ui-sm whitespace-pre-line">{p.body_vi}</p>
          <details className="mt-2 text-ui-sm">
            <summary className="cursor-pointer text-ink-soft">Bản nhắn tin thường, không dấu</summary>
            <p className="mt-1 rounded-control bg-secondary px-3 py-2 break-words">{p.sms}</p>
          </details>
          {isChief ? (
            <div className="mt-5 space-y-3">
              {n === 0 ? (
                <p className="text-ui-sm text-ink-soft">Không hộ nào nhắn được, nên đợt này không gửi. Cử người tới từng nhà.</p>
              ) : (
                <ConfirmDialog
                  trigger={<button type="button" className={cn(SOLID, "w-full")}>Duyệt và gửi</button>}
                  title={`Gửi tin điểm danh cho ${n} hộ ở ${communeName}?`}
                  confirmLabel={`Gửi cho ${n} hộ`}
                  onConfirm={() => command.mutateAsync({ command: ":approve" })}
                >
                  {round.simulated
                    ? "Đợt mô phỏng: tin chỉ chạy trong hệ thống, không tới điện thoại nào."
                    : `Tin đi thật tới điện thoại của ${n} hộ và không thu lại được.`}{" "}
                  Hộ có {round.deadline_minutes} phút để trả lời.
                </ConfirmDialog>
              )}
              <CancelRound roundId={round.round_id} label="Bỏ nháp này" />
            </div>
          ) : (
            <p className="mt-5 rounded-control bg-secondary px-3 py-2 text-ui-sm">
              Đã lưu nháp. Báo người chỉ huy mở màn này để xem và gửi.
            </p>
          )}
        </>
      )}
    </DataState>
  );
}

/** Một nhóm hộ: số ở ngoài, mã từng hộ sau một lần bấm. Nhóm trống không hiện. */
function Homes({ label, ids, children }: { label: string; ids: string[]; children?: ReactNode }) {
  if (!ids.length) return null;
  return (
    <details className="text-ui-sm">
      <summary className="flex min-h-8 cursor-pointer items-center justify-between gap-3 rounded-control transition-colors hover:text-primary">
        <span>{label}</span>
        <span className="font-semibold tabular">{ids.length} hộ</span>
      </summary>
      {children ?? <p className="max-h-32 overflow-y-auto pb-2 leading-relaxed text-ink-soft">{ids.join(", ")}</p>}
    </details>
  );
}

/** Sáu số chia hết số hộ nhận tin (AC-F32-20): năm kết quả của tin đã gửi, và số hộ tin không tới được. */
function Counts({ counts }: { counts: CheckInCounts }) {
  const tiles: [string, number][] = [
    ["Cần giúp", counts.can_giup],
    ["Chưa trả lời", counts.chua_tra_loi],
    ["Trả lời khác", counts.tra_loi_khac],
    ["Ổn", counts.on],
    ["Đã sơ tán", counts.da_so_tan],
    ["Chưa gửi được", counts.chua_gui_duoc],
  ];
  const total = counts.da_gui + counts.chua_gui_duoc + counts.cho_gui + counts.da_huy;
  return (
    <>
      <dl aria-label="Kết quả điểm danh" className="mt-4 grid grid-cols-3 gap-x-3 gap-y-4 border-t border-rule pt-4">
        {tiles.map(([label, value]) => (
          <div key={label} className="flex flex-col-reverse">
            <dt className="mt-1 text-xs leading-tight text-ink-soft">{label}</dt>
            <dd className={cn("num text-ui-2xl", value === 0 && "text-ink-faint")}>{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-ui-sm text-ink-soft">
        Tổng {total} hộ nhận tin.
        {counts.cho_gui > 0 && ` ${counts.cho_gui} tin còn chờ gửi.`}
        {counts.da_huy > 0 && ` ${counts.da_huy} tin chưa gửi thì đợt đã đóng.`}
      </p>
    </>
  );
}

/** Việc còn phải lo, nặng trước. Chỉ nói "không hộ nào cần giúp" khi mọi hộ đã trả lời rõ là ổn hay đã sơ tán. */
function headline(counts: CheckInCounts): [string, string] {
  if (counts.can_giup > 0) return [`${counts.can_giup} hộ`, "cần giúp"];
  if (counts.chua_tra_loi > 0) return [`${counts.chua_tra_loi} hộ`, "chưa trả lời"];
  if (counts.tra_loi_khac > 0) return [`${counts.tra_loi_khac} hộ`, "trả lời khác"];
  if (counts.on + counts.da_so_tan > 0 && counts.chua_gui_duoc === 0) return ["Không hộ nào", "cần giúp"];
  return [`${counts.chua_gui_duoc + counts.cho_gui + counts.da_huy} hộ`, "chưa nhận được tin"];
}

function ProgressBody({ detail }: { detail: CheckInDetail }) {
  const { round, counts, deadline_at, simulator_on } = detail;
  const isChief = useIdentity().role === "chi_huy";
  const close = useCheckInCommand(round.round_id);
  const simulate = useCheckInCommand(round.round_id);
  const waiting = round.state === "da_duyet";
  const [main, em] = waiting ? ["Tin đang chờ", "gửi đi"] : headline(counts);
  return (
    <>
      <Title main={main} em={em}>
        {waiting
          ? "Đã duyệt nhưng chưa tin nào tới hộ. Hạn trả lời tính từ lúc tin đầu tiên tới nơi."
          : counts.can_giup > 0
            ? "Các hộ này đã thành sự vụ ở Bàn trực, xếp hàng như mọi tin cầu cứu."
            : `Nhận trả lời tới ${fmtTime(deadline_at)}.`}
      </Title>
      <Counts counts={counts} />
      {counts.can_giup > 0 && (
        <p className="mt-2 text-ui-sm">
          <Link href="/" className="font-medium text-primary underline underline-offset-2">
            Xem ở Bàn trực
          </Link>
          <span className="text-ink-soft"> Nhận trả lời tới {fmtTime(deadline_at)}.</span>
        </p>
      )}
      <div className="mt-5 flex flex-wrap items-start gap-2">
        {round.simulated && !waiting && !simulator_on && (
          <button
            type="button"
            className={QUIET}
            disabled={simulate.isPending}
            onClick={() =>
              simulate.mutate(
                { command: "/simulator", body: { seed: SIMULATOR_SEED } },
                { onSuccess: () => toast.success("Hộ giả bắt đầu trả lời", { description: "Câu trả lời mô phỏng tới dần trong 1–15 phút." }) },
              )
            }
          >
            {simulate.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
            Cho hộ giả trả lời (mô phỏng)
          </button>
        )}
        {isChief && !waiting && (
          <ConfirmDialog
            trigger={<button type="button" className={QUIET}>Đóng đợt</button>}
            title="Đóng đợt điểm danh này?"
            confirmLabel="Đóng đợt"
            onConfirm={() => close.mutateAsync({ command: ":close" })}
          >
            {counts.chua_tra_loi > 0
              ? `${counts.chua_tra_loi} hộ chưa trả lời vẫn là chưa rõ tình trạng và ở lại hàng rà soát hộ.`
              : "Mọi hộ đã trả lời."}{" "}
            Đóng rồi thì không mở lại được.
          </ConfirmDialog>
        )}
        {isChief && waiting && <CancelRound roundId={round.round_id} label="Hủy đợt" />}
      </div>
      {round.simulated && simulator_on && !waiting && (
        <p className="mt-3 text-ui-sm text-ink-soft">Câu trả lời đang tới là mô phỏng, không phải người thật.</p>
      )}
      {!isChief && <p className="mt-3 text-ui-sm text-ink-soft">Chỉ người chỉ huy đóng hoặc hủy được đợt.</p>}
      <ErrorNotice error={simulate.error} />
    </>
  );
}

/** Hủy đợt chưa giao tin nào: phải ghi lý do, nên ô lý do chính là bước xác nhận. */
function CancelRound({ roundId, label }: { roundId: string; label: string }) {
  const command = useCheckInCommand(roundId);
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  if (!open) {
    return (
      <button type="button" className={QUIET} onClick={() => setOpen(true)}>
        {label}
      </button>
    );
  }
  return (
    <form
      className="w-full space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!command.isPending) command.mutate({ command: ":cancel", body: { reason: reason.trim() } });
      }}
    >
      <ReasonField id="dd-ly-do" label="Lý do hủy" value={reason} onChange={setReason} />
      <div className="flex gap-2">
        <Submit pending={command.isPending} disabled={reason.trim().length < 3}>
          {label}
        </Submit>
        <button type="button" className={QUIET} onClick={() => setOpen(false)}>
          Giữ lại
        </button>
      </div>
      <ErrorNotice error={command.error} />
    </form>
  );
}

function SummaryBody({ detail }: { detail: CheckInDetail }) {
  const { round, counts } = detail;
  const summary = useCheckInSummary(round.round_id);
  const s = summary.data;
  const [main, em] = headline(counts);
  return (
    <>
      <Title main={main} em={em}>
        Đợt đã đóng lúc {fmtTime(round.closed_at)}, {round.close_reason === "het_han" ? "vì hết hạn trả lời" : "do người chỉ huy đóng sớm"}.
      </Title>
      <Counts counts={counts} />
      <DataState
        status={summary.isPending ? "loading" : summary.isError ? "error" : "ready"}
        skeleton={<div className="h-24 animate-pulse rounded-control bg-secondary" />}
        empty={{ text: "" }}
        error={summary.error}
        onRetry={() => void summary.refetch()}
        className="mt-4"
      >
        {s && (
          <>
            <div className="space-y-1">
              <Homes label="Cần giúp" ids={s.can_giup.map((h) => h.household_id)}>
                <ul className="pb-2">
                  {s.can_giup.map((h) => (
                    <li key={h.household_id} className="flex justify-between gap-3 py-1 text-ink-soft">
                      <span>Hộ {h.household_id}</span>
                      {h.incident_id ? (
                        <Link href={`/?id=${encodeURIComponent(h.incident_id)}`} className="font-medium text-primary underline underline-offset-2">
                          Mở sự vụ
                        </Link>
                      ) : (
                        <span>Chưa có sự vụ</span>
                      )}
                    </li>
                  ))}
                </ul>
              </Homes>
              <Homes label="Không trả lời" ids={s.no_reply} />
              <Homes label="Trả lời khác, đã vào hàng đợi" ids={s.other_reply} />
              <Homes label="Trả lời muộn" ids={s.late} />
              <Homes label="Tin không tới được" ids={s.not_delivered} />
              <Homes label="Không nhắn vì chưa có số" ids={s.no_contact} />
              <Homes label="Không nhắn vì dùng chung một số" ids={s.shared_contact} />
              <Homes label="Không nhắn vì đang có sự vụ" ids={s.open_incident} />
              <Homes label="Không nhắn vì ở đợt khác" ids={s.other_round} />
            </div>
            {s.no_reply.length > 0 && (
              <p className="mt-3 text-ui-sm text-ink-soft">Im lặng không phải là an toàn: các hộ không trả lời vẫn ở hàng rà soát hộ.</p>
            )}
            <details className="mt-3 text-ui-sm">
              <summary className="cursor-pointer text-ink-soft">Dấu trong nhật ký, để kiểm lại sau này</summary>
              <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
                <Fact label="Lúc duyệt">{shortHash(s.approval_hash, 16)}</Fact>
                <Fact label="Lúc đóng">{shortHash(s.close_hash, 16)}</Fact>
              </dl>
            </details>
          </>
        )}
      </DataState>
    </>
  );
}
