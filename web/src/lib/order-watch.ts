import type { IncidentView, TaskCard, TeamSilence, TeamUpdateStatus } from "@/lib/api/types";
import { fmtDurationLong, minutesBetween } from "@/lib/format";
import { CLOSED_STATES } from "@/lib/vocab";

/** Theo dõi lệnh đã giao ở màn Điều động: lệnh nào đang chạy, đội nào cần gọi, chỗ nào đội báo không tới được. */

/** Lý do thu hồi thẻ khi đội báo không tới được; chép nguyên `CARD_NOT_REACHED_VI` của máy chủ (`service/center.py`). */
export const CARD_NOT_REACHED = "đội báo không tiếp cận được";
/** Chỉ huy bấm hộ đội mất liên lạc (`CARD_NOT_REACHED_BY_DESK_VI`): đội chưa biết lệnh đã rút. */
export const CARD_NOT_REACHED_BY_DESK = "chỉ huy báo đội không tới được";
const NOT_REACHED: ReadonlySet<string | null | undefined> = new Set([CARD_NOT_REACHED, CARD_NOT_REACHED_BY_DESK]);

export const LATE_STATUS_VI: Record<TeamUpdateStatus, string> = {
  nhan: "Nhận nhiệm vụ",
  da_toi: "Đã tới",
  da_an_toan: "Đã an toàn",
  khong_tiep_can: "Không tiếp cận được",
};

export interface WatchRow {
  incident: IncidentView;
  /** Thẻ đang hiệu lực của đội chính; chưa đọc được thẻ thì `null`. */
  card: TaskCard | null;
  /** Lệnh còn chạy (đã giao hoặc đội đang tới); `false` là lệnh đã rút mà còn việc phải xử lý. */
  running: boolean;
  /** Đọc thẻ của đội này bị lỗi: không biết đội đã nhận lệnh qua kênh nhắn tin chưa, và không được im lặng về việc đó. */
  unread: boolean;
  /** Đội bàn trực cần gọi: đang im lặng, hoặc vừa bị thu hồi lệnh. */
  toCall: string[];
}

export function channelMissed(card: Pick<TaskCard, "channel_delivered"> | null): boolean {
  return card?.channel_delivered === false;
}

/** Lệnh đang chạy và lệnh đã rút còn vướng việc; dòng cần xử lý đứng trước, trong mỗi nhóm giữ thứ tự hàng đợi. */
export function watchRows(
  incidents: readonly IncidentView[],
  cards: readonly TaskCard[],
  unreadTeams: readonly string[] = [],
): WatchRow[] {
  const active = new Map(cards.filter((c) => c.status === "hieu_luc").map((c) => [c.incident_id, c]));
  const rows = incidents.flatMap((incident) => {
    if (CLOSED_STATES.includes(incident.state)) return [];
    const running = incident.state === "ASSIGNED" || incident.state === "EN_ROUTE";
    const silent = incident.team_silence?.team_id;
    const toCall = [...new Set([...(silent ? [silent] : []), ...(incident.teams_held_off ?? [])])];
    if (!running && toCall.length === 0 && !incident.late_report_count) return [];
    const card = active.get(incident.incident_id);
    const team = incident.assigned_team_id;
    const unread = running && team !== null && unreadTeams.includes(team);
    return [{ incident, card: card && card.team_id === team ? card : null, running, unread, toCall }];
  });
  const urgent = (r: WatchRow) => r.unread || r.toCall.length > 0 || channelMissed(r.card) || Boolean(r.incident.late_report_count);
  return [...rows.filter(urgent), ...rows.filter((r) => !urgent(r))];
}

export function silenceVi(silence: TeamSilence, now: string | undefined): string {
  const waited = fmtDurationLong(minutesBetween(silence.silent_since, now ?? silence.raised_at));
  return silence.stage === "chua_nhan"
    ? `Đội im lặng ${waited}, chưa bấm Nhận.`
    : `Đội im lặng ${waited} kể từ tin gần nhất.`;
}

interface HumanClosure {
  properties: { kind: string; captured_at: string | null };
  geometry: { coordinates: [number, number][][] };
}

/** Vùng chặn cách điểm này không quá khoảng 2 km thì coi như vẽ cho chỗ đội báo. */
const NEAR_DEG = 0.02;

function covers(closure: HumanClosure, card: TaskCard): boolean {
  const { kind, captured_at } = closure.properties;
  if (kind !== "nguoi_ve" || !captured_at || Date.parse(captured_at) < Date.parse(card.updated_at)) return false;
  if (card.lat === null || card.lon === null) return true;
  const ring = closure.geometry.coordinates[0] ?? [];
  const lons = ring.map((p) => p[0]);
  const lats = ring.map((p) => p[1]);
  return (
    card.lon >= Math.min(...lons) - NEAR_DEG &&
    card.lon <= Math.max(...lons) + NEAR_DEG &&
    card.lat >= Math.min(...lats) - NEAR_DEG &&
    card.lat <= Math.max(...lats) + NEAR_DEG
  );
}

/**
 * Lần đội báo "Không tiếp cận được" chưa ai xử lý trên bản đồ (F23 T028, AC-F23-11): mỗi sự vụ còn mở lấy lần báo mới
 * nhất. Người trực đã vẽ vùng chặn quanh đó sau lần báo, hoặc đội khác đã lên đường, thì thôi gợi ý.
 */
export function blockedReports(
  cards: readonly TaskCard[],
  incidents: readonly IncidentView[],
  closures: readonly HumanClosure[],
): TaskCard[] {
  const open = new Set(
    incidents.filter((i) => i.state !== "EN_ROUTE" && !CLOSED_STATES.includes(i.state)).map((i) => i.incident_id),
  );
  const latest = new Map<string, TaskCard>();
  for (const card of cards) {
    if (card.status !== "thu_hoi" || !NOT_REACHED.has(card.revoked_reason) || !open.has(card.incident_id)) continue;
    const known = latest.get(card.incident_id);
    if (!known || Date.parse(known.updated_at) < Date.parse(card.updated_at)) latest.set(card.incident_id, card);
  }
  return [...latest.values()].filter((card) => !closures.some((c) => covers(c, card)));
}

/** Lối mở Bàn trực ở chế độ vẽ vùng chặn; chỗ đội báo chưa có tọa độ thì người trực tự tìm trên bản đồ. */
export function drawClosureHref(card: Pick<TaskCard, "lat" | "lon">): string {
  return card.lat === null || card.lon === null ? "/?ve=chan" : `/?ve=chan&lat=${card.lat}&lng=${card.lon}`;
}
