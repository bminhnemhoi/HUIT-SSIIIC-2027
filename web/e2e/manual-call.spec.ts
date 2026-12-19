import { expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/** F05 T042 (AC-F05-20): cán bộ trực mở hộp thoại bằng phím C, nhập cuộc gọi, thấy mã phiếu to để đọc cho người gọi. */
let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    backendUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
});

test("Phím C mở hộp thoại Nhập cuộc gọi, nhập xong thấy mã phiếu", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  const dialog = page.getByRole("alertdialog", { name: "Nhập cuộc gọi" });
  // Trang có thể chưa gắn xong phím tắt ngay khi tiêu đề hiện: bấm lại tới khi hộp thoại mở.
  await expect(async () => {
    await page.keyboard.press("c");
    await expect(dialog).toBeVisible({ timeout: 1000 });
  }).toPass({ timeout: 15000 });
  await dialog.getByLabel("Nội dung cuộc gọi").fill("Kiểm thử cuộc gọi (TỔNG HỢP): nước lên tới mái, 3 người ở thôn 2 xã Hòa Thịnh");
  await dialog.getByRole("button", { name: "Ghi cuộc gọi" }).click();
  await expect(dialog.getByTestId("ticket-code")).toHaveText(/^[A-Z0-9]{6}$/);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Gõ chữ c trong ô tìm kiếm không mở hộp thoại", async ({ page }) => {
  await blockExternal(page);
  await page.goto("/");
  // Ô tìm mở bằng icon kính lúp (H-05).
  await page.getByRole("button", { name: "Tìm", exact: true }).click();
  const search = page.getByLabel("Tìm theo mã phiếu hoặc địa danh");
  await search.click();
  await page.keyboard.type("c");
  await expect(search).toHaveValue("c");
  await expect(page.getByRole("alertdialog", { name: "Nhập cuộc gọi" })).toHaveCount(0);
});
