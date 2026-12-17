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
  // Bàn trực tự mở phiếu của sự vụ đứng đầu hàng đợi (P1 trước), nên luôn có đủ ba vùng.
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toBeVisible();
  await page.screenshot({ path: "test-results/ban-truc.png" });

  // Chọn sự vụ đầu tiên trong HÀNG ĐỢI bằng phím J (không lấy nhầm <option> của ô lọc trạng thái).
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("j");
  // H-05: ba tab Lý do, Bằng chứng, Nhật ký mặc định đóng; bấm Lý do mới thấy phần "Vì sao mức này".
  await page.getByRole("tab", { name: /^Lý do/ }).click();
  await expect(page.getByRole("heading", { name: "Vì sao mức này" })).toBeVisible();
  await page.getByRole("tab", { name: /Nhật ký/ }).click();
  await expect(page.getByRole("tabpanel", { name: "Nhật ký" })).toBeVisible();
  await page.screenshot({ path: "test-results/ban-truc-chi-tiet.png" });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Cổng người dân hiện biểu mẫu và tra cứu mã không tồn tại", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/gui-yeu-cau");
  await expect(page.getByRole("heading", { name: /Bạn cần cứu hộ/ })).toBeVisible();
  await expect(page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?")).toBeVisible();
  await expect(page.getByRole("link", { name: /gọi 112/i })).toBeVisible();
  // Chỉ đọc: tra cứu một mã không tồn tại, không tạo dữ liệu mới trong kho demo.
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill("ZZZZZZ");
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText("Không tìm thấy mã này")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "test-results/gui-yeu-cau-mobile.png", fullPage: true });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Toàn quốc: bấm Đắk Lắk mở ngăn tỉnh có nút sang bàn trực, không gọi ra Internet", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/ca-nuoc");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("cảnh báo lũ");
  // Ghim chỉ có vị trí thật sau khi bản đồ dựng xong (.ready), nên chờ cờ đó rồi mới bấm nhãn ghim.
  await page.locator(".home-page.ready").waitFor();
  await page.locator(".pin-tag").first().click();
  const cta = page.getByRole("link", { name: /Mở bàn trực Đắk Lắk/ });
  await expect(cta).toBeVisible();
  await page.screenshot({ path: "test-results/toan-quoc.png" });
  await cta.click();
  await expect(page).toHaveURL(/\/$/);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
