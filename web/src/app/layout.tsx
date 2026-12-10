import type { Metadata, Viewport } from "next";
// Phông Be Vietnam Pro (OFL) đóng gói cục bộ từ @fontsource: không gọi CDN khi chạy (demo OFFLINE).
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";
import { PRODUCT_NAME } from "@/lib/config";

export const metadata: Metadata = {
  title: { default: `${PRODUCT_NAME} · Bàn trực xã`, template: `%s · ${PRODUCT_NAME}` },
  description: "Trợ lý điều phối cứu nạn cấp xã: AI đề xuất, người chỉ huy quyết định. Bản demo GĐ0, dữ liệu tổng hợp.",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  themeColor: "#1c2530",
  colorScheme: "light",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className="h-full">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
