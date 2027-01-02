/** Tên thuộc tính trên `window` mà kiểm thử trình duyệt đọc để xem nguồn, lớp và khung nhìn bản đồ (F12 T002, T028). */
export const E2E_MAP_KEY = "__cuunanMap";

/**
 * Gắn `value` vào `target[key]` khi `enabled`; trả hàm gỡ. Tắt thì không đụng tới `target`.
 * Hàm gỡ chỉ xóa nếu thuộc tính vẫn trỏ đúng đối tượng đã gắn (bản đồ mới dựng lại không bị gỡ nhầm).
 */
export function attachTestHook(target: object, key: string, value: unknown, enabled: boolean): () => void {
  if (!enabled) return () => {};
  const bag = target as Record<string, unknown>;
  bag[key] = value;
  return () => {
    if (bag[key] === value) delete bag[key];
  };
}
