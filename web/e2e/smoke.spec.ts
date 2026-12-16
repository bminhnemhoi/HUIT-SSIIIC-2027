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
  if (process.env.CUUNAN_E2E_REQUIRE_BACKEND === "1") {
    expect(backendUp, `Backend phải sẵn sàng ở ${API}`).toBe(true);
  }
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử khói.`);
});

/**
 * Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2):
 * yêu cầu ra Internet bị hủy ngay, nên trang không thể "chạy được nhờ mạng" mà kiểm thử vẫn qua.
 */
async function blockExternal(page: Page): Promise<string[]> {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  return external;
}

test("Bàn trực tải đủ ba vùng, nhãn chế độ và không gọi ra Internet", async ({ page, request }) => {
  const external = await blockExternal(page);
  // Một tin TỔNG HỢP để hàng đợi luôn có sự vụ (không phụ thuộc dữ liệu đang có trong backend).
  const posted = await request.post(`${API}/api/messages`, {
    data: { text: "Kiểm thử khói: nước lên tới mái, 3 người kẹt trên nóc nhà ở thôn 2 xã Hòa Thịnh, có cháu bé 2 tháng" },
  });
  expect(posted.ok()).toBeTruthy();
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText(/ONLINE|DEGRADED|OFFLINE/);
  await expect(page.getByRole("region", { name: "Bản đồ sự vụ" })).toBeVisible();
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await expect(page.getByText("Chưa chọn sự vụ")).toBeVisible();
  await page.screenshot({ path: "test-results/ban-truc.png" });

  // Chọn sự vụ đầu tiên trong HÀNG ĐỢI bằng phím J (không lấy nhầm <option> của ô lọc trạng thái).
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("j");
  await expect(page.getByRole("heading", { name: "Vì sao mức này" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Nhật ký quyết định/ })).toBeVisible();
  await page.screenshot({ path: "test-results/ban-truc-chi-tiet.png" });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Cổng người dân hiện biểu mẫu và tra cứu mã không tồn tại", async ({ page }) => {
  const external = await blockExternal(page);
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

test("Cổng người dân nhận tin OFFLINE và hiển thị câu xác nhận an toàn", async ({ page, request }) => {
  const health = await request.get(`${API}/health`);
  expect(await health.json()).toMatchObject({ mode: "OFFLINE", llm_provider: "none" });
  const external = await blockExternal(page);
  await page.goto("/gui-yeu-cau");
  await page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?").fill(
    "Kiểm thử: nhà bị ngập ở thôn Mỹ Xuân xã Hòa Thịnh, có người kẹt trên mái.",
  );
  const [response] = await Promise.all([
    page.waitForResponse((r) => r.url() === `${API}/api/messages` && r.request().method() === "POST"),
    page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click(),
  ]);
  expect(response.status()).toBe(201);
  const { ticket_code } = await response.json();
  expect(ticket_code).toMatch(/^[A-Z0-9]{6}$/);
  await expect(page.getByText(ticket_code, { exact: true })).toBeVisible();
  await expect(page.getByText("Đã ghi nhận, chưa phải xác nhận cứu hộ", { exact: true })).toBeVisible();
  await expect(page.getByText(/Tin tự động\.\s*Khẩn cấp gọi 112\./)).toBeVisible();
  await expect(page.getByRole("link", { name: "Khẩn cấp gọi 112" })).toHaveAttribute("href", "tel:112");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
