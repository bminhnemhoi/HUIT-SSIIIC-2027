"use client";

import { cn } from "@/lib/utils";
import { TriangleAlertIcon } from "lucide-react";
import { useMemo, useState } from "react";
import { IncidentMap, type MapRoute } from "@/components/map/incident-map";
import { SimulatedLabel } from "@/components/design/labels";
import { useFloodZones, useHealth, useIncidents, useTeams } from "@/lib/api/queries";
import { useTeamCards } from "@/lib/api/queries-orders";
import { useAuth } from "@/lib/auth";
import { fmtTime } from "@/lib/format";
import { roleHint, roleLabel, useIdentity } from "@/lib/identity";
import { withdrawnCards } from "@/lib/task-card";
import { useMedia } from "@/lib/use-media";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { TEAM_MODE_VI, TEAM_STATUS_VI } from "@/lib/vocab";
import { PriorityBadge } from "./marks";
import { TeamCard } from "./team-card";

const ACTIVE = ["ASSIGNED", "EN_ROUTE"];

/**
 * Hiện trường (F15, mô phỏng GĐ0): đội trưởng xem nhiệm vụ được giao và báo trạng thái. Thiết kế cho điện thoại.
 * Có đăng nhập thì đội trưởng chỉ thấy đội của tài khoản mình (phần của Hiếu Nguyễn); `initialTeam` (`/doi?team=`) chỉ có nghĩa
 * với người được chọn đội.
 */
export function FieldView({ initialTeam = "" }: { initialTeam?: string }) {
  const teams = useTeams();
  const incidents = useIncidents();
  const health = useHealth();
  const identity = useIdentity();
  const { session } = useAuth();
  const bound = session?.identity.role === "doi_truong";
  const [selection, setTeamId] = useState(initialTeam);
  const teamId = bound ? (session.teamId ?? "") : selection;

  const all = teams.data ?? [];
  const list = bound ? all.filter((t) => t.team_id === teamId) : all;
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
  const cards = useTeamCards(teamId);
  // Chưa đọc được thì phải nói là chưa đọc được: "chưa có nhiệm vụ" làm đội có lệnh ở lại căn cứ.
  const unread = incidents.data ? null : incidents.isError ? "loi" : "dang_tai";
  const cardOf = new Map((cards.data ?? []).filter((c) => c.status === "hieu_luc").map((c) => [c.incident_id, c]));
  const withdrawn = withdrawnCards(cards.data ?? []);
  const nameOf = (id: string) => {
    const t = all.find((x) => x.team_id === id);
    return t ? shortName(t.name) : id;
  };
  const canAct = identity.role === "doi_truong" || identity.role === "chi_huy";
  const flood = useFloodZones();
  const narrow = useMedia(NARROW_QUERY);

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
    <>
      <div className={cn("fixed z-0", narrow ? "inset-x-0 top-11 bottom-13" : "inset-y-0 right-0 left-14")}>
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
          inset={narrow ? undefined : { top: 0, right: 0, bottom: 40, left: 348 }}
          deskControls
        />
      </div>
      <div className={cn(DOCK_RIGHT, narrow ? "left-0" : DOCK_RIGHT_WIDE)}>
        <StatusCluster strip />
      </div>
      <div className={cn(DOCK_LEFT, narrow ? cn(DOCK_SHEET, "max-h-[62dvh]") : DOCK_LEFT_WIDE)}>
        <div className="min-h-0 overflow-y-auto overscroll-contain">
          <header className="px-5 pt-4 pb-3">
            <h1 className="font-display text-ui-xl leading-tight [text-wrap:balance]">
              {team && unread ? (
                <>
                  Nhiệm vụ <em className="text-primary">{unread === "loi" ? "chưa đọc được" : "đang tải"}</em>
                </>
              ) : team ? (
                <>
                  {tasks.length} nhiệm vụ <em className="text-primary">{tasks.length ? "đang chờ đội" : "lúc này"}</em>
                </>
              ) : (
                <>
                  Bạn thuộc <em className="text-primary">đội nào?</em>
                </>
              )}
            </h1>
            {list.some((t) => /TỔNG HỢP|mô phỏng/i.test(t.name)) && <SimulatedLabel className="mt-2">đội mô phỏng</SimulatedLabel>}
          </header>

          <div role="radiogroup" aria-label="Đội của bạn" className="flex gap-1.5 overflow-x-auto border-y border-rule px-4 py-2">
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
                    "flex h-9 shrink-0 items-center gap-2 rounded-full border px-3.5 text-ui-sm whitespace-nowrap transition-colors duration-(--duration-base)",
                    on ? "border-primary/50 bg-select font-semibold text-primary" : "border-rule text-ink hover:bg-secondary",
                  )}
                >
                  {shortName(t.name)}
                  {withTasks.has(t.team_id) && <span className="size-1.5 rounded-full bg-p1" aria-label="có nhiệm vụ" />}
                </button>
              );
            })}
          </div>

          {bound && !team && teams.data && (
            <p role="alert" className="px-5 pt-3 text-ui-sm font-medium">
              Tài khoản này chưa gắn với đội nào. Nhờ quản trị viên gắn đội, trong lúc đó gọi bàn trực để nhận lệnh.
            </p>
          )}
          {team && (
            <p className="px-5 pt-3 text-ui-sm text-ink-soft">
              {TEAM_MODE_VI[team.mode]}, chở {team.capacity} người · <span className="text-ink">{TEAM_STATUS_VI[team.status]}</span>
            </p>
          )}

          {team && withdrawn.length > 0 && (
            <section aria-label="Lệnh đã thu hồi" role="alert" className="mx-5 mt-3 rounded-control border border-rule-strong bg-secondary px-3 py-3 text-ui-sm">
              <h2 className="flex items-start gap-2 font-semibold">
                <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
                Dừng lại, lệnh này không còn hiệu lực
              </h2>
              <ul className="mt-1">
                {withdrawn.map((c) => (
                  <li key={c.card_id}>
                    <span className="font-mono">{c.ticket_code}</span>: {c.revoked_reason}, lúc {fmtTime(c.updated_at)}
                  </li>
                ))}
              </ul>
              <p className="mt-1 text-ink-soft">Chưa rõ thì gọi bàn trực trước khi đi.</p>
            </section>
          )}

          {team && tasks.length === 0 && cards.isError && !cards.data && (
            <p role="alert" className="flex items-start gap-2 px-5 pt-3 text-ui-sm font-medium">
              <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
              Chưa đọc được lệnh đã thu hồi, gọi bàn trực trước khi đi.
            </p>
          )}

          {unread === "loi" && (
            <div role="alert" className="px-5 py-4">
              <p className="text-ui-base font-semibold">
                {team ? "Chưa đọc được nhiệm vụ của đội. Gọi bàn trực." : "Chưa đọc được nhiệm vụ của các đội"}
              </p>
              <p className="mt-1 text-ui-sm text-ink-soft">Đội có thể đang có lệnh. Màn hình tự đọc lại khi có mạng.</p>
            </div>
          )}
          {unread === "dang_tai" && (
            <p role="status" className="px-5 py-4 text-ui-sm text-ink-soft">
              Đang tải nhiệm vụ…
            </p>
          )}

          {!unread && (!team || tasks.length + helping.length === 0) && (
            <div className="px-5 py-4">
              <p className="text-ui-base font-semibold">
                {team ? "Đội chưa có nhiệm vụ" : withTasks.size > 0 ? `${withTasks.size} đội đang có nhiệm vụ` : "Chưa đội nào có nhiệm vụ"}
              </p>
              <p className="mt-1 text-ui-sm text-ink-soft">
                Nhiệm vụ hiện ở đây sau khi chỉ huy duyệt lệnh ở màn Điều động. Chấm đỏ là đội đang có việc.
              </p>
            </div>
          )}

          <ul className="mt-3">
            {tasks.map((i) => (
              <li key={i.incident_id}>
                <TeamCard
                  inc={i}
                  card={cardOf.get(i.incident_id) ?? null}
                  cardError={cards.error}
                  teamId={teamId}
                  teamName={nameOf}
                  now={health.data?.now}
                  canCheck={identity.role === "doi_truong"}
                />
              </li>
            ))}
          </ul>

          {helping.length > 0 && (
            <section aria-label="Đi hỗ trợ đội khác" className="border-t border-rule px-5 py-4">
              <h2 className="text-ui-md font-semibold">Đi hỗ trợ · {helping.length}</h2>
              <ul className="mt-2 divide-y divide-rule">
                {helping.map((i) => (
                  <li key={i.incident_id} className="py-2.5 text-ui-sm">
                    <p className="flex items-center gap-2 font-semibold">
                      <PriorityBadge priority={i.priority} />
                      <span className="font-mono">{i.ticket_code}</span>
                      <span className="truncate text-ink-soft">{i.location.commune ?? ""}</span>
                    </p>
                    <p className="mt-1 text-ink-soft">
                      {i.people_count != null ? `${i.people_count} người` : "chưa rõ số người"} · đội chính{" "}
                      <span className="text-ink">{i.assigned_team_id ? nameOf(i.assigned_team_id) : "chưa rõ"}</span>
                    </p>
                    <p className="mt-1 text-xs text-ink-soft">
                      Tiến độ (Nhận, Đã an toàn) do đội chính báo. Đội rảnh lại khi đội chính báo xong.
                    </p>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {team && !canAct && (
            <p className="px-5 pb-4 text-xs text-ink-soft">
              Bạn đang là {roleLabel(identity.role)}: chỉ đội trưởng hoặc chỉ huy báo được trạng thái. {roleHint()}
            </p>
          )}
        </div>
      </div>
    </>
  );
}

/** Tên đội ngắn: bỏ "(TỔNG HỢP)" và chữ "mô phỏng …". */
function shortName(name: string): string {
  return name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
}
