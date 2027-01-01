import { expect, test } from "@playwright/test";

/** Màn Toàn cảnh 3D: cảnh có kích thước thật, demo chỉ chạy khi bấm, có nhãn Diễn tập và bỏ qua được. */
test("toan canh 3d: canh hien, demo bam moi chay va bo qua duoc", async ({ page }) => {
  test.setTimeout(240_000); // thường 60 tới 80 giây; máy CI chậm từng vượt 120
  // Máy kiểm thử vẽ WebGL bằng CPU (vài khung một giây): giảm chuyển động để ca này kiểm chức năng, không đo tốc độ.
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/toan-canh");
  const scene = page.getByRole("region", { name: "Cảnh 3D phường Đông Hòa" });
  await expect(page.getByText("nhà trong vùng ngập")).toBeVisible({ timeout: 60_000 });
  const box = await scene.boundingBox();
  expect(box?.height ?? 0).toBeGreaterThan(400);

  // Dòng ghi công bắt buộc đọc được trọn: không khối nào nằm đè lên bất kỳ dòng chữ nào của nó.
  const credit = scene.locator(".maplibregl-ctrl-attrib-inner");
  await expect(credit).toContainText("OpenStreetMap");
  const covered = await credit.evaluate((el) => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return [...range.getClientRects()]
      .filter((r) => r.width > 4)
      .flatMap((r) => [r.left + 2, r.right - 2].map((x) => document.elementFromPoint(x, r.top + r.height / 2)))
      .filter((hit) => !hit?.closest(".maplibregl-ctrl-attrib")).length;
  });
  expect(covered).toBe(0);

  // F28 T074: hộp Nguồn dữ liệu nêu ESA WorldCover (lớp ruộng) và nằm trọn trong màn hình.
  await page.getByRole("button", { name: "Nguồn dữ liệu" }).click();
  const sources = page.getByRole("dialog", { name: "Nguồn dữ liệu" });
  await expect(sources).toContainText("© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium");
  await expect(sources.getByText("ESA WorldCover project 2021")).toBeInViewport({ ratio: 1 });
  await page.getByRole("button", { name: "Nguồn dữ liệu" }).click();
  await expect(sources).toHaveCount(0);

  // Mục menu "Diễn tập" luôn có; nhãn của demo đi cùng nút Bỏ qua.
  const demo = page.locator("div").filter({ has: page.getByRole("button", { name: "Bỏ qua" }) }).last();
  await expect(demo).toHaveCount(0);
  await page.getByRole("button", { name: "Xem demo" }).click();
  await expect(demo).toContainText("Diễn tập");
  await page.getByRole("button", { name: "Bỏ qua" }).click();
  await expect(page.getByRole("button", { name: "Xem demo" })).toBeVisible();

  await page.getByRole("button", { name: "26/11" }).click();
  await expect(page.getByRole("button", { name: "26/11" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Đường cứu" }).click();
  await expect(page.getByText(/Tránh ngập/)).toBeVisible();

  // Nước lên thêm là giả định: số nhà ngập tăng và có nhãn.
  await page.getByRole("button", { name: "20/11" }).click();
  await page.getByLabel("Nếu nước lên thêm").fill("1");
  await expect(page.getByText(/nhà ngập, giả định/)).toBeVisible();
});

/** Ba công cụ của chỉ huy: khoanh vùng đếm nhà, nơi bị cô lập, so hai ngày; mỗi lúc một công cụ và Esc đóng được. */
test("toan canh 3d: khoanh vung, noi bi co lap va so hai ngay", async ({ page }) => {
  test.setTimeout(240_000); // thường 60 tới 80 giây; máy CI chậm từng vượt 120
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/toan-canh");
  await expect(page.getByText("nhà trong vùng ngập")).toBeVisible({ timeout: 60_000 });

  await page.getByRole("button", { name: "Khoanh vùng", exact: true }).click();
  const area = page.getByRole("region", { name: "Khoanh vùng" });
  await area.getByRole("button", { name: "Lấy vùng đang nhìn" }).click();
  await expect(area.getByRole("status")).toContainText(/nhà ngập trong [\d.]+ nhà/);

  await page.getByRole("button", { name: "Bị cô lập" }).click();
  await expect(area).toHaveCount(0);
  const cut = page.getByRole("region", { name: "Nơi bị cô lập" });
  await expect(cut).toContainText("Đội cần xác minh");
  await expect(cut.getByRole("listitem")).toHaveCount(5);

  await page.getByRole("button", { name: "So hai ngày" }).click();
  await expect(cut).toHaveCount(0);
  const bar = page.getByRole("slider", { name: "Vạch so hai ngày" });
  const before = Number(await bar.getAttribute("aria-valuenow"));
  await bar.press("ArrowLeft");
  await expect(bar).toHaveAttribute("aria-valuenow", String(before - 2));
  await page.getByRole("button", { name: "So với 22/11" }).click();
  await expect(bar).toHaveAttribute("aria-valuetext", /bên phải 22\/11/);
  await page.keyboard.press("Escape");
  await expect(bar).toHaveCount(0);
});

/** Thiên tai hôm nay: thay hẳn bảng lũ 11/2025, ghi rõ nguồn và bản lưu, lớp nào không có dữ liệu thì nói thẳng. */
test("toan canh 3d: thien tai hom nay thay bang lu cu va noi ro cho chua co du lieu", async ({ page }) => {
  test.setTimeout(240_000); // thường 60 tới 80 giây; máy CI chậm từng vượt 120
  await page.emulateMedia({ reducedMotion: "reduce" });
  const got = new Date().toISOString();
  const base = { source: "x", licence: "x", observed_at: null, fetched_at: got, note_vi: "x", coverage: null };
  const sq = (r: number) => [[109.34 - r, 12.98 - r], [109.34 + r, 12.98 - r], [109.34 + r, 12.98 + r], [109.34 - r, 12.98 + r], [109.34 - r, 12.98 - r]];
  const area = (r: number, properties: object) => ({ type: "FeatureCollection", features: [{ type: "Feature", geometry: { type: "MultiPolygon", coordinates: [[sq(r)]] }, properties }] });
  const seen = { observed_at: got, resolution_m: 20 };
  await page.route("**/api/hazards?*", (r) =>
    r.fulfill({
      headers: { "access-control-allow-origin": "*" },
      json: {
        layers: [
          { ...base, status: "cached", kind: "flood", observed_at: got, coverage: area(0.1, seen), data: area(0.02, { ...seen, area_ha: 480 }) },
          { ...base, status: "cached", kind: "rain", data: { type: "FeatureCollection", features: [{ type: "Feature", geometry: { type: "Point", coordinates: [109.35, 12.97] }, properties: { valid_from: got, past_24h_mm: 1, next_24h_mm: 6.4, next_24h_max_hour_mm: 2 } }] } },
          { ...base, status: "cached", kind: "storm", data: { type: "FeatureCollection", features: [] } },
          { ...base, status: "unavailable", fetched_at: null, kind: "river", data: null },
        ],
      },
    }),
  );
  await page.goto("/toan-canh");
  await expect(page.getByText("nhà trong vùng ngập")).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "Thiên tai", exact: true }).click();
  const panel = page.getByRole("region", { name: "Thiên tai hôm nay" });
  await expect(panel).toContainText("4,8 km² có nước ngập");
  await expect(panel).toContainText("Không có bão gần Việt Nam");
  await expect(panel).toContainText("Đang dùng bản lưu");
  // F28 T074: hai câu nguồn bắt buộc đứng ngay dưới số liệu, liên kết bấm được.
  await expect(panel.getByRole("link", { name: "Weather data by Open-Meteo.com" })).toHaveAttribute("href", "https://open-meteo.com/");
  await expect(panel).toContainText(`Contains modified Copernicus Emergency Management Service information ${new Date(Date.parse(got) + 7 * 3600_000).getUTCFullYear()}`);
  await expect(page.getByText("nhà trong vùng ngập")).toHaveCount(0);
  await expect(panel.getByRole("button", { name: /Sông/ })).toBeDisabled();
  await expect(panel.getByRole("button", { name: /Sông/ })).toContainText("Chưa có dữ liệu");
  await panel.getByRole("button", { name: /Mưa/ }).click();
  await expect(page.getByRole("img", { name: "Mưa dự báo 24 giờ: 6 mm" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await expect(page.getByText("nhà trong vùng ngập")).toBeVisible();
});

test("ca nuoc 3d: may chu chua co du lieu thi noi ro va co loi ve", async ({ page }) => {
  await page.route("**/vn3d/communes.json", (r) => r.fulfill({ status: 404 }));
  await page.goto("/toan-canh/ca-nuoc");
  await expect(page.getByText("Máy chủ này chưa có dữ liệu bản đồ cả nước.")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("link", { name: "Về Đông Hòa" }).click();
  await expect(page).toHaveURL(/\/toan-canh$/);
});

/** Thông báo rơi xuống ở màn hẹp không được che thanh nút, dòng ghi công hay dải trạng thái. */
test("toan canh 3d: thong bao o man hep khong de len nut va dong ghi cong", async ({ page }) => {
  test.setTimeout(240_000); // thường 60 tới 80 giây; máy CI chậm từng vượt 120
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route(/\/api\/events/, (r) =>
    r.fulfill({
      contentType: "text/event-stream",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: 'event: stream.hello\ndata: {"boot_id":"e2e","last_seq":5}\n\nid: 6\nevent: alert\ndata: {"kind":"P1_QUA_HAN","incident_id":"su-vu-thu"}\n\n',
    }),
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/toan-canh");
  const toast = page.locator("[data-sonner-toast]").first();
  await expect(toast).toContainText("Nơi cần cứu ngay chưa có đội", { timeout: 60_000 });
  // Giữ thông báo đứng lại (Sonner ngừng đếm giờ khi rê chuột) trong lúc chờ cảnh dựng xong.
  await toast.hover();
  const credit = page.locator(".maplibregl-ctrl-attrib-inner");
  await expect(credit).toContainText("OpenStreetMap", { timeout: 60_000 });
  const lowest = await Promise.all([credit, page.getByRole("button", { name: "Xem demo" })].map(async (l) => { const b = await l.boundingBox(); return (b?.y ?? 9999) + (b?.height ?? 0); }));
  await expect.poll(async () => (await toast.boundingBox())?.y ?? 0).toBeGreaterThanOrEqual(Math.max(...lowest));
});
