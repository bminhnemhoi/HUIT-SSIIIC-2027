// Kiểu bản đồ chỉ cho bàn trực: trang người dân không tải (F05 T039, ngân sách tải trên mạng yếu).
import "maplibre-gl/dist/maplibre-gl.css";
import "./map.css";
import "@/components/app-fonts";
import { ConsoleProviders } from "@/components/providers";
import { ConsoleShell } from "@/components/shell/console-shell";

export default function ConsoleLayout({ children }: { children: React.ReactNode }) {
  return (
    <ConsoleProviders>
      <ConsoleShell>{children}</ConsoleShell>
    </ConsoleProviders>
  );
}
