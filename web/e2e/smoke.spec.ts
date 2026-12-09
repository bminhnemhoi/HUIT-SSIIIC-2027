import { expect, test, type Page } from "@playwright/test";

const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử khói.`);
});

/** Ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2). */
function recordExternal(page: Page): string[] {
  const external: string[] = [];
  page.on("request", (req) => {
    const url = new URL(req.url());
    if (url.protocol === "data:" || url.protocol === "blob:") return;
    if (!LOCAL_HOSTS.has(url.hostname)) external.push(req.url());
  });
  return external;
}

test("Bàn trực tải đủ ba vùng, nhãn chế độ và không gọi ra Internet", async ({ page }) => {
  const external = recordExternal(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText(/ONLINE|DEGRADED|OFFLINE/);
  await expect(page.getByRole("region", { name: "Bản đồ sự vụ" })).toBeVisible();
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await expect(page.getByText("Chưa chọn sự vụ")).toBeVisible();
  await page.screenshot({ path: "test-results/ban-truc.png" });

  // Nếu hàng đợi có sự vụ, chọn sự vụ đầu tiên bằng phím J và kiểm tra bảng chi tiết.
  const first = page.getByRole("option").first();
  if (await first.count()) {
    await page.keyboard.press("j");
    await expect(page.getByRole("heading", { name: "Vì sao mức này" })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Nhật ký quyết định/ })).toBeVisible();
    await page.screenshot({ path: "test-results/ban-truc-chi-tiet.png" });
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Cổng người dân hiện biểu mẫu và tra cứu mã không tồn tại", async ({ page }) => {
  const external = recordExternal(page);
  await page.goto("/gui-yeu-cau");
  await expect(page.getByRole("heading", { name: "Gửi yêu cầu cứu hộ" })).toBeVisible();
  await expect(page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?")).toBeVisible();
  await expect(page.getByRole("link", { name: /gọi 112/ })).toBeVisible();
  // Chỉ đọc: tra cứu một mã không tồn tại, không tạo dữ liệu mới trong kho demo.
  await page.getByRole("textbox", { name: "Mã theo dõi" }).fill("ZZZZZZ");
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText("Không tìm thấy mã này")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "test-results/gui-yeu-cau-mobile.png", fullPage: true });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
