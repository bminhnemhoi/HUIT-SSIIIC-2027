import type { NextConfig } from "next";

// Bàn trực chạy phía trình duyệt: dữ liệu lấy từ API FastAPI cục bộ (NEXT_PUBLIC_API_BASE).
// Phía máy chủ Next chỉ có route /basemap-status (dò tệp nền bản đồ). Không bật Cache Components.
const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Gói tự chứa cho Docker (web/Dockerfile): node .next/standalone/server.js
  output: "standalone",
  poweredByHeader: false,
  // Playwright và người trực có thể mở bằng 127.0.0.1 (khớp CORS của backend).
  allowedDevOrigins: ["127.0.0.1"],
  devIndicators: false,
  // Trang khác không được nhúng bàn trực vào khung rồi lừa người trực bấm duyệt; trình duyệt không đoán lại kiểu tệp.
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        { key: "X-Content-Type-Options", value: "nosniff" },
      ],
    },
  ],
  // Repo đã có AGENTS.md ở gốc; không để `next dev` sinh thêm web/AGENTS.md.
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
