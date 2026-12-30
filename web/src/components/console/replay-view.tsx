"use client";

import { cn } from "@/lib/utils";
import { CircleCheckIcon, CircleDotIcon, CirclePauseIcon, CircleStopIcon, LockIcon, RotateCcwIcon } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { DEMO_RESET_ROLES, REHEARSAL_ROLES, describeResetError } from "@/lib/api/commands";
import { useDemoReset, useHealth, useReplay, useReplayStart, useReplayStop } from "@/lib/api/queries";
import { useScenarios } from "@/lib/api/queries-replay";
import type { ScenarioCard } from "@/lib/api/replay";
import type { ReplayStatus } from "@/lib/api/types";
import { fmtDateTime, fmtNum } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { STAGE_VI, datasetRoleVi, drillStage, playTime, scenarioSpan, type DrillStage } from "@/lib/replay-state";
import { CHANNEL_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { DrillReport } from "./drill-report";
import { DrillTimeline } from "./drill-timeline";
import { DrillTransport } from "./drill-transport";
import { ErrorNotice } from "./error-notice";
import { OutageDrill } from "./outage-drill";

const SPEEDS = [60, 600, 2000];
const TZ = "Asia/Ho_Chi_Minh";

/**
 * Diễn tập (F04): phát lại kịch bản tổng hợp như một kênh thật, đồng hồ hệ thống theo giờ kịch bản. Đây là màn được bấm
 * nhiều nhất trên sân khấu: các nút không đổi chỗ, trạng thái viết bằng chữ, việc không lùi lại được đều hỏi lại.
 */
export function ReplayView() {
  const identity = useIdentity();
  const q = useReplay();
  const scenarios = useScenarios();
  const start = useReplayStart();
  const stop = useReplayStop();
  const s = q.data;
  const available = s?.available ?? [];
  const [scenario, setScenario] = useState("");
  const [speed, setSpeed] = useState("600");
  const [limit, setLimit] = useState("");
  const running = s?.running === true;
  // Đang phát thì ô kịch bản hiện đúng kịch bản đang phát, kể cả khi tab khác bắt đầu.
  const chosen = (running && s?.scenario_id) || scenario || available[0] || "";
  const card = scenarios.data?.find((c) => c.scenario_id === chosen);
  const titleOf = (id: string) => scenarios.data?.find((c) => c.scenario_id === id)?.title ?? id;
  const mayStart = REHEARSAL_ROLES.includes(identity.role);
  // `stop.isSuccess` che khoảng giữa lúc bấm và lần hỏi trạng thái kế tiếp; sau đó theo cờ `stopping` của backend.
  const stage = drillStage(s, stop.isSuccess);
  const stoppedNow = s?.running === false;
  const resetStop = stop.reset;
  // Dừng hẳn rồi thì quên lần bấm dừng, để buổi phát sau (kể cả do tab khác bắt đầu) không hiện nhầm "chưa dừng xong".
  useEffect(() => {
    if (stoppedNow) resetStop();
  }, [stoppedNow, resetStop]);

  const sp = Number(speed);
  const speedOk = sp > 0;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const lim = limit.trim() ? Number(limit) : null;
    if (!mayStart || !chosen || !speedOk || running || start.isPending) return;
    stop.reset();
    start.mutate(
      { scenario: chosen, speed: sp, limit: lim },
      {
        onSuccess: (r) =>
          toast.success("Đã bắt đầu phát", {
            description: `${titleOf(r.scenario_id ?? chosen)}: ${r.total} tin, tốc độ ${r.speed}×`,
          }),
      },
    );
  };
  const why = !mayStart
    ? `Chỉ chỉ huy hoặc quản trị điều khiển được buổi phát; bạn đang là ${roleLabel(identity.role)}. Ai cũng dừng hẳn được.`
    : running
      ? null
      : !speedOk
        ? "Nhập tốc độ lớn hơn 0 để bắt đầu."
        : "Bàn trực phải trống mới phát lại được; còn sự vụ cũ thì mở phiên mới ở cuối trang.";

  return (
    <div className="pb-10">
      {/* H-06: dải vàng đặc dính mép trên, không sọc. Nhãn trung thực bắt buộc (bất biến 7). */}
      <div className="flex h-9 items-center justify-center gap-3 bg-(--replay-banner-stripe) text-ui-sm font-bold tracking-wide text-replay-banner-ink">
        DIỄN TẬP · dữ liệu tổng hợp, không phải tình hình thật
      </div>

      <div className="mx-auto max-w-6xl space-y-8 px-4 pt-6 min-[861px]:px-8">
        <form
          onSubmit={submit}
          aria-label="Điều khiển phát lại"
          className="grid gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_20rem]"
        >
          <div className="min-w-0 space-y-6">
            <ScenarioClock status={s} stage={stage} title={titleOf(s?.scenario_id ?? chosen)} hasReport={mayStart} />
            <DrillTransport
              stage={stage}
              status={s}
              canControl={mayStart}
              canStart={mayStart && Boolean(chosen) && speedOk && !running}
              starting={start.isPending}
              startError={start.error}
              stop={stop}
              why={why}
            />
            {q.isPending && <div className="h-16 animate-pulse rounded-control bg-secondary" aria-hidden />}
            {s && <Progress status={s} />}
            <ErrorNotice error={q.error} />
            {card && (
              <DrillTimeline
                key={`${chosen}-${s?.scenario_id === chosen}-${running}`}
                card={card}
                status={s}
                stage={stage}
                canControl={mayStart}
              />
            )}
          </div>

          <fieldset disabled={running} className="min-w-0 space-y-5 lg:border-l lg:border-rule lg:pl-8">
            <legend className="mb-4 text-ui-md font-semibold">Kịch bản của buổi</legend>
            <div className="space-y-1.5">
              <Label htmlFor="scn">Kịch bản</Label>
              <select
                id="scn"
                value={chosen}
                onChange={(e) => {
                  start.reset();
                  setScenario(e.target.value);
                }}
                className="h-10 w-full truncate rounded-control border border-rule-strong bg-panel px-3 text-ui-sm text-ink disabled:opacity-70"
              >
                {available.length === 0 && (
                  <option value="">{q.isPending ? "Đang đọc danh sách" : "Không có kịch bản trong data/scenarios"}</option>
                )}
                {available.map((a) => (
                  <option key={a} value={a}>
                    {titleOf(a)}
                  </option>
                ))}
              </select>
            </div>
            {card && <ScenarioFacts card={card} />}
            <ErrorNotice error={scenarios.error} />
            <div className="space-y-1.5">
              <Label htmlFor="lim">Số tin tối đa</Label>
              <Input
                id="lim"
                type="number"
                min={1}
                inputMode="numeric"
                placeholder="tất cả"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
                className="h-10 rounded-control"
              />
            </div>
            <SpeedPicker speed={speed} onChange={setSpeed} card={card} />
          </fieldset>
        </form>

        <OutageDrill />
        <DrillReport status={s} />
        <DemoReset running={running} />
      </div>
    </div>
  );
}

const STAGE_ICON: Record<DrillStage, { icon: typeof CircleDotIcon; tone: string }> = {
  chua_phat: { icon: CircleStopIcon, tone: "text-ink-soft" },
  dang_phat: { icon: CircleDotIcon, tone: "text-ok-ink" },
  tam_dung: { icon: CirclePauseIcon, tone: "text-review-ink" },
  chua_dung_xong: { icon: CirclePauseIcon, tone: "text-review-ink" },
  da_phat_xong: { icon: CircleCheckIcon, tone: "text-ink" },
  da_dung_giua_chung: { icon: CircleStopIcon, tone: "text-review-ink" },
};

/** Giờ kịch bản cỡ lớn và một câu nói buổi đang ở bước nào; hình, chữ rồi mới tới màu. */
function ScenarioClock({
  status,
  stage,
  title,
  hasReport,
}: {
  status: ReplayStatus | undefined;
  stage: DrillStage;
  /** Luôn có chỗ cho tên kịch bản, kể cả khi chưa phát: thiếu dòng này thì hàng nút tụt xuống lúc vừa bấm bắt đầu. */
  title: string;
  /** Vai này xem được báo cáo sau diễn tập. */
  hasReport: boolean;
}) {
  const iso = status?.clock_now ?? status?.scenario_time ?? null;
  const at = iso ? new Date(iso) : null;
  const hhmm = at
    ? at.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: TZ })
    : "--:--";
  const day = at
    ? at.toLocaleDateString("vi-VN", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric", timeZone: TZ })
    : "Chưa có giờ kịch bản";
  const { icon: Icon, tone } = STAGE_ICON[stage];
  const { title: said, note } = STAGE_VI[stage];
  return (
    <section aria-labelledby="clock">
      <h1 id="clock" className="sr-only">
        Giờ kịch bản
      </h1>
      <p role="status" className={cn("flex items-center gap-2 text-ui-lg font-semibold", tone)}>
        <Icon className="size-5 shrink-0" aria-hidden />
        {said}
        {stage === "dang_phat" && status?.speed ? ` ${status.speed}×` : ""}
      </p>
      <p className="mt-0.5 text-ui-sm text-ink-soft">
        {note}
        {hasReport && (stage === "da_phat_xong" || stage === "da_dung_giua_chung") && (
          <>
            {" "}
            <a href="#drill-report" className="font-semibold text-primary underline underline-offset-2">
              Xem báo cáo
            </a>
          </>
        )}
      </p>
      <p className="num mt-3 text-[clamp(4.5rem,11vw,7.5rem)] leading-none tracking-tight" aria-live="off">
        {hhmm}
      </p>
      <p className="mt-2 text-ui-md text-ink-soft first-letter:uppercase">{day}</p>
      <p className="mt-0.5 min-h-5 text-ui-sm text-ink-soft">{title}</p>
    </section>
  );
}

/** Tiến độ và độ trễ so với lịch (AC-F04-25): máy chậm thì tin vào trễ, giờ trên màn không còn đúng nhịp kịch bản. */
function Progress({ status: s }: { status: ReplayStatus }) {
  const pct = s.total > 0 ? Math.round((s.sent / s.total) * 100) : 0;
  const late = s.late_count ?? 0;
  return (
    <section aria-label="Tiến độ phát lại" className="border-t border-rule pt-5">
      <div className="flex items-baseline justify-between text-ui-sm text-ink-soft tabular">
        <span>
          <span className="num text-ui-2xl text-ink">{s.sent}</span> {s.total > 0 ? `/ ${s.total} tin đã phát` : "tin đã phát"}
        </span>
        {s.total > 0 && <span>{pct}%</span>}
      </div>
      <div
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={s.total}
        aria-valuenow={s.sent}
        aria-label="Tiến độ phát lại"
        className="relative mt-3 h-2 overflow-hidden rounded-full bg-secondary"
      >
        <div
          className="h-full w-full origin-left rounded-full bg-primary transition-transform duration-(--duration-slow)"
          style={{ transform: `scaleX(${pct / 100})` }}
        />
      </div>
      {s.scenario_id && s.max_lag_s !== undefined && (
        <p className={cn("mt-3 text-ui-sm", late > 0 ? "font-medium text-review-ink" : "text-ink-soft")}>
          Độ trễ lớn nhất {fmtNum(s.max_lag_s, 1)} giây so với lịch;{" "}
          {late > 0 ? `${late} tin vào trễ quá 1 giây.` : "chưa tin nào trễ quá 1 giây."}
        </p>
      )}
      {s.errors.length > 0 && (
        <div className="mt-3 rounded-control bg-p1-soft px-3 py-2 text-ui-sm text-p1-ink">
          <p className="font-semibold">{s.errors.length} tin gặp lỗi khi xử lý; các tin khác vẫn chạy tiếp.</p>
          <ul className="mt-1 max-h-32 space-y-0.5 overflow-y-auto font-mono text-xs">
            {s.errors.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

/** Vai trò tập và kênh gốc mô phỏng (FR-011, AC-F04-05): nói trước khi phát, để số trên màn không bị đọc thành kết quả. */
function ScenarioFacts({ card }: { card: ScenarioCard }) {
  const span = scenarioSpan(card);
  const channels = Object.entries(card.origin_channels)
    .map(([k, n]) => `${CHANNEL_VI[k as keyof typeof CHANNEL_VI] ?? k} ${n}`)
    .join(", ");
  const rows: [string, string][] = [
    ["Vai trò tập", datasetRoleVi(card.dataset_role)],
    ["Số tin", `${card.message_count} tin ${card.synthetic ? "tổng hợp" : "chưa khai nguồn"}`],
    ["Giờ kịch bản", span ? `${fmtDateTime(card.base_time)} đến ${fmtDateTime(card.last_message_at)}` : "không đọc được"],
    ["Kênh gốc mô phỏng", channels],
  ];
  return (
    <div className="space-y-2 text-ui-sm">
      <dl aria-label="Thông tin kịch bản" className="divide-y divide-rule border-y border-rule">
        {rows.map(([k, v]) => (
          <div key={k} className="flex items-baseline justify-between gap-4 py-2">
            <dt className="shrink-0 text-ink-soft">{k}</dt>
            <dd className="text-right font-medium text-ink">{v}</dd>
          </div>
        ))}
      </dl>
      {card.warning_vi && <p className="font-medium text-review-ink">{card.warning_vi}.</p>}
      <p className="text-ink-soft">Mọi tin vào bàn trực qua kênh Phát lại, nên không tin phản hồi nào rời hệ thống.</p>
    </div>
  );
}

function SpeedPicker({ speed, onChange, card }: { speed: string; onChange: (v: string) => void; card: ScenarioCard | undefined }) {
  const span = card ? scenarioSpan(card) : null;
  const took = span ? playTime(span.end - span.start, Number(speed)) : null;
  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-medium">Tốc độ so với nhịp gốc</legend>
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex">
          {SPEEDS.map((v) => (
            <button
              key={v}
              type="button"
              aria-pressed={speed === String(v)}
              onClick={() => onChange(String(v))}
              className={cn(
                "-ml-px h-10 border border-rule-strong px-3 text-ui-sm tabular transition-colors duration-(--duration-base) first:ml-0 first:rounded-l-control last:rounded-r-control disabled:opacity-70",
                speed === String(v) ? "relative z-10 border-primary bg-select font-semibold text-ink" : "text-ink-soft hover:text-ink",
              )}
            >
              {v}×
            </button>
          ))}
        </div>
        <Input
          type="number"
          min={1}
          max={100000}
          value={speed}
          onChange={(e) => onChange(e.target.value)}
          aria-label="Tốc độ tùy chọn"
          className="h-10 w-24 rounded-control"
        />
      </div>
      {took && span && (
        <p className="text-xs text-ink-soft">
          Kịch bản dài {fmtNum((span.end - span.start) / 3_600_000, 0)} giờ, ở tốc độ này phát hết trong {took}.
        </p>
      )}
    </fieldset>
  );
}

/**
 * Mở phiên diễn tập mới (hợp đồng C4, AC-F04-24): cất chuỗi nhật ký cũ, làm trống kho, không phải khởi động lại backend.
 * Hai bước: bấm nút, rồi xác nhận trong hộp thoại (tiêu điểm nằm sẵn ở "Quay lại"). Backend trả 409 nếu đang phát.
 * Luồng SSE nhận `stream.reset` nên mọi màn hình tự tải lại.
 */
function DemoReset({ running }: { running: boolean }) {
  const identity = useIdentity();
  const health = useHealth();
  const reset = useDemoReset();
  const allowed = DEMO_RESET_ROLES.includes(identity.role);
  const h = health.data;
  const reasons = [
    !allowed &&
      `Chỉ người chỉ huy hoặc quản trị mở được phiên mới. Bạn đang là ${roleLabel(identity.role)}; đổi vai trò demo ở thanh trên.`,
    running && "Đang phát lại: bấm “Dừng hẳn” trước khi mở phiên mới.",
  ].filter((r): r is string => Boolean(r));

  return (
    <section aria-labelledby="demo-reset" className="space-y-3 border-t-2 border-p1/50 pt-5">
      <div>
        <h2 id="demo-reset" className="text-ui-md font-semibold">
          Mở phiên diễn tập mới
        </h2>
        <p className="mt-0.5 max-w-[72ch] text-ui-sm text-ink-soft">
          Xóa sự vụ, tin, phương án và hộp thư đi; đội về sẵn sàng. Nhật ký không bị xóa: chuỗi cũ được cất lại, mở
          chuỗi mới.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <ConfirmDialog
          title="Làm mới toàn bộ dữ liệu demo?"
          confirmLabel="Làm mới dữ liệu"
          confirmClassName="bg-destructive text-on-solid hover:bg-destructive/90"
          describe={describeResetError}
          onConfirm={() =>
            reset
              .mutateAsync()
              .then(() => toast.success("Đã mở phiên mới, dữ liệu demo trống", { description: "Có thể bắt đầu phát lại từ đầu." }))
          }
          trigger={
            <Button
              type="button"
              variant="outline"
              className="h-10"
              disabled={reasons.length > 0}
              aria-describedby={reasons.length > 0 ? "demo-reset-why" : undefined}
            >
              <RotateCcwIcon aria-hidden /> Làm mới dữ liệu demo
            </Button>
          }
        >
          <p>
            Sẽ xóa {h ? <strong>{h.incidents} sự vụ</strong> : "mọi sự vụ"} cùng tin, phương án và hộp thư đi đang có;{" "}
            {h ? `${h.teams} đội` : "các đội"} trở về sẵn sàng. Không hoàn tác được.
          </p>
          <p>
            Nhật ký hiện có {h ? `${h.ledger_entries} bản ghi` : "các bản ghi"} được cất nguyên vẹn để đối chiếu; chuỗi
            mới bắt đầu từ đầu. Mọi màn hình đang mở sẽ tự tải lại.
          </p>
        </ConfirmDialog>
        {reasons.length > 0 && (
          <p id="demo-reset-why" className="flex max-w-[60ch] items-start gap-1.5 text-xs text-ink-soft">
            <LockIcon className="mt-px size-3.5 shrink-0" aria-hidden />
            <span>{reasons.join(" ")}</span>
          </p>
        )}
      </div>
    </section>
  );
}
