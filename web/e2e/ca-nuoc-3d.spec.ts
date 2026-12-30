import { expect, test } from "@playwright/test";

/** Màn 3D cả nước với dữ liệu thật (ngoài repo, khoảng 2 GB): không chạy ở chế độ máy chủ giả. */
test("ca nuoc 3d: so ngap theo dung ranh gioi, tim xa va lui ve ca nuoc", async ({ page, request }) => {
  test.skip(!(await request.get("/vn3d/communes.json")).ok(), "máy này chưa có dữ liệu 3D cả nước");
  test.setTimeout(120_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/toan-canh/ca-nuoc");
  const panel = page.getByRole("region", { name: "Tình hình cả nước" });
  await expect(panel.getByText(/Vệ tinh nhìn rõ \d+% diện tích|Vệ tinh chưa nhìn rõ nơi này/)).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText("Quần đảo Hoàng Sa (Việt Nam)")).toBeVisible();
  await expect(page.getByText("Quần đảo Trường Sa (Việt Nam)")).toBeVisible();

  // Vùng vệ tinh chưa thấy không tự phủ lên bản đồ, nhưng luôn mở được.
  const unseen = panel.getByRole("button", { name: "Xem vùng vệ tinh chưa thấy" });
  await unseen.click();
  await panel.getByRole("button", { name: "Ẩn vùng vệ tinh chưa thấy" }).click();

  // F28 T074: ghi công cạnh số liệu, và nguồn ranh giới ở hộp Nguồn dữ liệu.
  await expect(panel.getByRole("link", { name: "Weather data by Open-Meteo.com" })).toBeVisible();
  await expect(panel).toContainText(/Copernicus Emergency Management Service information \d{4}/);
  await page.getByRole("button", { name: "Nguồn dữ liệu" }).click();
  await expect(page.getByRole("dialog", { name: "Nguồn dữ liệu" })).toContainText("sapnhap.bando.com.vn");
  await page.getByRole("button", { name: "Nguồn dữ liệu" }).click();

  // Ba mức nhìn, và quay lại từng bước.
  const levels = page.getByRole("group", { name: "Mức nhìn" });
  await levels.getByRole("button", { name: "Xã" }).click();
  await expect(panel.getByRole("heading", { name: "Phường Đông Hoà" })).toBeVisible();
  await expect(levels.getByRole("button", { name: "Xã" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Quay lại chỗ trước" }).click();
  await expect(panel.getByRole("heading", { name: "Cả nước" })).toBeVisible();
  await expect(levels.getByRole("button", { name: "Cả nước" })).toHaveAttribute("aria-pressed", "true");

  // Danh thắng: ảnh thật kèm tác giả; nơi chưa có ảnh thì nói rõ.
  await page.getByLabel("Tìm xã, tỉnh").fill("chua cau");
  await page.keyboard.press("Enter");
  const card = page.getByRole("region", { name: "Danh thắng đang xem" });
  await expect(card.getByRole("img", { name: /Chùa Cầu/ })).toBeVisible();
  await expect(card.getByRole("link", { name: /Gary Todd.*CC0/ })).toBeVisible();
  await expect(card).toContainText("Đã thu nhỏ và cắt.");
  await page.getByLabel("Tìm xã, tỉnh").fill("chua dau");
  await page.keyboard.press("Enter");
  await expect(card.getByText("Chưa có ảnh thật dùng được cho nơi này.")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(card).toHaveCount(0);

  await page.getByLabel("Tìm xã, tỉnh").fill("hoa thinh");
  await page.keyboard.press("Enter");
  await expect(panel.getByRole("heading", { name: "Xã Hoà Thịnh" })).toBeVisible();
  await expect(panel.getByText("Vệ tinh chưa thấy, chưa rõ có ngập")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(panel.getByRole("heading", { name: "Cả nước" })).toBeVisible();
});
