import { expect, test } from "@playwright/test";

import { API } from "./helpers";

/** Mã giao diện hỏng giữa chừng: hiện câu tiếng Việt nói phải làm gì, không phải trang trắng tiếng Anh của Next. */
test("ban truc: mot man hong thi con thanh dieu huong, sang man khac dung tiep duoc", async ({ page }) => {
  await page.route(`${API}/api/dispatch/plans`, (route) =>
    route.fulfill({ json: [{ plan_id: "hong", status: "DE_XUAT", created_at: "2026-12-31T00:00:00Z" }] }),
  );
  await page.goto("/dieu-dong");
  await expect(page.getByRole("heading", { name: "Trang này vừa gặp lỗi" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Tải lại trang" })).toBeVisible();

  await page.getByRole("link", { name: "Bàn trực" }).first().click();
  await expect(page.getByRole("heading", { name: "Trang này vừa gặp lỗi" })).toHaveCount(0);
  await expect(page).not.toHaveURL(/dieu-dong/);
});

test("trang nguoi dan hong thi van chi so 112 va noi tin da gui khong mat", async ({ page }) => {
  await page.route(`${API}/api/messages`, (route) =>
    route.fulfill({ json: { msg_id: "m1", ticket_code: { hong: true }, status: "received", received_at: "2026-12-31T00:00:00Z" } }),
  );
  await page.goto("/gui-yeu-cau");
  await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill("Nước lên tới gác, nhà 4 người ở thôn Phú Hữu");
  await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
  const screen = page.getByRole("alert").filter({ hasText: "Trang này vừa gặp lỗi" });
  await expect(screen.getByRole("link", { name: "112" })).toHaveAttribute("href", "tel:112");
  await expect(screen).toContainText("Tin đã gửi không mất");
});
