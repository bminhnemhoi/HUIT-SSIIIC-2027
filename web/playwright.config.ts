import { defineConfig, devices } from "@playwright/test";

/**
 * Kiểm thử khói (smoke) cho bàn trực. Hai cách chạy:
 * - Mặc định: cần backend đang chạy (`cd backend && uv run cuunan-api`); nếu không với tới backend, các ca
 *   kiểm thử tự bỏ qua.
 * - `E2E_MOCK=1` (CI, F12 T055): tự bật máy chủ API GIẢ (`e2e/mock-api/server.mjs`, dữ liệu tổng hợp) ở cổng
 *   8000, không cần backend thật và không cần mạng. Ở chế độ này, ca bị bỏ qua là lỗi: `e2e/report-skips.mjs`
 *   đọc báo cáo JSON và thất bại nếu số ca bỏ qua khác 0.
 * Web chạy ở cổng 3000 vì CORS của backend chỉ cho phép http://localhost:3000 và http://127.0.0.1:3000.
 * Trong CI dùng bản build (`pnpm start`, sau `pnpm build`) cho ổn định; cục bộ dùng `pnpm dev`.
 */
const PORT = 3000;
const MOCK = process.env.E2E_MOCK === "1";
const MOCK_PORT = Number(process.env.MOCK_API_PORT ?? 8000);

export default defineConfig({
  testDir: "./e2e",
  // Các tệp ở nhánh MOCK dưới đây cần backend THẬT (tự bỏ qua khi không với tới backend, mà với máy chủ giả thì ca bỏ qua là
  // lỗi). Các tệp ở nhánh sau thì ngược lại: chỉ có nghĩa khi máy chủ API là máy chủ giả (máy chủ thật chỉ đổi sang chế độ
  // đăng nhập lúc khởi động, và hộ giả lập của nó trả lời sau 1–15 phút).
  testIgnore: MOCK
    ? [
        "**/offline-map.spec.ts",
        "**/operator-console.spec.ts",
        "**/human-review.spec.ts",
        "**/blind-first.spec.ts",
        "**/kill-switch.spec.ts",
        "**/final-rehearsal.spec.ts",
        "**/dispatch.spec.ts",
        "**/voice-reread.spec.ts",
        "**/citizen-reply-closed.spec.ts",
        "**/reports.spec.ts",
        "**/policy-preview.spec.ts",
        // Cần sổ hộ, ô im lặng và trình phát lại thật (F38, F15, F04).
        "**/households.spec.ts",
        "**/late-reply.spec.ts",
        "**/field-round-trip.spec.ts",
        "**/checkin-live.spec.ts",
        "**/dien-tap.spec.ts",
        // Cần bằng chứng, đề xuất điều động, báo cáo và xếp mức thật (F41).
        "**/design-honesty.spec.ts",
        "**/design-print.spec.ts",
        "**/design-priority.spec.ts",
        // Cần kho ảnh, kho âm thanh và quyền xem thật (F21, F20); chạy với `python -m tests.media_fakes_server`.
        "**/image-evidence.spec.ts",
        "**/voice-intake.spec.ts",
        // Cần dữ liệu 3D cả nước nằm ngoài repo.
        "**/ca-nuoc-3d.spec.ts",
        // Cần gói địa hình đã dựng và card đồ họa thật (F40).
        "**/sandbox-perf.spec.ts",
      ]
    : [
        "**/operator-console-mock.spec.ts",
        "**/phieu-dang-mo.spec.ts",
        "**/household-review.spec.ts",
        "**/login.spec.ts",
        "**/checkin.spec.ts",
        "**/quan-tri.spec.ts",
        "**/drill-console.spec.ts",
        "**/outbox-delivery.spec.ts",
        "**/accessibility.spec.ts",
      ],
  // Mọi ca dùng CHUNG trạng thái của một máy chủ, giả hay thật: chín tệp xóa dữ liệu demo, ba tệp phát lại kịch bản. Chạy song song
  // là chúng giẫm lên nhau.
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  retries: 0,
  forbidOnly: Boolean(process.env.CI),
  reporter: [["list"], ["json", { outputFile: "playwright-report/results.json" }]],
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
  webServer: [
    ...(MOCK
      ? [
          {
            command: "node e2e/mock-api/server.mjs",
            url: `http://127.0.0.1:${MOCK_PORT}/__mock`,
            // Không dùng lại tiến trình sẵn có: cổng 8000 có thể là backend thật, không phải máy chủ giả.
            reuseExistingServer: false,
            timeout: 30_000,
            stdout: "pipe" as const,
            stderr: "pipe" as const,
          },
        ]
      : []),
    {
      command: process.env.CI ? "pnpm start" : "pnpm dev",
      // Móc kiểm thử bản đồ (F12 T002) chỉ bật cho máy chủ dev do Playwright tự dựng; reuseExistingServer dùng lại máy
      // đang chạy thì máy đó phải tự đặt NEXT_PUBLIC_E2E=1. Với `pnpm start`, biến NEXT_PUBLIC_* đã được chốt lúc
      // build, nên CI đặt NEXT_PUBLIC_E2E=1 ở bước `pnpm build` (ci.yml).
      env: { NEXT_PUBLIC_E2E: "1" },
      url: `http://127.0.0.1:${PORT}`,
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
      stdout: "ignore",
      stderr: "pipe",
    },
  ],
});
