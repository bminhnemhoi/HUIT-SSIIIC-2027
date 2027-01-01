"use client";

import { ArrowLeftIcon, Loader2Icon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { HOUSEHOLD_ROLES } from "@/lib/api/gd1";
import { useHouseholdCoverage, useHouseholdReview, useRequestHouseholdCheck } from "@/lib/api/gd1-queries";
import type { HouseholdCoverage, HouseholdReviewRow } from "@/lib/api/gd1-types";
import { useIdentity } from "@/lib/identity";
import { signedCm } from "@/lib/sandbox";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { BulkStatusForm, HouseholdStatusForm } from "./household-status-form";

/** Tỉ lệ hộ trong vùng ngập đã rõ tình trạng dưới mức này thì ô độ phủ chuyển sang cảnh báo. */
const COVERAGE_WARN_BELOW = 0.8;
/** Số hộ mỗi lượt đọc của thẻ Rà soát hộ: đủ cho cả hàng của một xã trong một lần mở. */
const REVIEW_PAGE_SIZE = 200;

/** Nút phụ: nền dịu, cao 40 px, vòng tiêu điểm của toàn ứng dụng. */
const QUIET_BUTTON =
  "inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-select disabled:cursor-default disabled:text-ink-faint";

/** Dòng độ phủ "Đã rõ X / Y hộ trong vùng ngập", kèm số hộ ngoài ảnh vệ tinh; tỉ lệ dưới 0,8 thì cảnh báo bằng chữ và data-tone. */
function CoverageText({ coverage }: { coverage: Pick<HouseholdCoverage, "known" | "in_flood" | "ratio" | "outside_image"> }) {
  const outside = coverage.outside_image ?? 0;
  if (coverage.in_flood <= 0 && outside <= 0) return null;
  const warn = coverage.ratio != null && coverage.ratio < COVERAGE_WARN_BELOW;
  return (
    <span data-tone={warn ? "warn" : undefined} className={warn ? "font-medium text-review-ink" : "text-ink-soft"}>
      Đã rõ {coverage.known} / {coverage.in_flood} hộ trong vùng ngập
      {outside > 0 && `; ${outside} hộ ngoài ảnh vệ tinh, chưa biết có ngập hay không`}
    </span>
  );
}

/**
 * Dòng cuối khối hàng đợi (F12 T048): số hộ trong vùng ngập chưa rõ tình trạng và độ phủ; cả dòng là một nút mở
 * thẻ "Rà soát hộ". Ẩn với vai không xem được sổ hộ, khi chưa đọc được lần nào, và khi không còn hộ nào.
 */
export function HouseholdFooter({ onOpen }: { onOpen: () => void }) {
  const identity = useIdentity();
  if (!HOUSEHOLD_ROLES.includes(identity.role)) return null;
  return <HouseholdFooterButton onOpen={onOpen} />;
}

function HouseholdFooterButton({ onOpen }: { onOpen: () => void }) {
  // Dòng chỉ cần tổng số hộ của cả hàng nên xin đúng một dòng.
  const review = useHouseholdReview(1, 1);
  const coverage = useHouseholdCoverage();
  // Lần đọc lại bị lỗi mạng thì giữ số cũ: dòng này biến mất sẽ bị hiểu là không còn hộ nào.
  if (!review.data) return null;
  const total = review.data.total;
  if (total <= 0) return null;
  const cov = coverage.data;
  return (
    <button
      type="button"
      onClick={onOpen}
      className="flex min-h-10 shrink-0 items-center justify-between gap-2 border-t border-rule px-5 py-1 text-left text-xs text-ink-soft outline-offset-[-2px] transition-colors hover:bg-secondary hover:text-ink"
    >
      <span className="shrink-0 whitespace-nowrap">
        <b className="font-semibold text-ink tabular">{total}</b> hộ chưa rõ tình trạng
      </span>
      {cov && cov.in_flood > 0 && (
        <span className="min-w-0 text-right leading-tight">
          <CoverageText coverage={cov} />
        </span>
      )}
    </button>
  );
}

/**
 * Đầu chung của các thẻ thay chỗ hàng đợi trong khối trái ("Rà soát hộ", "Tin cần người xem"): nút quay lại hàng
 * đợi và tiêu đề thẻ. Dùng chung một chỗ để hai thẻ cùng khung, không chép lại.
 */
export function PanelHeader({ title, onClose }: { title: string; onClose: () => void }) {
  return (
    <header className="flex shrink-0 items-center gap-2 px-3 pt-3 pb-2">
      <button
        type="button"
        aria-label="Về hàng đợi"
        onClick={onClose}
        className="grid size-10 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
      >
        <ArrowLeftIcon className="size-5" aria-hidden />
      </button>
      <h1 className="min-w-0 font-display text-ui-xl leading-tight [text-wrap:balance]">{title}</h1>
    </header>
  );
}

/**
 * Lý do do máy chủ ghép "cờ · cờ · im lặng X giờ · ghi chú": cờ đã có dòng riêng nên bỏ khỏi đây, và im lặng từ hai
 * ngày trở lên thì nói bằng ngày.
 */
export function householdReason(r: Pick<HouseholdReviewRow, "reason_vi" | "flags" | "silent_minutes" | "basis">): string {
  // Dòng mô phỏng (F40) và dòng ngoài ảnh vệ tinh có thêm một phần đứng đầu; phần đó hiện thành nhãn riêng.
  const skip = r.flags.length + (r.basis === "mo_phong" || r.basis === "ngoai_anh" ? 1 : 0);
  const rest = r.reason_vi.split(" · ").slice(skip).join(" · ") || r.reason_vi;
  const days = Math.floor((r.silent_minutes ?? 0) / 1440);
  const text = days >= 2 ? rest.replace(/im lặng \d+ giờ( \d+ phút)?/i, `im lặng ${days} ngày`) : rest;
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** "Thôn 2" giữ nguyên; dữ liệu chỉ ghi số ("2") thì thêm chữ "Thôn". */
function thonLabel(thon: string): string {
  const t = thon.trim();
  return /^thôn\b/i.test(t) ? t : `Thôn ${t}`;
}

/**
 * Thẻ "Rà soát hộ" (F12 T048, AC-F12-18, AC-F12-19): thay chỗ hàng đợi sự vụ trong cùng khung. Hộ trong vùng ngập
 * chưa rõ tình trạng hoặc mất liên lạc, xếp theo thứ tự của máy chủ; nút "Đề nghị cử người kiểm tra" chỉ tạo đề nghị
 * chờ người chỉ huy, không tự sinh sự vụ.
 */
export function HouseholdReview({ onClose }: { onClose: () => void }) {
  const identity = useIdentity();
  if (!HOUSEHOLD_ROLES.includes(identity.role)) return null;
  return <HouseholdReviewPanel onClose={onClose} />;
}

function HouseholdReviewPanel({ onClose }: { onClose: () => void }) {
  const review = useHouseholdReview(1, REVIEW_PAGE_SIZE);
  const coverage = useHouseholdCoverage();
  const check = useRequestHouseholdCheck();
  // Một biểu mẫu mở mỗi lúc: ghi một hộ hoặc dán nhiều mã. Dữ liệu tự cập nhật không đụng tới lựa chọn này.
  const [form, setForm] = useState<{ kind: "bulk" } | { kind: "row"; id: string } | null>(null);
  const rows = review.data?.rows ?? [];
  const total = review.data?.total ?? 0;
  const cov = coverage.data;
  const ask = (householdId: string) => {
    send(check, { householdId }, { confirm: () => toast.success("Đã gửi đề nghị cho người chỉ huy") });
  };

  return (
    <section aria-label="Rà soát hộ" className="flex min-h-0 flex-auto flex-col">
      <PanelHeader title="Hộ chưa rõ tình trạng" onClose={onClose} />

      {cov && cov.in_flood > 0 && (
        <p className="shrink-0 px-5 pb-3 text-ui-sm">
          <CoverageText coverage={cov} />
        </p>
      )}

      {form?.kind === "bulk" ? (
        <BulkStatusForm onDone={() => setForm(null)} />
      ) : (
        <div className="shrink-0 px-5 pb-3">
          <button
            type="button"
            onClick={() => setForm({ kind: "bulk" })}
            className="text-ui-sm font-semibold text-ink-soft underline-offset-4 transition-colors hover:text-ink hover:underline"
          >
            Ghi hàng loạt cho điểm sơ tán
          </button>
        </div>
      )}

      <ul
        aria-label="Hộ chưa rõ tình trạng"
        aria-busy={review.isPending}
        className="min-h-0 flex-auto divide-y divide-rule overflow-y-auto overscroll-contain p-2"
      >
        {review.isPending &&
          Array.from({ length: 3 }).map((_, i) => (
            <li key={i} className="space-y-2 px-3 py-3" aria-hidden>
              <div className="h-4 w-1/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              <div className="h-3 w-2/3 animate-pulse rounded-full bg-secondary motion-reduce:animate-none" />
              <div className="h-10 w-44 animate-pulse rounded-control bg-secondary motion-reduce:animate-none" />
            </li>
          ))}
        {review.isError && !review.data && (
          <li className="px-3 py-3">
            <ErrorNotice error={review.error} />
          </li>
        )}
        {review.data && rows.length === 0 && (
          <li className="px-3 py-3 text-ui-sm text-ink-soft">Không còn hộ nào chưa rõ tình trạng.</li>
        )}
        {review.data &&
          rows.map((r) => (
            <HouseholdRow
              key={r.household_id}
              row={r}
              busy={check.isPending && check.variables?.householdId === r.household_id}
              error={check.variables?.householdId === r.household_id ? check.error : null}
              onRequest={() => ask(r.household_id)}
              statusOpen={form?.kind === "row" && form.id === r.household_id}
              onToggleStatus={() =>
                setForm(form?.kind === "row" && form.id === r.household_id ? null : { kind: "row", id: r.household_id })
              }
              onStatusDone={() => setForm(null)}
            />
          ))}
        {total > rows.length && rows.length > 0 && (
          <li className="px-3 py-3 text-ui-sm text-ink-soft">
            Hiện {rows.length} trên {total} hộ, xếp theo thứ tự cần kiểm tra trước.
          </li>
        )}
      </ul>
    </section>
  );
}

function HouseholdRow({
  row: r,
  busy,
  error,
  onRequest,
  statusOpen,
  onToggleStatus,
  onStatusDone,
}: {
  row: HouseholdReviewRow;
  busy: boolean;
  error: unknown;
  onRequest: () => void;
  statusOpen: boolean;
  onToggleStatus: () => void;
  onStatusDone: () => void;
}) {
  return (
    <li className="px-3 py-3">
      <div className="flex items-baseline justify-between gap-2">
        <span className="min-w-0 text-ui-md font-semibold text-ink">{thonLabel(r.thon)} <span className="text-ui-sm font-normal text-ink-soft">{r.household_id}</span></span>
        <span className="shrink-0 text-ui-sm text-ink-soft tabular">{r.members} người</span>
      </div>
      {r.simulated_stage_delta_cm != null && (
        <p className="mt-1 w-fit rounded-control bg-secondary px-2 py-1 text-ui-xs font-semibold text-ink">
          Theo mô phỏng {signedCm(r.simulated_stage_delta_cm)}, chưa ngập
        </p>
      )}
      {r.basis === "ngoai_anh" && (
        <p className="mt-1 w-fit rounded-control bg-secondary px-2 py-1 text-ui-xs font-semibold text-ink">
          Ngoài ảnh vệ tinh, chưa biết có ngập
        </p>
      )}
      {r.flags.length > 0 && <p className="mt-0.5 text-xs text-ink-soft">{r.flags.join(", ")}</p>}
      <p className="mt-1 text-ui-sm text-ink">{householdReason(r)}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        {r.open_check_request_id ? (
          <p className="text-ui-sm text-ink-soft">Đã đề nghị, chờ người chỉ huy</p>
        ) : (
          <button type="button" onClick={onRequest} disabled={busy} className={QUIET_BUTTON}>
            {busy && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
            Đề nghị cử người kiểm tra
          </button>
        )}
        <button
          type="button"
          aria-expanded={statusOpen}
          onClick={onToggleStatus}
          className={QUIET_BUTTON}
        >
          Ghi tình trạng
        </button>
      </div>
      {statusOpen && <HouseholdStatusForm householdId={r.household_id} onDone={onStatusDone} />}
      {error ? <ErrorNotice error={error} /> : null}
    </li>
  );
}
