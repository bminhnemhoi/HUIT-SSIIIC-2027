"use client";

import { cn } from "cn";
import { CrosshairIcon, Loader2Icon } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { useCallbackAction, useLocationAction, usePriorityAction, useReviewAction } from "@/lib/api/queries";
import type { CallbackResult, IncidentDetail, Priority, ReviewAction } from "@/lib/api/types";
import { useIdentity, roleLabel } from "@/lib/identity";
import { canDecidePriority, REASON_PII_HINT, visibleTab, type ActionTab } from "@/lib/permissions";
import { CALLBACK_VI, PRIORITY_LONG_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { LocationFinder } from "./location-finder";
import { Kbd } from "./queue";

export interface PinControl {
  active: boolean;
  pending: [number, number] | null;
  start: () => void;
  cancel: () => void;
}

const LEVELS: Priority[] = ["P1", "P2", "P3"];
const CALLBACKS: CallbackResult[] = ["xac_nhan", "da_an_toan", "chua_lien_lac_duoc", "sai_thong_tin"];

function NativeSelect({
  id,
  value,
  onChange,
  children,
  required,
}: {
  id: string;
  value: string;
  onChange: (v: string) => void;
  children: ReactNode;
  required?: boolean;
}) {
  return (
    <select
      id={id}
      value={value}
      required={required}
      onChange={(e) => onChange(e.target.value)}
      className="h-8 w-full rounded-md border border-input bg-panel px-2 text-[0.8125rem] text-ink"
    >
      {children}
    </select>
  );
}

function Submit({ pending, children, disabled }: { pending: boolean; children: ReactNode; disabled?: boolean }) {
  return (
    <Button type="submit" size="sm" disabled={pending || disabled} className="min-w-28">
      {pending && <Loader2Icon className="animate-spin" aria-hidden />}
      {children}
    </Button>
  );
}

export function IncidentActions({ detail, pin }: { detail: IncidentDetail; pin: PinControl }) {
  const noLoc = detail.location.lat == null || detail.location.resolution === "khong_ro";
  const [tab, setTab] = useState<ActionTab>(detail.pending_review ? "duyet" : noLoc ? "ghim" : "goi-lai");
  const pinning = pin.active || pin.pending != null;
  const identity = useIdentity();
  // F13 T013, ma trận F26: bốn thao tác (Duyệt, Gọi lại, Ghim vị trí, Đổi mức) chỉ dành cho cán bộ trực xã và người
  // chỉ huy, đúng với máy chủ (vai khác nhận 403); vai khác chỉ xem.
  const mayDecide = canDecidePriority(identity.role);
  const showReview = detail.pending_review && mayDecide;
  const current = pinning
    ? "ghim"
    : visibleTab(tab, { role: identity.role, pendingReview: detail.pending_review, noLocation: noLoc });

  if (!mayDecide || current === null) {
    return (
      <section aria-label="Thao tác của người trực" className="border-t border-rule bg-background/30 px-5 pt-3 pb-4">
        <p className="text-sm text-ink-soft">
          Vai trò {roleLabel(identity.role)} chỉ xem sự vụ. Duyệt, gọi lại, ghim vị trí và đổi mức dành cho cán bộ trực xã
          và người chỉ huy.
        </p>
      </section>
    );
  }

  return (
    // Trần chiều cao: tab Ghim vị trí có danh sách ứng viên, không được đẩy hẳn phần chi tiết sự vụ lên trên.
    <section
      aria-label="Thao tác của người trực"
      className="shrink-0 overflow-y-auto border-t border-rule bg-background/30 px-5 pt-3 pb-4 lg:max-h-[58%]"
    >
      <Tabs
        value={current}
        onValueChange={(v) => {
          if (v !== "ghim" && pinning) pin.cancel();
          setTab(v as ActionTab);
        }}
      >
        <div className="sticky top-0 z-10 flex items-center justify-between gap-2 bg-panel pt-2">
          <TabsList className="h-8 bg-secondary">
            {showReview && (
              <TabsTrigger value="duyet" className="text-[0.8125rem] data-[state=active]:text-review-ink">
                Duyệt
              </TabsTrigger>
            )}
            <TabsTrigger value="goi-lai" className="text-[0.8125rem]">
              Gọi lại
            </TabsTrigger>
            <TabsTrigger value="ghim" className="text-[0.8125rem]">
              Ghim vị trí
            </TabsTrigger>
            <TabsTrigger value="doi-muc" className="text-[0.8125rem]">
              Đổi mức
            </TabsTrigger>
          </TabsList>
        </div>
        {showReview && (
          <TabsContent value="duyet" className="pt-2.5">
            <ReviewForm detail={detail} />
          </TabsContent>
        )}
        <TabsContent value="goi-lai" className="pt-2.5">
          <CallbackForm id={detail.incident_id} />
        </TabsContent>
        <TabsContent value="ghim" className="pt-2.5">
          <LocationForm detail={detail} pin={pin} />
        </TabsContent>
        <TabsContent value="doi-muc" className="pt-2.5">
          <PriorityForm detail={detail} />
        </TabsContent>
      </Tabs>
    </section>
  );
}

function CallbackForm({ id }: { id: string }) {
  const m = useCallbackAction();
  const [result, setResult] = useState<CallbackResult | "">("");
  const [note, setNote] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!result) return;
    m.mutate(
      { id, body: { result, note: note.trim() } },
      {
        onSuccess: () => {
          toast.success("Đã ghi kết quả gọi lại", { description: CALLBACK_VI[result] });
          setNote("");
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-2">
      <div className="grid grid-cols-[1fr_1.2fr] gap-2">
        <div className="space-y-1">
          <Label htmlFor="cb-result" className="text-xs">
            Kết quả gọi lại
          </Label>
          <NativeSelect id="cb-result" value={result} onChange={(v) => setResult(v as CallbackResult)} required>
            <option value="" disabled>
              Chọn kết quả…
            </option>
            {CALLBACKS.map((c) => (
              <option key={c} value={c}>
                {CALLBACK_VI[c]}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="space-y-1">
          <Label htmlFor="cb-note" className="text-xs">
            Ghi chú (không ghi số điện thoại)
          </Label>
          <Input id="cb-note" value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} className="h-8" />
        </div>
      </div>
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs text-ink-soft">“Còn nguy hiểm” mới chuyển sang Đã xác minh.</p>
        <Submit pending={m.isPending} disabled={!result}>
          Ghi kết quả
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}

function inVietnam(lat: number, lon: number) {
  return lat >= 8 && lat <= 23.5 && lon >= 102 && lon <= 110.5;
}

function LocationForm({ detail, pin }: { detail: IncidentDetail; pin: PinControl }) {
  const m = useLocationAction();
  const [note, setNote] = useState("");
  const p = pin.pending;
  const outside = p != null && !inVietnam(p[1], p[0]);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!p || outside) return;
    m.mutate(
      { id: detail.incident_id, body: { lat: p[1], lon: p[0], note: note.trim(), source: "ghim" } },
      {
        onSuccess: () => {
          toast.success("Đã ghim vị trí", { description: `Sự vụ ${detail.ticket_code ?? detail.incident_id} được xếp lại mức.` });
          pin.cancel();
          setNote("");
        },
      },
    );
  };
  if (!pin.active && !p) {
    return (
      <div>
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-ink-soft">
            Ghim điểm chính xác sau khi gọi lại xác nhận. Vị trí ghim tay có độ phân giải “tọa độ”.
          </p>
          <Button type="button" size="sm" variant="outline" onClick={pin.start}>
            <CrosshairIcon aria-hidden /> Chọn trên bản đồ <Kbd>G</Kbd>
          </Button>
        </div>
        <LocationFinder detail={detail} />
      </div>
    );
  }
  if (!p) {
    return (
      <div className="flex items-center justify-between gap-3">
        <p className="text-[0.8125rem] font-medium">Bấm vào bản đồ để đặt điểm. Kéo điểm để chỉnh.</p>
        <Button type="button" size="sm" variant="ghost" onClick={pin.cancel}>
          Hủy
        </Button>
      </div>
    );
  }
  return (
    <form onSubmit={submit} className="space-y-2">
      <div className="grid grid-cols-[auto_1fr] items-end gap-2">
        <div className="space-y-1">
          <p className="text-xs text-ink-soft">Điểm đã chọn</p>
          <p className={cn("h-8 rounded-md border border-rule px-2 font-mono text-xs leading-8", outside && "border-p1 text-p1-ink")}>
            {p[1].toFixed(5)}, {p[0].toFixed(5)}
          </p>
        </div>
        <div className="space-y-1">
          <Label htmlFor="loc-note" className="text-xs">
            Mốc nhận diện (tùy chọn)
          </Label>
          <Input id="loc-note" value={note} maxLength={200} onChange={(e) => setNote(e.target.value)} className="h-8" placeholder="ví dụ: nhà mái tôn xanh cạnh trạm bơm" />
        </div>
      </div>
      {outside && <p className="text-xs text-p1-ink">Điểm nằm ngoài lãnh thổ Việt Nam: chọn lại.</p>}
      <div className="flex justify-end gap-2">
        <Button type="button" size="sm" variant="ghost" onClick={pin.cancel}>
          Hủy
        </Button>
        <Submit pending={m.isPending} disabled={outside}>
          Xác nhận vị trí
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}

function PriorityForm({ detail }: { detail: IncidentDetail }) {
  const m = usePriorityAction();
  const [priority, setPriority] = useState<Priority | "">("");
  const [reason, setReason] = useState("");
  const lowering = detail.priority === "P1" && priority !== "" && priority !== "P1";
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!priority || reason.trim().length < 3) return;
    m.mutate(
      { id: detail.incident_id, body: { priority, reason: reason.trim() } },
      {
        onSuccess: () => {
          toast.success(`Đã đổi mức sang ${priority}`);
          setReason("");
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-2">
      <div className="grid grid-cols-[8rem_1fr] gap-2">
        <div className="space-y-1">
          <Label htmlFor="pr-level" className="text-xs">
            Mức mới
          </Label>
          <NativeSelect id="pr-level" value={priority} onChange={(v) => setPriority(v as Priority)} required>
            <option value="" disabled>
              Chọn…
            </option>
            {LEVELS.map((p) => (
              <option key={p} value={p} disabled={p === detail.priority}>
                {p}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="space-y-1">
          <Label htmlFor="pr-reason" className="text-xs">
            Lý do (bắt buộc)
          </Label>
          <Textarea
            id="pr-reason"
            value={reason}
            aria-describedby="pr-reason-hint"
            required
            minLength={3}
            maxLength={500}
            rows={2}
            onChange={(e) => setReason(e.target.value)}
            className="min-h-8 text-[0.8125rem]"
          />
          <p id="pr-reason-hint" className="text-xs text-ink-soft">
            {REASON_PII_HINT}
          </p>
        </div>
      </div>
      <div className="flex items-center justify-between gap-2">
        <p className={cn("text-xs", lowering ? "font-medium text-p1-ink" : "text-ink-soft")}>
          {lowering
            ? "Hạ mức P1: chỉ người được làm, phải có lý do, ghi nhật ký với danh tính của bạn."
            : priority
              ? PRIORITY_LONG_VI[priority]
              : "Mọi lần đổi mức đều ghi nhật ký."}
        </p>
        <Submit pending={m.isPending} disabled={!priority || reason.trim().length < 3}>
          Đổi mức
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}

function ReviewForm({ detail }: { detail: IncidentDetail }) {
  const m = useReviewAction();
  const canKeep = detail.priority != null && detail.priority !== "CHO_NGUOI_DUYET";
  const [action, setAction] = useState<ReviewAction>(canKeep ? "giu_muc" : "doi_muc");
  const [priority, setPriority] = useState<Priority | "">("");
  const [reason, setReason] = useState("");
  const needPriority = action === "doi_muc";
  const valid = reason.trim().length >= 3 && (!needPriority || priority !== "");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    m.mutate(
      {
        id: detail.incident_id,
        body: { action, priority: needPriority ? (priority as Priority) : null, reason: reason.trim() },
      },
      {
        onSuccess: () => {
          toast.success(action === "bac_bo" ? "Đã bác bỏ sự vụ" : "Đã duyệt mức ưu tiên");
          setReason("");
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-2">
      <RadioGroup value={action} onValueChange={(v) => setAction(v as ReviewAction)} className="flex flex-wrap gap-x-4 gap-y-1" aria-label="Quyết định duyệt">
        <label className={cn("flex items-center gap-1.5 text-[0.8125rem]", !canKeep && "opacity-50")}>
          <RadioGroupItem value="giu_muc" disabled={!canKeep} /> Giữ mức {canKeep ? detail.priority : ""}
        </label>
        <label className="flex items-center gap-1.5 text-[0.8125rem]">
          <RadioGroupItem value="doi_muc" /> Chọn mức khác
        </label>
        <label className="flex items-center gap-1.5 text-[0.8125rem]">
          <RadioGroupItem value="bac_bo" /> Bác bỏ
        </label>
      </RadioGroup>
      {!canKeep && <p className="text-xs text-ink-soft">Hệ thống chưa tự xếp mức: người duyệt chọn P1, P2 hoặc P3.</p>}
      <div className={cn("grid gap-2", needPriority ? "grid-cols-[8rem_1fr]" : "grid-cols-1")}>
        {needPriority && (
          <div className="space-y-1">
            <Label htmlFor="rv-level" className="text-xs">
              Mức
            </Label>
            <NativeSelect id="rv-level" value={priority} onChange={(v) => setPriority(v as Priority)} required>
              <option value="" disabled>
                Chọn…
              </option>
              {LEVELS.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </NativeSelect>
          </div>
        )}
        <div className="space-y-1">
          <Label htmlFor="rv-reason" className="text-xs">
            Lý do (bắt buộc{action === "bac_bo" ? "; chỉ người được bác bỏ, tin mới mâu thuẫn sẽ mở lại sự vụ" : ""})
          </Label>
          <Textarea
            id="rv-reason"
            value={reason}
            aria-describedby="rv-reason-hint"
            required
            minLength={3}
            maxLength={500}
            rows={2}
            onChange={(e) => setReason(e.target.value)}
            className="min-h-8 text-[0.8125rem]"
          />
          <p id="rv-reason-hint" className="text-xs text-ink-soft">
            {REASON_PII_HINT}
          </p>
        </div>
      </div>
      <div className="flex justify-end">
        <Submit pending={m.isPending} disabled={!valid}>
          {action === "bac_bo" ? "Bác bỏ" : "Duyệt"}
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
