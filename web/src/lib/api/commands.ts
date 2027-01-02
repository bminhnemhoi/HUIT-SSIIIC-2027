import type { ReplayIn, ReplayStatus, Role } from "./types";
import { ApiError, api, describeError, type Identity } from "./client";

/**
 * Lệnh có hậu quả ngoài các thao tác trên sự vụ. Đều gửi kèm danh tính demo (X-Actor-Id / X-Actor-Role);
 * backend vẫn là nơi quyết quyền qua lá chắn chính sách, nút bị khóa trên giao diện chỉ để nói trước lý do.
 */

/** Hợp đồng C3: tải CAP cần danh tính người chỉ huy, đi qua POL-006 và được ghi nhật ký. */
export const CAP_PATH = "/api/reports/cap";
/** Đường cũ, chưa kiểm danh tính. Chỉ thử khi đường mới trả 404 (backend chưa cập nhật), và vẫn kèm danh tính. */
export const LEGACY_CAP_PATH = "/api/reports/cap.xml";
export const CAP_ROLES: readonly Role[] = ["chi_huy"];

export async function fetchCapXml(identity: Identity): Promise<string> {
  try {
    return await api<string>(CAP_PATH, { identity });
  } catch (err) {
    if (!(err instanceof ApiError && err.status === 404)) throw err;
    return api<string>(LEGACY_CAP_PATH, { identity });
  }
}

/** Hợp đồng C4: làm mới dữ liệu demo. Backend lưu trữ nhật ký cũ (không sửa, không xóa bản ghi) rồi mở chuỗi mới.
 *  Vai theo POL-011 của backend: người chỉ huy hoặc quản trị. */
export const DEMO_RESET_ROLES: readonly Role[] = ["chi_huy", "quan_tri"];

export interface DemoResetOut {
  ok: boolean;
  boot_id: string;
}

export function resetDemo(identity: Identity): Promise<DemoResetOut> {
  return api<DemoResetOut>("/api/demo/reset", { method: "POST", identity });
}

export function describeResetError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    // Máy chủ trả 409 cho hai chuyện khác nhau: đang phát lại, hoặc không cất được nhật ký (ổ đĩa hết chỗ, tệp đang bị mở).
    return /phát lại/i.test(err.detail)
      ? { title: "Đang phát lại kịch bản", lines: ["Dừng phát lại rồi làm mới dữ liệu demo.", err.detail] }
      : { title: "Chưa làm mới được dữ liệu demo", lines: [err.detail] };
  }
  if (err instanceof ApiError && (err.status === 404 || err.status === 405)) {
    return {
      title: "Backend đang chạy chưa có chức năng làm mới dữ liệu demo",
      lines: ["Muốn bắt đầu sạch: khởi động lại backend rồi tải lại trang."],
    };
  }
  return describeError(err);
}

/**
 * Điều khiển diễn tập. Bơm tin tổng hợp và đổi đồng hồ hệ thống là việc có hậu quả, nên backend đòi danh tính:
 * bắt đầu chỉ cho người chỉ huy hoặc quản trị (403 với vai trò khác, 401 khi thiếu danh tính), dừng là hướng an
 * toàn nên ai có danh tính cũng dừng được. Cả hai đều được ghi nhật ký. Khớp `REHEARSAL_ROLES` trong
 * backend/src/cuunan/api/deps.py.
 */
export const REHEARSAL_ROLES: readonly Role[] = ["chi_huy", "quan_tri"];

/**
 * F04 T015: bước của buổi phát lại như người dùng thấy. Backend giữ `running` đúng cho tới khi luồng phát xử lý xong
 * tin đang dở, nên sau khi bấm "Dừng" có một khoảng "chưa dừng xong"; trong khoảng đó backend từ chối bắt đầu (409).
 * Backend báo khoảng này ở `ReplayStatus.stopping` (F04 T014), nên mọi tab đều thấy, kể cả sau khi tải lại trang.
 */
export type ReplayPhase = "dang_phat" | "chua_dung_xong" | "da_dung";

export function replayPhase(running: boolean | undefined, stopRequested: boolean): ReplayPhase {
  if (!running) return "da_dung";
  return stopRequested ? "chua_dung_xong" : "dang_phat";
}

/**
 * 409 khi bắt đầu: backend từ chối trước khi nạp kịch bản, nên bàn trực không có thêm tin nào. Lời của backend đã nói
 * phải làm gì (chờ dừng hẳn, hoặc làm mới dữ liệu demo), nên web không thêm lời khuyên riêng.
 */
export function describeReplayStartError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    return {
      title: "Backend từ chối bắt đầu phát lại",
      lines: [err.detail, "Bàn trực không đổi: không tin nào được thêm."],
    };
  }
  return describeError(err);
}

export function startReplay(identity: Identity, body: ReplayIn): Promise<ReplayStatus> {
  return api<ReplayStatus>("/api/replay/start", { method: "POST", body, identity });
}

export function stopReplay(identity: Identity): Promise<ReplayStatus> {
  return api<ReplayStatus>("/api/replay/stop", { method: "POST", identity });
}
