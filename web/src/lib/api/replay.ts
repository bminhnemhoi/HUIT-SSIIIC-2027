import { ApiError, api, describeError, type Identity } from "./client";
import type { ModeState } from "./mode";
import type { Channel, ReplayStatus } from "./types";

/**
 * Điều khiển buổi diễn tập GĐ1 (F04 US6, `specs/004-replay-simulator/contracts/replay-api.md` mục 2): thẻ kịch bản, tạm
 * dừng, chạy tiếp, tua; và công tắc mô phỏng mất mạng (F19 T022). Backend quyết quyền và ghi nhật ký mọi lệnh.
 */

/** Một dòng của `GET /api/replay/scenarios`. Không có lời văn hay nhãn của tin; tập giữ riêng không có trong danh sách. */
export interface ScenarioCard {
  scenario_id: string;
  title: string;
  synthetic: boolean;
  dataset_role: string;
  label_review_status: string;
  /** "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả"; `null` khi không có gì phải cảnh báo. */
  warning_vi: string | null;
  base_time: string;
  last_message_at: string;
  message_count: number;
  origin_channels: Partial<Record<Channel, number>>;
  /** Giờ từng tin, giây từ `base_time`, theo thứ tự phát. */
  offsets_s: number[];
}

export function fetchScenarios(signal?: AbortSignal): Promise<ScenarioCard[]> {
  return api<ScenarioCard[]>("/api/replay/scenarios", { signal });
}

export type ReplayCommand = "pause" | "resume";

export function controlReplay(identity: Identity, command: ReplayCommand): Promise<ReplayStatus> {
  return api<ReplayStatus>(`/api/replay/${command}`, { method: "POST", identity });
}

export function seekReplay(identity: Identity, to: string): Promise<ReplayStatus> {
  return api<ReplayStatus>("/api/replay/seek", { method: "POST", body: { to }, identity });
}

/** 409 của tạm dừng, chạy tiếp và tua: lượt phát vừa hết, hoặc mốc tua đã qua. Lời của backend nói rõ là chuyện nào. */
export function describeReplayControlError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    return /tua lùi/i.test(err.detail)
      ? { title: "Mốc này đã qua", lines: [err.detail, "Chọn mốc muộn hơn, hoặc mở phiên mới để phát lại từ đầu."] }
      : { title: "Lượt phát đã kết thúc", lines: [err.detail] };
  }
  return describeError(err);
}

/** `POST /api/mode/simulate-outage`: chỉ người có quyền nâng chế độ, chỉ khi hệ thống ở chế độ diễn tập (409 nếu không). */
export function simulateOutage(identity: Identity, on: boolean): Promise<ModeState> {
  return api<ModeState>("/api/mode/simulate-outage", { method: "POST", body: { on }, identity });
}
