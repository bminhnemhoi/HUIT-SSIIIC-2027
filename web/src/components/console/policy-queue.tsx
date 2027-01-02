"use client";

import Link from "next/link";
import { useId, useState } from "react";
import { toast } from "sonner";
import { DataState } from "@/components/design/data-state";
import { SimulatedLabel } from "@/components/design/labels";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/client";
import { useHealth, useIncidents } from "@/lib/api/queries";
import {
  POLICY_DECIDER_ROLES,
  useDecidePending,
  usePendingDocument,
  usePolicyPending,
  type MessagePreview,
  type PartnerPreview,
  type PendingAction,
  type PendingStatus,
} from "@/lib/api/queries-policy";
import { fmtDurationLong, fmtTime, minutesBetween } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { approveBlockedVi } from "@/lib/policy-queue";
import { saveFile } from "@/lib/save-file";
import { CHANNEL_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import { ErrorNotice } from "./error-notice";

/** Chỗ neo của hàng chờ trên màn Điều động, dùng cho mọi lối vào. */
export const POLICY_QUEUE_ID = "cho-tham-quyen";

interface ActionCopy {
  title: string;
  approve: string;
  /** Việc máy chủ làm ngay khi duyệt, đúng một lần. */
  consequence: string;
  done: string;
}

const ACTION_VI: Record<string, ActionCopy> = {
  XUAT_BAO_CAO: {
    title: "Xuất bản tin cảnh báo CAP",
    approve: "Duyệt và xuất bản tin",
    consequence:
      "Máy chủ xuất bản tin CAP từ báo cáo đã duyệt gần nhất và ghi vào nhật ký dưới tên bạn. Người yêu cầu tải được đúng tệp đó; hệ thống không tự phát tin ra ngoài.",
    done: "Đã xuất bản tin cảnh báo",
  },
  GUI_TIN_DAN: {
    title: "Gửi tin cho người dân",
    approve: "Duyệt và gửi tin",
    consequence: "Tin trên vào hộp thư đi ngay, tới đúng người đã báo sự vụ này.",
    done: "Đã duyệt, tin vào hộp thư đi",
  },
  GUI_DOI_TAC: {
    title: "Gửi thẻ chuyển giao sang tổng đài 113",
    approve: "Duyệt và gửi thẻ",
    consequence: "Thẻ chuyển giao của sự vụ này được gửi sang tổng đài 113 mô phỏng ngay sau khi duyệt; không gọi tổng đài thật.",
    done: "Đã duyệt, thẻ đang được gửi",
  },
};
const OTHER: ActionCopy = {
  title: "Việc cần người có thẩm quyền",
  approve: "Duyệt và thực hiện",
  consequence: "Máy chủ thực hiện việc này ngay, đúng một lần, dưới tên bạn.",
  done: "Đã duyệt",
};
const copyOf = (action: string) => ACTION_VI[action] ?? OTHER;

const STATUS_VI: Record<PendingStatus, string> = {
  CHO: "Đang chờ",
  DA_DUYET: "Đã duyệt",
  TU_CHOI: "Đã từ chối",
  HET_HAN: "Đã hết hạn",
};

/** Người yêu cầu như người đọc hiểu được: tiến trình của máy thì là "Hệ thống", người thì giữ mã đăng nhập. */
function requester(by: string): string {
  const [kind, ...id] = by.split(":");
  return kind === "human" ? id.join(":") || "chưa rõ" : "Hệ thống";
}

/** Con số trên lối vào màn Điều động (`usePolicyWaiting`); tên của liên kết nói thay cho trình đọc màn hình. */
export function WaitingBubble({ n }: { n: number }) {
  if (n === 0) return null;
  return (
    <span
      aria-hidden
      className="absolute -top-1 -right-1 grid h-5 min-w-5 place-items-center rounded-full border border-panel bg-primary px-1 text-xs font-semibold text-primary-foreground tabular"
    >
      {n}
    </span>
  );
}

export const waitingVi = (n: number) => (n > 0 ? `, ${n} việc chờ bạn quyết` : "");

/**
 * Hàng "Chờ người có thẩm quyền" (F18 T045): việc lá chắn chính sách giữ lại để hỏi người. Người chỉ huy duyệt hoặc
 * từ chối từng việc; vai khác chỉ xem việc của mình đi tới đâu. Duyệt thì máy chủ làm việc đó đúng một lần.
 */
export function PolicyQueue() {
  const q = usePolicyPending();
  const identity = useIdentity();
  const now = useHealth().data?.now;
  const canDecide = POLICY_DECIDER_ROLES.includes(identity.role);
  const items = q.data ?? [];
  const waiting = items.filter((p) => p.status === "CHO");
  const decided = items.filter((p) => p.status !== "CHO").reverse();
  // Vai không quyết được thì chỉ hiện khi có việc để xem.
  if (!canDecide && items.length === 0) return null;
  return (
    <section id={POLICY_QUEUE_ID} aria-labelledby="policy-queue" className="scroll-mt-4 border-t border-rule px-5 py-4">
      <h2 id="policy-queue" className="text-ui-md font-semibold">
        Chờ người có thẩm quyền <span className="font-normal text-ink-soft tabular">{waiting.length}</span>
      </h2>
      <DataState
        status={q.isPending ? "loading" : q.isError && !q.data ? "error" : waiting.length === 0 ? "empty" : "ready"}
        skeleton={<div className="h-20 animate-pulse rounded-control bg-secondary" />}
        empty={{ text: "Không có việc nào đang chờ quyết." }}
        error={q.error}
        onRetry={() => void q.refetch()}
        staleAt={q.isError && q.data ? new Date(q.dataUpdatedAt).toISOString() : null}
        className="mt-1"
      >
        {!canDecide && (
          <p className="text-ui-sm text-ink-soft">
            Người chỉ huy quyết các việc này; bạn đang là {roleLabel(identity.role)}.
          </p>
        )}
        <ul aria-label="Việc đang chờ quyết" className="divide-y divide-rule">
          {waiting.map((p) => (
            <PendingRow key={p.action_id} item={p} now={now} canDecide={canDecide} />
          ))}
        </ul>
      </DataState>
      {decided.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer text-ui-sm text-ink-soft select-none hover:text-ink">
            Đã xử lý <span className="tabular">{decided.length}</span>
          </summary>
          <ul aria-label="Việc đã xử lý" className="mt-1 divide-y divide-rule">
            {decided.map((p) => (
              <DecidedRow key={p.action_id} item={p} />
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

function PendingRow({ item, now, canDecide }: { item: PendingAction; now: string | undefined; canDecide: boolean }) {
  const copy = copyOf(item.action);
  const m = useDecidePending();
  const inc = useIncidents().data?.find((i) => i.incident_id === item.incident_id);
  const [asking, setAsking] = useState<"approve" | "reject" | null>(null);
  const [note, setNote] = useState("");
  const blocked = approveBlockedVi(item);
  const blockedId = useId();
  const left = now && item.expires_at ? minutesBetween(now, item.expires_at) : null;
  const decide = async (approve: boolean) => {
    try {
      await m.mutateAsync({ id: item.action_id, approve, note: note.trim() });
      toast.success(approve ? copy.done : "Đã từ chối yêu cầu");
    } catch (err) {
      // Người khác vừa quyết, hoặc mục vừa hết hạn: dòng này biến mất, nên phải nói ngoài hộp thoại. Các 409 khác (dữ liệu
      // sự vụ đã đổi, việc phải gọi 115 thay vì 113) thì mục VẪN chờ: để hộp thoại hiện nguyên câu của máy chủ.
      if (!(err instanceof ApiError && err.status === 409 && /không còn chờ/i.test(err.detail))) throw err;
      toast.warning("Việc này không còn chờ quyết", { description: "Có người vừa quyết hoặc yêu cầu đã hết hạn." });
    }
  };
  return (
    <li className="py-3 text-ui-sm" aria-label={copy.title}>
      <p className="flex flex-wrap items-center gap-2 font-semibold">
        {copy.title}
        {item.action === "GUI_DOI_TAC" && <SimulatedLabel />}
      </p>
      {item.incident_id && (
        <p>
          Sự vụ{" "}
          <Link href={`/?id=${encodeURIComponent(item.incident_id)}`} className="font-medium text-primary underline underline-offset-2">
            {inc?.ticket_code ?? "xem ở Bàn trực"}
          </Link>
        </p>
      )}
      {item.preview && <PendingPreview preview={item.preview} />}
      <ul aria-label="Vì sao phải hỏi" className="mt-1 text-ink-soft">
        {item.rules.map((r) => (
          <li key={r.rule_id}>
            {r.reason_vi} <span className="whitespace-nowrap">(luật {r.rule_id})</span>
          </li>
        ))}
      </ul>
      <p className="mt-1 text-xs text-ink-soft">
        {requester(item.requested_by)} yêu cầu lúc {fmtTime(item.requested_at)}
        {item.expires_at && `, hết hạn lúc ${fmtTime(item.expires_at)}`}
        {left != null && ` (còn ${fmtDurationLong(left)})`}
      </p>
      {canDecide && blocked && (
        <p id={blockedId} className="mt-1 text-ink-soft">
          {blocked}
        </p>
      )}
      {canDecide && (
        <div className="mt-2 flex gap-2">
          <Button
            variant="outline"
            className="h-10 flex-1"
            disabled={blocked !== null}
            aria-describedby={blocked ? blockedId : undefined}
            onClick={() => setAsking("approve")}
          >
            {copy.approve}
          </Button>
          <Button variant="outline" className="h-10" onClick={() => setAsking("reject")}>
            Từ chối
          </Button>
        </div>
      )}
      {asking && (
        <ConfirmDialog
          open
          onOpenChange={(open) => !open && setAsking(null)}
          title={asking === "approve" ? `${copy.title}?` : `Từ chối: ${copy.title.toLocaleLowerCase("vi")}?`}
          confirmLabel={asking === "approve" ? copy.approve : "Từ chối yêu cầu"}
          tone={asking === "approve" ? "default" : "destructive"}
          owner={roleLabel("chi_huy")}
          onConfirm={() => decide(asking === "approve")}
        >
          {item.preview && <PendingPreview preview={item.preview} />}
          <p>
            {asking === "approve"
              ? copy.consequence
              : "Việc này bị hủy, máy chủ không làm gì. Người yêu cầu phải gửi lại nếu vẫn cần."}
          </p>
          <Input
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={500}
            placeholder="Ghi chú vào nhật ký (tùy chọn)"
            aria-label="Ghi chú vào nhật ký"
            className="h-10"
          />
        </ConfirmDialog>
      )}
    </li>
  );
}

const QUOTE = "mt-1 rounded-control bg-secondary px-3 py-2 whitespace-pre-line";

/** Nguyên văn thứ sẽ rời hệ thống nếu duyệt (F18 T063). Máy chủ dựng bằng đúng hàm lúc gửi. */
function PendingPreview({ preview: v }: { preview: MessagePreview | PartnerPreview }) {
  const titleId = useId();
  if (v.kind === "GUI_DOI_TAC") {
    return (
      <div role="group" aria-labelledby={titleId} className="mt-1">
        <p id={titleId} className="text-ink-soft">
          Nội dung thẻ gửi {v.partner_name_vi}, bản {v.card_version}
        </p>
        <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 rounded-control bg-secondary px-3 py-2">
          {v.fields.map((f) => (
            <div key={f.name} className="contents">
              <dt className="text-ink-soft">{f.label_vi}</dt>
              <dd className="min-w-0 break-words tabular">{f.value_vi}</dd>
            </div>
          ))}
        </dl>
      </div>
    );
  }
  const bySms = v.channel === "sms" && v.sms !== null;
  return (
    <div role="group" aria-labelledby={titleId} className="mt-1">
      <p id={titleId} className="text-ink-soft">
        {v.pushed
          ? `Tin gửi người báo có mã ${v.ticket_code} qua ${CHANNEL_VI[v.channel]}`
          : `Tin cho người báo có mã ${v.ticket_code}, chỉ lưu ở hộp thư đi vì không có kênh gửi tới máy họ`}
      </p>
      <p className={QUOTE}>{bySms ? v.sms : v.body_vi}</p>
      {!bySms && v.sms !== null && (
        <>
          <p className="mt-2 text-ink-soft">Nếu kênh trên hỏng, SMS gửi bản này</p>
          <p className={QUOTE}>{v.sms}</p>
        </>
      )}
    </div>
  );
}

function DecidedRow({ item }: { item: PendingAction }) {
  const doc = usePendingDocument();
  const copy = copyOf(item.action);
  const download = () =>
    doc.mutate(item.action_id, {
      onSuccess: (xml) => {
        saveFile(`${item.action_id}.xml`, xml, "application/xml");
        toast.success("Đã tải tệp CAP về máy");
      },
    });
  return (
    <li className="py-2 text-ui-sm">
      <p className="font-medium">{copy.title}</p>
      <p className="text-ink-soft">
        {STATUS_VI[item.status]} lúc {fmtTime(item.decided_at)}
        {item.decided_by && `, người quyết ${item.decided_by}`}
      </p>
      {item.note && <p className="text-ink-soft">Ghi chú: {item.note}</p>}
      {item.action === "XUAT_BAO_CAO" && item.status === "DA_DUYET" && (
        <Button variant="outline" className="mt-1 h-10" disabled={doc.isPending} onClick={download}>
          Tải tệp đã duyệt
        </Button>
      )}
      <ErrorNotice error={doc.error} />
    </li>
  );
}
