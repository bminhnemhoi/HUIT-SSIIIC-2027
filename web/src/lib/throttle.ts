export interface Throttle<T> {
  /** Có giá trị mới. */
  next: (value: T) => void;
  /** Bỏ lần đẩy đang hẹn (khi gỡ thành phần). */
  stop: () => void;
}

/**
 * Tiết lưu: đẩy ra tối đa một lần mỗi `ms`. Giá trị đầu tiên sau khoảng lặng ≥ `ms` đẩy ngay; các giá trị tiếp theo trong
 * `ms` chỉ giữ bản mới nhất và đẩy một lần khi hết `ms`. Bản cuối cùng không bao giờ mất.
 */
export function createThrottle<T>(ms: number, push: (value: T) => void): Throttle<T> {
  let latest: T;
  let lastAt = Number.NEGATIVE_INFINITY;
  let timer: ReturnType<typeof setTimeout> | null = null;
  const stop = () => {
    if (timer) clearTimeout(timer);
    timer = null;
  };
  const flush = () => {
    stop();
    lastAt = Date.now();
    push(latest);
  };
  return {
    next(value) {
      latest = value;
      const wait = ms - (Date.now() - lastAt);
      if (wait <= 0) flush();
      else timer ??= setTimeout(flush, wait);
    },
    stop,
  };
}
