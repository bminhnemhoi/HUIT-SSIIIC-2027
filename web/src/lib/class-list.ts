/**
 * Nối tên lớp cho trang người dân (F05 T039). `cn` của bàn trực còn gỡ lớp trùng nhau, nhưng bảng lớp của nó nặng 28 KB
 * nén, tức thêm khoảng nửa giây trên 3G. Dùng hàm này khi các lớp nối vào không đè nhau.
 */
export function classList(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}
