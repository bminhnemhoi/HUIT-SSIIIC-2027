"use client";

import { ScreenError } from "@/components/screen-error";

/** Nằm trong khung bàn trực nên thanh điều hướng vẫn dùng được để sang màn khác. */
export default function ConsoleError({ error }: { error: Error }) {
  return (
    <ScreenError error={error}>
      <p>Sự vụ và lệnh đã ghi vẫn còn trên máy chủ. Tải lại trang; nếu vẫn lỗi, mở màn khác trên thanh điều hướng.</p>
    </ScreenError>
  );
}
