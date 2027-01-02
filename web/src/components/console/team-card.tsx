"use client";

import { cn } from "@/lib/utils";
import { CheckCheckIcon, EyeIcon, Loader2Icon, MapPinIcon, NavigationIcon, OctagonXIcon, PhoneIcon } from "lucide-react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { precisionVi } from "@/components/map/geo";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { SimulatedLabel } from "@/components/design/labels";
import { Input } from "@/components/ui/input";
import { useTeamStatus } from "@/lib/api/queries";
import { useCardHouseholds, useMarkHouseholdChecked } from "@/lib/api/queries-field";
import { useRevealContact } from "@/lib/api/queries-orders";
import type { IncidentView, TaskCard, TeamUpdateStatus } from "@/lib/api/types";
import { useAuth } from "@/lib/auth";
import { fmtDurationLong, fmtTime, minutesBetween } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { newId } from "@/lib/new-id";
import { changedVi, contactAccess, reasonForTeam } from "@/lib/task-card";
import { HAZARD_VI, SENDER_VI, TEAM_MODE_VI, VULNERABLE_VI, WATER_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL } from "./incident-actions";
import { Chip, PriorityBadge } from "./marks";

const ACTION_CONFIRMATION: Record<TeamUpdateStatus, string> = {
  nhan: "Đã nhận nhiệm vụ",
  da_toi: "Đã ghi giờ tới",
  da_an_toan: "Đã báo an toàn",
  khong_tiep_can: "Đã báo không tiếp cận được",
};

const STEPS = [
  { key: "ASSIGNED", label: "Được giao" },
  { key: "EN_ROUTE", label: "Đang đi" },
  { key: "RESOLVED", label: "An toàn" },
] as const;

/** Lý do hay gặp, chạm một lần thay cho gõ chữ giữa mưa; vẫn sửa và ghi thêm được. */
const BLOCKED_REASONS = ["Nước chảy xiết, không qua được", "Cầu hoặc đường bị chặn", "Không tìm thấy nhà", "Phương tiện hỏng"];

/** Tình trạng hộ trong sổ hộ F38; chỉ hiện khi đã có câu tiếng Việt, không hiện mã kỹ thuật. */
const HOUSEHOLD_STATE_VI: Record<string, string> = {
  can_ho_tro: "cần hỗ trợ",
  mat_lien_lac: "mất liên lạc",
  da_so_tan: "đã sơ tán",
  o_lai_an_toan: "ở lại an toàn",
  chua_ro: "chưa rõ tình trạng",
  da_kiem_tra: "đã kiểm tra",
};

/**
 * Thẻ nhiệm vụ của đội trên điện thoại (F15). Thẻ của máy chủ là bản chỉ huy đã duyệt, kèm phần bàn trực vừa đổi; chưa
 * đọc được thẻ thì hiện số liệu của sự vụ và nói rõ, không để trống.
 */
export function TeamCard({
  inc,
  card,
  cardError,
  teamId,
  teamName,
  now,
  canCheck,
}: {
  inc: IncidentView;
  card: TaskCard | null;
  cardError: unknown;
  teamId: string;
  teamName: (id: string) => string;
  now?: string;
  canCheck: boolean;
}) {
  const loc = inc.location;
  const people = card ? card.people_count : inc.people_count;
  const vulnerable = (card?.vulnerable ?? inc.vulnerable).map((v) => VULNERABLE_VI[v]).join(", ");
  const hazards = (card?.hazards ?? inc.hazards).map((h) => HAZARD_VI[h]).join(", ");
  const lat = card ? card.lat : loc.lat;
  const lon = card ? card.lon : loc.lon;
  const coarse = loc.resolution === "xa" || loc.resolution === "thon_to";
  const changed = changedVi(card?.changed_fields);
  const mark = (name: string) => changed.includes(name) && <Chip tone="info">vừa đổi</Chip>;
  return (
    <article className="border-t border-rule" aria-label={`Nhiệm vụ ${inc.ticket_code}`}>
      <div className="px-5 pt-4">
        {card?.drill && (
          <p className="mb-2 rounded-control bg-ink px-3 py-2 text-ui-sm font-semibold text-background">
            DIỄN TẬP: không phải tình hình thật
          </p>
        )}
        <p className="flex items-center gap-2 text-xs text-ink-soft">
          <PriorityBadge priority={card ? card.priority : inc.priority} />
          <span className="font-mono tracking-wide">{inc.ticket_code}</span>
          <span className="ml-auto">{card ? `Chỉ huy duyệt lúc ${fmtTime(card.approved_at)}` : "Chỉ huy đã duyệt"}</span>
        </p>
        <h2 className="mt-2 font-display text-ui-xl leading-tight text-balance">{loc.commune ?? "Chưa rõ xã"}</h2>
        {changed.length > 0 && (
          <p role="status" className="mt-2 rounded-control bg-select px-3 py-2 text-ui-sm font-medium">
            Bàn trực vừa đổi: {changed.join(", ")}.
          </p>
        )}

        <div className="mt-4 flex items-end gap-3">
          <span className="num text-[2.75rem]">{people ?? "?"}</span>
          <p className="pb-1.5 text-ui-base leading-snug">
            {people != null ? "người cần đưa ra" : "chưa rõ số người"} {mark("số người")}
            <span className="block text-xs text-ink-soft">
              {vulnerable || "chưa có tin về người già, trẻ em hay người bệnh"} {mark("người cần giúp đỡ thêm")}
            </span>
          </p>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-3 text-ui-sm">
          <Field label="Vị trí" wide mark={mark("vị trí")}>
            <span className={cn(coarse && "text-review-ink")}>
              {lat != null && lon != null ? (
                <span className="font-mono">
                  {lat.toFixed(5)}, {lon.toFixed(5)}
                </span>
              ) : (
                "chưa có tọa độ"
              )}
              {(loc.resolution !== "toa_do" || loc.commune_centre) && <span className="block text-xs">{precisionVi(loc)}</span>}
            </span>
            {card?.raw_place_text && <span className="block">Lời người báo: {card.raw_place_text}</span>}
            {(card?.place_note_vi ?? loc.place_note_vi) && (
              <span className="mt-1 block" role="note">
                {card?.place_note_vi ?? loc.place_note_vi} Gọi bàn trực để hỏi đường. {mark("chỉ dẫn đường")}
              </span>
            )}
          </Field>
          {card && (
            <>
              <Field label="Plus Code" mark={mark("Plus Code")}>
                {card.plus_code ? <span className="font-mono">{card.plus_code}</span> : "chưa có Plus Code"}
              </Field>
              <Field label="Địa chỉ mới" mark={mark("địa chỉ mới")}>
                {card.address_new ?? "chưa có địa chỉ mới"}
              </Field>
            </>
          )}
          <Field label="Địa chỉ cũ" mark={mark("địa chỉ cũ")}>
            {(card ? card.address_old : loc.old_admin) ?? "chưa có địa chỉ cũ"}
          </Field>
          <Field label="Nguy hiểm" mark={mark("nguy hiểm")}>
            {hazards || "tin không nêu"}
            <span className="block text-xs text-ink-soft">{WATER_VI[inc.water_trend]}</span>
          </Field>
          {card && (
            <>
              <Field label="Phương tiện">{TEAM_MODE_VI[card.mode]}</Field>
              <Field label="Thời gian đi">
                khoảng {Math.round(card.eta_minutes)} phút
                <span className="block text-xs text-ink-soft">
                  {card.eta_outdated
                    ? "tính cho vị trí cũ, hỏi bàn trực"
                    : card.route_ref
                      ? "theo tuyến đã tính, vẫn là ước tính"
                      : "ước tính, chưa có tuyến đường cụ thể"}
                </span>
              </Field>
            </>
          )}
          <Field label="Đã chờ">{fmtDurationLong(minutesBetween(inc.first_reported_at, now))}</Field>
          {inc.arrived_at && <Field label="Giờ tới">{fmtTime(inc.arrived_at)}</Field>}
          {card && (
            <>
              <Field label="Người duyệt">{card.approver_id}</Field>
              <Field label="Vì sao xếp mức này" wide>
                {reasonForTeam(card.rationale_vi)}
              </Field>
              {(card.support_teams ?? []).length > 0 && (
                <Field label="Đi cùng" wide>
                  {card.people_carried != null && <span className="block">Đội này chở {card.people_carried} người.</span>}
                  {(card.support_teams ?? []).map(([id, n]) => (
                    <span key={id} className="block">
                      {teamName(id)}
                      {n != null && ` chở ${n} người`}
                    </span>
                  ))}
                </Field>
              )}
            </>
          )}
        </dl>

        {card ? (
          <>
            <Contact card={card} now={now} />
            <ChannelLine card={card} />
            {canCheck && <Households card={card} teamId={teamId} />}
          </>
        ) : (
          <p role="status" className="mt-4 text-ui-sm text-ink-soft">
            {cardError ? "Chưa đọc được thẻ của đội, đang hiện số liệu của sự vụ. Gọi bàn trực để hỏi đủ địa chỉ." : "Đang tải thẻ của đội…"}
          </p>
        )}
      </div>
      <Progress inc={inc} teamId={teamId} people={people} vulnerable={vulnerable} />
    </article>
  );
}

function Field({ label, wide, mark, children }: { label: string; wide?: boolean; mark?: ReactNode; children: ReactNode }) {
  return (
    <div className={cn("min-w-0", wide && "col-span-2")}>
      <dt className="flex flex-wrap items-center gap-1.5 text-xs text-ink-soft">
        {label} {mark}
      </dt>
      <dd className="break-words">{children}</dd>
    </div>
  );
}

/** Khớp `_CONTACT_VALID` của máy chủ (`service/center.py`). */
const CONTACT_MS = 5 * 60_000;

/**
 * Số của người báo (F15 T020). Số không nằm trên thẻ: bấm mới gọi máy chủ, mỗi lần xem có một dòng nhật ký, và số rời
 * màn hình khi hết hạn máy chủ cho.
 */
function Contact({ card, now }: { card: TaskCard; now?: string }) {
  const access = contactAccess(useIdentity().role, card, useAuth().phase === "signedIn");
  const reveal = useRevealContact();
  // Đồng hồ máy chủ đứng yên khi hết kịch bản phát lại hay khi mất mạng, nên máy này tự đếm thêm một hạn của mình.
  const { data, reset } = reveal;
  useEffect(() => {
    if (!data) return;
    const t = setTimeout(reset, CONTACT_MS);
    return () => clearTimeout(t);
  }, [data, reset]);
  const shown =
    reveal.data && !(now && Date.parse(now) >= Date.parse(reveal.data.valid_until)) ? reveal.data : null;
  return (
    <section aria-label="Liên lạc" className="mt-4 border-t border-rule pt-3 text-ui-sm">
      <h3 className="font-semibold">Liên lạc người báo</h3>
      {access === "khong_co_so" && (
        <p className="mt-1 text-ink-soft">Người báo không để lại số. Cần hỏi thêm thì gọi bàn trực.</p>
      )}
      {access === "qua_ban_truc" && (
        <p className="mt-1">
          <span className="font-semibold">Gọi qua bàn trực</span>
          <span className="block text-ink-soft">Số người báo chỉ hiện khi đăng nhập bằng tài khoản của đội.</span>
        </p>
      )}
      {access === "xem" &&
        (shown ? (
          <div className="mt-2">
            <div className="flex flex-wrap items-center gap-2">
              <Button asChild variant="outline" className="h-12 px-4 text-base">
                <a href={`tel:${shown.phone}`}>
                  <PhoneIcon aria-hidden /> Gọi {shown.phone}
                </a>
              </Button>
              <Button variant="ghost" className="h-12" onClick={() => reveal.reset()}>
                Ẩn số
              </Button>
            </div>
            <p className="mt-1 text-xs text-ink-soft first-letter:uppercase">
              {SENDER_VI[shown.sender_kind]}, số tự ẩn sau 5 phút.
            </p>
          </div>
        ) : (
          <div className="mt-2">
            <Button
              variant="outline"
              className="h-11"
              disabled={reveal.isPending}
              aria-describedby={`contact-${card.card_id}`}
              onClick={() => reveal.mutate(card.card_id)}
            >
              {reveal.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <EyeIcon aria-hidden />}
              Xem số
            </Button>
            <p id={`contact-${card.card_id}`} className="mt-1 text-xs text-ink-soft">
              Mỗi lần xem được ghi vào nhật ký.
            </p>
          </div>
        ))}
      <ErrorNotice error={reveal.error} />
    </section>
  );
}

/** Đội đã nhận thẻ qua kênh nhắn tin chưa (F15 T026). Chưa có kết quả gửi thì không nói gì. */
function ChannelLine({ card }: { card: TaskCard }) {
  if (card.channel_delivered == null) return null;
  return (
    <p className={cn("mt-3 flex flex-wrap items-center gap-2 text-ui-sm", card.channel_delivered ? "text-ink-soft" : "font-medium")}>
      {card.channel_delivered ? "Đội đã nhận thẻ qua kênh nhắn tin" : "Đội chưa nhận qua kênh nhắn tin"}
      {card.channel_simulated && <SimulatedLabel />}
    </p>
  );
}

/** Hộ cần kiểm tra trên thẻ (F15 T029). Đội đánh dấu từng hộ; sổ hộ ở máy chủ là nơi giữ kết quả. */
function Households({ card, teamId }: { card: TaskCard; teamId: string }) {
  const list = useCardHouseholds(card.card_id, teamId);
  const mark = useMarkHouseholdChecked();
  const rows = list.data ?? [];
  const error = list.error ?? mark.error;
  // Thẻ không có hộ nào thì không chiếm chỗ.
  if (!error && rows.length === 0) return null;
  const marking = mark.isPending ? mark.variables.householdId : null;
  return (
    <section aria-label="Hộ cần kiểm tra" className="mt-4 border-t border-rule pt-3">
      <h3 className="text-ui-sm font-semibold">
        Hộ cần kiểm tra{" "}
        {rows.length > 0 && (
          <span className="font-normal text-ink-soft tabular">
            xong {rows.filter((h) => h.checked).length}/{rows.length}
          </span>
        )}
      </h3>
      <ul className="mt-1 divide-y divide-rule">
        {rows.map((h) => (
          <li key={h.household_id} className="flex items-center justify-between gap-3 py-2">
            <div className="min-w-0 text-ui-sm">
              <p className="font-semibold">
                Hộ <span className="font-mono">{h.household_id}</span>
              </p>
              <p className="text-xs text-ink-soft">
                {[h.thon, h.members != null && `${h.members} người`, h.cannot_self_move && "có người không tự đi được"]
                  .filter(Boolean)
                  .join(", ")}
              </p>
              {h.plus_code && <p className="font-mono text-xs text-ink-soft">{h.plus_code}</p>}
              {!h.checked && HOUSEHOLD_STATE_VI[h.state] && (
                <p className="text-xs text-ink-soft">{HOUSEHOLD_STATE_VI[h.state]}</p>
              )}
            </div>
            {h.checked ? (
              <span className="inline-flex h-11 shrink-0 items-center gap-1.5 text-ui-sm font-semibold text-ok-ink">
                <CheckCheckIcon className="size-4" aria-hidden /> Đã kiểm tra
              </span>
            ) : (
              <Button
                variant="outline"
                className="h-11 shrink-0 px-3 text-ui-sm"
                aria-label={`Đã kiểm tra hộ ${h.household_id}`}
                disabled={marking !== null}
                onClick={() =>
                  mark.mutate(
                    { cardId: card.card_id, householdId: h.household_id, teamId },
                    { onSuccess: () => toast.success(`Đã ghi hộ ${h.household_id} đã kiểm tra`) },
                  )
                }
              >
                {marking === h.household_id ? <Loader2Icon className="animate-spin" aria-hidden /> : <CheckCheckIcon aria-hidden />}
                Đã kiểm tra
              </Button>
            )}
          </li>
        ))}
      </ul>
      <ErrorNotice error={error} />
    </section>
  );
}

/** Bốn nút của đội (S08): Nhận, Đã tới, Đã an toàn, Không tiếp cận được. */
function Progress({ inc, teamId, people, vulnerable }: { inc: IncidentView; teamId: string; people: number | null; vulnerable: string }) {
  const m = useTeamStatus();
  const [note, setNote] = useState("");
  const [blocked, setBlocked] = useState(false);
  const vars = (status: TeamUpdateStatus) => ({
    teamId,
    body: { incident_id: inc.incident_id, status, note: note.trim(), client_action_id: newId() },
  });
  // Chỉ xóa ghi chú vừa gửi: đội trưởng có thể đã gõ câu mới trong lúc chờ máy chủ trả lời lần bấm trước.
  const done = (status: TeamUpdateStatus, sent: string) => {
    toast.success(ACTION_CONFIRMATION[status]);
    setNote((current) => (current.trim() === sent ? "" : current));
    setBlocked(false);
  };
  // Báo xong thì thẻ rời màn hình trước khi `mutate` kịp gọi `onSuccess` (hàm đó bị bỏ khi thành phần đã gỡ), nên câu xác nhận
  // gắn vào lời hứa. Lỗi hiện ở `m.error`.
  const post = (status: TeamUpdateStatus) => {
    const v = vars(status);
    return m.mutateAsync(v).then(() => done(status, v.body.note));
  };
  const send = (status: TeamUpdateStatus) => void post(status).catch(() => undefined);
  // "Đã an toàn" đóng hẳn sự vụ (RESOLVED không có đường ra), nên phải xác nhận lại đúng phiếu trước khi gửi.
  const sendSafe = () => post("da_an_toan");
  const busy = m.isPending;
  const step = STEPS.findIndex((s) => s.key === inc.state);
  const reasonId = `blocked-${inc.incident_id}`;
  return (
    <>
      <div className="mt-4 space-y-3 border-t border-rule px-5 py-4">
        <ol className="grid grid-cols-3 gap-1" aria-label="Tiến độ">
          {STEPS.map((s, i) => (
            <li key={s.key} className="text-center text-xs" aria-current={i === step ? "step" : undefined}>
              <span className={cn("mb-1.5 block h-1 rounded-full", i <= step ? "bg-primary" : "bg-rule")} aria-hidden />
              <span className={cn(i === step ? "font-semibold text-ink" : "text-ink-soft")}>{s.label}</span>
            </li>
          ))}
        </ol>
        {inc.state === "EN_ROUTE" && blocked ? (
          <form
            aria-label="Báo không tiếp cận được"
            className="space-y-3"
            onSubmit={(e: FormEvent) => {
              e.preventDefault();
              if (note.trim() && !busy) send("khong_tiep_can");
            }}
          >
            <p className="text-ui-sm">
              Đội được nhả khỏi nhiệm vụ này và sự vụ về bàn trực để giao đội khác. Người ở đó vẫn đang chờ, nên ghi rõ vì sao
              và ở đâu.
            </p>
            <div role="group" aria-label="Lý do hay gặp" className="flex flex-wrap gap-2">
              {BLOCKED_REASONS.map((r) => (
                <Button key={r} type="button" variant="outline" className="h-11" aria-pressed={note === r} onClick={() => setNote(r)}>
                  {r}
                </Button>
              ))}
            </div>
            <div>
              <label htmlFor={reasonId} className={LABEL}>
                Lý do và chỗ bị chặn (bắt buộc)
              </label>
              <textarea
                id={reasonId}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                maxLength={300}
                rows={2}
                required
                className={cn(FIELD, "min-h-16 py-2 text-base")}
              />
            </div>
            <Button type="submit" className="h-12 w-full bg-destructive text-base text-on-solid hover:bg-destructive/90" disabled={busy || !note.trim()}>
              {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <OctagonXIcon aria-hidden />}
              Báo bàn trực không tiếp cận được
            </Button>
            <Button type="button" variant="ghost" className="h-11 w-full text-base" disabled={busy} onClick={() => setBlocked(false)}>
              Quay lại
            </Button>
          </form>
        ) : (
          <Input
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={300}
            placeholder="Ghi chú cho bàn trực (tùy chọn)"
            aria-label="Ghi chú cho bàn trực"
            className="h-11 text-base"
          />
        )}
        {inc.state === "EN_ROUTE" && !blocked && (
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
                <span className="font-mono font-semibold">{inc.ticket_code}</span> · {inc.location.commune ?? "chưa rõ xã"} ·{" "}
                {people != null ? `${people} người` : "chưa rõ số người"}
                {vulnerable && ` · ${vulnerable}`}
              </p>
              <p>
                Chỉ xác nhận khi mọi người của phiếu này đã ở nơi an toàn. Sự vụ sẽ chuyển sang “Đã an toàn” và đóng lại; thao
                tác này không hoàn tác được.
              </p>
              {note.trim() && <p className="text-ink-soft">Ghi chú gửi kèm: {note.trim()}</p>}
            </ConfirmDialog>
            <Button
              variant="outline"
              className="h-11 w-full border-p1/60 text-base text-p1-ink hover:bg-p1-soft"
              disabled={busy}
              onClick={() => setBlocked(true)}
            >
              <OctagonXIcon aria-hidden /> Không tiếp cận được
            </Button>
          </div>
        )}
        {inc.state !== "ASSIGNED" && <ErrorNotice error={m.error} />}
      </div>
      {/* Thẻ dài hơn màn điện thoại: nút Nhận luôn trong tầm ngón tay, vì đội chưa nhận thì bàn trực phải gọi. */}
      {inc.state === "ASSIGNED" && (
        <div className="sticky bottom-0 border-t border-rule bg-panel px-5 py-3">
          <Button className="h-12 w-full text-base" disabled={busy} onClick={() => send("nhan")}>
            {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <NavigationIcon aria-hidden />}
            Nhận nhiệm vụ, lên đường
          </Button>
          <ErrorNotice error={m.error} />
        </div>
      )}
    </>
  );
}
