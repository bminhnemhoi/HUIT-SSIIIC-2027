import type { Metadata, Viewport } from "next";
// Phông đóng gói cục bộ từ @fontsource (OFL), không gọi CDN khi chạy (demo OFFLINE).
// Be Vietnam Pro cho giao diện, Lora cho tiêu đề và số lớn, IBM Plex Mono cho giờ và mã.
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "@fontsource/lora/400.css";
import "@fontsource/lora/500.css";
import "@fontsource/lora/400-italic.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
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
 */
const THEME_SCRIPT = `try{if(localStorage.getItem("theme.console")==="light"&&!location.pathname.startsWith("/gui-yeu-cau"))document.documentElement.dataset.theme="light"}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className="h-full" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-full">{children}</body>
    </html>
  );
}
