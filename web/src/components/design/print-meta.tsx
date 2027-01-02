"use client";

import { useEffect, useState } from "react";
import { fmtFull } from "@/lib/format";

/** Neo nhật ký in trên báo cáo (F41 T047, F17 FR-015): lấy từ dữ liệu báo cáo lúc TẠO, không đọc lại lúc in. */
export interface PrintAnchor {
  seq: number;
  headHash: string;
  anchoredAt: string;
}

/**
 * Khối chỉ hiện khi in (AC-F41-21): neo nhật ký của bản báo cáo đang xem và thời điểm in ở một dòng riêng.
 * Không tự đọc nhật ký: `anchor` do màn báo cáo truyền vào từ bản đã tạo/lưu. Thiếu neo thì ghi đúng "chưa có neo
 * nhật ký", không bịa số.
 */
export function PrintMeta({ anchor, printedAt }: { anchor?: PrintAnchor | null; printedAt?: Date }) {
  // Trang dựng sẵn lúc build: giờ ban đầu phải để trống, không thì tờ in giữ giờ build.
  const [now, setNow] = useState<Date | null>(printedAt ?? null);
  useEffect(() => {
    if (printedAt) return;
    const bump = () => setNow(new Date());
    const media = window.matchMedia("print");
    const onMedia = () => media.matches && bump();
    window.addEventListener("beforeprint", bump);
    media.addEventListener("change", onMedia);
    return () => {
      window.removeEventListener("beforeprint", bump);
      media.removeEventListener("change", onMedia);
    };
  }, [printedAt]);
  return (
    <div className="hidden border-t border-rule pt-3 text-ui-sm text-ink print:block">
      {anchor ? (
        <p className="break-all">
          Neo nhật ký: #{anchor.seq} · {anchor.headHash}
          {anchor.anchoredAt ? ` · lấy lúc ${fmtFull(anchor.anchoredAt)}` : ""}
        </p>
      ) : (
        <p>Neo nhật ký: chưa có neo nhật ký</p>
      )}
      {now && <p>Thời điểm in: {fmtFull(now.toISOString())}</p>}
    </div>
  );
}
