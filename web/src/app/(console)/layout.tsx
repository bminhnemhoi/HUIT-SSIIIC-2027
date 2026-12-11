// Phông Be Vietnam Pro (OFL) đóng gói cục bộ từ @fontsource: không gọi CDN khi chạy (demo OFFLINE).
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
// Trang người dân dùng phông hệ thống (globals.css --font-sans) để tải nhanh trên mạng 3G (F05 T039).
// Kiểu bản đồ chỉ cho bàn trực; trang người dân không tải (F05 T039, ngân sách tải trang).
import "maplibre-gl/dist/maplibre-gl.css";
import "./map.css";
import { AppHeader } from "@/components/app-header";
import { ConsoleProviders } from "@/components/providers";

export default function ConsoleLayout({ children }: { children: React.ReactNode }) {
  return (
    <ConsoleProviders>
      <div className="flex h-dvh flex-col">
        <AppHeader />
        <main className="min-h-0 flex-1">{children}</main>
      </div>
    </ConsoleProviders>
  );
}
