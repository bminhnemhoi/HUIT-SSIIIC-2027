"use client";

import { cn } from "@/lib/utils";
import { CheckCheckIcon, Loader2Icon, MapPinIcon, NavigationIcon, OctagonXIcon } from "lucide-react";
import { useMemo, useState } from "react";
import { IncidentMap, type MapRoute } from "@/components/map/incident-map";
import { precisionVi } from "@/components/map/geo";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { SimulatedLabel } from "@/components/design/labels";
import { Input } from "@/components/ui/input";
import { useFloodZones, useHealth, useIncidents, useTeamStatus, useTeams } from "@/lib/api/queries";
import { activeCardFor, cardChangesVi, cardPositionVi, useTeamCards, useCardHouseholds, useMarkHouseholdChecked } from "@/lib/api/queries-field";
import { useSessionCookies } from "@/lib/api/client";
import { CardChannel } from "./card-channel";
import { CardContact } from "./card-contact";
import type { IncidentView, TeamUpdateStatus } from "@/lib/api/types";
import { fmtDurationLong, fmtTime, minutesBetween } from "@/lib/format";
import { roleLabel, useFieldSession, useIdentity } from "@/lib/identity";
import { newId } from "@/lib/new-id";
import { useMedia } from "@/lib/use-media";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { HAZARD_VI, TEAM_MODE_VI, TEAM_STATUS_VI, VULNERABLE_VI, WATER_VI } from "@/lib/vocab";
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
export function FieldView({ initialTeam = "" }: { initialTeam?: string }) {
  const teams = useTeams();
  const incidents = useIncidents();
  const health = useHealth();
  const identity = useIdentity();
  const session = useFieldSession();
  const actor = useSessionCookies ? (session.isSuccess ? session.data : null) : identity;
  const [selection, setTeamId] = useState(initialTeam);
  const teamId = useSessionCookies && actor?.role === "doi_truong" ? session.data?.team_id ?? "" : selection;

  const list = (teams.data ?? []).filter((team) => actor && (
    !useSessionCookies || actor.role !== "doi_truong" || team.team_id === teamId
  ));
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
  const canAct = actor?.role === "doi_truong" || actor?.role === "chi_huy";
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
              {team ? (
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

          {team && (
            <p className="px-5 pt-3 text-ui-sm text-ink-soft">
              {TEAM_MODE_VI[team.mode]}, chở {team.capacity} người · <span className="text-ink">{TEAM_STATUS_VI[team.status]}</span>
            </p>
          )}

          {(!team || tasks.length + helping.length === 0) && (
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
                <TaskCard inc={i} teamId={teamId} now={health.data?.now} canAct={canAct} canCheck={actor?.role === "doi_truong"} />
              </li>
            ))}
          </ul>

          {helping.length > 0 && (
            <section aria-label="Đi hỗ trợ đội khác" className="border-t border-rule px-5 py-4">
              <h2 className="text-ui-md font-semibold">Đi hỗ trợ · {helping.length}</h2>
              <ul className="mt-2 divide-y divide-rule">
                {helping.map((i) => {
                  const lead = list.find((t) => t.team_id === i.assigned_team_id);
                  return (
                    <li key={i.incident_id} className="py-2.5 text-ui-sm">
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
            <p className="px-5 pb-4 text-xs text-ink-soft">
              {actor && <>Bạn đang là {roleLabel(actor.role)}. </>}Chỉ đội trưởng hoặc chỉ huy báo được trạng thái.
              {!useSessionCookies && " Đổi vai trò demo ở góc trên."}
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

const STEPS = [
  { key: "ASSIGNED", label: "Được giao" },
  { key: "EN_ROUTE", label: "Đang đi" },
  { key: "RESOLVED", label: "An toàn" },
] as const;

/** Tình trạng hộ trong sổ hộ F38; chỉ hiện khi đã có câu tiếng Việt, không hiện mã kỹ thuật. */
const HOUSEHOLD_STATE_VI: Record<string, string> = {
  can_ho_tro: "cần hỗ trợ",
  mat_lien_lac: "mất liên lạc",
  da_so_tan: "đã sơ tán",
  o_lai_an_toan: "ở lại an toàn",
  chua_ro: "chưa rõ tình trạng",
  da_kiem_tra: "đã kiểm tra",
};

function Households({ cardId, teamId }: { cardId: string; teamId: string }) {
  const list = useCardHouseholds(cardId, teamId);
  const mark = useMarkHouseholdChecked();
  const [marking, setMarking] = useState<string | null>(null);
  const rows = list.data ?? [];
  const error = list.error ?? mark.error;
  const loading = list.isFetching;
  // Chưa có hộ nào và không có lỗi thì không chiếm chỗ; lỗi và danh sách có hộ thì hiện đủ ba trạng thái.
  if (!error && !loading && rows.length === 0) return null;
  return (
    <section aria-label="Hộ cần kiểm tra" className="mt-4 border-t border-rule pt-3">
      <h3 className="text-ui-sm font-semibold">Hộ cần kiểm tra</h3>
      {loading && rows.length === 0 && !error && (
        <p role="status" className="mt-1 text-xs text-ink-soft">
          Đang tải danh sách hộ…
        </p>
      )}
      {rows.length > 0 && (
        <ul className="mt-1 divide-y divide-rule">
          {rows.map((h) => (
            <li key={h.household_id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <div className="min-w-0 text-ui-sm">
                <p className="font-semibold">
                  Hộ <span className="font-mono">{h.household_id}</span>
                </p>
                <p className="text-xs text-ink-soft">
                  {h.thon}
                  {h.members != null && ` · ${h.members} người`}
                  {h.cannot_self_move && " · không tự di chuyển được"}
                </p>
                {h.plus_code && <p className="font-mono text-xs text-ink-soft">{h.plus_code}</p>}
                {HOUSEHOLD_STATE_VI[h.state] && <p className="text-xs text-ink-soft">{HOUSEHOLD_STATE_VI[h.state]}</p>}
              </div>
              {h.checked ? (
                <span className="inline-flex h-11 items-center gap-1.5 text-ui-sm font-semibold text-ok-ink">
                  <CheckCheckIcon className="size-4" aria-hidden /> Đã kiểm tra
                </span>
              ) : (
                <Button
                  variant="outline"
                  className="h-11 shrink-0 px-3 text-ui-sm"
                  disabled={marking !== null}
                  onClick={() => {
                    setMarking(h.household_id);
                    mark.mutate(
                      { cardId, householdId: h.household_id, teamId },
                      {
                        onSuccess: () => toast.success(`Đã ghi hộ ${h.household_id} đã kiểm tra`),
                        onSettled: () => setMarking(null),
                      },
                    );
                  }}
                >
                  {marking === h.household_id ? (
                    <Loader2Icon className="animate-spin" aria-hidden />
                  ) : (
                    <CheckCheckIcon aria-hidden />
                  )}
                  Đã kiểm tra
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <ErrorNotice error={error} />
    </section>
  );
}

function TaskCard({ inc, teamId, now, canAct, canCheck }: {
  inc: IncidentView; teamId: string; now?: string; canAct: boolean; canCheck: boolean;
}) {
  const m = useTeamStatus();
  const session = useFieldSession();
  const actor = useSessionCookies && session.isSuccess ? session.data : undefined;
  const cards = useTeamCards(teamId);
  const card = cards.isSuccess ? activeCardFor(cards.data, inc) : undefined;
  const changes = card && cardChangesVi(card);
  const [note, setNote] = useState("");
  const loc = inc.location;
  const vars = (status: TeamUpdateStatus) => ({
    teamId,
    body: { incident_id: inc.incident_id, status, note: note.trim(), client_action_id: newId() },
  });
  // Chỉ xóa ghi chú vừa gửi: đội trưởng có thể đã gõ câu mới trong lúc chờ máy chủ trả lời lần bấm trước.
  const done = (status: TeamUpdateStatus, sent: string) => {
    toast.success(ACTION_CONFIRMATION[status]);
    setNote((current) => (current.trim() === sent ? "" : current));
  };
  const send = (status: TeamUpdateStatus) => {
    const v = vars(status);
    // Không dùng onSuccess của mutate: "Không tiếp cận được" gỡ thẻ khỏi màn, và lời gọi đó không chạy khi thẻ đã gỡ.
    m.mutateAsync(v).then(() => done(status, v.body.note), () => undefined); // lỗi hiện qua m.error
  };
  // "Đã an toàn" đóng hẳn sự vụ (RESOLVED không có đường ra), nên phải xác nhận lại đúng phiếu trước khi gửi.
  const sendSafe = () => {
    const v = vars("da_an_toan");
    return m.mutateAsync(v).then(() => done("da_an_toan", v.body.note));
  };
  const busy = m.isPending;
  const people = inc.people_count != null ? `${inc.people_count} người` : "chưa rõ số người";
  const step = STEPS.findIndex((s) => s.key === inc.state);
  const vulnerable = inc.vulnerable.map((v) => VULNERABLE_VI[v]).join(", ");
  const coarse = loc.resolution === "xa" || loc.resolution === "thon_to";
  return (
    <article className="border-t border-rule" aria-label={`Nhiệm vụ ${inc.ticket_code}`}>
      <div className="px-5 pt-4">
        <p className="flex items-center gap-2 text-xs text-ink-soft">
          <PriorityBadge priority={inc.priority} />
          <span className="font-mono tracking-wide">{inc.ticket_code}</span>
          <span className="ml-auto">Chỉ huy đã duyệt</span>
        </p>
        {card && <div className="mt-2 space-y-1.5 text-xs">
          {card.drill && <p className="font-semibold text-review-ink">DIỄN TẬP: không phải tình hình thật</p>}
          <CardChannel card={card} />
          {changes && <p className="text-review-ink" role="status">Vừa đổi · {changes}</p>}
        </div>}
        <ErrorNotice error={cards.error} />
        <h2 className="mt-2 font-display text-ui-xl leading-tight text-balance">{loc.commune ?? "Chưa rõ xã"}</h2>
        {loc.old_admin && <p className="mt-0.5 text-xs text-ink-soft">Tên cũ: {loc.old_admin}</p>}

        <div className="mt-4 flex items-end gap-3">
          <span className="num text-[2.75rem]">{inc.people_count ?? "?"}</span>
          <p className="pb-1.5 text-ui-base leading-snug">
            {inc.people_count != null ? "người cần đưa ra" : "chưa rõ số người"}
            {vulnerable && <span className="block text-xs text-ink-soft">{vulnerable}</span>}
          </p>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-3 text-ui-sm">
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
              {card ? <span className="font-mono text-xs">{cardPositionVi(card)}</span> : loc.lat != null ? (
                <span className="font-mono text-xs">
                  {loc.lat.toFixed(5)}, {loc.lon?.toFixed(5)}
                </span>
              ) : (
                "chưa có tọa độ"
              )}
              <span className="block text-xs">{precisionVi(loc)}</span>
              {(card ? card.place_note_vi : loc.place_note_vi) && (
                <span className="mt-1 block text-ui-sm" role="note">
                  {card ? card.place_note_vi : loc.place_note_vi} Gọi bàn trực để hỏi đường.
                </span>
              )}
            </dd>
          </div>
        </dl>

        {card && (
          <dl className="mt-3 grid grid-cols-2 gap-3 text-ui-sm wrap-anywhere">
            {[
              ["Địa chỉ mới", card.address_new], ["Địa chỉ cũ", card.address_old],
              ["Vị trí người báo", card.raw_place_text], ["Plus Code", card.plus_code],
              ["Lý do ưu tiên", card.rationale_vi], ["Phương tiện", TEAM_MODE_VI[card.mode]],
              ["Tuyến", card.route_ref ?? "Chưa có tuyến"], ["Thời gian đến ước tính", `${card.eta_minutes} phút`],
              ["Người duyệt", card.approver_id], ["Giờ duyệt", fmtTime(card.approved_at)],
            ].map(([label, value]) => value && (
              <div key={label} className={value.length > 22 ? "col-span-2" : undefined}>
                <dt className="text-xs text-ink-soft">{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
            <div className="col-span-2">
              <dt className="text-xs text-ink-soft">Liên lạc</dt>
              <dd><CardContact key={JSON.stringify([card.card_id, card.version, actor?.user_id, actor?.expires_at])}
                card={card} session={actor} /></dd>
            </div>
          </dl>
        )}
        {canCheck && card && <Households cardId={card.card_id} teamId={teamId} />}
      </div>

      {canAct && <div className="mt-4 space-y-3 border-t border-rule px-5 pt-4 pb-5">
        <ol className="grid grid-cols-3 gap-1" aria-label="Tiến độ">
          {STEPS.map((s, i) => (
            <li key={s.key} className="text-center text-xs" aria-current={i === step ? "step" : undefined}>
              <span className={cn("mb-1.5 block h-1 rounded-full", i <= step ? "bg-primary" : "bg-rule")} aria-hidden />
              <span className={cn(i === step ? "font-semibold text-ink" : "text-ink-soft")}>{s.label}</span>
            </li>
          ))}
        </ol>
        <Input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          maxLength={300}
          placeholder="Ghi chú (bắt buộc khi không tiếp cận được)"
          aria-label="Ghi chú cho bàn trực"
          className="h-11 text-base"
        />
        {inc.state === "ASSIGNED" && (
          <Button className="h-12 w-full text-base" disabled={busy} onClick={() => send("nhan")}>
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
                <Button className="h-12 w-full bg-ok text-base text-on-solid hover:bg-ok/90" disabled={busy}>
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
              className="h-11 w-full border-p1/60 text-base text-p1-ink hover:bg-p1-soft"
              disabled={busy}
              onClick={() => send("khong_tiep_can")}
            >
              <OctagonXIcon aria-hidden /> Không tiếp cận được
            </Button>
          </div>
        )}
        <ErrorNotice error={m.error} />
      </div>}
    </article>
  );
}
