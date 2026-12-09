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

test("Cổng người dân gợi ý xã từ danh bạ cục bộ và gửi yêu cầu kèm địa chỉ", async ({ page }) => {
  const external = await blockExternal(page);
  const suggestUrls: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/geo/suggest")) suggestUrls.push(r.url());
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/gui-yeu-cau");
  await page
    .getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?")
    .fill("Kiểm thử khói: nước lên tới cửa sổ, 2 người già cần sơ tán");

  // Gõ không dấu: danh bạ cục bộ trả cả tên xã mới và tên xã cũ (không cần mạng, không gọi Goong).
  const addr = page.getByRole("combobox", { name: "Thôn/xóm, xã (tên cũ cũng được)" });
  await addr.pressSequentially("thôn 2 hoa thinh", { delay: 15 });
  const list = page.getByRole("listbox", { name: "Gợi ý địa chỉ" });
  await expect(list).toBeVisible();
  const options = list.getByRole("option");
  await expect(options.first()).toContainText("Xã Hòa Thịnh");
  await expect(options.first()).toContainText("Tỉnh Đắk Lắk");
  await expect(options.filter({ hasText: "Xã Hòa Thịnh (cũ)" })).toContainText("Huyện Tây Hòa");
  await expect(page.getByText("Gợi ý địa chỉ: Goong")).toHaveCount(0);
  await page.screenshot({ path: "test-results/gui-yeu-cau-goi-y.png" });

  // Bàn phím: ↓ chọn gợi ý đầu, Enter dùng gợi ý; tên thôn đã gõ được giữ lại.
  await addr.press("ArrowDown");
  await expect(addr).toHaveAttribute("aria-activedescendant", /.+/);
  await addr.press("Enter");
  await expect(list).toBeHidden();
  await expect(addr).toHaveValue("thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk");

  // Esc đóng danh sách mà không xóa chữ.
  await addr.pressSequentially(" ", { delay: 15 });
  await expect(list).toBeVisible();
  await addr.press("Escape");
  await expect(list).toBeHidden();
  await expect(addr).toHaveValue("thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk ");

  const [req] = await Promise.all([
    page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST"),
    page.getByRole("button", { name: "Gửi yêu cầu" }).click(),
  ]);
  // Gửi đi đã bỏ khoảng trắng thừa.
  expect((req.postDataJSON() as { address?: string }).address).toBe("thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk");
  await expect(page.getByRole("heading", { name: "Đã ghi nhận yêu cầu" })).toBeVisible();

  // Cổng công khai chỉ xin gợi ý cục bộ (live=false), sau ít nhất 3 ký tự.
  expect(suggestUrls.length).toBeGreaterThan(0);
  for (const u of suggestUrls) {
    const q = new URL(u).searchParams;
    expect(q.get("live")).toBe("false");
    expect((q.get("q") ?? "").length).toBeGreaterThanOrEqual(3);
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Ghim vị trí: tìm ứng viên vị trí ở chế độ cục bộ, người trực xác nhận mới đặt", async ({ page, request }) => {
  const external = await blockExternal(page);
  const posted = await request.post(`${API}/api/messages`, {
    data: {
      text: "Kiểm thử khói: nhà ngập nửa mét, 2 người cần sơ tán, có cụ già",
      address: "thôn Mỹ Xuân, xã Hòa Thịnh",
    },
  });
  expect(posted.ok()).toBeTruthy();
  const { incident_id: id } = (await posted.json()) as { incident_id: string };
  const geo = (await (await request.get(`${API}/api/geo/status`)).json()) as { active: boolean; provider: string };

  await page.goto(`/?id=${encodeURIComponent(id)}`);
  const bar = page.getByLabel("Trạng thái hệ thống");
  await expect(bar).toContainText(/Địa chỉ: (cục bộ|Goong)/);
  await page.getByRole("tab", { name: "Ghim vị trí" }).click();
  const finder = page.getByRole("region", { name: "Tìm vị trí chi tiết" });
  await finder.getByRole("button", { name: "Tìm ứng viên từ tin báo" }).click();
  await expect(finder.getByText(/Ứng viên từ tin báo · \d+/)).toBeVisible();
  const first = finder.getByRole("listitem").first();
  await expect(first).toContainText("Hòa Thịnh");
  await expect(first.getByText(/^Nguồn: (cục bộ|bộ đệm|trực tiếp)$/)).toBeVisible();
  await expect(first).toContainText(/±\d/);
  if (!geo.active) {
    // Không có bản đồ trực tuyến: hiện lý do thay vì im lặng.
    await expect(finder.getByText("Bản đồ trực tuyến chưa dùng:")).toBeVisible();
  }

  // Không gì tự áp dụng: bấm "Dùng vị trí này" chỉ mở bước xác nhận.
  await first.getByRole("button", { name: "Dùng vị trí này" }).click();
  await expect(first.getByRole("button", { name: "Xác nhận vị trí" })).toBeVisible();
  await page.screenshot({ path: "test-results/ghim-ung-vien.png" });
  await first.getByRole("button", { name: "Xác nhận vị trí" }).click();
  await expect(page.getByText("Đã đặt vị trí theo gợi ý").first()).toBeVisible();
  // Nhật ký của sự vụ ghi cả lần tìm ứng viên và lần đặt vị trí theo gợi ý.
  await expect(page.getByText("Đặt vị trí theo gợi ý địa chỉ").first()).toBeVisible();
  await expect(page.getByText("Tìm ứng viên vị trí").first()).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
