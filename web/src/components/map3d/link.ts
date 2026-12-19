/**
 * Chỗ nối sa bàn 3D vào bản đồ sự vụ (#41, Tiến chốt cách (c)): cả nút "Mở sa bàn 3D" trong phiếu sự vụ lẫn chế độ 2D/3D
 * trên bản đồ. Ở 2D, nhấn sự vụ vẫn chỉ là chọn sự vụ. Hàm thuần, không cần bản đồ, nên kiểm thử được.
 *
 * Sa bàn chỉ để xem: không tạo sự vụ, không đổi mức ưu tiên, không ra lệnh. Vì vậy mọi vai đều mở được và không có
 * kiểm quyền ở đây.
 */
import { isOutOfArea } from "@/components/map/geo";
import type { IncidentLocation } from "@/lib/api/types";
import { MAP_MAX_ZOOM, SA_BAN_MAX_ZOOM } from "@/lib/config";

export type SandboxTarget = { ok: true; center: [number, number] } | { ok: false; reason: string };

/** Sự vụ này mở được sa bàn không, và tại đâu. Không mở được thì trả lý do để nút hiện rõ vì sao bị khóa. */
export function sandboxTargetOf(loc: Pick<IncidentLocation, "lat" | "lon" | "resolution"> & Partial<IncidentLocation>): SandboxTarget {
  if (loc.lat == null || loc.lon == null || loc.resolution === "khong_ro") {
    return { ok: false, reason: "Sự vụ chưa có tọa độ nên chưa dựng được sa bàn." };
  }
  if (isOutOfArea(loc as IncidentLocation)) {
    return { ok: false, reason: "Tọa độ ngoài vùng bản đồ Đắk Lắk nên chưa dựng được sa bàn." };
  }
  return { ok: true, center: [loc.lon, loc.lat] };
}

/** Thứ bản đồ trả về dưới con trỏ khi nhấn. */
export type MapHit = { kind: "incident"; id: string } | { kind: "cluster" } | null;

export type MapClickAction =
  | { kind: "pick" }
  | { kind: "ignore" }
  | { kind: "close_spot" }
  | { kind: "open_cluster" }
  | { kind: "open_sandbox_at_cluster" }
  | { kind: "select"; id: string; openSandbox: boolean }
  | { kind: "open_sandbox_here" };

/**
 * Cú nhấn bản đồ làm gì. Thứ tự ưu tiên: đang ghim vị trí, rồi dấu nhóm, rồi sự vụ, rồi chỗ trống.
 * Ở 3D, nhấn sự vụ vừa chọn vừa mở sa bàn tại đó, nhấn chỗ trống mở sa bàn tại điểm nhấn, nhấn dấu nhóm mở sa bàn tại
 * tâm nhóm. Trường hợp cuối là chính yếu với dữ liệu thật: sự vụ dồn tụ nên gần như mọi lần nhấn trúng một nhóm. Muốn
 * xem danh sách các sự vụ trong nhóm thì tắt chế độ 3D.
 */
export function mapClickAction({
  pinMode,
  mode3d,
  sandboxOpen = false,
  hit,
}: {
  pinMode: boolean;
  mode3d: boolean;
  /** Sa bàn đang bay tới hoặc đang mở. Mặc định đóng, để lời gọi cũ giữ nguyên hành vi. */
  sandboxOpen?: boolean;
  hit: MapHit;
}): MapClickAction {
  if (pinMode) return { kind: "pick" };
  // Sa bàn mở bằng nút ở phiếu sự vụ (chưa bật chế độ 3D): các dấu 2D nằm dưới cảnh 3D nhưng vẫn bấm được, và xử lý như
  // 2D (nhất là mở nhóm bằng easeTo) sẽ kéo camera ra khỏi cảnh. Muốn dời sa bàn thì bật chế độ 3D.
  if (sandboxOpen && !mode3d) return { kind: "ignore" };
  if (hit?.kind === "cluster") return mode3d ? { kind: "open_sandbox_at_cluster" } : { kind: "open_cluster" };
  if (hit?.kind === "incident") return { kind: "select", id: hit.id, openSandbox: mode3d };
  return mode3d ? { kind: "open_sandbox_here" } : { kind: "close_spot" };
}

/** Trần thu phóng của bản đồ: nâng riêng khi sa bàn đang mở, về lại khi đóng. */
export function maxZoomFor(sandboxOpen: boolean): number {
  return sandboxOpen ? SA_BAN_MAX_ZOOM : MAP_MAX_ZOOM;
}
