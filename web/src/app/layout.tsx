import type { Metadata, Viewport } from "next";
// Phông đóng gói cục bộ từ @fontsource (OFL), không gọi CDN khi chạy (demo OFFLINE).
// Một họ phông duy nhất: Be Vietnam Pro (H-07). Tiêu đề và số lớn phân biệt bằng cỡ và độ đậm.
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";
import { PRODUCT_NAME } from "@/lib/config";
import { TOKENS } from "@/design/tokens";

export const metadata: Metadata = {
  title: { default: `${PRODUCT_NAME} · Bàn trực xã`, template: `%s · ${PRODUCT_NAME}` },
  description: "Trợ lý điều phối cứu nạn cấp xã: AI đề xuất, người chỉ huy quyết định. Bản demo, dữ liệu tổng hợp.",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  // Màu thanh trình duyệt của bàn trực tối (F41 T019): đọc từ token, cùng giá trị với mã cũ.
  themeColor: TOKENS.dark["background"],
  colorScheme: "dark light",
};

/**
 * Chế độ của bàn trực đọc trước khi vẽ để không chớp trắng: mặc định tối "phòng trực đêm",
 * người trực chọn sáng thì lưu ở localStorage["theme.console"] (F41).
 * `<html>` mang sẵn lớp `dark` (máy chủ vẽ); đoạn chặn đổi sang `light` trước khung hình đầu (F41 T044).
 */
const THEME_SCRIPT = `try{var e=document.documentElement,p=location.pathname.startsWith("/gui-yeu-cau");if(p){if(matchMedia("(prefers-color-scheme: light)").matches){e.classList.remove("dark");e.classList.add("light")}}else if(localStorage.getItem("theme.console")==="light"){e.dataset.theme="light";e.classList.remove("dark");e.classList.add("light")}}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className="h-full dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-full">{children}</body>
    </html>
  );
}
