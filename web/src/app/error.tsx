"use client";

import { ScreenError } from "@/components/screen-error";

/** Khi chính khung bàn trực hay khung trang người dân hỏng. */
export default function RootError({ error }: { error: Error }) {
  return (
    <ScreenError error={error}>
      <p>Dữ liệu đã ghi vẫn còn trên máy chủ. Tải lại trang để làm tiếp. Nếu đang cần cứu, gọi ngay 112.</p>
    </ScreenError>
  );
}
