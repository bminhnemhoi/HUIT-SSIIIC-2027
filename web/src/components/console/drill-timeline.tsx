"use client";

import { ChevronsRightIcon, Loader2Icon } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useReplaySeek } from "@/lib/api/queries-replay";
import { describeReplayControlError, type ScenarioCard } from "@/lib/api/replay";
import type { ReplayStatus } from "@/lib/api/types";
import { fmtDateTime } from "@/lib/format";
import { SEEK_STEP_MS, hourCounts, scenarioSpan, seekPlan, type DrillStage } from "@/lib/replay-state";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./error-notice";

const HOUR = 3_600_000;
const STEPS = [1, 3, 6];
const clock = (ms: number) => fmtDateTime(new Date(ms).toISOString());

/**
 * Nhịp tin của kịch bản theo giờ và ô tua (F04 T049, AC-F04-21). Kéo thanh hay bấm mốc nhanh chỉ CHỌN mốc; bấm nút
 * "Tua tới …" mới tua, và nút nói trước bao nhiêu tin sẽ vào ngay, vì tua rồi không lùi lại được. Nơi dùng đặt `key`
 * theo lượt phát, để mốc đã chọn và lệnh tua của lượt cũ không sót sang lượt sau.
 */
export function DrillTimeline({
  card,
  status,
  stage,
  canControl,
}: {
  card: ScenarioCard;
  status: ReplayStatus | undefined;
  stage: DrillStage;
  canControl: boolean;
}) {
  const seek = useReplaySeek();
  const [wanted, setWanted] = useState<number | null>(null);
  const span = scenarioSpan(card);
  const mine = status?.scenario_id === card.scenario_id;
  const running = mine && (stage === "dang_phat" || stage === "tam_dung");
  if (!span || card.offsets_s.length === 0) return null;

  const total = mine && status ? status.total : card.offsets_s.length;
  const hours = hourCounts(card.offsets_s, total);
  const top = Math.max(...hours);
  const axisEnd = span.start + hours.length * HOUR;
  const now = mine && status?.clock_now ? Date.parse(status.clock_now) : span.start;
  const end = span.start + (card.offsets_s.slice(0, total).at(-1) ?? 0) * 1000;
  const plan = running && status ? seekPlan(card, status, now, wanted ?? now) : null;
  const picked = wanted != null && wanted > now && plan != null;
  // Đang tiêm bù các tin trước mốc: máy chủ nhận lệnh rồi mới tiêm, nên giờ kịch bản chưa tới mốc ngay.
  const seekingTo = running && seek.isSuccess && seek.variables ? Date.parse(seek.variables) : null;
  const catchingUp = seekingTo != null && now < seekingTo;
  const usable = running && canControl && plan != null && !seek.isPending && !catchingUp;
  const at = (ms: number) => ((Math.min(Math.max(ms, span.start), axisEnd) - span.start) / (axisEnd - span.start)) * 100;

  const send = () => {
    if (!usable || !plan || !picked) return;
    seek.mutate(plan.iso, { onSuccess: () => setWanted(null) });
  };

  return (
    <section aria-labelledby="drill-seek" className="space-y-3 border-t border-rule pt-5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 id="drill-seek" className="text-ui-md font-semibold">
          Tua tới giờ kịch bản
        </h2>
        <p className="text-ui-sm text-ink-soft">Mỗi cột là số tin trong một giờ, nhiều nhất {top} tin.</p>
      </div>

      <div className="px-2">
        <div className="relative h-14" aria-hidden>
          <svg viewBox={`0 0 ${hours.length} ${top}`} preserveAspectRatio="none" className="absolute inset-0 size-full">
            {hours.map((n, i) => {
              const from = span.start + i * HOUR;
              const done = mine && from + HOUR <= now;
              const next = picked && !done && from < plan.target;
              return (
                <rect
                  key={i}
                  x={i + 0.1}
                  width={0.8}
                  y={top - n}
                  height={n}
                  className={cn(done ? "fill-ink-soft" : next ? "fill-primary" : "fill-rule-strong")}
                />
              );
            })}
          </svg>
          {mine && <span className="absolute inset-y-0 w-0.5 bg-ink" style={{ left: `${at(now)}%` }} />}
          {picked && <span className="absolute inset-y-0 w-0.5 bg-primary" style={{ left: `${at(plan.target)}%` }} />}
        </div>
      </div>
      <input
        type="range"
        aria-label="Chọn mốc giờ kịch bản để tua tới"
        aria-valuetext={plan ? clock(plan.target) : clock(now)}
        min={span.start}
        max={axisEnd}
        step={SEEK_STEP_MS}
        value={Math.min(plan?.target ?? now, axisEnd)}
        disabled={!usable}
        onChange={(e) => {
          seek.reset();
          setWanted(Number(e.target.value));
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.preventDefault(); // Enter trên thanh kéo không được gửi biểu mẫu "Bắt đầu phát"
        }}
        className="block h-6 w-full accent-primary disabled:opacity-50"
      />
      <div className="flex justify-between px-2 text-xs text-ink-soft tabular" aria-hidden>
        <span>{clock(span.start)}</span>
        <span>{clock(end)}</span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {STEPS.map((h) => (
          <Button
            key={h}
            type="button"
            variant="outline"
            className="h-10"
            disabled={!usable || now + h * HOUR > end}
            onClick={() => {
              seek.reset();
              setWanted(now + h * HOUR);
            }}
          >
            Thêm {h} giờ
          </Button>
        ))}
        <Button type="button" variant="outline" className="h-10 px-4 font-semibold" disabled={!usable || !picked} onClick={send}>
          {seek.isPending || catchingUp ? <Loader2Icon className="animate-spin" aria-hidden /> : <ChevronsRightIcon aria-hidden />}
          {picked ? `Tua tới ${clock(plan.target)}` : "Tua tới mốc đã chọn"}
        </Button>
      </div>
      <p role="status" className="text-ui-sm text-ink-soft">
        {catchingUp
          ? `Đang tua tới ${clock(seekingTo)}: các tin trước mốc đang vào bàn trực.`
          : picked
            ? `${plan.incoming} tin trước mốc sẽ vào bàn trực ngay.${plan.toEnd ? " Đây là hết kịch bản." : ""} Tua rồi không lùi lại được.`
            : !running
              ? "Tua được khi buổi đang phát hoặc đang tạm dừng."
              : !plan
                ? "Đã tới tin cuối của lượt này, không còn gì để tua."
                : stage === "dang_phat"
                  ? "Nên tạm dừng trước khi chọn mốc: giờ kịch bản đang chạy nhanh."
                  : "Kéo thanh hoặc bấm mốc nhanh để chọn, rồi bấm “Tua tới”. Tua xong vẫn đang tạm dừng."}
      </p>
      <ErrorNotice error={seek.error} describe={describeReplayControlError} />
    </section>
  );
}
