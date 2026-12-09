"use client";

import { cn } from "cn";
import { Loader2Icon, PlayIcon, SquareIcon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useReplay, useReplayStart, useReplayStop } from "@/lib/api/queries";
import { fmtFull } from "@/lib/format";
import { ErrorNotice } from "./error-notice";
import { Chip } from "./marks";

const SPEEDS = [60, 600, 2000];

/** Diễn tập (F04): phát lại kịch bản tổng hợp như một kênh thật, đồng hồ hệ thống theo giờ kịch bản. */
export function ReplayView() {
  const q = useReplay();
  const start = useReplayStart();
  const stop = useReplayStop();
  const s = q.data;
  const available = s?.available ?? [];
  const [scenario, setScenario] = useState("");
  const [speed, setSpeed] = useState("600");
  const [limit, setLimit] = useState("");
  const chosen = scenario || available[0] || "";
  const pct = s && s.total > 0 ? Math.round((s.sent / s.total) * 100) : 0;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const sp = Number(speed);
    const lim = limit.trim() ? Number(limit) : null;
    if (!chosen || !(sp > 0)) return;
    start.mutate(
      { scenario: chosen, speed: sp, limit: lim },
      { onSuccess: (r) => toast.success(`Bắt đầu phát ${r.scenario_id}`, { description: `${r.total} tin, tốc độ ${r.speed}×` }) },
    );
  };

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl space-y-5 px-5 py-5">
        <header>
          <h1 className="text-lg font-semibold">Diễn tập bằng kịch bản phát lại</h1>
          <p className="mt-0.5 max-w-[70ch] text-[0.8125rem] text-ink-soft">
            Trình phát lại bơm tin kêu cứu <strong className="text-ink">tổng hợp</strong> vào cổng tiếp nhận như một kênh thật. Trong
            lúc phát, đồng hồ hệ thống chạy theo giờ của kịch bản, nên thời gian chờ và cảnh báo quá hạn diễn ra đúng nhịp sự kiện.
          </p>
        </header>

        <section aria-labelledby="status" className="rounded-md border border-rule-strong/60 bg-panel px-4 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <h2 id="status" className="text-[0.9375rem] font-semibold">
              Trạng thái
            </h2>
            {s?.running ? <Chip tone="info">Đang phát</Chip> : <Chip tone="quiet">Đang dừng</Chip>}
            {s?.scenario_id && <span className="font-mono text-xs text-ink-soft">{s.scenario_id}</span>}
          </div>
          {q.isPending && <div className="mt-3 h-16 animate-pulse rounded-sm bg-secondary" />}
          {s && (
            <>
              <div className="mt-3">
                <div className="flex justify-between text-xs text-ink-soft tabular">
                  <span>
                    Đã phát {s.sent}/{s.total} tin
                  </span>
                  <span>{pct}%</span>
                </div>
                <div
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={s.total}
                  aria-valuenow={s.sent}
                  aria-label="Tiến độ phát lại"
                  className="mt-1 h-2.5 overflow-hidden rounded-[2px] bg-secondary ring-1 ring-rule ring-inset"
                >
                  <div className={cn("h-full bg-primary transition-[width] duration-300")} style={{ width: `${pct}%` }} />
                </div>
              </div>
              <dl className="mt-3 grid grid-cols-[9rem_1fr] gap-y-1 text-[0.8125rem]">
                <dt className="text-ink-soft">Giờ kịch bản</dt>
                <dd className="tabular">{fmtFull(s.scenario_time)}</dd>
                <dt className="text-ink-soft">Tốc độ</dt>
                <dd className="tabular">{s.speed ? `${s.speed}×` : "—"}</dd>
                <dt className="text-ink-soft">Lỗi khi tiêm tin</dt>
                <dd className="tabular">{s.errors.length}</dd>
              </dl>
              {s.errors.length > 0 && (
                <ul className="mt-2 max-h-40 space-y-0.5 overflow-y-auto rounded-sm border border-p1/30 bg-p1-soft px-3 py-2 font-mono text-xs text-p1-ink">
                  {s.errors.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              )}
            </>
          )}
          <ErrorNotice error={q.error} />
        </section>

        <form onSubmit={submit} className="space-y-4 rounded-md border border-rule bg-panel px-4 py-4" aria-labelledby="ctl">
          <h2 id="ctl" className="text-[0.9375rem] font-semibold">
            Điều khiển
          </h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="scn">Kịch bản</Label>
              <select
                id="scn"
                value={chosen}
                onChange={(e) => setScenario(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-panel px-2 text-[0.8125rem] text-ink"
              >
                {available.length === 0 && <option value="">Không có kịch bản trong data/scenarios</option>}
                {available.map((a) => (
                  <option key={a} value={a}>
                    {a}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="lim">Giới hạn số tin (để trống = tất cả)</Label>
              <Input id="lim" type="number" min={1} inputMode="numeric" value={limit} onChange={(e) => setLimit(e.target.value)} className="h-9" />
            </div>
          </div>
          <fieldset className="space-y-1">
            <legend className="text-sm font-medium">Tốc độ (lần thời gian thực)</legend>
            <div className="flex flex-wrap items-center gap-2">
              {SPEEDS.map((v) => (
                <button
                  key={v}
                  type="button"
                  aria-pressed={speed === String(v)}
                  onClick={() => setSpeed(String(v))}
                  className={cn(
                    "h-8 rounded-md border px-3 text-[0.8125rem] tabular transition-colors",
                    speed === String(v) ? "border-primary bg-select font-semibold text-primary" : "border-input bg-panel hover:bg-secondary",
                  )}
                >
                  {v}×
                </button>
              ))}
              <Input
                type="number"
                min={1}
                max={100000}
                value={speed}
                onChange={(e) => setSpeed(e.target.value)}
                aria-label="Tốc độ tùy chọn"
                className="h-8 w-28"
              />
            </div>
            <p className="text-xs text-ink-soft">
              Kịch bản S1 dài 36 giờ: ở 600× mất khoảng 3,6 phút, ở 2000× khoảng 65 giây.
            </p>
          </fieldset>
          <div className="flex flex-wrap items-center gap-2 border-t border-rule pt-3">
            <Button type="submit" disabled={!chosen || s?.running || start.isPending}>
              {start.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <PlayIcon aria-hidden />}
              Bắt đầu phát
            </Button>
            <Button type="button" variant="outline" disabled={!s?.running || stop.isPending} onClick={() => stop.mutate()}>
              <SquareIcon aria-hidden /> Dừng
            </Button>
            <p className="ml-auto max-w-[44ch] text-xs text-ink-soft">
              Phát lại lần nữa sẽ thêm tin vào kho hiện tại. Muốn bắt đầu sạch, khởi động lại backend.
            </p>
          </div>
          <ErrorNotice error={start.error ?? stop.error} />
        </form>
      </div>
    </div>
  );
}
