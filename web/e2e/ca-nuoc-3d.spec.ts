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

  await page.getByLabel("Tìm xã, tỉnh").fill("hoa thinh");
  await page.keyboard.press("Enter");
  await expect(panel.getByRole("heading", { name: "Xã Hoà Thịnh" })).toBeVisible();
  await expect(panel.getByText("Vệ tinh chưa thấy, chưa rõ có ngập")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(panel.getByRole("heading", { name: "Cả nước" })).toBeVisible();
});
