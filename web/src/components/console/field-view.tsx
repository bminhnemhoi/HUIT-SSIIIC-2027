"use client";

import { cn } from "cn";
import { CheckCheckIcon, Loader2Icon, MapPinIcon, NavigationIcon, OctagonXIcon } from "lucide-react";
import { useMemo, useState } from "react";
import { IncidentMap, type MapRoute } from "@/components/map/incident-map";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useFloodZones, useHealth, useIncidents, useTeamStatus, useTeams } from "@/lib/api/queries";
import type { IncidentView, TeamUpdateStatus } from "@/lib/api/types";
import { fmtDurationLong, fmtTime, minutesBetween } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { useMedia } from "@/lib/use-media";
import { HAZARD_VI, RESOLUTION_VI, TEAM_MODE_VI, TEAM_STATUS_VI, VULNERABLE_VI, WATER_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { PriorityBadge } from "./marks";

const ACTIVE = ["ASSIGNED", "EN_ROUTE"];
const ACTION_CONFIRMATION: Record<TeamUpdateStatus, string> = {
  nhan: "Đã nhận nhiệm vụ",
  da_toi: "Đã ghi giờ tới",
  da_an_toan: "Đã báo an toàn",
  khong_tiep_can: "Đã báo không tiếp cận được",
};

/** Hiện trường (F15, mô phỏng GĐ0): đội trưởng xem nhiệm vụ được giao và báo trạng thái. Thiết kế cho điện thoại. */
export function FieldView() {
  const teams = useTeams();
  const incidents = useIncidents();
  const health = useHealth();
  const identity = useIdentity();
  const [teamId, setTeamId] = useState<string>("");

  const list = teams.data ?? [];
  const team = list.find((t) => t.team_id === teamId) ?? null;
  const tasks = useMemo(
    () => (incidents.data ?? []).filter((i) => i.assigned_team_id === teamId && ACTIVE.includes(i.state)),
    [incidents.data, teamId],
  );
  // F14 T027: sự vụ tách cho nhiều đội. Đội hỗ trợ thấy việc mình đi cùng, nhưng tiến độ do đội chính báo.
  const helping = useMemo(
    () => (incidents.data ?? []).filter((i) => i.support_team_ids?.includes(teamId) && ACTIVE.includes(i.state)),
    [incidents.data, teamId],
  );
  const withTasks = new Set(
    (incidents.data ?? [])
      .filter((i) => ACTIVE.includes(i.state))
      .flatMap((i) => [i.assigned_team_id, ...(i.support_team_ids ?? [])])
      .filter(Boolean),
  );
  const canAct = identity.role === "doi_truong" || identity.role === "chi_huy";
  const flood = useFloodZones();
  const wide = useMedia("(min-width: 1024px)");

  const routes = useMemo<MapRoute[]>(
    () =>
      team
        ? tasks.flatMap((i) =>
            i.location.lat != null && i.location.lon != null
              ? [{ id: i.incident_id, from: [team.lon, team.lat] as [number, number], to: [i.location.lon, i.location.lat] as [number, number], on: true, focus: false }]
              : [],
          )
        : [],
    [team, tasks],
  );

  return (
    <div className="lg:grid lg:h-[calc(100dvh-88px)] lg:grid-cols-[minmax(0,28rem)_minmax(0,1fr)] lg:gap-4 lg:overflow-hidden lg:pr-4">
      {wide && (
        <div className="order-2 hidden overflow-hidden rounded-3xl border border-rule lg:block">
          <IncidentMap
            incidents={tasks}
            teams={team ? [team] : list}
            flood={flood.data}
            selectedId={null}
            onSelect={() => {}}
            pinMode={false}
            pendingPin={null}
            onPick={() => {}}
            routes={routes}
            fitTo={team ? [[team.lon, team.lat], ...routes.map((r) => r.to)] : undefined}
          />
        </div>
      )}
      <div className="mx-auto w-full max-w-[26rem] space-y-4 px-4 pt-3 pb-24 lg:overflow-y-auto lg:pt-6 lg:pb-6">
        <header>
          <p className="text-xs text-ink-soft">Thẻ nhiệm vụ</p>
          <h1 className="mt-1 font-display text-[1.75rem] leading-tight">
            {team ? (
              <>
                {tasks.length} nhiệm vụ
                <br />
                <em className="text-primary">{tasks.length ? "đang chờ đội" : "lúc này"}</em>
              </>
            ) : (
              <>
                Bạn thuộc
                <br />
                <em className="text-primary">đội nào?</em>
              </>
            )}
          </h1>
        </header>

        <div role="radiogroup" aria-label="Đội của bạn" className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
          {list.map((t) => {
            const on = t.team_id === teamId;
            return (
              <button
                key={t.team_id}
                type="button"
                role="radio"
                aria-checked={on}
                onClick={() => setTeamId(t.team_id)}
                className={cn(
                  "flex h-11 shrink-0 items-center gap-2 rounded-full border px-4 text-[0.875rem] whitespace-nowrap transition-colors duration-150",
                  on ? "border-primary bg-primary text-primary-foreground" : "chrome-surface text-ink hover:bg-secondary",
                )}
              >
                {shortName(t.name)}
                {withTasks.has(t.team_id) && (
                  <span className={cn("size-1.5 rounded-full", on ? "bg-primary-foreground" : "bg-p1")} aria-label="có nhiệm vụ" />
                )}
              </button>
            );
          })}
        </div>

        {team && (
          <p className="text-[0.8125rem] text-ink-soft">
            {TEAM_MODE_VI[team.mode]}, chở {team.capacity} người · <span className="text-ink">{TEAM_STATUS_VI[team.status]}</span>
          </p>
        )}

        {(!team || tasks.length + helping.length === 0) && (
          <div className="paper rounded-3xl px-5 py-6">
            <p className="font-display text-[1.25rem] leading-snug">
              {team ? "Đội chưa có nhiệm vụ" : withTasks.size > 0 ? `${withTasks.size} đội đang có nhiệm vụ` : "Chưa đội nào có nhiệm vụ"}
            </p>
            <p className="mt-2 text-[0.8125rem] text-ink-soft">
              Nhiệm vụ hiện ở đây sau khi chỉ huy duyệt lệnh ở màn Điều động. Chấm đỏ là đội đang có việc.
            </p>
          </div>
        )}

        <ul className="space-y-4">
          {tasks.map((i) => (
            <li key={i.incident_id}>
              <TaskCard inc={i} teamId={teamId} now={health.data?.now} />
            </li>
          ))}
        </ul>

        {helping.length > 0 && (
          <section aria-label="Đi hỗ trợ đội khác" className="space-y-2">
            <h2 className="text-[0.9375rem] font-semibold">Đi hỗ trợ · {helping.length}</h2>
            <ul className="space-y-2">
              {helping.map((i) => {
                const lead = list.find((t) => t.team_id === i.assigned_team_id);
                return (
                  <li key={i.incident_id} className="paper rounded-2xl px-4 py-3 text-[0.8125rem]">
                    <p className="flex items-center gap-2 font-semibold">
                      <PriorityBadge priority={i.priority} />
                      <span className="font-mono">{i.ticket_code}</span>
                      <span className="truncate text-ink-soft">{i.location.commune ?? ""}</span>
                    </p>
                    <p className="mt-1 text-ink-soft">
                      {i.people_count != null ? `${i.people_count} người` : "chưa rõ số người"} · đội chính{" "}
                      <span className="text-ink">{lead ? shortName(lead.name) : (i.assigned_team_id ?? "—")}</span>
                    </p>
                    <p className="mt-1 text-xs text-ink-soft">
                      Tiến độ (Nhận, Đã an toàn) do đội chính báo. Đội rảnh lại khi đội chính báo xong.
                    </p>
                  </li>
                );
              })}
            </ul>
          </section>
        )}

        {team && !canAct && (
          <p className="text-xs text-ink-soft">
            Bạn đang là {roleLabel(identity.role)}: chỉ đội trưởng hoặc chỉ huy báo được trạng thái. Đổi vai trò demo ở góc trên.
          </p>
        )}
      </div>
    </div>
  );
}

/** Tên đội ngắn: bỏ "(TỔNG HỢP)" và chữ "mô phỏng …". */
function shortName(name: string): string {
  return name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
}

const STEPS = [
  { key: "ASSIGNED", label: "Được giao" },
  { key: "EN_ROUTE", label: "Đang đi" },
  { key: "RESOLVED", label: "An toàn" },
] as const;

function TaskCard({ inc, teamId, now }: { inc: IncidentView; teamId: string; now?: string }) {
  const m = useTeamStatus();
  const [note, setNote] = useState("");
  const loc = inc.location;
  const vars = (status: TeamUpdateStatus) => ({
    teamId,
    body: { incident_id: inc.incident_id, status, note: note.trim(), client_action_id: crypto.randomUUID() },
  });
  const done = (status: TeamUpdateStatus) => {
    toast.success(ACTION_CONFIRMATION[status]);
    setNote("");
  };
  const send = (status: TeamUpdateStatus) => m.mutate(vars(status), { onSuccess: () => done(status) });
  // "Đã an toàn" đóng hẳn sự vụ (RESOLVED không có đường ra), nên phải xác nhận lại đúng phiếu trước khi gửi.
  const sendSafe = () => m.mutateAsync(vars("da_an_toan")).then(() => done("da_an_toan"));
  const busy = m.isPending;
  const people = inc.people_count != null ? `${inc.people_count} người` : "chưa rõ số người";
  const step = STEPS.findIndex((s) => s.key === inc.state);
  const vulnerable = inc.vulnerable.map((v) => VULNERABLE_VI[v]).join(", ");
  const coarse = loc.resolution === "xa" || loc.resolution === "thon_to";
  return (
    <article className="paper relative overflow-hidden rounded-3xl" aria-label={`Nhiệm vụ ${inc.ticket_code}`}>
      <div
        className="pointer-events-none absolute top-5 right-4 rotate-[-8deg] rounded-md border-2 border-double border-p1/70 px-2 py-0.5 text-center text-p1/80"
        aria-hidden
      >
        <p className="font-display text-[0.8125rem] leading-none tracking-wide">ĐÃ DUYỆT</p>
        <p className="mt-0.5 font-mono text-[0.5625rem]">chỉ huy</p>
      </div>
      <div className="px-5 pt-5">
        <p className="flex items-center gap-2 text-xs text-ink-soft">
          <PriorityBadge priority={inc.priority} />
          <span className="font-mono tracking-wide">{inc.ticket_code}</span>
        </p>
        <h2 className="mt-2 pr-20 font-display text-[1.625rem] leading-tight text-balance">{loc.commune ?? "Chưa rõ xã"}</h2>
        {loc.old_admin && <p className="mt-0.5 text-xs text-ink-soft">Tên cũ: {loc.old_admin}</p>}

        <div className="mt-4 flex items-end gap-3">
          <span className="num text-[3.5rem]">{inc.people_count ?? "?"}</span>
          <p className="pb-1.5 text-[0.875rem] leading-snug">
            {inc.people_count != null ? "người cần đưa ra" : "chưa rõ số người"}
            {vulnerable && <span className="block text-xs text-ink-soft">{vulnerable}</span>}
          </p>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-3 text-[0.8125rem]">
          <div>
            <dt className="text-xs text-ink-soft">Nguy hiểm</dt>
            <dd>
              {inc.hazards.map((h) => HAZARD_VI[h]).join(", ") || "không nêu"}
              <span className="block text-xs text-ink-soft">{WATER_VI[inc.water_trend]}</span>
            </dd>
          </div>
          <div>
            <dt className="text-xs text-ink-soft">Đã chờ</dt>
            <dd className="tabular">{fmtDurationLong(minutesBetween(inc.first_reported_at, now))}</dd>
          </div>
          {inc.arrived_at && (
            <div className="col-span-2">
              <dt className="text-xs text-ink-soft">Giờ tới</dt>
              <dd className="tabular">{fmtTime(inc.arrived_at)}</dd>
            </div>
          )}
          <div className="col-span-2">
            <dt className="text-xs text-ink-soft">Vị trí</dt>
            <dd className={cn(coarse && "text-review-ink")}>
              {loc.lat != null ? (
                <span className="font-mono text-xs">
                  {loc.lat.toFixed(5)}, {loc.lon?.toFixed(5)}
                </span>
              ) : (
                "chưa có tọa độ"
              )}
              <span className="block text-xs">{RESOLUTION_VI[loc.resolution]}</span>
            </dd>
          </div>
        </dl>
      </div>

      <div className="tear mx-5 mt-5" aria-hidden />

      <div className="space-y-3 px-5 pt-4 pb-5">
        <ol className="grid grid-cols-3 gap-1" aria-label="Tiến độ">
          {STEPS.map((s, i) => (
            <li key={s.key} className="text-center text-[0.6875rem]" aria-current={i === step ? "step" : undefined}>
              <span className={cn("mb-1.5 block h-1 rounded-full", i <= step ? "bg-primary" : "bg-rule")} aria-hidden />
              <span className={cn(i === step ? "font-semibold text-ink" : "text-ink-soft")}>{s.label}</span>
            </li>
          ))}
        </ol>
        <Input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          maxLength={300}
          placeholder="Ghi chú cho bàn trực (tùy chọn)"
          aria-label="Ghi chú cho bàn trực"
          className="h-11 text-base"
        />
        {inc.state === "ASSIGNED" && (
          <Button className="h-14 w-full rounded-full text-base" disabled={busy} onClick={() => send("nhan")}>
            {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <NavigationIcon aria-hidden />}
            Nhận nhiệm vụ, lên đường
          </Button>
        )}
        {inc.state === "EN_ROUTE" && (
          <div className="grid gap-2">
            {!inc.arrived_at && (
              <Button variant="outline" className="h-12 w-full rounded-full text-base" disabled={busy} onClick={() => send("da_toi")}>
                <MapPinIcon aria-hidden /> Đã tới
              </Button>
            )}
            <ConfirmDialog
              title={`Báo phiếu ${inc.ticket_code} đã an toàn?`}
              confirmLabel="Xác nhận đã an toàn"
              confirmClassName="bg-ok text-on-solid hover:bg-ok/90"
              onConfirm={sendSafe}
              trigger={
                <Button className="h-14 w-full rounded-full bg-ok text-base text-on-solid hover:bg-ok/90" disabled={busy}>
                  <CheckCheckIcon aria-hidden /> Mọi người đã an toàn
                </Button>
              }
            >
              <p>
                <span className="font-mono font-semibold">{inc.ticket_code}</span> · {loc.commune ?? "chưa rõ xã"} · {people}
                {vulnerable && ` · ${vulnerable}`}
              </p>
              <p>
                Chỉ xác nhận khi mọi người của phiếu này đã ở nơi an toàn. Sự vụ sẽ chuyển sang “Đã an toàn” và đóng lại;
                thao tác này không hoàn tác được.
              </p>
              {note.trim() && <p className="text-ink-soft">Ghi chú gửi kèm: {note.trim()}</p>}
            </ConfirmDialog>
            <Button
              variant="outline"
              className="h-12 w-full rounded-full border-p1/60 text-base text-p1-ink hover:bg-p1-soft"
              disabled={busy}
              onClick={() => send("khong_tiep_can")}
            >
              <OctagonXIcon aria-hidden /> Không tiếp cận được
            </Button>
          </div>
        )}
        <ErrorNotice error={m.error} />
      </div>
    </article>
  );
}
