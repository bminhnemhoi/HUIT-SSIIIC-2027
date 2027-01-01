"use client";

import { ScreenError } from "@/components/screen-error";

/** Khi chính khung bàn trực hỏng, và cho trang người dân: một màn chung để trang đó không phải tải thêm tệp (AC-F05-19). */
export default function RootError({ error }: { error: Error }) {
  return (
    <ScreenError error={error}>
      <p>
        Nếu đang nguy hiểm, gọi ngay{" "}
        <a href="tel:112" className="font-semibold underline">
          112
        </a>
        . Tin đã gửi không mất, dữ liệu đã ghi vẫn còn trên máy chủ. Tải lại trang để làm tiếp.
      </p>
    </ScreenError>
  );
}
