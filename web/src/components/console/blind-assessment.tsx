"use client";

import { Loader2Icon, TriangleAlertIcon } from "lucide-react";
import { useState, type ReactNode } from "react";
import { toast } from "sonner";
import { BLIND_ROLES } from "@/lib/api/gd1";
import { useAssessBlind, useFinalizeBlind } from "@/lib/api/gd1-queries";
import type { BlindLevel, IncidentBlind, IncidentDetail } from "@/lib/api/types";
import { useIdentity } from "@/lib/identity";
import { canDecidePriority } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { PRIORITY_LONG_VI } from "@/lib/vocab";
import { send, sendAndWait } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { ReasonField, SOLID } from "./incident-actions";

const LEVELS: BlindLevel[] = ["P1", "P2", "P3"];

/** Nghĩa của từng mức theo `eval/HUONG-DAN-GAN-NHAN.md`: người thử không phân biệt được "khẩn" với "cần hỗ trợ". */
const LEVEL_MEANING_VI: Record<BlindLevel, string> = {
  P1: "Nguy hiểm tính mạng ngay",
  P2: "Khẩn, cần giúp trong vài giờ",
  P3: "Cần hỗ trợ, không khẩn cấp",
};

const SEVERITY: Record<BlindLevel, number> = { P1: 3, P2: 2, P3: 1 };

/**
 * Lý do gợi sẵn khi giữ mức khác máy: bấm là điền vào ô, người trực sửa được, và vẫn phải bấm nút giữ mức. Có người
 * thử theo máy dù còn ngờ chỉ vì ngại gõ.
 */
const LOWER_REASONS_VI = ["Tin hỏi thông tin, không ai gặp nguy", "Chuyện ở nơi khác", "Tin cũ hoặc đã xong"];
const HIGHER_REASONS_VI = ["Có dấu hiệu nguy hiểm tính mạng máy chưa nhận ra", "Tình hình đang xấu đi nhanh"];

/** Hai lựa chọn khi bất đồng phải nặng ngang nhau: nút đậm hơn kéo người trực về phía nó. */
const CHOICE =
  "inline-flex h-auto min-h-12 flex-1 items-center justify-center rounded-control border border-rule-strong bg-panel px-2 py-2 text-ui-sm leading-tight font-semibold text-ink transition-colors hover:bg-select disabled:cursor-default disabled:opacity-50";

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
    void sendAndWait(
      assess,
      { id: detail.incident_id, priority: p },
      { confirm: () => toast.success(`Đã ghi mức ${p} bạn chọn`) },
    )
      .catch(() => undefined)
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
                <span id={`blind-desc-${p}`} className="block text-center text-ui-sm leading-tight text-ink-soft [text-wrap:balance]">
                  {LEVEL_MEANING_VI[p]}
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

const REASON_ID = "bl-reason";

/**
 * Bước 2: đề xuất của máy đã hiện, chốt mức cuối. Máy đề xuất P1 mà mức của mình thấp hơn: giữ mức của mình là hạ P1,
 * POL-001 chỉ cho cán bộ trực và người chỉ huy làm, bắt buộc ghi lý do (ít nhất 3 ký tự). Ô lý do hiện ngay khi hai
 * bên khác nhau, không đợi bấm một lần rồi mới hiện (góp ý của người thử ngày 02/01/2027).
 */
function FinalizeLevel({ detail, blind }: { detail: IncidentDetail; blind: IncidentBlind }) {
  const identity = useIdentity();
  const finalize = useFinalizeBlind();
  const [reason, setReason] = useState("");
  const [missingReason, setMissingReason] = useState(false);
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
  const askReason = needReason && !(lowersP1 && !mayLowerP1);
  const suggestions = sys === null || sys === own ? [] : SEVERITY[own] < SEVERITY[sys] ? LOWER_REASONS_VI : HIGHER_REASONS_VI;

  const finish = (keep: "own" | "system", why = "") => {
    if (finalize.isPending) return;
    send(
      finalize,
      { id: detail.incident_id, body: { keep, reason: keep === "own" ? why : "" } },
      { confirm: () => toast.success(`Đã chốt mức cuối: ${keep === "own" ? own : sys}`) },
    );
  };
  const keepOwn = () => {
    if (finalize.isPending) return;
    if (lowersP1 && !mayLowerP1) return;
    if (!needReason) {
      finish("own");
      return;
    }
    if (!reasonReady) {
      // Không khóa nút rồi im lặng: người thử tưởng mất mạng. Nói thiếu gì và đưa con trỏ vào đúng ô.
      setMissingReason(true);
      document.getElementById(REASON_ID)?.focus();
      return;
    }
    finish("own", reason.trim());
  };

  const base = blind.base_accuracy;
  const accText = base.measured
    ? `${fmtAccuracy(base.accuracy)} (đo ngày ${fmtMeasuredOn(base.measured_on)}, n = ${base.n})`
    : (base.label_vi?.trim() || "chưa đo");

  const keepDisabled = finalize.isPending || (lowersP1 && !mayLowerP1);
  let actions: ReactNode;
  if (sys === null || agree) {
    // Máy chưa có đề xuất, hoặc hai bên giống nhau: chỉ một nút chốt.
    const label = sys === null ? `Giữ mức của tôi (${own})` : `Chốt ${own}`;
    actions = (
      <button type="button" disabled={keepDisabled} onClick={keepOwn} className={cn(SOLID, "h-auto min-h-10 flex-1 px-2 py-2 text-ui-sm leading-tight")}>
        {label}
      </button>
    );
  } else {
    actions = (
      <>
        <button type="button" disabled={keepDisabled} onClick={keepOwn} className={CHOICE}>
          Giữ mức của tôi ({own})
        </button>
        <button type="button" disabled={finalize.isPending} onClick={() => finish("system")} className={CHOICE}>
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
          <p>
            Bạn chọn: <strong>{PRIORITY_LONG_VI[own]}</strong>
          </p>
          {sys !== null && (
            <p>
              Máy đề xuất: <strong>{PRIORITY_LONG_VI[sys]}</strong>
            </p>
          )}
          <p className="mt-1 text-ink-soft">
            {sys === null
              ? "Máy chưa có đề xuất."
              : agree
                ? "Hai bên giống nhau. Bấm chốt để xong."
                : "Hai bên khác nhau, hãy chọn mức cuối. Chọn nút nào thì bạn vẫn là người chốt, nhật ký ghi như vậy."}
          </p>
        </div>
        {askReason && (
          <div className="space-y-2">
            <ReasonField id={REASON_ID} label={`Lý do giữ mức ${own} (bắt buộc nếu giữ mức của bạn)`} value={reason} onChange={setReason} />
            {suggestions.length > 0 && (
              <div role="group" aria-label="Lý do gợi sẵn" className="flex flex-wrap gap-1.5">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    disabled={finalize.isPending}
                    onClick={() => setReason(s)}
                    className="min-h-8 rounded-full border border-rule-strong bg-panel px-3 py-1 text-left text-ui-sm text-ink transition-colors hover:bg-select disabled:opacity-50"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
            {missingReason && !reasonReady && (
              <p role="alert" className="flex items-center gap-1.5 text-ui-sm font-medium">
                <TriangleAlertIcon className="size-4 shrink-0" aria-hidden />
                Chưa chốt: ghi hoặc chọn một lý do rồi bấm lại.
              </p>
            )}
          </div>
        )}
        {lowersP1 && !mayLowerP1 && (
          <p className="text-ui-sm text-ink-soft">Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1.</p>
        )}
        <div className="flex flex-wrap gap-2">{actions}</div>
        <ErrorNotice error={finalize.error} />
        <p className="text-xs text-ink-soft">Độ chính xác nền trên tập đánh giá: {accText}</p>
        {base.measured && <p className="text-xs text-ink-soft">{base.notice_vi}</p>}
        <p className="text-xs text-ink-soft">Máy có thể sai: đọc tin gốc trước khi theo.</p>
      </div>
    </section>
  );
}
