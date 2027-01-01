import type { ReplayStatus } from "@/lib/api/types";
import { replayPhase } from "@/lib/api/commands";
import type { ScenarioCard } from "@/lib/api/replay";

/**
 * Phần tính toán của màn Diễn tập (F04 T015, T049): buổi phát đang ở bước nào, nút nào bấm được, tua tới đâu và tua thì
 * bao nhiêu tin vào ngay. Hàm thuần để kiểm bằng node, không phụ thuộc React.
 */

export type DrillStage =
  | "chua_phat"
  | "dang_phat"
  | "tam_dung"
  | "chua_dung_xong"
  | "da_phat_xong"
  | "da_dung_giua_chung";

/** `stopRequested`: tab này vừa bấm dừng mà trạng thái kế tiếp chưa về; cờ `stopping` của máy chủ đúng với mọi tab. */
export function drillStage(s: ReplayStatus | undefined, stopRequested = false): DrillStage {
  const phase = replayPhase(s?.running, stopRequested || s?.stopping === true);
  if (phase === "chua_dung_xong") return "chua_dung_xong";
  if (phase === "dang_phat") return s?.paused ? "tam_dung" : "dang_phat";
  if (!s?.scenario_id) return "chua_phat";
  return s.sent >= s.total ? "da_phat_xong" : "da_dung_giua_chung";
}

export const STAGE_VI: Record<DrillStage, { title: string; note: string }> = {
  chua_phat: { title: "Chưa phát", note: "Chọn kịch bản rồi bấm “Bắt đầu phát”." },
  dang_phat: { title: "Đang phát", note: "Tin tổng hợp đang vào bàn trực theo giờ kịch bản." },
  tam_dung: { title: "Đang tạm dừng", note: "Không tin nào vào, giờ kịch bản đứng yên. Bấm “Chạy tiếp” để phát tiếp." },
  chua_dung_xong: {
    title: "Chưa dừng xong: đang xử lý nốt một tin",
    note: "Chờ vài giây; chưa bắt đầu lượt mới được.",
  },
  da_phat_xong: { title: "Đã phát xong", note: "Giờ kịch bản đi tiếp theo nhịp thật để làm nốt các ca." },
  da_dung_giua_chung: {
    title: "Đã dừng giữa chừng",
    note: "Không phát tiếp được lượt này. Muốn phát lại thì mở phiên mới.",
  },
};

/** Các mốc giờ kịch bản (mili giây) của kịch bản trên thẻ; `null` khi thẻ hỏng giờ. */
export function scenarioSpan(card: ScenarioCard): { start: number; end: number } | null {
  const start = Date.parse(card.base_time);
  const end = Date.parse(card.last_message_at);
  return Number.isFinite(start) && Number.isFinite(end) && end >= start ? { start, end } : null;
}

/** Số tin mỗi giờ kịch bản. `total` là số tin của lượt này (có thể ít hơn cả kịch bản khi đặt "Số tin tối đa"). */
export function hourCounts(offsets: readonly number[], total = offsets.length): number[] {
  const used = offsets.slice(0, total);
  const hours: number[] = new Array(Math.floor(Math.max(0, ...used) / 3600) + 1).fill(0);
  for (const s of used) hours[Math.floor(s / 3600)]! += 1;
  return hours;
}

/** Bước của thanh tua: 15 phút giờ kịch bản. */
export const SEEK_STEP_MS = 15 * 60_000;

export interface SeekPlan {
  /** Mốc tua, đã kẹp trong khoảng được phép (mili giây). */
  target: number;
  /** ISO 8601 có múi giờ Việt Nam, đúng thứ `POST /api/replay/seek` đòi. */
  iso: string;
  /** Số tin của kịch bản sẽ vào ngay, không theo nhịp. */
  incoming: number;
  /** Mốc này là hết kịch bản: tua xong là phát xong. */
  toEnd: boolean;
}

/** `+07:00` cố định: Việt Nam không đổi giờ theo mùa, và mốc phải mang múi giờ để không phụ thuộc máy đang mở trang. */
export function vietnamIso(ms: number): string {
  return new Date(ms + 7 * 3_600_000).toISOString().replace(/\.\d{3}Z$/, "+07:00");
}

/**
 * Tua tới `wanted`: không sớm hơn giờ kịch bản hiện tại (máy chủ từ chối tua lùi) và không muộn hơn tin cuối của lượt.
 * `null` khi không còn gì để tua.
 */
export function seekPlan(card: ScenarioCard, s: ReplayStatus, nowMs: number, wanted: number): SeekPlan | null {
  const span = scenarioSpan(card);
  if (!span) return null;
  const offsets = card.offsets_s.slice(0, s.total);
  const end = span.start + (offsets.at(-1) ?? 0) * 1000;
  if (nowMs >= end) return null;
  // Tròn phút và luôn sau giờ hiện tại ít nhất một phút: mốc trùng giờ hiện tại sẽ bị từ chối là tua lùi.
  const minute = (ms: number) => Math.ceil(ms / 60_000) * 60_000;
  const target = Math.min(Math.max(minute(wanted), minute(nowMs + 60_000)), end);
  const upTo = offsets.filter((o) => span.start + o * 1000 <= target).length;
  return { target, iso: vietnamIso(target), incoming: Math.max(0, upTo - s.sent), toEnd: target >= end };
}

/** Thời gian thực để phát hết ở tốc độ này: "khoảng 65 giây", "khoảng 3,6 phút", "khoảng 2 giờ". */
export function playTime(durationMs: number, speed: number): string | null {
  if (!(speed > 0) || !(durationMs > 0)) return null;
  const s = durationMs / 1000 / speed;
  if (s < 90) return `khoảng ${Math.max(1, Math.round(s))} giây`;
  const fmt = (n: number) => n.toLocaleString("vi-VN", { maximumFractionDigits: 1 });
  return s < 5400 ? `khoảng ${fmt(s / 60)} phút` : `khoảng ${fmt(s / 3600)} giờ`;
}

/** Vai trò tập (eval/PROTOCOL.md mục 2.1): nói bằng chữ để không ai lấy số của tập phát triển làm kết quả. */
export function datasetRoleVi(role: string): string {
  if (role === "hieu_chuan") return "Tập hiệu chuẩn";
  if (role === "phat_trien") return "Tập phát triển";
  return "Chưa rõ vai trò tập";
}
