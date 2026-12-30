import { expect, test } from "@playwright/test";

import { blockExternal } from "./helpers";

/**
 * Cờ nhật ký ở dải trạng thái (F02 T056, AC-F02-05). Chuỗi băm lỗi không dựng được qua API thật (nhật ký chỉ ghi thêm),
 * nên ca này sửa đúng một trường `ledger_valid` trong phản hồi `/health`, phần còn lại giữ nguyên của máy chủ.
 */
for (const valid of [true, false]) {
  test(valid ? "chuoi hop le thi hien so ban ghi" : "chuoi loi thi bao loi va chi sang Bao cao", async ({ page }) => {
    const external = await blockExternal(page);
    await page.route("**/health", async (route) => {
      const res = await route.fetch();
      const body = (await res.json()) as Record<string, unknown>;
      await route.fulfill({ response: res, json: { ...body, ledger_entries: 57, ledger_valid: valid } });
    });
    await page.goto("/bao-cao");
    const bar = page.getByLabel("Trạng thái hệ thống");
    const flag = bar.getByLabel(valid ? "Nhật ký hợp lệ" : "Nhật ký lỗi");
    await expect(flag).toBeVisible();
    await expect(bar.getByLabel(valid ? "Nhật ký lỗi" : "Nhật ký hợp lệ")).toHaveCount(0);
    await expect(bar.getByText("57", { exact: true })).toBeVisible();
    await flag.hover();
    await expect(page.getByRole("tooltip")).toContainText(
      valid ? "Nhật ký quyết định hợp lệ, 57 bản ghi" : "Chuỗi băm của nhật ký bị lỗi. Xem chi tiết ở Báo cáo.",
    );
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
    await page.unrouteAll({ behavior: "ignoreErrors" }); // lượt hỏi cuối có thể còn dở khi ca đã xong
  });
}

test("chua co du lieu suc khoe thi khong noi nhat ky hop le", async ({ page }) => {
  // Bàn trực mở lúc máy chủ chưa trả lời: chưa kiểm chuỗi băm thì không được đọc là hợp lệ.
  await page.route("**/health", (route) => route.fulfill({ status: 503, json: { detail: "chưa sẵn sàng" } }));
  await page.goto("/bao-cao");
  const bar = page.getByLabel("Trạng thái hệ thống");
  await expect(bar.getByLabel("Chưa kiểm tra được nhật ký")).toBeVisible();
  await expect(bar.getByLabel("Nhật ký hợp lệ")).toHaveCount(0);
  await page.unrouteAll({ behavior: "ignoreErrors" });
});
