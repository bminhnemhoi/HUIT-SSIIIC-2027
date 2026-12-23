/**
 * Các dòng hàng đợi ảo phải vẽ: dải đang thấy, cộng những dòng luôn cần có mặt (dòng đầu, dòng đang chọn). Mỗi dòng
 * đúng một lần: dòng đang chọn thường chính là dòng đầu, thêm hai lần thì một sự vụ hiện thành hai dòng trùng `id` (#206).
 */
export function withPinned(visible: number[], pinned: number[], count: number): number[] {
  const kept = pinned.filter((i) => i >= 0 && i < count);
  return [...new Set([...visible, ...kept])].sort((a, b) => a - b);
}
