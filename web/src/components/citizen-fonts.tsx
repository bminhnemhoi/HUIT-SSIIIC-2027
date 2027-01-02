"use client";

import { useEffect } from "react";

/**
 * Phông của trang người dân (F05 T039). Phông nặng hơn mã của form và trình duyệt tải nó trước mã, nên trên 3G form chậm
 * thêm khoảng một giây mới bấm được. Vì vậy: đợi trang tải xong rồi mới nạp, và mạng yếu hay bật tiết kiệm dữ liệu thì
 * giữ phông hệ thống, để đường truyền dành cho tin cầu cứu.
 */
export function CitizenFonts() {
  useEffect(() => {
    const net = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
    if (net?.saveData || (net?.effectiveType && net.effectiveType !== "4g")) return;
    const start = () => void import("./app-fonts").catch(() => undefined); // rớt mạng: giữ phông hệ thống
    if (document.readyState === "complete") {
      const id = window.setTimeout(start);
      return () => window.clearTimeout(id);
    }
    window.addEventListener("load", start, { once: true });
    return () => window.removeEventListener("load", start);
  }, []);
  return null;
}
