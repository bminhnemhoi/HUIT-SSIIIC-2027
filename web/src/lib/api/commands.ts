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

/** Hợp đồng C4: làm mới dữ liệu demo. Backend lưu trữ nhật ký cũ (không sửa, không xóa bản ghi) rồi mở chuỗi mới. */
export const DEMO_RESET_ROLES: readonly Role[] = ["chi_huy"];

export interface DemoResetOut {
  ok: boolean;
  boot_id: string;
}

export function resetDemo(identity: Identity): Promise<DemoResetOut> {
  return api<DemoResetOut>("/api/demo/reset", { method: "POST", identity });
}

export function describeResetError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    return { title: "Đang phát lại kịch bản", lines: ["Dừng phát lại rồi làm mới dữ liệu demo.", err.detail] };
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

export function startReplay(identity: Identity, body: ReplayIn): Promise<ReplayStatus> {
  return api<ReplayStatus>("/api/replay/start", { method: "POST", body, identity });
}

export function stopReplay(identity: Identity): Promise<ReplayStatus> {
  return api<ReplayStatus>("/api/replay/stop", { method: "POST", identity });
}
