"use client";

import { TriangleAlertIcon } from "lucide-react";
import type { Team } from "@/lib/api/types";
import { TEAM_MODE_VI } from "@/lib/vocab";

/** Tên đội bỏ chữ "(TỔNG HỢP)" của dữ liệu mô phỏng, như thanh đội và tờ lệnh. */
export function teamDisplayName(team: Team | undefined, fallback: string): string {
  return team?.name.replace(/\s*\(TỔNG HỢP\)/i, "") ?? fallback;
}

/** Chữ một lựa chọn đội: tên đội, phương tiện (nhãn tiếng Việt) và sức chở. */
export function teamOptionLabel(t: Team): string {
  return `${teamDisplayName(t, t.team_id)} · ${TEAM_MODE_VI[t.mode] ?? t.mode}, chở ${t.capacity} người`;
}

/**
 * Ô chọn đội nhận lệnh trong một dòng lệnh của tờ phương án (F14 T022). Chỉ chỉ huy thấy khi phương án còn chờ duyệt;
 * lựa chọn giữ nguyên khi danh sách đội tự cập nhật, kể cả khi đội đã chọn không còn sẵn sàng (khi đó hiện lời nhắc và
 * tờ lệnh khóa nút duyệt).
 */
export function TeamSwap({
  incidentId,
  options,
  value,
  chosenTeam,
  onChange,
  stale,
}: {
  incidentId: string;
  options: Team[];
  value: string;
  chosenTeam?: Team;
  onChange: (teamId: string) => void;
  stale?: boolean;
}) {
  const id = `swap-${incidentId}`;
  const inOptions = options.some((t) => t.team_id === value);
  // Đội đã chọn không còn trong danh sách chọn được (vừa nhận nhiệm vụ khác): vẫn giữ trong ô chọn để không mất lựa chọn.
  const extra = !inOptions && chosenTeam ? chosenTeam : null;
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-xs text-ink-soft">
        Đội nhận lệnh
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="h-10 w-full rounded-control border border-input bg-background px-3 text-ui-sm text-ink"
      >
        {options.map((t) => (
          <option key={t.team_id} value={t.team_id}>
            {teamOptionLabel(t)}
          </option>
        ))}
        {extra && <option value={extra.team_id}>{teamOptionLabel(extra)}</option>}
        {!inOptions && !extra && <option value={value}>{value}</option>}
      </select>
      {stale && (
        <p className="mt-1 flex items-start gap-1 text-xs font-medium text-p1-ink">
          <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />
          Đội này vừa nhận nhiệm vụ khác, hãy chọn lại
        </p>
      )}
    </div>
  );
}
