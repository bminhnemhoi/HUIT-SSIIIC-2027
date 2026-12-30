"use client";

import { ScreenError } from "@/components/screen-error";

export default function PublicError({ error }: { error: Error }) {
  return (
    <ScreenError error={error}>
      <p>
        Nếu đang nguy hiểm, gọi ngay{" "}
        <a href="tel:112" className="font-semibold underline">
          112
        </a>
        . Tin đã gửi không mất; tải lại trang để xem phiếu hoặc gửi tiếp.
      </p>
    </ScreenError>
  );
}
