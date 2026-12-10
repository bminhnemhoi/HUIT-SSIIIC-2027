/** Chỗ giữ tên khi tên sản phẩm chưa đặt cho bản dựng này (AGENTS.md mục 1). */
export const PRODUCT_NAME_PLACEHOLDER = "[Tên dự án]";

const MAX_LENGTH = 40;

/**
 * Tên hiển thị trên thanh tiêu đề và tiêu đề trang. Lấy từ biến lúc build `NEXT_PUBLIC_TEN_SAN_PHAM`, gọn khoảng
 * trắng, cắt ở 40 ký tự để không vỡ thanh tiêu đề; trống thì dùng chỗ giữ tên. Tên không nằm trong mã nguồn.
 */
export function resolveProductName(raw: string | undefined): string {
  const name = (raw ?? "").replace(/\s+/g, " ").trim().slice(0, MAX_LENGTH).trim();
  return name || PRODUCT_NAME_PLACEHOLDER;
}
