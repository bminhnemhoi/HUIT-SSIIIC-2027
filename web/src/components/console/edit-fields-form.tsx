"use client";

import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { useEditIncidentFields } from "@/lib/api/gd1-queries";
import type { EditFieldsIn } from "@/lib/api/gd1-types";
import type { Hazard, IncidentDetail, RereadField, Vulnerable } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { AUDIO_UI_VI, HAZARD_VI, VULNERABLE_VI } from "@/lib/vocab";
import { openRereadFields, rereadFieldLabel, stillAsRead } from "@/lib/voice-transcript";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, ReasonField, Submit } from "./incident-actions";

const HAZARDS = Object.keys(HAZARD_VI) as Hazard[];
const VULNERABLES = Object.keys(VULNERABLE_VI) as Vulnerable[];

/** Xếp lại danh sách chọn theo thứ tự ô hiển thị để so sánh và gửi ổn định. */
function canonical<T extends string>(order: readonly T[], chosen: readonly T[]): T[] {
  const set = new Set(chosen);
  return order.filter((v) => set.has(v));
}

function sameList<T extends string>(a: readonly T[], b: readonly T[]): boolean {
  return a.length === b.length && a.every((v, i) => v === b[i]);
}

/** Nhóm chip tròn chọn nhiều: checkbox thật ẩn về mặt hình, chữ và viền đổi theo `:checked`. */
function ChipGroup<T extends string>({
  legend,
  options,
  labels,
  value,
  onChange,
}: {
  legend: string;
  options: readonly T[];
  labels: Record<T, string>;
  value: readonly T[];
  onChange: (next: T[]) => void;
}) {
  return (
    <fieldset>
      <legend className={LABEL}>{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((v) => {
          const on = value.includes(v);
          return (
            <label
              key={v}
              className={cn(
                "relative inline-flex h-10 cursor-pointer items-center rounded-full border px-3 text-ui-sm transition-colors",
                on
                  ? "border-primary bg-select font-semibold text-primary"
                  : "border-rule-strong text-ink hover:bg-secondary",
                "has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring",
              )}
            >
              <input
                type="checkbox"
                checked={on}
                className="sr-only"
                onChange={(e) => onChange(e.target.checked ? canonical(options, [...value, v]) : value.filter((x) => x !== v))}
              />
              {labels[v]}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** Giá trị đang có của trường mang cờ "Đọc lại"; `null` là chưa có gì để xác nhận, phải sửa hoặc ghim vị trí. */
function currentValue(detail: IncidentDetail, field: RereadField): string | null {
  const names = <T extends string>(values: readonly T[], labels: Record<T, string>) =>
    values.map((v) => labels[v] ?? v).join(", ") || "không ghi nhận";
  switch (field) {
    case "people_count":
      return detail.people_count != null ? String(detail.people_count) : null;
    case "location":
      return detail.location?.commune ?? null;
    case "hazard":
      return names(detail.hazards, HAZARD_VI);
    case "age":
    case "vulnerable":
      return names(detail.vulnerable, VULNERABLE_VI);
  }
}

/**
 * Sửa số người, loại nguy hiểm và nhóm cần ưu tiên (F13 T048). Giá trị đầu chốt một lần lúc mở form: dữ liệu tự
 * cập nhật không ghi đè thứ đang sửa. Trường có cờ "Đọc lại" còn đúng thì xác nhận ở đây để gỡ cờ (F20 AC-F20-16). Chỉ gửi trường đã đổi; tin gốc của người dân không bị sửa.
 */
export function EditFieldsForm({ detail, done }: { detail: IncidentDetail; done: () => void }) {
  const m = useEditIncidentFields();
  const [initial] = useState(() => ({
    people: detail.people_count ?? null,
    hazards: canonical(HAZARDS, detail.hazards),
    vulnerable: canonical(VULNERABLES, detail.vulnerable),
  }));
  const [people, setPeople] = useState(() => (initial.people != null ? String(initial.people) : ""));
  const [hazards, setHazards] = useState<Hazard[]>(() => [...initial.hazards]);
  const [vulnerable, setVulnerable] = useState<Vulnerable[]>(() => [...initial.vulnerable]);
  // Giữ dấu của thứ đang hiện lúc đánh dấu: tin mới đổi giá trị hay cờ thì ô tự bỏ chọn, không xác nhận theo giá trị mới.
  const [ticked, setTicked] = useState<Partial<Record<RereadField, string>>>({});
  const [reason, setReason] = useState("");

  const trimmedPeople = people.trim();
  const parsedPeople = /^\d+$/.test(trimmedPeople) ? Number(trimmedPeople) : NaN;
  const peopleValid =
    trimmedPeople === "" ? initial.people == null : Number.isInteger(parsedPeople) && parsedPeople >= 1 && parsedPeople <= 500;
  const peopleChanged = peopleValid && (trimmedPeople === "" ? null : parsedPeople) !== initial.people;
  const hazardsChanged = !sameList(hazards, initial.hazards);
  const vulnerableChanged = !sameList(vulnerable, initial.vulnerable);
  const changed = peopleChanged || hazardsChanged || vulnerableChanged;
  // Trường đang sửa thì máy chủ tự chuyển cờ sang "Đã sửa"; "Tuổi" nằm trong nhóm cần ưu tiên.
  const editing: Record<RereadField, boolean> = {
    people_count: !peopleValid || peopleChanged,
    location: false,
    age: vulnerableChanged,
    hazard: hazardsChanged,
    vulnerable: vulnerableChanged,
  };
  const marks = detail.reread_marks ?? {};
  const confirmable = openRereadFields(detail.requests).filter((f) => !editing[f] && marks[f] && currentValue(detail, f) != null);
  const asRead = stillAsRead(ticked, marks);
  const confirmed = confirmable.filter((f) => asRead.includes(f));
  const valid = (changed || confirmed.length > 0) && peopleValid && reason.trim().length >= 3;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid) return;
    const body: EditFieldsIn = { reason: reason.trim() };
    if (peopleChanged) body.people_count = parsedPeople;
    if (hazardsChanged) body.hazards = hazards;
    if (vulnerableChanged) body.vulnerable = vulnerable;
    if (confirmed.length > 0) {
      body.confirmed = confirmed;
      body.confirmed_marks = Object.fromEntries(confirmed.map((f) => [f, marks[f]!]));
    }
    send(
      m,
      { id: detail.incident_id, body },
      {
        confirm: () => toast.success(changed ? "Đã sửa thông tin, máy xếp lại mức" : AUDIO_UI_VI.confirmSaved),
        close: () => {
          setReason("");
          done();
        },
      },
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <div>
        <label htmlFor="ed-people" className={LABEL}>
          Số người
        </label>
        <input
          id="ed-people"
          type="number"
          inputMode="numeric"
          min={1}
          max={500}
          step={1}
          value={people}
          aria-invalid={!peopleValid}
          onChange={(e) => setPeople(e.target.value)}
          className={cn(FIELD, "h-10 w-28 tabular")}
        />
        {!peopleValid && <p className="mt-1 text-xs text-p1-ink">Số người phải từ 1 đến 500.</p>}
      </div>
      <ChipGroup legend="Nguy hiểm" options={HAZARDS} labels={HAZARD_VI} value={hazards} onChange={setHazards} />
      <ChipGroup legend="Người cần ưu tiên" options={VULNERABLES} labels={VULNERABLE_VI} value={vulnerable} onChange={setVulnerable} />
      {confirmable.length > 0 && (
        <fieldset>
          <legend className={LABEL}>{AUDIO_UI_VI.confirmTitle}</legend>
          <div className="space-y-1">
            {confirmable.map((f) => (
              <label key={f} className="flex min-h-10 cursor-pointer items-center gap-2 text-ui-sm text-ink">
                <input
                  type="checkbox"
                  className="size-4 accent-primary"
                  checked={confirmed.includes(f)}
                  onChange={(e) => setTicked({ ...ticked, [f]: e.target.checked ? marks[f] : undefined })}
                />
                {rereadFieldLabel(f)}: {currentValue(detail, f)}
              </label>
            ))}
          </div>
          <p className="text-xs text-ink-soft">{AUDIO_UI_VI.confirmHint}</p>
        </fieldset>
      )}
      <ReasonField id="ed-reason" label="Lý do sửa (bắt buộc)" value={reason} onChange={setReason} />
      <p className="text-ui-sm text-ink-soft">Tin gốc của người dân không bị sửa.</p>
      <div className="flex justify-end">
        <Submit pending={m.isPending} disabled={!valid}>
          Lưu thay đổi
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}
