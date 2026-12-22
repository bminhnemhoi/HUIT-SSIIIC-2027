/** Tên sản phẩm mặc định (Lâm Tiến chốt 19/12/2026, DESIGN.md H-07). */
export const DEFAULT_PRODUCT_NAME = "Kairos";

const MAX_LENGTH = 40;

/**
 * Tên hiển thị trên thanh tiêu đề và tiêu đề trang. Lấy từ biến lúc build `NEXT_PUBLIC_TEN_SAN_PHAM`, gọn khoảng
 * trắng, cắt ở 40 ký tự để không vỡ thanh tiêu đề; trống thì dùng tên mặc định.
 */
export function resolveProductName(raw: string | undefined): string {
  const name = (raw ?? "").replace(/\s+/g, " ").trim().slice(0, MAX_LENGTH).trim();
  return name || DEFAULT_PRODUCT_NAME;
}
