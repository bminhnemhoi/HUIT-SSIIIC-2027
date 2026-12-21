import { expect, test } from "@playwright/test";

/** Màn Toàn cảnh 3D: cảnh có kích thước thật, demo chỉ chạy khi bấm, có nhãn Diễn tập và bỏ qua được. */
test("toan canh 3d: canh hien, demo bam moi chay va bo qua duoc", async ({ page }) => {
  test.setTimeout(120_000);
  // Máy kiểm thử vẽ WebGL bằng CPU (vài khung một giây): giảm chuyển động để ca này kiểm chức năng, không đo tốc độ.
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/toan-canh");
  const scene = page.getByRole("region", { name: "Cảnh 3D phường Đông Hòa" });
  await expect(page.getByText("nhà trong vùng ngập")).toBeVisible({ timeout: 60_000 });
  const box = await scene.boundingBox();
  expect(box?.height ?? 0).toBeGreaterThan(400);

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
  test.setTimeout(120_000);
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
