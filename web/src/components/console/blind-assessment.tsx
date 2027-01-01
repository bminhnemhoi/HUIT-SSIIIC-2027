"use client";

import { Loader2Icon } from "lucide-react";
import { useState, type ReactNode } from "react";
import { toast } from "sonner";
import { BLIND_ROLES } from "@/lib/api/gd1";
import { useAssessBlind, useFinalizeBlind } from "@/lib/api/gd1-queries";
import type { BlindLevel, IncidentBlind, IncidentDetail } from "@/lib/api/types";
import { useIdentity } from "@/lib/identity";
import { canDecidePriority } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { PRIORITY_LONG_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { QUIET, ReasonField, SOLID } from "./incident-actions";

const LEVELS: BlindLevel[] = ["P1", "P2", "P3"];

/** Nhãn ngắn của mức ("nguy hiểm tính mạng", "khẩn", "cần hỗ trợ"), lấy từ `PRIORITY_LONG_VI` của vocab. */
function shortLabel(p: BlindLevel): string {
  const long = PRIORITY_LONG_VI[p];
  const i = long.indexOf("·");
  return (i >= 0 ? long.slice(i + 1) : long).trim();
}

function fmtAccuracy(a: number): string {
  return `${new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(a * 100)}%`;
}

/** "2026-12-20" → "20/12/2026"; dạng khác giữ nguyên. */
function fmtMeasuredOn(s: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : s;
}

/**
 * Đánh giá độc lập trước cho ca "có thể là P1" (F13 T030, T031): người trực chọn mức của mình trước, máy mới hiện
 * đề xuất; bất đồng thì chọn giữ mức của mình (hạ P1 của máy phải có lý do, POL-001) hay theo máy. Chỉ hiện khi máy
 * chủ đang chờ người xem chọn (`blind_pending`) hoặc người đã chọn mà chưa chốt (`blind.final === null`).
 */
export function BlindAssessment({ detail }: { detail: IncidentDetail }) {
  const pending = detail.blind_pending === true;
  const blind = detail.blind;
  if (pending) return <ChooseLevel detail={detail} />;
  if (blind && blind.final === null) return <FinalizeLevel detail={detail} blind={blind} />;
  return null;
}

/** Bước 1: chọn mức của mình trước khi thấy đề xuất của máy. Bấm là gửi ngay; đang gửi thì khóa cả ba nút. */
function ChooseLevel({ detail }: { detail: IncidentDetail }) {
  const identity = useIdentity();
  const assess = useAssessBlind();
  const [choosing, setChoosing] = useState<BlindLevel | null>(null);
  if (!BLIND_ROLES.includes(identity.role)) {
    return (
      <section aria-label="Đánh giá độc lập" className="px-5 pb-4">
        <p className="text-ui-sm text-ink-soft">Đang chờ cán bộ trực đánh giá.</p>
      </section>
    );
  }
  const choose = (p: BlindLevel) => {
    if (assess.isPending) return;
    setChoosing(p);
    // Ghi xong thì biểu mẫu này rời màn hình trước khi `mutate` kịp gọi `onSuccess`: gắn câu báo vào lời hứa.
    void assess
      .mutateAsync({ id: detail.incident_id, priority: p })
      .then(
        () => toast.success(`Đã ghi mức ${p} bạn chọn`),
        () => undefined,
      )
      .finally(() => setChoosing(null));
  };
  return (
    <section aria-label="Đánh giá độc lập" className="px-5 pb-4">
      <div className="rounded-control border border-rule bg-secondary px-3 py-3">
        <h3 className="text-ui-md font-semibold">Bạn đánh giá mức nào?</h3>
        <p className="mt-1 text-ui-sm text-ink-soft">Máy sẽ hiện đề xuất sau khi bạn chọn.</p>
        <div className="mt-3 grid grid-cols-3 gap-2">
          {LEVELS.map((p) => {
            const busy = assess.isPending && choosing === p;
            return (
              <div key={p} className="flex flex-col gap-1">
                <button
                  type="button"
                  aria-label={p}
                  aria-describedby={`blind-desc-${p}`}
                  disabled={assess.isPending}
                  onClick={() => choose(p)}
                  className="inline-flex h-12 items-center justify-center gap-1.5 rounded-control border border-rule-strong bg-panel text-ui-xl font-semibold text-ink transition-colors hover:bg-select disabled:cursor-default disabled:opacity-50"
                >
                  {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
                  <span aria-hidden="true">{p}</span>
                </button>
                <span id={`blind-desc-${p}`} className="block text-center text-xs text-ink-soft">
                  {shortLabel(p)}
                </span>
              </div>
            );
          })}
        </div>
        <ErrorNotice error={assess.error} />
      </div>
    </section>
  );
}

/**
 * Bước 2: đề xuất của máy đã hiện, chốt mức cuối. Máy đề xuất P1 mà mức của mình thấp hơn: giữ mức của mình là hạ P1,
 * POL-001 chỉ cho cán bộ trực và người chỉ huy làm, bắt buộc ghi lý do (ít nhất 3 ký tự).
 */
function FinalizeLevel({ detail, blind }: { detail: IncidentDetail; blind: IncidentBlind }) {
  const identity = useIdentity();
  const finalize = useFinalizeBlind();
  const [reason, setReason] = useState("");
  const [askReason, setAskReason] = useState(false);
  const own = blind.independent;
  const sys = blind.system_proposal;
  const agree = blind.agree === true;
  const disagree = blind.agree === false;
  const lowersP1 = sys === "P1" && own !== "P1";
  const mayLowerP1 = canDecidePriority(identity.role);
  // Giữ mức của mình khi khác đề xuất của máy (hoặc máy chưa có đề xuất) là đổi mức so với hiện tại: máy chủ đòi lý do
  // cho mọi lần đổi mức (POL-001 khi hạ P1, lời nhắc chung cho mức khác).
  const needReason = sys === null || sys !== own;
  const reasonReady = reason.trim().length >= 3;

  const send = (keep: "own" | "system", why = "") => {
    if (finalize.isPending) return;
    // Ghi xong thì biểu mẫu này rời màn hình trước khi `mutate` kịp gọi `onSuccess`: gắn câu báo vào lời hứa.
    void finalize.mutateAsync({ id: detail.incident_id, body: { keep, reason: keep === "own" ? why : "" } }).then(
      () => toast.success("Đã chốt mức cuối"),
      () => undefined,
    );
  };
  const keepOwn = () => {
    if (finalize.isPending) return;
    if (lowersP1 && !mayLowerP1) return;
    if (!needReason) {
      send("own");
      return;
    }
    if (!askReason) {
      setAskReason(true);
      return;
    }
    if (!reasonReady) return;
    send("own", reason.trim());
  };

  const base = blind.base_accuracy;
  const accText = base.measured
    ? `${fmtAccuracy(base.accuracy)} (đo ngày ${fmtMeasuredOn(base.measured_on)}, n = ${base.n})`
    : (base.label_vi?.trim() || "chưa đo");

  const btn = (solid: boolean, extra?: string) => cn(solid ? SOLID : QUIET, "min-h-10 h-auto flex-1 px-2 py-2 text-ui-sm leading-tight", extra);

  const keepDisabled = finalize.isPending || (lowersP1 && !mayLowerP1) || (askReason && !reasonReady);
  let actions: ReactNode;
  if (sys === null || agree) {
    // Máy chưa có đề xuất, hoặc hai bên giống nhau: chỉ một nút chốt.
    const label = sys === null ? `Giữ mức của tôi (${own})` : `Chốt ${own}`;
    actions = (
      <button type="button" disabled={keepDisabled} onClick={keepOwn} className={btn(true)}>
        {label}
      </button>
    );
  } else {
    const keepSolid = sys !== "P1";
    actions = (
      <>
        <button type="button" disabled={keepDisabled} onClick={keepOwn} className={btn(keepSolid)}>
          Giữ mức của tôi ({own})
        </button>
        <button type="button" disabled={finalize.isPending} onClick={() => send("system")} className={btn(!keepSolid)}>
          Theo máy ({sys})
        </button>
      </>
    );
  }

  return (
    <section aria-label="Đánh giá độc lập" className="px-5 pb-4">
      <div className="space-y-3 rounded-control border border-rule bg-secondary px-3 py-3">
        <div
          role="status"
          className={cn("rounded-control border px-3 py-2 text-ui-sm", disagree ? "border-rule-strong" : "border-rule")}
        >
          <p>Bạn chọn: {own}</p>
          {sys !== null && <p>Máy đề xuất: {sys}</p>}
          <p className="mt-1 text-ink-soft">
            {sys === null ? "Máy chưa có đề xuất." : agree ? "Hai bên giống nhau." : "Hai bên khác nhau, hãy chọn mức cuối."}
          </p>
        </div>
        {askReason && needReason && !(lowersP1 && !mayLowerP1) && (
          <>
            <ReasonField id="bl-reason" label="Lý do (bắt buộc)" value={reason} onChange={setReason} />
            <p className="text-ui-sm text-ink-soft">
              {lowersP1 ? "Máy đề xuất P1; giữ mức thấp hơn phải ghi lý do." : "Giữ mức khác đề xuất của máy phải ghi lý do."}
            </p>
          </>
        )}
        {lowersP1 && !mayLowerP1 && (
          <p className="text-ui-sm text-ink-soft">Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1.</p>
        )}
        <div className="flex flex-wrap gap-2">{actions}</div>
        <ErrorNotice error={finalize.error} />
        <p className="text-xs text-ink-soft">Độ chính xác nền trên tập đánh giá: {accText}</p>
      </div>
    </section>
  );
}
