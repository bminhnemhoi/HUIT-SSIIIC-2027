import { expect, test } from "@playwright/test";
import type { IncidentDetail } from "../src/lib/api/types";

import { API, blockExternal, postMessage } from "./helpers";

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

test("Phiếu sự vụ: giá trị chỉ do mô hình nêu có dấu, từng tin nói rõ trường nào đọc bằng gì", async ({ page, request }) => {
  // AC-F07-21. Máy chủ OFFLINE không gọi mô hình nên không tự có giá trị chỉ do mô hình: sửa đúng phần đó trong phản hồi chi
  // tiết (hình dạng của `service/center.py:incident_detail`), phần còn lại giữ nguyên của máy chủ.
  const { incident_id: id } = await postMessage(request, {
    text: "Kiểm thử khói: nước vào nhà nửa mét ở thôn Phú Thứ xã Tây Hòa, 2 người, có cụ già",
  });
  await page.route(`**/api/incidents/${id}`, async (route) => {
    const res = await route.fetch();
    const body = (await res.json()) as IncidentDetail;
    const requests: IncidentDetail["requests"] = [
      {
        report_id: "msg-khoi-1",
        channel: "web",
        received_at: new Date().toISOString(),
        sender_kind: "khong_ro",
        people_count: 2,
        vulnerable: ["nguoi_gia", "benh_nen"],
        hazards: ["nuoc_dang"],
        says_already_safe: false,
        missing_fields: [],
        extraction_confidence: 0.6,
        source: "live",
        model_version: "e2e",
        has_contact: false,
        text: "Kiểm thử khói: nước vào nhà nửa mét ở thôn Phú Thứ xã Tây Hòa, 2 người, có cụ già",
        provenance: [
          { field: "hazards", origin: "quy_tac", model_only: false },
          { field: "vulnerable", origin: "ca_hai", model_only: true },
        ],
      },
    ];
    await route.fulfill({
      response: res,
      json: {
        ...body,
        vulnerable: ["nguoi_gia", "benh_nen"],
        hazards: ["nuoc_dang"],
        model_only: ["vulnerable:benh_nen"],
        requests,
      },
    });
  });
  await page.goto(`/?id=${encodeURIComponent(id)}`);
  const panel = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await panel.getByRole("tab", { name: /^Bằng chứng/ }).click();
  // Dấu đứng ngay sau đúng giá trị, giá trị quy tắc cũng thấy thì không có dấu.
  await expect(panel.getByText("bệnh nền (chỉ do mô hình)")).toBeVisible();
  await expect(panel.getByText(/\(chỉ do mô hình\)/)).toHaveCount(1);
  await expect(panel.getByText("Chỉ do mô hình: quy tắc không thấy trong tin, hỏi lại khi gọi.")).toBeVisible();
  await panel.getByText("Nguồn từng trường", { exact: true }).click();
  const term = (name: string) => panel.locator("details dt", { hasText: new RegExp(`^${name}$`) }).locator("xpath=following-sibling::dd[1]");
  await expect(term("Chỉ do mô hình")).toHaveText("nhóm dễ tổn thương");
  await expect(term("Quy tắc")).toHaveText("nguy hiểm");
  await page.unrouteAll({ behavior: "ignoreErrors" });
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

test("Cổng người dân nhận tin OFFLINE và hiển thị câu xác nhận an toàn", async ({ page, request }) => {
  const health = await request.get(`${API}/health`);
  expect(await health.json()).toMatchObject({ mode: "OFFLINE", llm_provider: "none" });
  const external = await blockExternal(page);
  await page.goto("/gui-yeu-cau");
  await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(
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
  await expect(page.getByText("Đây chưa phải xác nhận cứu hộ.", { exact: true })).toBeVisible();
  await expect(page.getByText(/Tin tự động\.\s*Khẩn cấp gọi 112\./)).toBeVisible();
  await expect(page.getByRole("link", { name: "Khẩn cấp gọi 112" })).toHaveAttribute("href", "tel:112");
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
  // F28 T055: số mưa có liên kết Open-Meteo đứng cạnh, ảnh tỉnh nói đã sửa gì, hình tỉnh nói lấy từ đâu.
  const panel = page.getByRole("complementary", { name: "Đắk Lắk" });
  await expect(panel).toContainText("mưa 72 giờ");
  await expect(panel.getByRole("link", { name: "Weather data by Open-Meteo.com" })).toHaveAttribute("href", "https://open-meteo.com/");
  await expect(panel.getByText(/^Ảnh: .*Đã cắt theo hình tỉnh/)).toBeVisible();
  await expect(page.getByText(/^Ranh tỉnh: OCHA, Cục Thống kê \(CC BY-IGO 3\.0\)/)).toBeVisible();
  await page.screenshot({ path: "test-results/toan-quoc.png" });
  await cta.click();
  await expect(page).toHaveURL(/\/$/);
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
    .getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?")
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
    page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click(),
  ]);
  // Gửi đi đã bỏ khoảng trắng thừa.
  expect((req.postDataJSON() as { address?: string }).address).toBe("thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk");
  await expect(page.getByRole("heading", { name: /Đã ghi nhận/ })).toBeVisible();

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
  const { incident_id: id } = await postMessage(request, {
    text: "Kiểm thử khói: nhà ngập nửa mét, 2 người cần sơ tán, có cụ già",
    address: "thôn Mỹ Xuân, xã Hòa Thịnh",
  });
  const geo = (await (await request.get(`${API}/api/geo/status`)).json()) as { active: boolean; provider: string };

  await page.goto(`/?id=${encodeURIComponent(id)}`);
  const bar = page.getByLabel("Trạng thái hệ thống");
  // Dải trạng thái chỉ báo dịch vụ địa chỉ khi có trục trặc (H-06); nguồn ghi ở từng ứng viên bên dưới.
  await expect(bar).toBeVisible();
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
  // F12 T057: chưa xác nhận thì phiếu chưa được mang nhãn, nếu không người trực tưởng máy đã tự đặt.
  await expect(page.getByText("Vị trí ứng viên", { exact: true })).toHaveCount(0);
  await page.screenshot({ path: "test-results/ghim-ung-vien.png" });
  await first.getByRole("button", { name: "Xác nhận vị trí" }).click();
  await expect(page.getByText("Đã đặt vị trí theo gợi ý").first()).toBeVisible();
  // F12 T057: nhãn cho biết vị trí này do người chọn từ ứng viên, không phải máy tự đặt.
  await expect(page.getByText("Vị trí ứng viên", { exact: true })).toBeVisible();
  // Nhật ký của sự vụ (tab "Nhật ký" của thẻ chi tiết) ghi cả lần tìm ứng viên và lần đặt vị trí theo gợi ý.
  await page.getByRole("tab", { name: /^Nhật ký/ }).click();
  await expect(page.getByText("Đặt vị trí theo gợi ý địa chỉ").first()).toBeVisible();
  await expect(page.getByText("Tìm ứng viên vị trí").first()).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
