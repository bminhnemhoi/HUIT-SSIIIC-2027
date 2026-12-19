"use client";

import { Loader2Icon } from "lucide-react";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { HOUSEHOLD_ROLES } from "@/lib/api/gd1";
import { useHouseholdCandidates, useLinkHousehold, useUnlinkHousehold } from "@/lib/api/queries-households";
import { formatHouseholdDistance, householdThonLabel } from "@/lib/household-state";
import { useIdentity } from "@/lib/identity";
import { REASON_PII_HINT } from "@/lib/permissions";
import { ErrorNotice } from "./error-notice";

/** Nút phụ: nền dịu, cao 40 px, cùng kiểu với thẻ rà soát hộ. */
const QUIET_BUTTON =
  "inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-control bg-secondary px-4 text-ui-sm font-semibold text-ink transition-colors hover:bg-select focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-default disabled:text-ink-faint";

const FIELD =
  "w-full rounded-control border border-rule-strong bg-panel px-3 text-ui-base text-ink outline-none placeholder:text-ink-faint focus-visible:border-primary";
const LABEL = "mb-2 block text-ui-sm font-medium text-ink-soft";

/**
 * Liên kết hộ còn hiệu lực của sự vụ. Máy chủ trả trong chi tiết sự vụ (`service/center.py:incident_detail`,
 * trường `household_links`); `types.ts` chưa khai báo nên đọc qua kiểu cục bộ này.
 */
export interface LinkedHousehold {
  household_id: string;
  method: string;
  distance_m: number | null;
}

/**
 * Gắn hộ vào sự vụ (F38 T044, AC-F38-21, AC-F38-22): chỉ người trực xã và người chỉ huy.
 * Có ứng viên mà chưa gắn thì hiện danh sách kèm khoảng cách; người trực chọn rồi bấm gắn. Không tự gắn.
 * Đã gắn rồi thì chỉ hiện hộ đã gắn và nút gỡ (gắn nhầm thì gỡ được, phải ghi lý do).
 */
export function HouseholdLink({
  incidentId,
  linked = [],
}: {
  incidentId: string;
  linked?: LinkedHousehold[];
}) {
  const identity = useIdentity();
  if (!HOUSEHOLD_ROLES.includes(identity.role)) return null;
  // Đổi sự vụ thì dựng lại phần này: mã hộ đã gỡ ở sự vụ trước không được ẩn nhầm hộ của sự vụ mới.
  return <HouseholdLinkPanel key={incidentId} incidentId={incidentId} linked={linked} />;
}

function HouseholdLinkPanel({ incidentId, linked }: { incidentId: string; linked: LinkedHousehold[] }) {
  const [gone, setGone] = useState<string[]>([]);
  const visible = linked.filter((l) => !gone.includes(l.household_id));

  // Chưa gắn hộ nào: chỉ hiện hộp chọn khi máy chủ trả ứng viên; không có ứng viên thì phần này không hiện gì.
  if (visible.length === 0) return <CandidatePicker incidentId={incidentId} />;

  return (
    <section>
      <h3 className="mb-2 text-ui-sm font-semibold text-ink-soft">Hộ gắn với sự vụ</h3>
      <ul className="divide-y divide-rule overflow-hidden rounded-control border border-rule">
        {visible.map((l) => (
          <li key={l.household_id} className="px-3 py-2 text-ui-sm">
            <LinkedRow
              incidentId={incidentId}
              householdId={l.household_id}
              distance={l.distance_m}
              onUnlinked={() => setGone((g) => [...g, l.household_id])}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Một hộ đã gắn: mã hộ, khoảng cách nếu có, và nút gỡ kèm ô lý do. */
function LinkedRow({
  incidentId,
  householdId,
  distance,
  onUnlinked,
}: {
  incidentId: string;
  householdId: string;
  distance: number | null;
  onUnlinked: () => void;
}) {
  const [unlinkOpen, setUnlinkOpen] = useState(false);
  return (
    <>
      <p className="text-ink">
        Đã gắn hộ <span className="font-semibold">{householdId}</span>
        {distance != null && <> · {formatHouseholdDistance(distance)}</>}
      </p>
      {unlinkOpen ? (
        <UnlinkForm
          incidentId={incidentId}
          householdId={householdId}
          onDone={() => {
            setUnlinkOpen(false);
            onUnlinked();
          }}
          onCancel={() => setUnlinkOpen(false)}
        />
      ) : (
        <button type="button" onClick={() => setUnlinkOpen(true)} className={`${QUIET_BUTTON} mt-2`}>
          Gỡ gắn
        </button>
      )}
    </>
  );
}

/** Chỉ gọi máy chủ khi sự vụ chưa gắn hộ nào; không có ứng viên thì không hiện gì. */
function CandidatePicker({ incidentId }: { incidentId: string }) {
  const q = useHouseholdCandidates(incidentId, true);
  const link = useLinkHousehold();
  const [chosen, setChosen] = useState("");

  if (!q.data || q.data.length === 0) return null;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const pick = q.data?.find((c) => c.household_id === chosen);
    if (!pick) return;
    link.mutate(
      { incidentId, householdId: pick.household_id },
      {
        onSuccess: () => {
          toast.success(`Đã gắn hộ ${pick.household_id}`);
          setChosen("");
        },
      },
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <p className="text-ui-sm text-ink-soft">Chưa gắn chắc. Chọn hộ đúng với sự vụ này:</p>
      <fieldset>
        <legend className={LABEL}>Hộ gần nhất</legend>
        <div className="divide-y divide-rule overflow-hidden rounded-control border border-rule">
          {q.data.map((c) => (
            <label
              key={c.household_id}
              className="flex min-h-10 cursor-pointer items-center gap-2 px-3 py-2 text-ui-sm text-ink transition-colors hover:bg-secondary has-focus-visible:outline-2 has-focus-visible:outline-offset-[-2px] has-focus-visible:outline-ring"
            >
              <input
                type="radio"
                name={`household-link-${incidentId}`}
                value={c.household_id}
                checked={chosen === c.household_id}
                onChange={() => setChosen(c.household_id)}
                className="size-4 accent-primary"
              />
              <span className="min-w-0">
                <span className="font-semibold">{c.household_id}</span> · {householdThonLabel(c.thon)}
              </span>
              <span className="ml-auto shrink-0 text-xs text-ink-soft tabular">{formatHouseholdDistance(c.distance_m)}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="flex justify-end">
        <button type="submit" disabled={link.isPending || !chosen} className={QUIET_BUTTON}>
          {link.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
          Gắn hộ này
        </button>
      </div>
      <ErrorNotice error={link.error} />
    </form>
  );
}

/** Gỡ gắn phải ghi lý do (máy chủ chặn thiếu lý do); hộ về trạng thái trước lần gắn. */
function UnlinkForm({
  incidentId,
  householdId,
  onDone,
  onCancel,
}: {
  incidentId: string;
  householdId: string;
  onDone: () => void;
  onCancel: () => void;
}) {
  const m = useUnlinkHousehold();
  const [reason, setReason] = useState("");
  const id = `unlink-${householdId}`;
  const valid = reason.trim().length >= 3;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    m.mutate(
      { incidentId, householdId, reason: reason.trim() },
      {
        onSuccess: () => {
          toast.success("Đã gỡ gắn hộ");
          onDone();
        },
      },
    );
  };

  return (
    <form onSubmit={submit} className="mt-2 space-y-2">
      <label htmlFor={`${id}-reason`} className={LABEL}>
        Lý do gỡ gắn
      </label>
      <textarea
        id={`${id}-reason`}
        autoFocus
        rows={2}
        required
        minLength={3}
        maxLength={200}
        value={reason}
        aria-describedby={`${id}-hint`}
        onChange={(e) => setReason(e.target.value)}
        className={`${FIELD} min-h-16 py-2`}
      />
      <p id={`${id}-hint`} className="text-xs text-ink-soft">
        {REASON_PII_HINT}
      </p>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onCancel} className={QUIET_BUTTON}>
          Thôi
        </button>
        <button type="submit" disabled={m.isPending || !valid} className={QUIET_BUTTON}>
          {m.isPending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
          Gỡ gắn
        </button>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
