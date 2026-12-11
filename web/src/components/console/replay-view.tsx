"use client";

import { cn } from "cn";
import { Loader2Icon, LockIcon, PlayIcon, RotateCcwIcon, SquareIcon } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  DEMO_RESET_ROLES,
  REHEARSAL_ROLES,
  describeReplayStartError,
  describeResetError,
  replayPhase,
} from "@/lib/api/commands";
import { useDemoReset, useHealth, useReplay, useReplayStart, useReplayStop } from "@/lib/api/queries";
import { fmtFull } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { Chip } from "./marks";

const SPEEDS = [60, 600, 2000];

/** Diễn tập (F04): phát lại kịch bản tổng hợp như một kênh thật, đồng hồ hệ thống theo giờ kịch bản. */
export function ReplayView() {
  const identity = useIdentity();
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
  const mayStart = REHEARSAL_ROLES.includes(identity.role);
  // Đã nhận lệnh dừng nhưng backend còn báo đang chạy: luồng phát đang xử lý nốt một tin. Ưu tiên cờ `stopping` của
  // backend (đúng với mọi tab); `stop.isSuccess` chỉ che khoảng giữa lúc bấm và lần hỏi trạng thái kế tiếp.
  const phase = replayPhase(s?.running, stop.isSuccess || s?.stopping === true);
  const stoppedNow = s?.running === false;
  const resetStop = stop.reset;
  // Dừng hẳn rồi thì quên lần bấm "Dừng", để buổi phát sau (kể cả do tab khác bắt đầu) không hiện nhầm "chưa dừng xong".
  useEffect(() => {
    if (stoppedNow) resetStop();
  }, [stoppedNow, resetStop]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const sp = Number(speed);
    const lim = limit.trim() ? Number(limit) : null;
    if (!mayStart || !chosen || !(sp > 0)) return;
    stop.reset();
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
            <span role="status" className="inline-flex">
              {phase === "dang_phat" && <Chip tone="info">Đang phát</Chip>}
              {phase === "chua_dung_xong" && <Chip tone="info">Chưa dừng xong: đang xử lý nốt một tin</Chip>}
              {phase === "da_dung" && <Chip tone="quiet">Đang dừng</Chip>}
            </span>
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
            <legend className="text-sm font-medium">Tốc độ phát (so với nhịp gốc của kịch bản)</legend>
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
            <Button
              type="submit"
              disabled={!mayStart || !chosen || s?.running || start.isPending}
              aria-describedby={mayStart ? undefined : "replay-start-why"}
            >
              {start.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <PlayIcon aria-hidden />}
              Bắt đầu phát
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={!s?.running || stop.isPending}
              onClick={() => stop.mutate()}
            >
              <SquareIcon aria-hidden /> Dừng
            </Button>
            {!mayStart && (
              <p id="replay-start-why" className="flex max-w-[44ch] items-start gap-1.5 text-xs text-ink-soft">
                <LockIcon className="mt-px size-3.5 shrink-0" aria-hidden />
                <span>
                  Chỉ người chỉ huy hoặc quản trị được bắt đầu phát. Bạn đang là {roleLabel(identity.role)}; đổi vai trò
                  demo ở thanh trên. Vai trò nào cũng dừng được.
                </span>
              </p>
            )}
            <p className="ml-auto max-w-[44ch] text-xs text-ink-soft">
              Bàn trực phải trống mới phát lại được; nếu đã có tin (kể cả tin gửi thử ở cổng người dân), bấm “Làm mới
              dữ liệu demo” bên dưới trước.
            </p>
          </div>
          {start.error ? (
            <ErrorNotice error={start.error} describe={describeReplayStartError} />
          ) : (
            <ErrorNotice error={stop.error} />
          )}
        </form>

        <DemoReset running={Boolean(s?.running)} />
      </div>
    </div>
  );
}

/**
 * Làm mới dữ liệu demo (hợp đồng C4) để bắt đầu một lượt diễn tập sạch mà không phải khởi động lại backend.
 * Chỉ người chỉ huy; backend trả 409 nếu đang phát lại. Luồng SSE nhận `stream.reset` nên mọi màn hình tự tải lại.
 */
function DemoReset({ running }: { running: boolean }) {
  const identity = useIdentity();
  const health = useHealth();
  const reset = useDemoReset();
  const allowed = DEMO_RESET_ROLES.includes(identity.role);
  const h = health.data;
  const reasons = [
    !allowed && `Chỉ người chỉ huy được làm mới dữ liệu demo. Bạn đang là ${roleLabel(identity.role)}; đổi vai trò demo ở thanh trên.`,
    running && "Đang phát lại: bấm “Dừng” trước khi làm mới.",
  ].filter((r): r is string => Boolean(r));

  return (
    <section aria-labelledby="demo-reset" className="space-y-3 rounded-md border border-rule bg-panel px-4 py-4">
      <div>
        <h2 id="demo-reset" className="text-[0.9375rem] font-semibold">
          Làm mới dữ liệu demo
        </h2>
        <p className="mt-0.5 max-w-[70ch] text-[0.8125rem] text-ink-soft">
          Xóa khỏi bộ nhớ mọi sự vụ, tin đã nhận, phương án điều động và hộp thư đi, trả các đội về sẵn sàng. Nhật ký
          quyết định không bị sửa hay xóa: backend ghi thêm một bản ghi làm mới vào cuối chuỗi, cất tệp nhật ký đó lại
          rồi mở chuỗi băm mới.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <ConfirmDialog
          title="Làm mới toàn bộ dữ liệu demo?"
          confirmLabel="Làm mới dữ liệu"
          confirmClassName="bg-destructive text-white hover:bg-destructive/90"
          describe={describeResetError}
          onConfirm={() =>
            reset
              .mutateAsync()
              .then(() => toast.success("Đã làm mới dữ liệu demo", { description: "Có thể bắt đầu phát lại từ đầu." }))
          }
          trigger={
            <Button
              type="button"
              variant="outline"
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
