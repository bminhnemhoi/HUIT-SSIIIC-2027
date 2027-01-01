"use client";

import { Loader2Icon, PhoneIcon, TriangleAlertIcon } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent, type ReactNode } from "react";
import { toast } from "sonner";
import { SimulatedLabel } from "@/components/design/labels";
import { Button } from "@/components/ui/button";
import { useHealth, useIncident } from "@/lib/api/queries";
import {
  DESK_ROLES,
  RECALL_ROLES,
  useAllCards,
  useClosures,
  useIncidentLedger,
  useRecallOrder,
  useTeamContact,
} from "@/lib/api/queries-orders";
import type { IncidentView, TaskCard, Team, TeamContactResult } from "@/lib/api/types";
import { fmtTime } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import {
  CARD_NOT_REACHED_BY_DESK,
  LATE_STATUS_VI,
  blockedReports,
  channelMissed,
  drawClosureHref,
  silenceVi,
  watchRows,
  type WatchRow,
} from "@/lib/order-watch";
import { STATE_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { ReasonField } from "./incident-actions";
import { PriorityGlyph } from "./marks";
import { teamDisplayName } from "./team-swap";

/**
 * Lệnh đã giao trên màn Điều động: đội nào im lặng phải gọi, đội nào chưa nhận qua kênh nhắn tin, lệnh cũ nào đội báo
 * muộn, và nút thu hồi lệnh. Máy chỉ báo; gọi đội và thu hồi là việc của người.
 */
export function OrderWatch({ incidents, teams }: { incidents: IncidentView[]; teams: Team[] }) {
  const identity = useIdentity();
  const desk = DESK_ROLES.includes(identity.role);
  const canRecall = RECALL_ROLES.includes(identity.role);
  const now = useHealth().data?.now;
  const { cards, unread } = useAllCards(teams.map((t) => t.team_id));
  const closures = useClosures(desk);
  if (!desk) return null;
  const rows = watchRows(incidents, cards, unread);
  // Chưa đọc được lớp chặn thì chưa biết đã vẽ hay chưa: vẫn gợi ý, thừa một lời nhắc hơn là thiếu.
  const blocked = blockedReports(cards, incidents, closures.data?.features ?? []);
  if (rows.length === 0 && blocked.length === 0) return null;
  const nameOf = (id: string) => teamDisplayName(teams.find((t) => t.team_id === id), id);
  const running = rows.filter((r) => r.running).length;
  return (
    <section aria-labelledby="order-watch" className="border-t border-rule px-5 py-4">
      <h2 id="order-watch" className="text-ui-md font-semibold">
        Lệnh đã giao <span className="font-normal text-ink-soft tabular">{running}</span>
      </h2>
      <ul aria-label="Lệnh đã giao" className="divide-y divide-rule">
        {blocked.map((card) => (
          <ClosureHint key={card.card_id} card={card} team={nameOf(card.team_id)} />
        ))}
        {rows.map((row) => (
          <OrderRow key={row.incident.incident_id} row={row} now={now} nameOf={nameOf} canRecall={canRecall} />
        ))}
      </ul>
      {canRecall && rows.some((r) => r.incident.state === "EN_ROUTE") && (
        <p className="mt-2 text-xs text-ink-soft">
          Đội đã bấm Nhận thì không thu hồi được lệnh. Gọi đội; đội không tới được thì bấm “Không tiếp cận được” trên thẻ
          của đội.
        </p>
      )}
    </section>
  );
}

function Alert({ children }: { children: ReactNode }) {
  return (
    <p className="mt-1 flex items-start gap-1.5 font-medium">
      <TriangleAlertIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />
      <span>{children}</span>
    </p>
  );
}

function OrderRow({
  row: { incident: inc, card, running, unread, toCall },
  now,
  nameOf,
  canRecall,
}: {
  row: WatchRow;
  now: string | undefined;
  nameOf: (teamId: string) => string;
  canRecall: boolean;
}) {
  const [recalling, setRecalling] = useState(false);
  const ticket = inc.ticket_code ?? inc.incident_id;
  const silence = inc.team_silence;
  const support = inc.support_team_ids ?? [];
  return (
    <li className="py-3 text-ui-sm" aria-label={`Lệnh ${ticket}`}>
      <p className="flex items-center gap-2 font-semibold">
        <PriorityGlyph priority={inc.priority} size={11} />
        <Link href={`/?id=${encodeURIComponent(inc.incident_id)}`} className="min-w-0 break-words hover:underline">
          {inc.location.commune ?? "Chưa rõ xã"} <span className="font-mono text-xs font-normal">{ticket}</span>
        </Link>
      </p>
      {inc.assigned_team_id && (
        <p className="text-ink-soft">
          {nameOf(inc.assigned_team_id)}: {inc.state === "ASSIGNED" ? "chờ đội bấm Nhận" : "đội đang tới"}
        </p>
      )}
      {!running && <p className="text-ink-soft">Hiện: {STATE_VI[inc.state]}</p>}
      {silence && (
        <Alert>
          {silenceVi(silence, now)}
          {silence.check_result === "khong_lien_lac_duoc" && ` Đã gọi lúc ${fmtTime(silence.checked_at)}, không gọi được.`}
        </Alert>
      )}
      {unread && <Alert>Chưa đọc được thẻ của đội này, gọi đội để hỏi đã nhận lệnh chưa.</Alert>}
      {channelMissed(card) && (
        <Alert>
          Đội chưa nhận qua kênh nhắn tin, gọi đội để báo lệnh. {card?.channel_simulated && <SimulatedLabel>kênh mô phỏng</SimulatedLabel>}
        </Alert>
      )}
      {(inc.teams_held_off ?? []).map((id) => (
        <p key={id} className="mt-1 text-ink-soft">
          {nameOf(id)} vừa bị thu hồi lệnh, chưa được đề xuất lại cho sự vụ này tới khi liên lạc được.
        </p>
      ))}
      {Boolean(inc.late_report_count) && <LateReports incidentId={inc.incident_id} count={inc.late_report_count!} nameOf={nameOf} />}
      {toCall.map((id) => (
        <ContactButtons key={id} teamId={id} team={nameOf(id)} />
      ))}
      {canRecall && inc.state === "ASSIGNED" && inc.assigned_team_id && !recalling && (
        <Button variant="outline" className="mt-2 h-10" onClick={() => setRecalling(true)}>
          Thu hồi lệnh
        </Button>
      )}
      {recalling && inc.state === "ASSIGNED" && inc.assigned_team_id && (
        <RecallForm
          key={inc.assigned_team_id}
          incident={inc}
          teamId={inc.assigned_team_id}
          team={nameOf(inc.assigned_team_id)}
          support={support.map(nameOf)}
          onClose={() => setRecalling(false)}
        />
      )}
    </li>
  );
}

/** Bàn trực ghi kết quả cuộc gọi. Hệ thống không tự gọi: người bấm sau khi đã gọi đội bằng điện thoại hay bộ đàm. */
function ContactButtons({ teamId, team }: { teamId: string; team: string }) {
  const m = useTeamContact();
  // Ghi xong thì dòng cảnh báo mất, kéo theo thành phần này: câu xác nhận phải gắn vào lời hứa. Lỗi hiện ở `m.error`.
  const record = (result: TeamContactResult) =>
    void m.mutateAsync({ teamId, result }).then(
      () =>
        toast.success(result === "lien_lac_duoc" ? `Đã ghi: liên lạc được ${team}` : `Đã ghi: chưa gọi được ${team}`, {
          description:
            result === "lien_lac_duoc" ? "Hết cảnh báo cho đội này." : "Thử bộ đàm hoặc gọi lại; cần thì giao đội khác.",
        }),
      () => undefined,
    );
  return (
    <div role="group" aria-label={`Kết quả gọi ${team}`} className="mt-2">
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" className="h-10" disabled={m.isPending} onClick={() => record("lien_lac_duoc")}>
          {m.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <PhoneIcon aria-hidden />}
          Đã liên lạc được đội
        </Button>
        <Button variant="outline" className="h-10" disabled={m.isPending} onClick={() => record("khong_lien_lac_duoc")}>
          Chưa gọi được
        </Button>
      </div>
      <ErrorNotice error={m.error} />
    </div>
  );
}

function LateReports({ incidentId, count, nameOf }: { incidentId: string; count: number; nameOf: (id: string) => string }) {
  const [open, setOpen] = useState(false);
  const detail = useIncident(open ? incidentId : null);
  return (
    <details className="mt-1" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary className="cursor-pointer font-medium">Lệnh cũ, đội báo muộn {count} lần</summary>
      <p className="mt-1 text-ink-soft">Lệnh đã rút trước lúc đội bấm nên trạng thái sự vụ không đổi. Gọi đội để hỏi lại.</p>
      {detail.isPending && open && <p className="mt-1 text-ink-soft">Đang tải…</p>}
      <ul className="mt-1 space-y-1">
        {(detail.data?.late_reports ?? []).map((r) => (
          <li key={r.report_id}>
            {fmtTime(r.at)} {nameOf(r.team_id)} bấm “{LATE_STATUS_VI[r.status] ?? "không rõ nút"}”
            {r.note && <span className="block text-ink-soft">Đội ghi: {r.note}</span>}
          </li>
        ))}
      </ul>
      <ErrorNotice error={detail.error} />
    </details>
  );
}

/** Mẫu mở ra ở cuối khung cuộn: kéo cả nút gửi vào tầm nhìn. Hàm đứng ngoài để chỉ chạy lúc mở, không chạy mỗi lần gõ. */
function showWhole(el: HTMLElement | null) {
  el?.scrollIntoView({ block: "nearest" });
}

/** Thu hồi lệnh: lý do bắt buộc, rồi một hộp nói rõ hậu quả trước khi gửi (F01 T058). */
function RecallForm({
  incident,
  teamId,
  team,
  support,
  onClose,
}: {
  incident: IncidentView;
  teamId: string;
  team: string;
  support: string[];
  onClose: () => void;
}) {
  const m = useRecallOrder();
  const [reason, setReason] = useState("");
  const [asking, setAsking] = useState(false);
  const ticket = incident.ticket_code ?? incident.incident_id;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (reason.trim().length >= 3) setAsking(true);
  };
  const recall = async () => {
    await m.mutateAsync({ incidentId: incident.incident_id, teamId, reason: reason.trim() });
    toast.success(`Đã thu hồi lệnh ${ticket}`, {
      description:
        // Đội hỗ trợ không có thẻ riêng nên không máy nào báo cho họ dừng: chỉ còn cuộc gọi của người trực.
        (support.length > 0 ? `Gọi báo cả đội hỗ trợ dừng lại: ${support.join(", ")}. ` : "") +
        "Sự vụ về hàng chờ điều động. Đề xuất phương án để giao đội khác.",
      duration: support.length > 0 ? Infinity : undefined,
    });
    onClose();
  };
  return (
    <form ref={showWhole} onSubmit={submit} className="mt-2 space-y-2">
      <ReasonField id={`recall-${incident.incident_id}`} label="Lý do thu hồi lệnh (bắt buộc)" value={reason} onChange={setReason} />
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" className="h-10" onClick={onClose}>
          Giữ lệnh
        </Button>
        <Button type="submit" variant="outline" className="h-10" disabled={reason.trim().length < 3}>
          Thu hồi lệnh
        </Button>
      </div>
      {asking && (
        <ConfirmDialog
          open
          onOpenChange={setAsking}
          title={`Thu hồi lệnh ${ticket} của ${team}?`}
          confirmLabel="Thu hồi lệnh"
          cancelLabel="Giữ lệnh"
          tone="destructive"
          owner={roleLabel("chi_huy")}
          entered={[{ label: "Lý do", value: reason.trim() }]}
          onConfirm={recall}
        >
          <p>
            Thẻ nhiệm vụ của đội hết hiệu lực. Sự vụ giữ nguyên mức ưu tiên và về hàng chờ, chưa có đội nào đi cho tới khi bạn
            duyệt lệnh mới. Người báo nhận tin đang phân công lại.
          </p>
          {support.length > 0 && <p>Các đội đi hỗ trợ cũng được nhả: {support.join(", ")}.</p>}
          <p>Gọi báo cho đội ngay: đội có thể đang chuẩn bị xuất phát.</p>
        </ConfirmDialog>
      )}
    </form>
  );
}

/** Đội báo không tới được (F23 T028): chỉ gợi ý người trực vẽ vùng chặn. Lớp chặn không đổi cho tới khi người lưu. */
function ClosureHint({ card, team }: { card: TaskCard; team: string }) {
  const ledger = useIncidentLedger(card.incident_id);
  const [hidden, setHidden] = useState(false);
  if (hidden) return null;
  const last = (ledger.data ?? []).findLast((e) => e.action === "STATE:EN_ROUTE->BLOCKED");
  const said = typeof last?.payload.reason === "string" ? last.payload.reason : "";
  const byDesk = card.revoked_reason === CARD_NOT_REACHED_BY_DESK;
  return (
    <li className="py-3 text-ui-sm" aria-label={`Đường tới ${card.ticket_code} có thể bị chặn`}>
      <p className="font-semibold">
        {byDesk ? `Chỉ huy báo ${team} không tới được` : `${team} báo không tiếp cận được`} <span className="font-mono text-xs font-normal">{card.ticket_code}</span>
      </p>
      <p className="text-ink-soft">
        {fmtTime(card.updated_at)}
        {said && `, ${byDesk ? "chỉ huy" : "đội"} ghi: ${said}`}
      </p>
      <p className="mt-1">
        Nếu đường bị ngập hoặc sạt lở, vẽ vùng chặn quanh chỗ đó: lệnh nào cắt qua sẽ có cảnh báo. Hệ thống không tự
        thêm vùng chặn.
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button asChild variant="outline" className="h-10">
          <Link href={drawClosureHref(card)}>Mở bản đồ để vẽ vùng chặn</Link>
        </Button>
        <Button variant="ghost" className="h-10" onClick={() => setHidden(true)}>
          Bỏ qua
        </Button>
      </div>
    </li>
  );
}
