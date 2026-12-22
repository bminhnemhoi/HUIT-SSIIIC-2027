import { api, ApiError, describeError, type Identity } from "./client";
import type { Role } from "./types";

/**
 * Chế độ vận hành (F19; `specs/019-operating-modes/contracts/mode-api.md`). Hạ chế độ là hướng an toàn, nâng chế độ
 * mở đường ra ngoài máy nên cần vai cao hơn; quyền thật do POL-013 ở backend quyết.
 */
export type OperatingMode = "ONLINE" | "DEGRADED" | "OFFLINE";

/** Xếp từ mở nhất tới kín nhất: đi về cuối là hạ. */
export const OPERATING_MODES: readonly OperatingMode[] = ["ONLINE", "DEGRADED", "OFFLINE"];

export const MODE_VI: Record<OperatingMode, string> = {
  ONLINE: "Trực tuyến",
  DEGRADED: "Suy giảm",
  OFFLINE: "Offline",
};

/** Lý do ngắn hơn bị POL-013 chặn; dài hơn bị 422. */
export const MODE_REASON_MIN = 3;
export const MODE_REASON_MAX = 300;

export interface ModeState {
  mode: OperatingMode;
  /** Rỗng, hoặc ví dụ "không có mô hình đám mây". */
  mode_note: string;
  changed_at: string;
  changed_by: string;
  kind: string;
  reason: string;
  /** Mạng đã ổn định lại sau khi bộ theo dõi tự hạ chế độ. */
  upgrade_suggested: boolean;
  allowed: { ha: Role[]; nang: Role[] };
}

export interface ModeChangeIn {
  from_mode: OperatingMode;
  to_mode: OperatingMode;
  reason: string;
}

/** Vai này có được đổi từ chế độ hiện tại sang `to` không (theo `allowed` của backend). */
export function canChangeMode(state: ModeState, to: OperatingMode, role: Role): boolean {
  if (to === state.mode) return false;
  const lowering = OPERATING_MODES.indexOf(to) > OPERATING_MODES.indexOf(state.mode);
  return (lowering ? state.allowed.ha : state.allowed.nang).includes(role);
}

/** 409: người khác vừa đổi trước. Nói rõ chế độ đang chạy để người bấm quyết lại, không tự gửi lại. */
export function describeModeError(err: unknown, current?: OperatingMode): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409 && current) {
    return {
      title: `Chế độ vừa được người khác đổi sang ${MODE_VI[current]}.`,
      lines: ["Chưa đổi gì. Xem lại rồi bấm xác nhận nếu vẫn cần đổi."],
    };
  }
  return describeError(err);
}

/** `GET /api/mode`. Không cần danh tính. */
export function fetchMode(signal?: AbortSignal): Promise<ModeState> {
  return api<ModeState>("/api/mode", { signal });
}

/** `POST /api/mode`: so rồi đặt theo `from_mode`. */
export function changeMode(identity: Identity, body: ModeChangeIn): Promise<ModeState> {
  return api<ModeState>("/api/mode", { method: "POST", body, identity });
}
