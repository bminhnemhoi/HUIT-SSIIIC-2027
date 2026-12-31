"use client";

/**
 * Sa bàn nước dâng (F40): kéo thanh mực nước, thấy vùng ngập ước tính và những hộ nằm trong đó. Con số tính ngay ở trình duyệt
 * bằng cùng quy tắc với máy chủ; bản đồ chỉ để nhìn, tắt bản đồ thì thanh và bảng số vẫn đủ.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { ErrorNotice } from "@/components/console/error-notice";
import { MAP_COLORS } from "@/components/map/geo";
import { DOCK_LEFT, NARROW_QUERY } from "@/components/shell/console-shell";
import { TOKENS } from "@/design/tokens";
import { useSandboxCurves, useSandboxHomes, useSandboxMeta } from "@/lib/api/queries-sandbox";
import { indexHomes, numbersAt } from "@/lib/sandbox";
import { useMedia } from "@/lib/use-media";
import { cn } from "@/lib/utils";
import { DEPTH_VI } from "@/lib/vocab";
import { probeFps, SLOW_FPS } from "./fps-probe";
import { HomeCard, HomesList } from "./homes-list";
import { DEPTH_STEPS } from "./map-style";
import { NumbersPanel, SourceNote } from "./numbers-panel";
import { useRenderMode } from "./render-mode";
import { SandboxMap } from "./sandbox-map";
import { StageSlider } from "./stage-slider";
import { WatchPanel } from "./watch-panel";

const PANEL_PX = 348;
const EXAGGERATIONS = [1, 2, 3] as const;
const SEGMENT =
  "min-h-10 min-w-10 rounded-control px-3 text-ui-sm font-semibold text-ink-soft tabular transition-colors hover:bg-secondary aria-pressed:bg-secondary aria-pressed:text-ink max-[860px]:min-h-11 max-[860px]:min-w-11";

function Legend() {
  return (
    <ul aria-label="Chú giải" className="grid gap-1 text-ui-xs text-ink-soft">
      {DEPTH_STEPS.map((s) => (
        <li key={s.code} className="flex items-center gap-2">
          {/* Lót màu đất của bản đồ dưới màu nước trong, để ô màu giống hệt trên cảnh ở cả hai giao diện */}
          <span className="h-3 w-5 overflow-hidden rounded-sm" style={{ background: TOKENS.dark["map-base-minor"] }} aria-hidden>
            <span className="block size-full" style={{ background: s.color, opacity: s.alpha }} />
          </span>
          {DEPTH_VI[s.code]}
        </li>
      ))}
      <li className="flex items-center gap-2">
        <span className="mx-1 size-3 rounded-full border-2" style={{ borderColor: MAP_COLORS.CHO_NGUOI_DUYET }} aria-hidden />
        hộ chưa rõ tình trạng
      </li>
      <li className="flex items-center gap-2">
        <span className="mx-1 size-3 rounded-full border-2" style={{ borderColor: MAP_COLORS.P1 }} aria-hidden />
        có thể ngập tới mái
      </li>
      <li className="flex items-center gap-2">
        <span className="mx-1.5 size-2 rounded-full bg-ink-soft" aria-hidden />
        chưa ngập ở mực này
      </li>
    </ul>
  );
}

export function SandboxView() {
  const meta = useSandboxMeta();
  const homes = useSandboxHomes();
  const curves = useSandboxCurves(meta.data);
  const { mode, choose, fail, phone, reduced, decided } = useRenderMode();
  const narrow = useMedia(NARROW_QUERY, false);
  const [deltaCm, setDelta] = useState(0);
  const [exaggeration, setExaggeration] = useState<number>(1);
  const [pickedId, setPicked] = useState<string | null>(null);
  const [focus, setFocus] = useState<{ id: string; key: number } | null>(null);
  const [ready, setReady] = useState(false);
  const [slowFps, setSlowFps] = useState<number | null>(null);

  const list = useMemo(() => homes.data?.features.map((f) => f.properties) ?? [], [homes.data]);
  const index = useMemo(() => indexHomes(list), [list]);
  const numbers = meta.data && curves.data && homes.data ? numbersAt(meta.data, curves.data, index, deltaCm) : null;
  const picked = pickedId === null ? undefined : list.find((h) => h.household_id === pickedId);
  const onReady = useCallback(() => setReady(true), []);

  // Năm giây đầu ở 3D mà giật thì đề nghị 2D, không tự ép; đã chọn trên máy này rồi thì thôi hỏi (AC-F40-27).
  useEffect(() => {
    if (!ready || mode !== "3d" || decided) return;
    return probeFps((fps) => {
      if (fps < SLOW_FPS) setSlowFps(fps);
    });
  }, [ready, mode, decided]);

  const pickMode = (next: "3d" | "2d") => {
    setSlowFps(null);
    choose(next);
  };
  const error = meta.error ?? curves.error ?? homes.error;

  return (
    <div className={cn("fixed inset-x-0 bg-background", narrow ? "top-11 bottom-13 flex flex-col" : "inset-y-0 left-14")}>
      <section
        aria-label="Sa bàn nước dâng"
        style={narrow ? undefined : { width: PANEL_PX }}
        className={cn(
          "gap-4 overflow-y-auto overscroll-contain p-4",
          narrow
            ? cn("flex shrink-0 flex-col border-b border-rule bg-panel", mode === "none" ? "max-h-full" : "max-h-[62%]")
            : cn(DOCK_LEFT, "top-0 left-14 max-h-dvh rounded-br-frame border-r border-b"),
        )}
      >
        <h1 className="font-display text-ui-xl leading-tight text-ink">Sa bàn nước dâng</h1>
        {numbers && meta.data ? (
          <>
            <StageSlider
              deltaCm={deltaCm}
              range={meta.data.delta_range_cm}
              step={meta.data.step_cm}
              baseline={meta.data.baseline}
              households={numbers.households}
              onChange={setDelta}
            />
            {picked && (
              <HomeCard
                home={picked}
                stageCm={numbers.stage_abs_cm}
                roofDepthCm={meta.data.roof_risk_depth_cm}
                onLocate={mode === "none" ? undefined : () => setFocus({ id: picked.household_id, key: (focus?.key ?? 0) + 1 })}
                onClose={() => setPicked(null)}
              />
            )}
            <NumbersPanel numbers={numbers} meta={meta.data} />
            <WatchPanel deltaCm={deltaCm} />
            <HomesList homes={list} stageCm={numbers.stage_abs_cm} pickedId={pickedId} onPick={setPicked} />
            <SourceNote meta={meta.data} />
          </>
        ) : error ? (
          <ErrorNotice error={error} />
        ) : (
          <p role="status" className="text-ui-sm text-ink-soft">
            Đang đọc dữ liệu sa bàn…
          </p>
        )}
      </section>

      <div className={cn(narrow ? "relative min-h-0 flex-auto" : "absolute inset-0")}>
        {mode === "none" ? (
          <p role="status" className={cn("absolute inset-0 grid place-items-center p-6 text-center text-ui-base text-ink-soft", !narrow && "pl-96")}>
            Máy này không vẽ được bản đồ; các con số vẫn đúng.
          </p>
        ) : (
          mode &&
          numbers &&
          meta.data &&
          homes.data && (
            <SandboxMap
              meta={meta.data}
              homes={homes.data}
              stageCm={numbers.stage_abs_cm}
              mode={mode}
              exaggeration={exaggeration}
              pickedId={pickedId}
              focus={focus}
              onPick={setPicked}
              onReady={onReady}
              onFail={fail}
              reduced={reduced}
              insetLeft={narrow ? 0 : PANEL_PX}
            />
          )
        )}

        {ready && mode !== "none" && (
          <div className="absolute top-14 right-4 z-10 flex flex-col items-end gap-2 max-[860px]:top-2 max-[860px]:right-2">
            {!phone && (
              <div className="flex gap-1 rounded-control bg-panel p-1 shadow-float" role="group" aria-label="Bản vẽ">
                {(["3d", "2d"] as const).map((m) => (
                  <button key={m} type="button" aria-pressed={mode === m} onClick={() => pickMode(m)} className={SEGMENT}>
                    {m === "3d" ? "3D" : "2D"}
                  </button>
                ))}
              </div>
            )}
            {mode === "3d" && (
              <div className="flex items-center gap-1 rounded-control bg-panel p-1 shadow-float" role="group" aria-label="Phóng đại độ cao">
                {EXAGGERATIONS.map((x) => (
                  <button key={x} type="button" aria-pressed={exaggeration === x} aria-label={`Độ cao nhân ${x}`} onClick={() => setExaggeration(x)} className={SEGMENT}>
                    ×{x}
                  </button>
                ))}
              </div>
            )}
            {mode === "3d" && exaggeration !== 1 && (
              <p role="status" className="rounded-control bg-panel px-3 py-2 text-ui-sm font-semibold text-ink shadow-float">
                Độ cao phóng đại ×{exaggeration}
              </p>
            )}
            {!narrow && (
              <div className="rounded-control bg-panel px-3 py-2 shadow-float">
                <Legend />
              </div>
            )}
          </div>
        )}

        {slowFps !== null && mode === "3d" && (
          <div role="status" className="absolute inset-x-4 bottom-12 z-10 mx-auto flex w-fit flex-wrap items-center gap-3 rounded-control bg-panel p-3 text-ui-sm text-ink shadow-float">
            Bản 3D đang chậm trên máy này (khoảng {Math.round(slowFps)} khung mỗi giây).
            <button type="button" onClick={() => pickMode("2d")} className={cn(SEGMENT, "bg-secondary text-ink")}>
              Chuyển sang 2D
            </button>
            <button type="button" onClick={() => pickMode("3d")} className={SEGMENT}>
              Giữ 3D
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
