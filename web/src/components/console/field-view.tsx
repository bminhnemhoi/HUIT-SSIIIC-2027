"use client";

import { cn } from "cn";
import { CheckCheckIcon, Loader2Icon, MapPinIcon, NavigationIcon, OctagonXIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useHealth, useIncidents, useTeamStatus, useTeams } from "@/lib/api/queries";
import type { IncidentView, TeamUpdateStatus } from "@/lib/api/types";
import { fmtDurationLong, fmtTime, minutesBetween } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { HAZARD_VI, RESOLUTION_VI, STATE_VI, TEAM_MODE_VI, TEAM_STATUS_VI, VULNERABLE_VI, WATER_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { Chip, PriorityBadge } from "./marks";

const ACTIVE = ["ASSIGNED", "EN_ROUTE"];
const ACTION_CONFIRMATION: Record<TeamUpdateStatus, string> = {
  nhan: "Đã nhận nhiệm vụ",
  da_toi: "Đã ghi giờ tới",
  da_an_toan: "Đã báo an toàn",
  khong_tiep_can: "Đã báo không tiếp cận được",
};

/** Hiện trường (F15, mô phỏng GĐ0): đội trưởng xem nhiệm vụ được giao và báo trạng thái. */
export function FieldView() {
  const teams = useTeams();
  const incidents = useIncidents();
  const health = useHealth();
  const identity = useIdentity();
  const [teamId, setTeamId] = useState<string>("");

  const list = teams.data ?? [];
  const team = list.find((t) => t.team_id === teamId) ?? null;
  const tasks = (incidents.data ?? []).filter((i) => i.assigned_team_id === teamId && ACTIVE.includes(i.state));
  const withTasks = new Set((incidents.data ?? []).filter((i) => i.assigned_team_id && ACTIVE.includes(i.state)).map((i) => i.assigned_team_id));

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-xl space-y-4 px-4 py-5">
        <header>
          <h1 className="text-lg font-semibold">Hiện trường</h1>
          <p className="text-[0.8125rem] text-ink-soft">
            Mô phỏng ứng dụng đội cứu hộ (GĐ0). Bạn đang thao tác với vai trò {roleLabel(identity.role)}; chỉ đội
            trưởng hoặc người chỉ huy được cập nhật trạng thái (đổi vai trò demo ở thanh trên).
          </p>
        </header>

        <div className="space-y-1">
          <label htmlFor="team" className="text-[0.8125rem] font-medium">
            Đội của bạn
          </label>
          <select
            id="team"
            value={teamId}
            onChange={(e) => setTeamId(e.target.value)}
            className="h-11 w-full rounded-md border border-input bg-panel px-3 text-base text-ink"
          >
            <option value="">Chọn đội…</option>
            {list.map((t) => (
              <option key={t.team_id} value={t.team_id}>
                {t.name}
                {withTasks.has(t.team_id) ? " · đang có nhiệm vụ" : ""}
              </option>
            ))}
          </select>
        </div>

        {!team && (
          <div className="rounded-md border border-dashed border-rule-strong/70 px-4 py-6 text-[0.8125rem] text-ink-soft">
            <p className="font-medium text-ink">Chọn đội để xem nhiệm vụ được giao.</p>
            <p className="mt-1">
              {withTasks.size > 0
                ? `${withTasks.size} đội đang có nhiệm vụ (đánh dấu “đang có nhiệm vụ” trong danh sách).`
                : "Chưa đội nào có nhiệm vụ. Nhiệm vụ xuất hiện sau khi người chỉ huy phê duyệt phương án ở màn Điều động."}
            </p>
          </div>
        )}

        {team && (
          <p className="text-[0.8125rem] text-ink-soft">
            {TEAM_MODE_VI[team.mode]} · chở {team.capacity} người · <span className="font-medium text-ink">{TEAM_STATUS_VI[team.status]}</span>
          </p>
        )}

        {team && tasks.length === 0 && (
          <div className="rounded-md border border-dashed border-rule-strong/70 px-4 py-6 text-[0.8125rem] text-ink-soft">
            <p className="font-medium text-ink">Đội chưa có nhiệm vụ.</p>
            <p className="mt-1">Nhiệm vụ xuất hiện ở đây sau khi người chỉ huy phê duyệt phương án điều động.</p>
          </div>
        )}

        <ul className="space-y-3">
          {tasks.map((i) => (
            <li key={i.incident_id}>
              <TaskCard inc={i} teamId={teamId} now={health.data?.now} />
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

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
  return (
    <article className="rounded-md border border-rule-strong/60 bg-panel">
      <header className="flex items-center gap-2 border-b border-rule px-4 py-3">
        <PriorityBadge priority={inc.priority} size="lg" />
        <h2 className="font-mono text-base font-semibold tracking-wide">{inc.ticket_code}</h2>
        <Chip tone={inc.state === "EN_ROUTE" ? "info" : "warn"} className="ml-auto">
          {STATE_VI[inc.state]}
        </Chip>
      </header>
      <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1.5 px-4 py-3 text-[0.9375rem]">
        <dt className="text-ink-soft">Nơi</dt>
        <dd>
          {loc.commune ?? "chưa rõ xã"}
          {loc.old_admin && <span className="block text-[0.8125rem] text-ink-soft">tên cũ: {loc.old_admin}</span>}
        </dd>
        <dt className="text-ink-soft">Tọa độ</dt>
        <dd>
          {loc.lat != null ? (
            <span className="font-mono text-[0.8125rem]">
              {loc.lat.toFixed(5)}, {loc.lon?.toFixed(5)}
            </span>
          ) : (
            "chưa có"
          )}
          <span className={cn("block text-[0.8125rem]", loc.resolution === "xa" || loc.resolution === "thon_to" ? "text-review-ink" : "text-ink-soft")}>
            {RESOLUTION_VI[loc.resolution]}
          </span>
        </dd>
        <dt className="text-ink-soft">Số người</dt>
        <dd>{inc.people_count ?? "chưa rõ"}</dd>
        <dt className="text-ink-soft">Dễ tổn thương</dt>
        <dd>{inc.vulnerable.length ? inc.vulnerable.map((v) => VULNERABLE_VI[v]).join(", ") : "không nêu"}</dd>
        <dt className="text-ink-soft">Nguy hiểm</dt>
        <dd>
          {inc.hazards.map((h) => HAZARD_VI[h]).join(", ") || "không nêu"} · {WATER_VI[inc.water_trend]}
        </dd>
        <dt className="text-ink-soft">Đã chờ</dt>
        <dd className="tabular">{fmtDurationLong(minutesBetween(inc.first_reported_at, now))}</dd>
        {inc.arrived_at && (
          <>
            <dt className="text-ink-soft">Giờ tới</dt>
            <dd className="tabular">{fmtTime(inc.arrived_at)}</dd>
          </>
        )}
      </dl>
      <div className="space-y-2 border-t border-rule px-4 py-3">
        <Input value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} placeholder="Ghi chú cho bàn trực (tùy chọn)" aria-label="Ghi chú cho bàn trực" className="h-10 text-base" />
        {inc.state === "ASSIGNED" && (
          <Button className="h-12 w-full text-base" disabled={busy} onClick={() => send("nhan")}>
            {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <NavigationIcon aria-hidden />}
            Nhận nhiệm vụ, lên đường
          </Button>
        )}
        {inc.state === "EN_ROUTE" && (
          <div className="grid gap-2 sm:grid-cols-2">
            {!inc.arrived_at && (
              <Button variant="outline" className="h-12 text-base sm:col-span-2" disabled={busy} onClick={() => send("da_toi")}>
                <MapPinIcon aria-hidden /> Đã tới
              </Button>
            )}
            <ConfirmDialog
              title={`Báo phiếu ${inc.ticket_code} đã an toàn?`}
              confirmLabel="Xác nhận đã an toàn"
              confirmClassName="bg-ok text-white hover:bg-ok/90"
              onConfirm={sendSafe}
              trigger={
                <Button className="h-12 bg-ok text-base text-white hover:bg-ok/90" disabled={busy}>
                  <CheckCheckIcon aria-hidden /> Đã an toàn
                </Button>
              }
            >
              <p>
                <span className="font-mono font-semibold">{inc.ticket_code}</span> · {loc.commune ?? "chưa rõ xã"} · {people}
                {inc.vulnerable.length > 0 && ` · ${inc.vulnerable.map((v) => VULNERABLE_VI[v]).join(", ")}`}
              </p>
              <p>
                Chỉ xác nhận khi mọi người của phiếu này đã ở nơi an toàn. Sự vụ sẽ chuyển sang “Đã an toàn” và đóng lại;
                thao tác này không hoàn tác được.
              </p>
              {note.trim() && <p className="text-ink-soft">Ghi chú gửi kèm: {note.trim()}</p>}
            </ConfirmDialog>
            <Button variant="outline" className="h-12 border-p1 text-base text-p1-ink hover:bg-p1-soft" disabled={busy} onClick={() => send("khong_tiep_can")}>
              <OctagonXIcon aria-hidden /> Không tiếp cận được
            </Button>
          </div>
        )}
        <ErrorNotice error={m.error} />
      </div>
    </article>
  );
}
