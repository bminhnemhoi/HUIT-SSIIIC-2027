"use client";

import { ShieldQuestionIcon } from "lucide-react";
import { useId, useState } from "react";
import { toast } from "sonner";
import { POLICY_DECIDE_ROLES, useDecidePending, usePolicyPending, type PendingAction } from "@/lib/api/policy-queries";
import { fmtTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { sendAndWait } from "@/lib/late-reply";
import { REASON_PII_HINT } from "@/lib/permissions";
import { PENDING_STATUS_VI, approveBlockedVi, pendingActionVi, requesterName, visiblePending } from "@/lib/policy-queue";
import { cn } from "@/lib/utils";
import { CHANNEL_VI } from "@/lib/vocab";
import { pendingConfirmCopy } from "./confirm-copy";
import { ConfirmDialog } from "./confirm-dialog";
import { PanelHeader } from "./household-review";

const BUTTON =
  "inline-flex h-10 shrink-0 items-center justify-center rounded-control px-4 text-ui-sm font-semibold transition-colors";
const QUIET = "bg-secondary text-ink hover:bg-select";
const SOLID = "bg-primary text-primary-foreground hover:bg-primary/90";

/**
 * Bảng "Chờ người có thẩm quyền" ở bàn trực (F18 T045, AC-F18-19): việc cổng chính sách không cho chạy ngay, kèm mã luật
 * và lý do. Người chỉ huy duyệt hoặc từ chối, luôn qua hộp xác nhận; vai khác chỉ thấy trạng thái. Không có việc nào thì
 * bảng không hiện. Đọc lại lỗi mạng thì giữ danh sách cũ (cùng cách với dòng "tin cần người xem").
 *
 * Màn rộng: bảng nằm sẵn dưới hàng đợi. Màn hẹp không đủ chỗ cho cả hai: `PolicyQueueFooter` là một dòng, bấm vào thì
 * `PolicyQueuePanel` thay chỗ hàng đợi như thẻ "Tin cần người xem".
 */
export function PolicyQueue({ now, onOpenIncident }: { now?: string; onOpenIncident: (id: string) => void }) {
  const { items, canDecide } = useVisiblePending(now);
  const titleId = useId();
  if (items.length === 0) return null;
  return (
    <section aria-labelledby={titleId} className="flex max-h-[36dvh] shrink-0 flex-col border-t border-rule">
      <h2 id={titleId} className="flex shrink-0 items-center gap-2 px-5 pt-3 pb-1 text-ui-sm font-semibold text-ink">
        <ShieldQuestionIcon className="size-4 shrink-0 text-ink-soft" aria-hidden />
        Chờ người có thẩm quyền
      </h2>
      <ul className="min-h-0 divide-y divide-rule overflow-y-auto overscroll-contain px-5 pb-2">
        {items.map((p) => (
          <PolicyRow key={p.action_id} item={p} canDecide={canDecide} onOpenIncident={onOpenIncident} />
        ))}
      </ul>
    </section>
  );
}

function useVisiblePending(now?: string) {
  const identity = useIdentity();
  const q = usePolicyPending();
  const canDecide = POLICY_DECIDE_ROLES.includes(identity.role);
  return { items: visiblePending(q.data ?? [], { canDecide, actorId: identity.actorId, now }), canDecide };
}

export function PolicyQueueFooter({ now, onOpen }: { now?: string; onOpen: () => void }) {
  const { items } = useVisiblePending(now);
  if (items.length === 0) return null;
  return (
    <button
      type="button"
      onClick={onOpen}
      className="flex min-h-10 shrink-0 items-center gap-2 border-t border-rule px-5 py-1 text-left text-xs text-ink-soft outline-offset-[-2px] transition-colors hover:bg-secondary hover:text-ink"
    >
      <b className="font-semibold text-ink tabular">{items.length}</b> việc ở hàng chờ người có thẩm quyền
    </button>
  );
}

export function PolicyQueuePanel({
  now,
  onClose,
  onOpenIncident,
}: {
  now?: string;
  onClose: () => void;
  onOpenIncident: (id: string) => void;
}) {
  const { items, canDecide } = useVisiblePending(now);
  return (
    <section aria-label="Chờ người có thẩm quyền" className="flex min-h-0 flex-auto flex-col">
      <PanelHeader title="Chờ người có thẩm quyền" onClose={onClose} />
      <ul className="min-h-0 flex-auto divide-y divide-rule overflow-y-auto overscroll-contain px-5 pb-2">
        {items.length === 0 && <li className="py-3 text-ui-sm text-ink-soft">Không còn việc nào chờ.</li>}
        {items.map((p) => (
          <PolicyRow key={p.action_id} item={p} canDecide={canDecide} onOpenIncident={onOpenIncident} />
        ))}
      </ul>
    </section>
  );
}

function PolicyRow({
  item: p,
  canDecide,
  onOpenIncident,
}: {
  item: PendingAction;
  canDecide: boolean;
  onOpenIncident: (id: string) => void;
}) {
  const identity = useIdentity();
  const m = useDecidePending();
  const [asking, setAsking] = useState<"approve" | "reject" | null>(null);
  const [note, setNote] = useState("");
  const noteId = useId();
  const blockedId = useId();
  const waiting = p.status === "CHO";
  const blocked = approveBlockedVi(p);
  // Giữ câu chữ của lần mở gần nhất để hộp không đổi chữ trong lúc đang đóng.
  const [approve, setApprove] = useState(true);
  const copy = pendingConfirmCopy({ action: p.action, approve, role: identity.role });
  const ask = (kind: "approve" | "reject") => {
    setApprove(kind === "approve");
    setNote("");
    setAsking(kind);
  };
  const decide = () =>
    sendAndWait(
      m,
      { actionId: p.action_id, approve, note: note.trim() },
      { confirm: () => toast.success(`${approve ? "Đã duyệt" : "Đã từ chối"}: ${pendingActionVi(p.action)}`) },
    );
  return (
    <li className="py-2.5">
      <p className="text-ui-sm font-semibold text-ink">{pendingActionVi(p.action)}</p>
      <p className="mt-0.5 text-xs text-ink-soft tabular">
        {requesterName(p.requested_by)} yêu cầu lúc {fmtTime(p.requested_at)}
        {waiting && p.expires_at && <>, hết hạn lúc {fmtTime(p.expires_at)}</>}
      </p>
      {p.rules.map((r) => (
        <p key={r.rule_id} className="mt-1 text-ui-sm leading-snug text-ink">
          <span className="font-semibold">{r.rule_id}</span>: {r.reason_vi}
        </p>
      ))}
      {canDecide && blocked && (
        <p id={blockedId} className="mt-1 text-xs text-ink-soft">
          {blocked}
        </p>
      )}
      {!canDecide && (
        <p role="status" className="mt-1 text-ui-sm font-medium text-ink-soft">
          {PENDING_STATUS_VI[p.status]}
          {!waiting && p.decided_at && p.status !== "HET_HAN" && <> lúc {fmtTime(p.decided_at)}</>}
          {p.note && <>. Ghi chú: {p.note}</>}
        </p>
      )}
      {(canDecide || p.incident_id) && (
        <div className="mt-2 flex flex-wrap gap-2">
          {canDecide && (
            <>
              <button
                type="button"
                onClick={() => ask("approve")}
                disabled={blocked !== null}
                aria-describedby={blocked ? blockedId : undefined}
                className={cn(BUTTON, SOLID, "disabled:cursor-not-allowed disabled:opacity-50")}
              >
                Duyệt
              </button>
              <button type="button" onClick={() => ask("reject")} className={cn(BUTTON, QUIET)}>
                Từ chối
              </button>
            </>
          )}
          {p.incident_id && (
            <button type="button" onClick={() => onOpenIncident(p.incident_id!)} className={cn(BUTTON, QUIET)}>
              Mở sự vụ
            </button>
          )}
        </div>
      )}
      <ConfirmDialog
        open={asking !== null}
        onOpenChange={(next) => !next && setAsking(null)}
        title={copy.title}
        confirmLabel={copy.confirmLabel}
        tone={copy.destructive ? "destructive" : "default"}
        owner={copy.owner}
        entered={copy.entered}
        onConfirm={decide}
      >
        <p>{copy.consequence}</p>
        {p.preview && <PendingPreview preview={p.preview} />}
        <div>
          <label htmlFor={noteId} className="mb-1 block text-ui-sm font-medium text-ink-soft">
            Ghi chú (không bắt buộc). {REASON_PII_HINT}
          </label>
          <input
            id={noteId}
            value={note}
            maxLength={500}
            onChange={(e) => setNote(e.target.value)}
            className="h-10 w-full rounded-control border border-rule-strong bg-panel px-3 text-ui-sm text-ink"
          />
        </div>
      </ConfirmDialog>
    </li>
  );
}

const QUOTE = "mt-1 rounded-control border border-rule bg-panel px-3 py-2 whitespace-pre-wrap text-ui-sm text-ink";

/** Nguyên văn thứ sẽ rời hệ thống nếu duyệt (F18 T063). Máy chủ dựng bằng đúng hàm lúc gửi. */
function PendingPreview({ preview: v }: { preview: NonNullable<PendingAction["preview"]> }) {
  const titleId = useId();
  if (v.kind === "GUI_DOI_TAC") {
    return (
      <div role="group" aria-labelledby={titleId}>
        <p id={titleId} className="text-ui-sm font-medium text-ink-soft">
          Nội dung thẻ gửi {v.partner_name_vi}, bản {v.card_version}
        </p>
        <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm">
          {v.fields.map((f) => (
            <div key={f.name} className="contents">
              <dt className="text-ink-soft">{f.label_vi}</dt>
              <dd className="min-w-0 break-words text-ink tabular">{f.value_vi}</dd>
            </div>
          ))}
        </dl>
      </div>
    );
  }
  const bySms = v.channel === "sms" && v.sms !== null;
  return (
    <div role="group" aria-labelledby={titleId}>
      <p id={titleId} className="text-ui-sm font-medium text-ink-soft">
        {v.pushed
          ? `Tin gửi người báo có mã ${v.ticket_code} qua ${CHANNEL_VI[v.channel]}`
          : `Tin cho người báo có mã ${v.ticket_code}, chỉ lưu ở hộp thư đi vì không có kênh gửi tới máy họ`}
      </p>
      <p className={QUOTE}>{bySms ? v.sms : v.body_vi}</p>
      {!bySms && v.sms !== null && (
        <>
          <p className="mt-2 text-ui-sm font-medium text-ink-soft">Nếu kênh trên hỏng, SMS gửi bản này</p>
          <p className={QUOTE}>{v.sms}</p>
        </>
      )}
    </div>
  );
}
