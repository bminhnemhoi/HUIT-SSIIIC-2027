"use client";

import { cn } from "@/lib/utils";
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
      {
        onSuccess: (r) =>
          toast.success(`Bắt đầu phát ${r.scenario_id}`, { description: `${r.total} tin, tốc độ ${r.speed}×` }),
      },
    );
  };

  const clock = s?.scenario_time ? new Date(s.scenario_time) : null;
  const hhmm = clock
    ? clock.toLocaleTimeString("vi-VN", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
        timeZone: "Asia/Ho_Chi_Minh",
      })
    : "--:--";
  const day = clock
    ? clock.toLocaleDateString("vi-VN", {
        weekday: "long",
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        timeZone: "Asia/Ho_Chi_Minh",
      })
    : "chưa có giờ kịch bản";

  return (
    <div className="pb-6">
      {/* H-06: dải vàng đặc dính mép trên, không sọc. Nhãn trung thực bắt buộc (bất biến 7). */}
      <div className="flex h-9 items-center justify-center gap-3 bg-(--replay-banner-stripe) text-ui-sm font-bold tracking-wide text-replay-banner-ink">
        DIỄN TẬP · dữ liệu tổng hợp, không phải tình hình thật
      </div>

      <div className="mx-auto max-w-3xl space-y-6 px-4 pt-8">
        <section aria-labelledby="clock" className="text-center">
          <p className="flex items-center justify-center gap-2 text-xs text-ink-soft">
            <span role="status" className="inline-flex">
              {phase === "dang_phat" && <Chip tone="info">Đang phát {s?.speed ? `${s.speed}×` : ""}</Chip>}
              {phase === "chua_dung_xong" && <Chip tone="info">Chưa dừng xong: đang xử lý nốt một tin</Chip>}
              {phase === "da_dung" && <Chip tone="quiet">Đang dừng</Chip>}
            </span>
            {s?.scenario_id && <span className="font-mono">{s.scenario_id}</span>}
          </p>
          <h1 id="clock" className="sr-only">
            Giờ kịch bản
          </h1>
          <p className="num mt-4 text-[clamp(4.5rem,12vw,8rem)] tracking-tight" aria-live="off">
            {hhmm}
          </p>
          <p className="mt-2 text-ui-md text-ink-soft first-letter:uppercase">{day}</p>
        </section>

        {q.isPending && <div className="h-16 animate-pulse rounded-control bg-secondary" />}
        {s && (
          <section aria-label="Tiến độ phát lại" className="border-t border-rule pt-5">
            <div className="flex items-baseline justify-between text-ui-sm text-ink-soft tabular">
              <span>
                <span className="num text-ui-2xl text-ink">{s.sent}</span> / {s.total} tin đã phát
              </span>
              <span>{pct}%</span>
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
            {s.errors.length > 0 && (
              <ul className="mt-3 max-h-32 space-y-0.5 overflow-y-auto rounded-control bg-p1-soft px-3 py-2 font-mono text-xs text-p1-ink">
                {s.errors.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            )}
          </section>
        )}
        <ErrorNotice error={q.error} />

        <form onSubmit={submit} className="space-y-5 border-t border-rule pt-5" aria-label="Điều khiển phát lại">
          <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_9rem]">
            <div className="space-y-1.5">
              <Label htmlFor="scn">Kịch bản</Label>
              <select
                id="scn"
                value={chosen}
                onChange={(e) => setScenario(e.target.value)}
                className="h-10 w-full rounded-control border border-rule-strong bg-panel px-3 font-mono text-ui-sm text-ink"
              >
                {available.length === 0 && <option value="">Không có kịch bản trong data/scenarios</option>}
                {available.map((a) => (
                  <option key={a} value={a}>
                    {a}
                  </option>
                ))}
              </select>
            </div>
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
          </div>
          <fieldset className="space-y-2">
            <legend className="text-sm font-medium">Tốc độ so với nhịp gốc</legend>
            <div className="flex flex-wrap items-center gap-2">
              <div className="flex">
                {SPEEDS.map((v) => (
                  <button
                    key={v}
                    type="button"
                    aria-pressed={speed === String(v)}
                    onClick={() => setSpeed(String(v))}
                    className={cn(
                      "-ml-px h-10 border border-rule-strong px-4 text-ui-sm tabular transition-colors duration-(--duration-base) first:ml-0 first:rounded-l-control last:rounded-r-control",
                      speed === String(v)
                        ? "relative z-10 border-primary bg-select font-semibold text-ink"
                        : "text-ink-soft hover:text-ink",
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
                onChange={(e) => setSpeed(e.target.value)}
                aria-label="Tốc độ tùy chọn"
                className="h-10 w-28 rounded-control"
              />
            </div>
            <p className="text-xs text-ink-soft">S1 dài 36 giờ: 600× mất khoảng 3,6 phút, 2000× khoảng 65 giây.</p>
          </fieldset>
          <div className="flex flex-wrap items-center gap-3 border-t border-rule pt-4">
            <Button
              type="submit"
              className="h-10 px-5"
              disabled={!mayStart || !chosen || s?.running || start.isPending}
              aria-describedby={mayStart ? undefined : "replay-start-why"}
            >
              {start.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <PlayIcon aria-hidden />}
              Bắt đầu phát
            </Button>
            <Button
              type="button"
              variant="outline"
              className="h-10 px-5"
              disabled={!s?.running || stop.isPending}
              onClick={() => stop.mutate()}
            >
              <SquareIcon aria-hidden /> Dừng
            </Button>
            <p id="replay-start-why" className="min-w-0 flex-1 text-xs text-ink-soft">
              {!mayStart && (
                <>
                  <LockIcon className="mr-1 inline size-3.5 align-[-2px]" aria-hidden />
                  Chỉ chỉ huy hoặc quản trị bắt đầu được; bạn đang là {roleLabel(identity.role)}.{" "}
                </>
              )}
              Bàn trực phải trống mới phát lại được.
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
    !allowed &&
      `Chỉ người chỉ huy được làm mới dữ liệu demo. Bạn đang là ${roleLabel(identity.role)}; đổi vai trò demo ở thanh trên.`,
    running && "Đang phát lại: bấm “Dừng” trước khi làm mới.",
  ].filter((r): r is string => Boolean(r));

  return (
    <section aria-labelledby="demo-reset" className="space-y-3 border-t-2 border-p1/50 pt-5">
      <div>
        <h2 id="demo-reset" className="text-ui-md font-semibold">
          Làm mới dữ liệu demo
        </h2>
        <p className="mt-0.5 text-ui-sm text-ink-soft">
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
