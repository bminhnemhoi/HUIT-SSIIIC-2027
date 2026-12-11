import { defineConfig, devices } from "@playwright/test";

/**
 * Kiểm thử khói (smoke) cho bàn trực. Cần backend đang chạy (`cd backend && uv run cuunan-api`);
 * nếu không với tới backend, các ca kiểm thử tự bỏ qua. Web chạy ở cổng 3000 vì CORS của backend
 * chỉ cho phép http://localhost:3000 và http://127.0.0.1:3000.
 */
const PORT = 3000;

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  retries: 0,
  reporter: [["list"]],
  outputDir: "test-results",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    locale: "vi-VN",
    timezoneId: "Asia/Ho_Chi_Minh",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } },
    },
  ],
  webServer: {
    command: "pnpm dev",
    // Móc kiểm thử bản đồ (F12 T002) chỉ bật cho máy chủ dev do Playwright tự dựng; reuseExistingServer dùng lại máy
    // đang chạy thì máy đó phải tự đặt NEXT_PUBLIC_E2E=1.
    env: { NEXT_PUBLIC_E2E: "1" },
    url: `http://127.0.0.1:${PORT}`,
    reuseExistingServer: true,
    timeout: 180_000,
    stdout: "ignore",
    stderr: "pipe",
  },
});
