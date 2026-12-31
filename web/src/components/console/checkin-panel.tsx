"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AreaDraw, emptyDrawing, polygonArea, type AreaDrawing } from "@/components/map/area-draw";
import { Button } from "@/components/ui/button";
import { api, describeError, useSessionCookies, type Identity } from "@/lib/api/client";
import { useHouseholdMap } from "@/lib/api/queries-households";
import type { components } from "@/lib/api/schema";
import { useFieldSession, useIdentity } from "@/lib/identity";

type Round = components["schemas"]["CheckInRound"];
type Preview = components["schemas"]["CheckInPreview"];
type Draft = Pick<Round, "area" | "event_kind" | "deadline_minutes">;
type Counts = Record<"on" | "can_giup" | "da_so_tan" | "tra_loi_khac" | "chua_tra_loi" |
  "da_gui" | "chua_gui_duoc" | "cho_gui" | "da_huy", number>;
type Detail = { round: Round; status_vi: string; simulated_vi: string; counts: Counts };
type DrawProps = { drawing: AreaDrawing | null; onDraw: (draft: AreaDrawing | null) => void };

const events: Record<Round["event_kind"], string> = {
  mua_lu: "Mưa lũ", bao: "Bão", sat_lo: "Sạt lở", trieu_cuong: "Triều cường", ngap: "Ngập",
};
const inputClass = "w-full min-w-0 rounded-control border border-rule bg-panel px-2 py-2 text-ui-sm text-ink";

export function useCheckinActor(): Identity | null {
  const demo = useIdentity();
  const session = useFieldSession();
  const actor = useSessionCookies
    ? session.isSuccess ? { actorId: session.data.user_id, role: session.data.role } : null
    : demo;
  return actor?.role === "chi_huy" || actor?.role === "truc_xa" ? actor : null;
}

function Issue({ error }: { error: unknown }) {
  const message = describeError(error);
  return <p role="alert" className="text-sm text-ink">{[message.title, ...message.lines].join(". ")}</p>;
}

function Composer({ drawing, onDraw, submit, busy }: DrawProps & { submit: (draft: Draft) => void; busy: boolean }) {
  const households = useHouseholdMap(!drawing);
  const names = [...new Set(households.data?.features.map((f) => f.properties.thon).filter(Boolean))].sort();
  const [chosen, choose] = useState<string[]>([]);
  const [kind, setKind] = useState<Round["event_kind"]>("mua_lu");
  const [minutes, setMinutes] = useState<Round["deadline_minutes"]>(60);
  const area: Draft["area"] | null = drawing ? polygonArea(drawing) : chosen.length ? { kind: "thon", thon: chosen } : null;
  return (
    <fieldset className="min-w-0 space-y-3" disabled={busy}>
      <div className="grid grid-cols-2 gap-2">
        <label>Thiên tai
          <select className={inputClass} value={kind} onChange={(e) => setKind(e.target.value as Round["event_kind"])}>
            {Object.entries(events).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
        <label>Hạn trả lời
          <select className={inputClass} value={minutes} onChange={(e) => setMinutes(Number(e.target.value) as Round["deadline_minutes"])}>
            {[30, 60, 120].map((n) => <option key={n} value={n}>{n} phút</option>)}
          </select>
        </label>
      </div>
      <div className="flex flex-wrap gap-1">
        <Button size="sm" variant={drawing ? "outline" : "default"} aria-pressed={!drawing} onClick={() => onDraw(null)}>Chọn thôn</Button>
        <Button size="sm" variant={drawing ? "default" : "outline"} aria-pressed={!!drawing} onClick={() => onDraw(drawing ?? emptyDrawing)}>Vẽ trên bản đồ</Button>
      </div>
      {drawing ? <AreaDraw drawing={drawing} onChange={onDraw} /> : (
        <div className="grid max-h-44 grid-cols-2 gap-x-2 overflow-y-auto">
          {households.isError && <Issue error={households.error} />}
          {households.isSuccess && !names.length && <p className="col-span-2">Chưa có thôn trên bản đồ hộ.</p>}
          {names.map((name) => (
            <label key={name} className="flex min-h-9 items-center gap-2">
              <input type="checkbox" checked={chosen.includes(name)}
                onChange={(e) => choose(e.target.checked ? [...chosen, name] : chosen.filter((t) => t !== name))} />{name}
            </label>
          ))}
        </div>
      )}
      <Button disabled={!area} onClick={() => area && submit({ area, event_kind: kind, deadline_minutes: minutes })}>Xem trước</Button>
      <p className="text-xs text-ink-soft">Lưu nháp để kiểm tra danh sách hộ trước khi gửi.</p>
    </fieldset>
  );
}

function Breakdown({ preview }: { preview: Preview }) {
  return (
    <>
      <dl className="grid grid-cols-[1fr_auto] gap-x-2 gap-y-1 tabular">
        <dt className="font-semibold">Hộ trong vùng</dt><dd>{preview.in_area}</dd>
        <dt>Đủ điều kiện nhận</dt><dd data-testid="recipients">{preview.recipients.length}</dd>
        <dt>Dùng chung liên hệ</dt><dd>{preview.shared_contact.length}</dd>
        <dt>Không có liên hệ</dt><dd>{preview.no_contact.length}</dd>
        <dt>Đang có sự vụ mở</dt><dd>{preview.open_incident.length}</dd>
        <dt>Thuộc đợt khác</dt><dd>{preview.other_round.length}</dd>
      </dl>
      <p className="border-t border-rule pt-3">{preview.body_vi}</p>
      <p className="text-xs text-ink-soft">SMS · {preview.sms}</p>
    </>
  );
}

function Results({ counts: c }: { counts: Counts }) {
  const waiting = c.cho_gui + c.chua_gui_duoc + c.da_huy;
  const rows = [
    ["Ổn", c.on], ["Cần giúp", c.can_giup], ["Đã sơ tán", c.da_so_tan],
    ["Trả lời khác", c.tra_loi_khac], ["Chưa trả lời", c.chua_tra_loi], ["Chưa nhận tin", waiting],
  ] as const;
  return (
    <div className="space-y-2" aria-live="polite" aria-atomic="true">
      <b>{c.da_gui + waiting} hộ trong danh sách gửi</b>
      <dl className="divide-y divide-rule">
        {rows.map(([label, count]) => (
          <div key={label} className="flex items-baseline justify-between py-1.5">
            <dt>{label}</dt><dd data-testid="checkin-count" className="text-base font-semibold tabular">{count}</dd>
          </div>
        ))}
      </dl>
      <p className="text-xs text-ink-soft">Trong nhóm chưa nhận tin có {c.cho_gui} hộ chờ gửi, {c.chua_gui_duoc} hộ gửi lỗi và {c.da_huy} hộ đã hủy.</p>
    </div>
  );
}

type Summary = {
  can_giup: { household_id: string; incident_id: string | null }[];
  no_reply: string[];
  approval_hash: string;
  close_hash: string;
};

function RoundSummary({ path, actor }: { path: string; actor: Identity }) {
  const summary = useQuery({
    queryKey: ["checkins", "summary", path, actor],
    queryFn: ({ signal }) => api<Summary>(path + "/summary", { identity: actor, signal }),
    retry: false,
  });
  if (summary.isError) return <Issue error={summary.error} />;
  if (!summary.data) return <p>Đang đọc tổng kết…</p>;
  const data = summary.data;
  return (
    <section className="space-y-2 border-t border-rule pt-3 [overflow-wrap:anywhere]" aria-label="Tổng kết đợt">
      <h3 className="font-semibold">Hộ cần giúp</h3>
      {data.can_giup.length ? (
        <ul className="space-y-1">
          {data.can_giup.map((row) => (
            <li key={row.household_id}>{row.household_id} · {row.incident_id ?? "Chưa có mã sự vụ"}</li>
          ))}
        </ul>
      ) : <p>Không có hộ báo cần giúp.</p>}
      <h3 className="font-semibold">Hộ chưa trả lời</h3>
      <p>{data.no_reply.join(", ") || "Không còn hộ chờ trả lời."}</p>
      <p>Mã băm khi duyệt <code className="block text-xs">{data.approval_hash}</code></p>
      <p>Mã băm khi đóng <code className="block text-xs">{data.close_hash}</code></p>
    </section>
  );
}

function RoundActions({ detail, actor }: { detail: Detail; actor: Identity }) {
  const { round, status_vi, simulated_vi, counts } = detail;
  const [confirmation, confirm] = useState<"close" | "cancel" | null>(null);
  const [reason, setReason] = useState("");
  const cache = useQueryClient();
  const path = "/api/checkins/" + encodeURIComponent(round.round_id);
  const preview = useQuery({
    queryKey: ["checkins", "preview", round.round_id, actor],
    queryFn: ({ signal }) => api<Preview>(path + "/preview", { identity: actor, signal }),
    enabled: round.state === "nhap",
    retry: false,
  });
  const action = useMutation({
    mutationFn: (op: "approve" | "cancel" | "close" | "simulator") =>
      api<{ scheduled?: number }>(path + (op === "simulator" ? "/" : ":") + op, {
        method: "POST", identity: actor,
        body: op === "cancel" ? { reason: reason.trim() } : op === "simulator" ? { seed: 2026 } : undefined,
      }),
    onSuccess: () => confirm(null),
    onSettled: () => cache.invalidateQueries({ queryKey: ["checkins"] }),
  });
  const draft = round.state === "nhap";
  const waiting = round.state === "dang_cho";
  return (
    <div className="space-y-3">
      <div>
        <p className="font-semibold">{status_vi} · <span>{simulated_vi}</span></p>
        <p>{events[round.event_kind]} · {round.deadline_minutes} phút</p>
        <p className="text-ink-soft">{round.area.thon?.join(", ") ?? "Vùng đa giác"} · Xã {round.commune_code}</p>
      </div>
      {draft ? (
        preview.isError ? <Issue error={preview.error} /> : preview.data ? <Breakdown preview={preview.data} /> : <p>Đang tính số hộ…</p>
      ) : round.state !== "da_huy" && <Results counts={counts} />}
      {round.state === "da_dong" && <RoundSummary path={path} actor={actor} />}
      {action.isError && <Issue error={action.error} />}
      {actor.role === "chi_huy" && (
        <fieldset disabled={action.isPending} className="flex min-w-0 flex-wrap items-center gap-2">
          {confirmation ? (
            <>
              {confirmation === "cancel" ?
                <label className="w-full">Lý do hủy, bỏ qua tên và số liên lạc
                  <input className={inputClass} value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} />
                </label> : <p>Ngừng nhận phản hồi trước hạn của đợt này?</p>}
              <Button disabled={confirmation === "cancel" && reason.trim().length < 3}
                onClick={() => action.mutate(confirmation)}>{confirmation === "close" ? "Xác nhận đóng" : "Xác nhận hủy"}</Button>
              <Button variant="outline" onClick={() => confirm(null)}>Quay lại</Button>
            </>
          ) : (
            <>
              {draft && preview.isSuccess && round.simulated && (
                <Button disabled={!preview.data.recipients.length || preview.isFetching} onClick={() => action.mutate("approve")}>Duyệt và gửi</Button>
              )}
              {draft && !round.simulated && <p>Bản diễn tập chỉ cho phép duyệt kênh mô phỏng.</p>}
              {(draft || round.state === "da_duyet") && <Button variant="outline" onClick={() => confirm("cancel")}>Hủy đợt</Button>}
              {waiting && round.simulated && (action.data?.scheduled !== undefined
                ? <p role="status">Đã lên lịch mô phỏng cho {action.data.scheduled} hộ.</p>
                : <Button variant="outline" onClick={() => action.mutate("simulator")}>Giả lập trả lời</Button>)}
              {waiting && <Button variant="outline" onClick={() => confirm("close")}>Đóng sớm</Button>}
            </>
          )}
        </fieldset>
      )}
    </div>
  );
}

export function CheckinPanel({ actor, drawing, onDraw, onClose }: DrawProps & { actor: Identity; onClose: () => void }) {
  const [selected, select] = useState("");
  const [composing, compose] = useState(false);
  const cache = useQueryClient();
  const rounds = useQuery({
    queryKey: ["checkins", "rounds", actor],
    queryFn: ({ signal }) => api<Detail[]>("/api/checkins", { identity: actor, signal }),
    retry: false,
    refetchInterval: (q) => q.state.data?.some(({ round }) => ["da_duyet", "dang_cho"].includes(round.state)) ? 1000 : 5000,
  });
  const draft = useMutation({
    mutationFn: (body: Draft) => api<Round>("/api/checkins", { method: "POST", identity: actor, body }),
    onSuccess: async (row) => {
      onDraw(null);
      select(row.round_id);
      await cache.invalidateQueries({ queryKey: ["checkins"] });
      compose(false);
    },
  });
  const current = rounds.data?.find((d) => d.round.round_id === selected) ?? rounds.data?.at(-1);
  return (
    <section aria-label="Điểm danh an toàn" className="min-h-0 overflow-y-auto overscroll-contain text-ui-sm text-ink">
      <div className="sticky top-0 flex items-center justify-between border-b border-rule bg-panel px-4 py-2">
        <h2 className="text-base font-semibold">Điểm danh an toàn</h2>
        <Button size="sm" variant="ghost" onClick={onClose}>Trở lại</Button>
      </div>
      <div className="space-y-3 p-4">
        {rounds.isError && <Issue error={rounds.error} />}
        {composing ? (
          <>
            <Composer drawing={drawing} onDraw={onDraw} busy={draft.isPending} submit={draft.mutate} />
            {draft.isError && <Issue error={draft.error} />}
            <Button variant="outline" size="sm" disabled={draft.isPending} onClick={() => { onDraw(null); compose(false); }}>Bỏ soạn</Button>
          </>
        ) : (
          <>
            <Button variant="outline" onClick={() => { draft.reset(); compose(true); }}>Soạn đợt</Button>
            {rounds.isSuccess && !current && <p>Chưa có đợt điểm danh. Chọn thôn hoặc khoanh vùng để xem số hộ nhận tin.</p>}
            {current && (
              <>
                <select className={inputClass} aria-label="Đợt điểm danh" value={current.round.round_id} onChange={(e) => select(e.target.value)}>
                  {rounds.data?.slice().reverse().map(({ round, status_vi }) => (
                    <option key={round.round_id} value={round.round_id}>{status_vi} · {round.round_id}</option>
                  ))}
                </select>
                <RoundActions key={[current.round.round_id, actor.actorId, actor.role].join("-")} detail={current} actor={actor} />
              </>
            )}
          </>
        )}
      </div>
    </section>
  );
}
