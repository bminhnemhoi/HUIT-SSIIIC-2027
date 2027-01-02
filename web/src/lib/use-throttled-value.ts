"use client";

import { useEffect, useMemo, useState } from "react";
import { createThrottle } from "./throttle";

/**
 * Giữ lại giá trị mới nhất nhưng chỉ đẩy ra tối đa một lần mỗi `ms` (luật ở `throttle.ts`). Dùng cho nguồn dữ liệu bản đồ:
 * sự kiện dồn dập không dựng lại GeoJSON 2 000 điểm mỗi khung hình.
 */
export function useThrottledValue<T>(value: T, ms: number): T {
  const [throttled, setThrottled] = useState(value);
  const throttle = useMemo(() => createThrottle<T>(ms, setThrottled), [ms]);

  useEffect(() => throttle.next(value), [throttle, value]);
  useEffect(() => throttle.stop, [throttle]);

  return throttled;
}
