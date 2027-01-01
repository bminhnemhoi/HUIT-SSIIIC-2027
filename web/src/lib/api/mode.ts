import { api, ApiError, describeError, type Identity } from "./client";
import type { Role } from "./types";
import { fmtDateTime } from "@/lib/format";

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
  /** F19 T022: công tắc diễn tập đang làm máy coi như mất mạng; mạng thật không bị ngắt. Backend cũ không gửi. */
  simulated_outage?: boolean;
  allowed: { ha: Role[]; nang: Role[] };
}

export interface ModeChangeIn {
  from_mode: OperatingMode;
  to_mode: OperatingMode;
  reason: string;
}

export function isLowering(from: OperatingMode, to: OperatingMode): boolean {
  return OPERATING_MODES.indexOf(to) > OPERATING_MODES.indexOf(from);
}

/** Vai này có được đổi từ chế độ hiện tại sang `to` không (theo `allowed` của backend). */
export function canChangeMode(state: ModeState, to: OperatingMode, role: Role): boolean {
  if (to === state.mode) return false;
  return (isLowering(state.mode, to) ? state.allowed.ha : state.allowed.nang).includes(role);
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

/** Người đổi trong `changed_by` ("human:<mã>:<vai>"): chỉ lấy vai, không hiện mã người. */
const CHANGER_VI: Record<string, string> = {
  truc_xa: "Cán bộ trực xã",
  chi_huy: "Người chỉ huy",
  quan_tri: "Quản trị",
};

const sentence = (text: string) => (/[.!?…]$/.test(text) ? text : `${text}.`);

/** Ai đổi, lúc nào, vì sao (F19 AC-F19-15), thành một câu ngắn cho bảng điều khiển. */
export function modeChangeVi(state: Pick<ModeState, "kind" | "changed_at" | "changed_by" | "reason">): string {
  const at = fmtDateTime(state.changed_at);
  if (state.kind === "khoi_dong") return `Theo cấu hình khi khởi động, từ ${at}.`;
  const who = state.kind === "tu_dong" ? "Máy tự hạ" : `${CHANGER_VI[state.changed_by.split(":").at(-1) ?? ""] ?? "Người trực"} đổi`;
  const reason = state.reason.trim();
  return `${who} lúc ${at}.${reason ? ` Lý do: ${sentence(reason)}` : ""}`;
}

export interface ModeNoticeText {
  /** Dòng đậm: chuyện gì đang xảy ra với chế độ. */
  title: string;
  detail: string | null;
  simulated: boolean;
  /** Chế độ nên nâng lên khi mạng đã ổn định lại; máy không bao giờ tự nâng. */
  raiseTo: OperatingMode | null;
}

/**
 * Dòng báo dưới dải trạng thái (F19 T021, T022): chỉ khi máy tự hạ chế độ, có đề nghị nâng, hoặc đang mô phỏng mất mạng.
 * Người tự đổi chế độ thì không cần báo; ai, lúc nào, vì sao vẫn xem được trong bảng "Điều khiển ca trực".
 */
export function modeNotice(state: ModeState): ModeNoticeText | null {
  const lowered = state.kind === "tu_dong";
  const simulated = state.simulated_outage === true;
  if (!lowered && !simulated && !state.upgrade_suggested) return null;
  const reason = state.reason.trim();
  return {
    title: lowered
      ? `Máy tự hạ xuống ${MODE_VI[state.mode]} lúc ${fmtDateTime(state.changed_at)}`
      : simulated
        ? "Đang mô phỏng mất mạng"
        : "Có thể nâng chế độ",
    detail: state.upgrade_suggested
      ? "Mạng đã ổn định. Máy không tự nâng, chờ người có quyền bấm."
      : lowered
        ? sentence(`Lý do: ${reason}`)
        : state.mode === "OFFLINE"
          ? "Hệ thống đã ở Offline từ trước nên chế độ không đổi. Mạng thật không bị ngắt."
          : "Mạng thật không bị ngắt; máy sẽ tự hạ chế độ như khi rút cáp.",
    simulated: simulated || (lowered && /mô phỏng/i.test(reason)),
    raiseTo: state.upgrade_suggested && state.mode !== "ONLINE" ? "ONLINE" : null,
  };
}

/**
 * Dòng trạng thái của công tắc mô phỏng mất mạng (F19 T022): đang xảy ra gì, và sẽ xảy ra gì. Máy chỉ đề nghị nâng lại khi
 * chính nó đã hạ (`tu_dong`); người trực đặt Offline từ trước, hay máy khởi động ở Offline, thì không có gì xảy ra cả.
 */
export function outageDrillVi(state: Pick<ModeState, "mode" | "kind" | "simulated_outage">): string {
  const offline = state.mode === "OFFLINE";
  if (!state.simulated_outage)
    return offline
      ? "Hệ thống đang ở Offline sẵn nên bật lên cũng không thấy máy tự hạ. Muốn diễn tập cảnh này thì nâng chế độ trước."
      : "Máy coi như mất mạng rồi tự hạ xuống Offline, như khi rút cáp. Mạng thật không bị ngắt.";
  if (!offline)
    return `Máy đang dò mạng và chưa thấy phản hồi. Sau vài lần dò lỗi liên tiếp, máy tự hạ từ ${MODE_VI[state.mode]} xuống Offline.`;
  return state.kind === "tu_dong"
    ? "Máy đang chạy Offline. Kết thúc mô phỏng thì máy đề nghị nâng lại khi mạng ổn định, người có quyền bấm mới nâng."
    : "Hệ thống đã ở Offline từ trước nên chế độ không đổi, và máy sẽ không đề nghị nâng. Muốn thấy máy tự hạ thì nâng chế độ trước.";
}
