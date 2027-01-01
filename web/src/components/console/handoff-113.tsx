"use client";

import { Loader2Icon, PhoneIcon } from "lucide-react";
import Link from "next/link";
import { useId, useState } from "react";
import { useHandoffPreview, useHandoffTargets, useHandoffs, useProposeHandoff, INTEROP_ROLES, type Handoff, type HandoffKind } from "@/lib/api/queries-admin";
import { fmtTime } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, QUIET } from "./incident-actions";

/** Từng trường của gói chuyển, dạng chữ do máy chủ soạn. */
export function HandoffFields({ fields }: { fields: Handoff["fields"] }) {
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-ui-sm">
      {fields.map((f) => (
        <div key={f.name} className="contents">
          <dt className="text-ink-soft">{f.label_vi}</dt>
          <dd className="min-w-0 break-words">{f.value_vi}</dd>
        </div>
      ))}
    </dl>
  );
}

/**
 * Gửi kèm một thẻ điện tử tới bàn 113 mô phỏng (F36), nằm dưới thẻ chuyển giao khi nơi nhận là 113. Đây chỉ là đề nghị:
 * người chỉ huy duyệt thì thẻ mới đi, và thẻ không bao giờ thay cuộc gọi.
 */
export function Handoff113({ incidentId }: { incidentId: string }) {
  const allowed = INTEROP_ROLES.includes(useIdentity().role);
  const cards = useHandoffs(allowed, incidentId);
  const [again, setAgain] = useState(false);
  if (!allowed) return null;
  const last = cards.data?.at(-1);
  // Thẻ bị từ chối, hết hạn hay gửi hỏng thì đề nghị lại được; thẻ đang đi hay đã tới thì chỉ theo dõi.
  const stopped = last && ["tu_choi_duyet", "het_han", "that_bai"].includes(last.state);
  // Còn chờ duyệt: lập thẻ mới là thay thẻ này, nên chọn nhầm loại việc hay dữ liệu đã đổi đều sửa được ngay.
  const waiting = last?.state === "cho_duyet";
  const drifted = last !== undefined && last.data_drift.length > 0;
  return (
    <section aria-label="Thẻ điện tử tới bàn 113 mô phỏng" className="border-t border-rule pt-3">
      {last && !again ? (
        <div className="space-y-2 text-ui-sm">
          <p className="font-semibold">Thẻ điện tử (mô phỏng)</p>
          <p role="status">{last.state_vi}.</p>
          {last.call_hint_vi !== last.state_vi && <p>{last.call_hint_vi}.</p>}
          {last.statuses.length > 0 && <p className="text-ink-soft">Bàn kia báo: {last.statuses.at(-1)!.status_vi.toLowerCase()} lúc {fmtTime(last.statuses.at(-1)!.at)}.</p>}
          {drifted && (
            <p>
              {waiting
                ? "Thông tin sự vụ đã đổi nên thẻ này không duyệt được nữa. Đề nghị lại để gửi thông tin mới."
                : "Thông tin sự vụ đã đổi từ lúc lập thẻ. Báo lại cho 113 qua điện thoại."}
            </p>
          )}
          {waiting && <HandoffFields fields={last.fields} />}
          <div className="flex flex-wrap gap-4">
            <Link href="/ban-113" className="font-medium text-primary underline underline-offset-2">
              Xem ở bàn 113 mô phỏng
            </Link>
            {(stopped || waiting) && (
              <button type="button" onClick={() => setAgain(true)} className="font-medium text-primary underline underline-offset-2">
                {waiting && !drifted ? "Đổi loại việc" : "Đề nghị lại"}
              </button>
            )}
          </div>
        </div>
      ) : (
        <details open={again} onToggle={(e) => !e.currentTarget.open && setAgain(false)} className="text-ui-sm">
          <summary className="min-h-8 cursor-pointer font-semibold">Gửi kèm thẻ điện tử (mô phỏng)</summary>
          <ProposeForm incidentId={incidentId} onSent={() => setAgain(false)} />
        </details>
      )}
    </section>
  );
}

function ProposeForm({ incidentId, onSent }: { incidentId: string; onSent: () => void }) {
  const targets = useHandoffTargets(true);
  const [kind, setKind] = useState<HandoffKind | "">("");
  const preview = useHandoffPreview(incidentId, kind);
  const send = useProposeHandoff();
  const id = useId();
  const p = kind ? preview.data : undefined;
  return (
    <div className="mt-2 space-y-3">
      <div>
        <label htmlFor={id} className={LABEL}>
          Việc gì đang xảy ra
        </label>
        <select
          id={id}
          value={kind}
          onChange={(e) => {
            setKind(e.target.value as HandoffKind | "");
            send.reset();
          }}
          className={cn(FIELD, "h-10")}
        >
          <option value="">Chọn việc</option>
          {targets.data?.kinds.map((k) => (
            <option key={k.code} value={k.code}>
              {k.label_vi}
            </option>
          ))}
        </select>
      </div>
      {kind && preview.isPending && <div className="h-24 animate-pulse rounded-control bg-secondary" aria-busy />}
      {p && !p.can_send && (
        <div className="space-y-2">
          <p role="status">{p.refusal_vi}.</p>
          <a href={`tel:${p.call}`} className={cn(QUIET, "w-full")}>
            <PhoneIcon className="size-4" aria-hidden /> Gọi {p.call}
          </a>
        </div>
      )}
      {p?.can_send && (
        <>
          <HandoffFields fields={p.fields ?? []} />
          <p className="text-ink-soft">
            Chỉ gửi bảy dòng trên, không có số điện thoại hay tên người. Người chỉ huy duyệt thì thẻ mới đi. Vẫn phải gọi 113.
          </p>
          <button
            type="button"
            className={cn(QUIET, "w-full")}
            disabled={send.isPending}
            onClick={() => kind && !send.isPending && send.mutate({ incident_id: incidentId, kind }, { onSuccess: onSent })}
          >
            {send.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
            Đề nghị gửi thẻ mô phỏng
          </button>
        </>
      )}
      <ErrorNotice error={targets.error ?? preview.error ?? send.error} />
    </div>
  );
}
