"use client";

import { cn } from "@/lib/utils";
import { CrosshairIcon, EllipsisIcon, Loader2Icon } from "lucide-react";
import { DropdownMenu } from "radix-ui";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { toast } from "sonner";
import { ESCALATION_ROLES, FIELD_EDIT_ROLES, HANDOVER_ROLES } from "@/lib/api/gd1";
import { useCallbackAction, useLocationAction, usePriorityAction, useReviewAction } from "@/lib/api/queries";
import type { CallbackResult, IncidentDetail, Priority, ReviewAction } from "@/lib/api/types";
import { useIdentity, roleLabel } from "@/lib/identity";
import { canDecidePriority, REASON_PII_HINT, visibleTab, type ActionTab } from "@/lib/permissions";
import { CALLBACK_VI, CLOSED_STATES, PRIORITY_LONG_VI } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import {
  priorityConfirmCopy,
  priorityConfirmSnapshot,
  prioritySnapshotValid,
  rejectConfirmSnapshot,
  rejectIncidentCopy,
  rejectSnapshotValid,
  type ConfirmCopy,
  type PriorityConfirmSnapshot,
  type RejectConfirmSnapshot,
} from "./confirm-copy";
import { EditFieldsForm } from "./edit-fields-form";
import { send, sendAndWait } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { HandoffCard } from "./handoff-card";
import { LocationFinder } from "./location-finder";
import { MergeForm } from "./merge-form";
import { Kbd } from "./queue";
import { ReturnQueueForm } from "./return-queue-form";
import { SplitForm } from "./split-form";

export interface PinControl {
  active: boolean;
  pending: [number, number] | null;
  start: () => void;
  cancel: () => void;
}

const LEVELS: Priority[] = ["P1", "P2", "P3"];
const CALLBACKS: CallbackResult[] = ["xac_nhan", "da_an_toan", "chua_lien_lac_duoc", "sai_thong_tin"];
/** Chữ ngắn trên nút kết quả gọi lại; nhật ký vẫn ghi câu đầy đủ của `CALLBACK_VI`. */
const CALLBACK_SHORT: Record<CallbackResult, string> = {
  xac_nhan: "Còn nguy hiểm",
  da_an_toan: "Đã an toàn",
  chua_lien_lac_duoc: "Chưa gọi được",
  sai_thong_tin: "Tin sai",
};

export const ACTION_LABEL: Record<ActionTab, string> = {
  "goi-lai": "Gọi lại",
  ghim: "Ghim vị trí",
  "doi-muc": "Đổi mức",
  duyet: "Duyệt",
  sua: "Sửa thông tin",
  tach: "Tách tin ra",
  gop: "Gộp sự vụ khác vào đây",
  chuyen: "Chuyển 113, 114, 115",
  "tra-ve": "Trả về hàng chờ xã",
};

/** Năm thao tác ít dùng trong menu "⋯"; phần còn lại là bốn thẻ chính trên hàng nút. */
const MENU_TABS: ActionTab[] = ["sua", "tach", "gop", "chuyen", "tra-ve"];
const isMenuTab = (t: ActionTab | null): t is (typeof MENU_TABS)[number] => t != null && MENU_TABS.includes(t);

/** Nút chính, đặc màu mực tím. Mỗi lúc chỉ một nút như vậy trên khối chi tiết. */
export const SOLID =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-primary px-4 font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-default disabled:bg-secondary disabled:text-ink-faint";
export const QUIET =
  "inline-flex h-10 items-center justify-center gap-2 rounded-control bg-secondary px-4 font-semibold text-ink transition-colors hover:bg-muted";
export const FIELD =
  "w-full rounded-control border border-input bg-background px-3 text-ui-base text-ink outline-none placeholder:text-ink-faint focus-visible:border-primary";
export const LABEL = "mb-2 block text-ui-sm font-medium text-ink-soft";

/**
 * Nút nối liền nhau dạng radio (chọn một): chỉ bo hai đầu ngoài, chỗ nối để vuông. `cols` = 2 xếp lưới 2×2 (bốn
 * lựa chọn trong khối 372–400 px), khi đó bo bốn góc ngoài của lưới.
 */
function Segmented<T extends string>({
  name,
  legend,
  options,
  value,
  onChange,
  cols,
}: {
  name: string;
  legend: string;
  options: { value: T; label: ReactNode; disabled?: boolean }[];
  value: T | "";
  onChange: (v: T) => void;
  cols?: 2;
}) {
  const n = options.length;
  return (
    <fieldset>
      <legend className={LABEL}>{legend}</legend>
      <div className={cn("grid", cols === 2 ? "grid-cols-2" : "auto-cols-fr grid-flow-col")}>
        {options.map((o, i) => {
          const corner =
            cols === 2
              ? [i === 0 && "rounded-tl-control", i === 1 && "rounded-tr-control", i === n - 2 && "rounded-bl-control", i === n - 1 && "rounded-br-control"]
              : [i === 0 && "rounded-l-control", i === n - 1 && "rounded-r-control"];
          const edge = cols === 2 ? [i % 2 === 1 && "-ml-px", i >= 2 && "-mt-px"] : [i > 0 && "-ml-px"];
          return (
            <label
              key={o.value}
              className={cn(
                "relative flex h-10 cursor-pointer items-center justify-center border border-rule-strong px-2 text-center text-ui-sm whitespace-nowrap transition-colors hover:bg-secondary",
                "has-checked:z-10 has-checked:border-ink has-checked:bg-ink has-checked:font-semibold has-checked:text-background",
                "has-focus-visible:z-20 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring",
                "has-disabled:cursor-not-allowed has-disabled:text-ink-faint has-disabled:hover:bg-transparent",
                ...corner,
                ...edge,
              )}
            >
              <input
                type="radio"
                name={name}
                value={o.value}
                checked={value === o.value}
                disabled={o.disabled}
                onChange={() => onChange(o.value)}
                className="absolute inset-0 m-0 cursor-pointer appearance-none opacity-0 disabled:cursor-not-allowed"
              />
              {o.label}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export function Submit({ pending, children, disabled, joined }: { pending: boolean; children: ReactNode; disabled?: boolean; joined?: boolean }) {
  return (
    <button
      type="submit"
      disabled={pending || disabled}
      className={cn(SOLID, "shrink-0 whitespace-nowrap", joined && "rounded-l-none")}
    >
      {pending && <Loader2Icon className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

/**
 * Ba nút thao tác (Gọi lại, Ghim vị trí, Đổi mức; sự vụ chờ duyệt thì "Duyệt" thay "Đổi mức"), nút "⋯" cho các thao tác ít
 * dùng (sửa thông tin, tách tin ra, gộp sự vụ khác vào đây, chuyển 113/114/115, trả về hàng chờ xã) và form của nút đang
 * mở. Form chỉ bung khi bấm, mỗi lúc một form. Khi form mở, nút của nó chuyển nền tím nhạt để nút gửi trong form là nút
 * chính duy nhất. Nút "⋯" nằm ngoài `role="tablist"` vì các mục của nó là lệnh, không phải thẻ.
 */
export function IncidentActions({
  detail,
  pin,
  open,
  onOpen,
}: {
  detail: IncidentDetail;
  pin: PinControl;
  open: ActionTab | null;
  onOpen: (tab: ActionTab | null) => void;
}) {
  const identity = useIdentity();
  // F13 T013, ma trận F26: bốn thao tác chỉ dành cho cán bộ trực xã và người chỉ huy, đúng với máy chủ (vai khác nhận
  // 403); vai khác chỉ xem.
  const mayDecide = canDecidePriority(identity.role);
  const review = detail.pending_review;
  const pinning = pin.active || pin.pending != null;
  // F13 T030: đang chờ người trực chọn mức độc lập thì chưa mở "Duyệt" và "Đổi mức" (máy chưa hiện đề xuất).
  const blindPending = detail.blind_pending === true;
  const tabOpts = { role: identity.role, pendingReview: review, noLocation: false, blindPending };

  // Mục của menu "⋯" theo vai và trạng thái sự vụ (đúng bảng quyền của máy chủ); không có mục nào thì không hiện nút.
  // Tách và gộp chỉ với sự vụ còn mở (đã đóng thì máy chủ từ chối); tách cần ít nhất hai tin mới đáng mở.
  const closed = CLOSED_STATES.includes(detail.state);
  const maySplitMerge = FIELD_EDIT_ROLES.includes(identity.role) && !closed;
  const menu: ActionTab[] = [
    ...(FIELD_EDIT_ROLES.includes(identity.role) ? (["sua"] as const) : []),
    ...(maySplitMerge && detail.requests.length >= 2 ? (["tach"] as const) : []),
    ...(maySplitMerge ? (["gop"] as const) : []),
    ...(HANDOVER_ROLES.includes(identity.role) ? (["chuyen"] as const) : []),
    ...(detail.state === "ESCALATED" && ESCALATION_ROLES.includes(identity.role) ? (["tra-ve"] as const) : []),
  ];
  const hasMenu = menu.length > 0;
  const raw: ActionTab | null = pinning
    ? "ghim"
    : open != null && visibleTab(open, tabOpts) == null
      ? null
      : open === "duyet" && !review
        ? null
        : open;
  // Thao tác trong menu đã không còn dùng được (đổi vai, sự vụ hết ESCALATED) thì đóng form.
  const current: ActionTab | null = raw != null && isMenuTab(raw) && !menu.includes(raw) ? null : raw;
  // Form nằm trên hàng nút (như file mẫu), nên khi người trực mở form thì đưa con trỏ vào ô đầu tiên của form: dùng
  // bàn phím không phải Tab vòng lên. Bấm chuột thì không thấy viền con trỏ (chỉ hiện với bàn phím).
  const panelRef = useRef<HTMLDivElement>(null);
  const focusForm = useRef(false);
  // Chọn mục trong menu thì Radix tự trả con trỏ về nút "⋯"; nhường con trỏ cho form vừa mở (effect bên dưới).
  const fromMenu = useRef(false);
  useEffect(() => {
    if (!current || !focusForm.current) return;
    focusForm.current = false;
    panelRef.current?.querySelector<HTMLElement>("input:not(:disabled), select, textarea, button:not(:disabled)")?.focus();
  }, [current]);

  if (!mayDecide) {
    return (
      <section aria-label="Thao tác của người trực" className="shrink-0 border-t border-rule px-5 py-4">
        <p className="text-ui-sm text-ink-soft">
          Vai trò {roleLabel(identity.role)} chỉ xem sự vụ. Duyệt, gọi lại, ghim vị trí và đổi mức dành cho cán bộ trực xã
          và người chỉ huy.
        </p>
      </section>
    );
  }

  const baseTabs: ActionTab[] = review ? ["goi-lai", "ghim", "duyet"] : ["goi-lai", "ghim", "doi-muc"];
  const tabs: ActionTab[] = baseTabs.filter((t) => visibleTab(t, tabOpts) != null);
  const primary: ActionTab = review && !blindPending ? "duyet" : "goi-lai";
  const toggle = (t: ActionTab) => {
    if (current === t) {
      fromMenu.current = false;
      if (t === "ghim") pin.cancel();
      onOpen(null);
      return;
    }
    if (pinning) pin.cancel();
    focusForm.current = true;
    onOpen(t);
    if (t === "ghim") pin.start();
  };
  const menuOpen = isMenuTab(current);

  return (
    <section aria-label="Thao tác của người trực" className="shrink-0">
      {current && (
        <div
          ref={panelRef}
          id={`act-${current}`}
          role={menuOpen ? "region" : "tabpanel"}
          aria-label={menuOpen ? ACTION_LABEL[current] : undefined}
          aria-labelledby={menuOpen ? undefined : `act-tab-${current}`}
          className="border-t border-rule px-5 pt-4"
        >
          {current === "goi-lai" && <CallbackForm id={detail.incident_id} done={() => onOpen(null)} />}
          {current === "ghim" && <LocationForm detail={detail} pin={pin} done={() => onOpen(null)} />}
          {current === "doi-muc" && <PriorityForm detail={detail} done={() => onOpen(null)} />}
          {current === "duyet" && <ReviewForm detail={detail} done={() => onOpen(null)} />}
          {current === "sua" && <EditFieldsForm detail={detail} done={() => onOpen(null)} />}
          {current === "chuyen" && <HandoffCard id={detail.incident_id} done={() => onOpen(null)} />}
          {current === "tach" && <SplitForm detail={detail} done={() => onOpen(null)} />}
          {current === "gop" && <MergeForm detail={detail} done={() => onOpen(null)} />}
          {current === "tra-ve" && <ReturnQueueForm id={detail.incident_id} done={() => onOpen(null)} />}
        </div>
      )}
      <div
        className={cn(
          "grid gap-2 px-5 pt-4 pb-5",
          !current && "border-t border-rule",
          hasMenu ? "grid-cols-[1fr_1fr_1fr_40px]" : "grid-cols-3",
        )}
      >
        <div role="tablist" aria-label="Thao tác" className={cn("col-span-3 grid gap-2", tabs.length === 2 ? "grid-cols-2" : "grid-cols-3")}>
          {tabs.map((t) => {
            const on = current === t;
            return (
              <button
                key={t}
                id={`act-tab-${t}`}
                type="button"
                role="tab"
                aria-selected={on}
                aria-controls={on ? `act-${t}` : undefined}
                onClick={() => toggle(t)}
                className={cn(
                  on ? "inline-flex h-10 items-center justify-center rounded-control bg-select font-semibold text-primary" : current === null && t === primary ? SOLID : QUIET,
                  "px-2",
                )}
              >
                {ACTION_LABEL[t]}
              </button>
            );
          })}
        </div>
        {hasMenu && (
          <DropdownMenu.Root>
            <DropdownMenu.Trigger asChild>
              <button
                type="button"
                aria-label="Thao tác khác"
                className={cn(
                  menuOpen ? "inline-flex h-10 items-center justify-center rounded-control bg-select text-primary" : cn(QUIET, "px-0"),
                )}
              >
                <EllipsisIcon className="size-4" aria-hidden />
              </button>
            </DropdownMenu.Trigger>
            <DropdownMenu.Portal>
              <DropdownMenu.Content
                align="end"
                sideOffset={4}
                onCloseAutoFocus={(e) => {
                  if (!fromMenu.current) return;
                  fromMenu.current = false;
                  e.preventDefault();
                }}
                className="z-50 min-w-44 rounded-control border border-rule-strong bg-panel p-1"
              >
                {menu.map((t) => (
                  <DropdownMenu.Item
                    key={t}
                    onSelect={() => {
                      fromMenu.current = true;
                      toggle(t);
                    }}
                    className="flex h-10 cursor-pointer items-center rounded-control px-3 text-ui-sm whitespace-nowrap text-ink outline-none select-none data-[highlighted]:bg-secondary"
                  >
                    {ACTION_LABEL[t]}
                  </DropdownMenu.Item>
                ))}
              </DropdownMenu.Content>
            </DropdownMenu.Portal>
          </DropdownMenu.Root>
        )}
      </div>
    </section>
  );
}

function CallbackForm({ id, done }: { id: string; done: () => void }) {
  const m = useCallbackAction();
  const [result, setResult] = useState<CallbackResult | "">("");
  // Ghi chú giữ nguyên khi đổi lựa chọn kết quả (hai trạng thái riêng).
  const [note, setNote] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!result) return;
    send(
      m,
      { id, body: { result, note: note.trim() } },
      {
        confirm: () => toast.success("Đã ghi kết quả gọi lại", { description: CALLBACK_VI[result] }),
        close: () => {
          setNote("");
          setResult("");
          done();
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-3">
      <Segmented
        name="cb-result"
        legend="Kết quả gọi lại"
        cols={2}
        value={result}
        onChange={setResult}
        options={CALLBACKS.map((c) => ({ value: c, label: CALLBACK_SHORT[c] }))}
      />
      <div>
        <label htmlFor="cb-note" className={LABEL}>
          Ghi chú (không ghi số điện thoại)
        </label>
        <div className="flex">
          <input
            id="cb-note"
            value={note}
            maxLength={500}
            autoComplete="off"
            onChange={(e) => setNote(e.target.value)}
            className={cn(FIELD, "h-10 min-w-0 flex-1 rounded-r-none border-r-0")}
          />
          <Submit pending={m.isPending} disabled={!result} joined>
            Ghi kết quả
          </Submit>
        </div>
      </div>
      {result === "sai_thong_tin" && <p className="text-ui-sm text-ink-soft">Sự vụ sẽ vào hàng chờ duyệt để bác bỏ.</p>}
      <p className="text-ui-sm text-ink-soft">“Còn nguy hiểm” mới chuyển sang Đã xác minh.</p>
      <ErrorNotice error={m.error} />
    </form>
  );
}

function inVietnam(lat: number, lon: number) {
  return lat >= 8 && lat <= 23.5 && lon >= 102 && lon <= 110.5;
}

function LocationForm({ detail, pin, done }: { detail: IncidentDetail; pin: PinControl; done: () => void }) {
  const m = useLocationAction();
  const [note, setNote] = useState("");
  const p = pin.pending;
  const outside = p != null && !inVietnam(p[1], p[0]);
  // Máy chủ từ chối điểm ngoài địa bàn (hợp đồng C2): nói rõ việc cần làm, điểm vẫn giữ trên bản đồ (F13 T022).
  const outOfArea = m.error instanceof Error && /ngoài địa bàn/i.test(m.error.message);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!p || outside) return;
    send(
      m,
      { id: detail.incident_id, body: { lat: p[1], lon: p[0], note: note.trim(), source: "ghim" } },
      {
        confirm: () => toast.success("Đã ghim vị trí", { description: `Sự vụ ${detail.ticket_code ?? detail.incident_id} được xếp lại mức.` }),
        close: () => {
          pin.cancel();
          setNote("");
          done();
        },
      },
    );
  };
  if (!pin.active && !p) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 pb-1">
        <p className="text-ui-sm text-ink-soft">Ghim điểm chính xác sau khi gọi lại xác nhận.</p>
        <button type="button" onClick={pin.start} className={QUIET}>
          <CrosshairIcon className="size-4" aria-hidden /> Chọn trên bản đồ <Kbd>G</Kbd>
        </button>
        <div className="w-full">
          <LocationFinder detail={detail} />
        </div>
      </div>
    );
  }
  if (!p) {
    // Nút "Ghim vị trí" vào thẳng chế độ bấm bản đồ, nên ô tìm theo địa chỉ phải có ngay ở đây.
    return (
      <div className="space-y-3 pb-1">
        <p className="flex items-center gap-2 text-ui-base font-medium" role="status">
          <CrosshairIcon className="size-4 shrink-0 text-primary" aria-hidden />
          Bấm vào bản đồ để đặt điểm. Esc để bỏ.
        </p>
        <LocationFinder detail={detail} onApplied={pin.cancel} />
      </div>
    );
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="grid grid-cols-[auto_1fr] items-end gap-3">
        <div>
          <p className={LABEL}>Điểm đã chọn</p>
          <p className={cn("h-10 rounded-control border border-rule px-3 font-mono text-xs leading-10", outside && "border-p1 text-p1-ink")}>
            {p[1].toFixed(5)}, {p[0].toFixed(5)}
          </p>
        </div>
        <div>
          <label htmlFor="loc-note" className={LABEL}>
            Mốc nhận diện (tùy chọn)
          </label>
          <input
            id="loc-note"
            value={note}
            maxLength={200}
            autoComplete="off"
            onChange={(e) => setNote(e.target.value)}
            className={cn(FIELD, "h-10")}
            placeholder="nhà mái tôn xanh cạnh trạm bơm"
          />
        </div>
      </div>
      {outside && <p className="text-ui-sm text-p1-ink">Điểm nằm ngoài lãnh thổ Việt Nam: chọn lại.</p>}
      {outOfArea && (
        <p role="alert" className="text-ui-sm font-medium text-p1-ink">
          Điểm nằm ngoài địa bàn: chọn lại. Sự vụ ở tỉnh khác thì chuyển cho địa phương đó.
        </p>
      )}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={pin.cancel} className={QUIET}>
          Bỏ điểm
        </button>
        <Submit pending={m.isPending} disabled={outside}>
          Xác nhận vị trí
        </Submit>
      </div>
      {!outOfArea && <ErrorNotice error={m.error} />}
    </form>
  );
}

export function ReasonField({ id, value, onChange, label }: { id: string; value: string; onChange: (v: string) => void; label: string }) {
  return (
    <div>
      <label htmlFor={id} className={LABEL}>
        {label}
      </label>
      <textarea
        id={id}
        value={value}
        aria-describedby={`${id}-hint`}
        required
        minLength={3}
        maxLength={500}
        rows={2}
        onChange={(e) => onChange(e.target.value)}
        className={cn(FIELD, "min-h-16 py-2")}
      />
      <p id={`${id}-hint`} className="mt-1 text-xs text-ink-soft">
        {REASON_PII_HINT}
      </p>
    </div>
  );
}

function PriorityForm({ detail, done }: { detail: IncidentDetail; done: () => void }) {
  const identity = useIdentity();
  const m = usePriorityAction();
  const [priority, setPriority] = useState<Priority | "">("");
  const [reason, setReason] = useState("");
  // F41 T053: hạ P1 mở hộp xác nhận; chốt sẵn mức mới và lý do đang hiển thị để hộp gửi đúng những gì nó hiện.
  const [confirm, setConfirm] = useState<{ snap: PriorityConfirmSnapshot; copy: ConfirmCopy } | null>(null);
  const lowering = detail.priority === "P1" && priority !== "" && priority !== "P1";
  // Dữ liệu tự làm mới: sự vụ không còn là P1 đó nữa thì hộp đóng, không gửi.
  const confirmLive = confirm != null && prioritySnapshotValid(confirm.snap, detail);
  if (confirm && !confirmLive) setConfirm(null);
  const sendPriority = async (to: Priority | "", text: string) => {
    if (!to || text.length < 3) return;
    await sendAndWait(
      m,
      { id: detail.incident_id, body: { priority: to, reason: text } },
      {
        confirm: () => toast.success(`Đã đổi mức sang ${to}`),
        close: () => {
          setReason("");
          done();
        },
      },
    );
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!priority || reason.trim().length < 3) return;
    const snap = priorityConfirmSnapshot({ incidentId: detail.incident_id, from: detail.priority, to: priority, reason });
    const copy = priorityConfirmCopy({ from: detail.priority, to: priority, reason, role: identity.role });
    if (snap && copy) {
      setConfirm({ snap, copy });
      return;
    }
    void sendPriority(priority, reason.trim()).catch(() => undefined);
  };
  return (
    <>
      <form onSubmit={submit} className="space-y-3">
        <Segmented
          name="pr-level"
          legend="Mức mới"
          value={priority}
          onChange={setPriority}
          options={LEVELS.map((p) => ({ value: p, label: p, disabled: p === detail.priority }))}
        />
        <ReasonField id="pr-reason" label="Lý do (bắt buộc)" value={reason} onChange={setReason} />
        <p className={cn("text-ui-sm", lowering ? "font-medium text-p1-ink" : "text-ink-soft")}>
          {lowering
            ? "Hạ mức P1: chỉ người được làm, phải có lý do, ghi nhật ký với danh tính của bạn."
            : priority
              ? PRIORITY_LONG_VI[priority]
              : "Mọi lần đổi mức đều ghi nhật ký."}
        </p>
        <div className="flex justify-end">
          <Submit pending={m.isPending} disabled={!priority || reason.trim().length < 3}>
            Đổi mức
          </Submit>
        </div>
        <ErrorNotice error={m.error} />
      </form>
      {confirm && confirmLive && (
        <ConfirmDialog
          open
          onOpenChange={(next) => !next && setConfirm(null)}
          title={confirm.copy.title}
          confirmLabel={confirm.copy.confirmLabel}
          tone={confirm.copy.destructive ? "destructive" : "default"}
          owner={confirm.copy.owner}
          entered={confirm.copy.entered}
          onConfirm={async () => {
            if (!prioritySnapshotValid(confirm.snap, detail)) {
              setConfirm(null);
              return;
            }
            await sendPriority(confirm.snap.to, confirm.snap.reason);
          }}
        >
          <p>{confirm.copy.consequence}</p>
        </ConfirmDialog>
      )}
    </>
  );
}

function ReviewForm({ detail, done }: { detail: IncidentDetail; done: () => void }) {
  const identity = useIdentity();
  const m = useReviewAction();
  const canKeep = detail.priority != null && detail.priority !== "CHO_NGUOI_DUYET";
  const [action, setAction] = useState<ReviewAction>(canKeep ? "giu_muc" : "doi_muc");
  const [priority, setPriority] = useState<Priority | "">("");
  const [reason, setReason] = useState("");
  // F41 T053: bác bỏ và hạ P1 qua thẻ Duyệt mở hộp xác nhận; giữ mức hoặc đổi mức khác gửi ngay như trước.
  const [confirm, setConfirm] = useState<
    | { kind: "reject"; snap: RejectConfirmSnapshot; copy: ConfirmCopy }
    | { kind: "priority"; snap: PriorityConfirmSnapshot; copy: ConfirmCopy }
    | null
  >(null);
  const confirmLive =
    confirm != null &&
    (confirm.kind === "reject"
      ? rejectSnapshotValid(confirm.snap, detail)
      : prioritySnapshotValid(confirm.snap, detail));
  if (confirm && !confirmLive) setConfirm(null);
  const needPriority = action === "doi_muc";
  const valid = reason.trim().length >= 3 && (!needPriority || priority !== "");
  const sendReview = async (body: { action: ReviewAction; priority: Priority | null; reason: string }) => {
    await sendAndWait(
      m,
      { id: detail.incident_id, body },
      {
        confirm: () => toast.success(body.action === "bac_bo" ? "Đã bác bỏ sự vụ" : "Đã duyệt mức ưu tiên"),
        close: () => {
          setReason("");
          done();
        },
      },
    );
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    const text = reason.trim();
    if (action === "bac_bo") {
      const snap = rejectConfirmSnapshot({ incidentId: detail.incident_id, ticketCode: detail.ticket_code, reason: text });
      const copy = rejectIncidentCopy({ ticketCode: detail.ticket_code, incidentId: detail.incident_id, reason: text, role: identity.role });
      setConfirm({ kind: "reject", snap, copy });
      return;
    }
    if (needPriority) {
      const snap = priorityConfirmSnapshot({
        incidentId: detail.incident_id,
        from: detail.priority,
        to: priority,
        reason: text,
        viaReview: true,
      });
      const copy = priorityConfirmCopy({ from: detail.priority, to: priority, reason: text, role: identity.role, viaReview: true });
      if (snap && copy) {
        setConfirm({ kind: "priority", snap, copy });
        return;
      }
    }
    void sendReview({
      action,
      priority: needPriority ? (priority as Priority) : null,
      reason: text,
    }).catch(() => undefined);
  };
  return (
    <>
      <form onSubmit={submit} className="space-y-3">
        <Segmented
          name="rv-action"
          legend="Quyết định duyệt"
          value={action}
          onChange={setAction}
          options={[
            { value: "giu_muc", label: `Giữ mức${canKeep ? ` ${detail.priority}` : ""}`, disabled: !canKeep },
            { value: "doi_muc", label: "Mức khác" },
            { value: "bac_bo", label: "Bác bỏ" },
          ]}
        />
        {!canKeep && <p className="text-ui-sm text-ink-soft">Hệ thống chưa tự xếp mức: người duyệt chọn P1, P2 hoặc P3.</p>}
        {needPriority && (
          <Segmented name="rv-level" legend="Mức" value={priority} onChange={setPriority} options={LEVELS.map((p) => ({ value: p, label: p }))} />
        )}
        <ReasonField
          id="rv-reason"
          label={`Lý do (bắt buộc${action === "bac_bo" ? "; chỉ người được bác bỏ, tin mới mâu thuẫn sẽ mở lại sự vụ" : ""})`}
          value={reason}
          onChange={setReason}
        />
        <div className="flex justify-end">
          <Submit pending={m.isPending} disabled={!valid}>
            {action === "bac_bo" ? "Bác bỏ" : "Duyệt"}
          </Submit>
        </div>
        <ErrorNotice error={m.error} />
      </form>
      {confirm && confirmLive && (
        <ConfirmDialog
          open
          onOpenChange={(next) => !next && setConfirm(null)}
          title={confirm.copy.title}
          confirmLabel={confirm.copy.confirmLabel}
          tone={confirm.copy.destructive ? "destructive" : "default"}
          owner={confirm.copy.owner}
          entered={confirm.copy.entered}
          onConfirm={async () => {
            if (confirm.kind === "reject") {
              if (!rejectSnapshotValid(confirm.snap, detail)) {
                setConfirm(null);
                return;
              }
              await sendReview({ action: "bac_bo", priority: null, reason: confirm.snap.reason });
              return;
            }
            if (!prioritySnapshotValid(confirm.snap, detail)) {
              setConfirm(null);
              return;
            }
            await sendReview({ action: "doi_muc", priority: confirm.snap.to, reason: confirm.snap.reason });
          }}
        >
          <p>{confirm.copy.consequence}</p>
        </ConfirmDialog>
      )}
    </>
  );
}
