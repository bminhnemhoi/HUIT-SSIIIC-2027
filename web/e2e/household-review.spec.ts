import { expect, test } from "@playwright/test";
import { blockExternal, mockReset } from "./fixtures/console";

/**
 * F12 T044, T048: dòng "N hộ chưa rõ tình trạng" ở cuối khối hàng đợi, thẻ "Rà soát hộ" và ô độ phủ
 * (User Story 5, AC-F12-18, AC-F12-19), chạy với MÁY CHỦ GIẢ.
 *
 * Máy chủ giả trả hai hộ tổng hợp trong `/api/households/review`: một hộ chưa từng liên lạc được, một hộ im lặng
 * 45 phút; độ phủ 0/2 (ratio thấp, cảnh báo).
 *
 * Mọi dữ liệu là TỔNG HỢP: không họ tên, không số điện thoại. Không dùng chờ cứng.
 */

const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

test.beforeEach(async ({ request }) => {
  await mockReset(request);
});

test("the ra soat ho", async ({ page, request }) => {
  const external = await blockExternal(page);

  // Máy chủ giả trả đúng hai hộ trong hàng rà soát (dạng `HouseholdReviewPage`).
  const res = await request.get(`${API}/api/households/review`);
  expect(res.ok(), `Đọc hàng rà soát thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
  const data = (await res.json()) as { rows: { reason_vi: string }[]; total: number };
  expect(data.rows, "Hàng rà soát phải có đúng hai hộ").toHaveLength(2);
  expect(data.total, "Tổng số hộ của cả hàng").toBe(2);

  await page.goto("/");

  // Dòng cuối khối hàng đợi: "2 hộ chưa rõ tình trạng" và ô độ phủ ở trạng thái cảnh báo (AC-F12-19).
  const footer = page.getByRole("button", { name: /2 hộ chưa rõ tình trạng/ });
  await expect(footer).toBeVisible();
  const coverage = footer.getByText(/Đã rõ 0 \/ 2 hộ trong vùng ngập/);
  await expect(coverage).toBeVisible();
  const warning = coverage.locator(
    "xpath=ancestor-or-self::*[@data-tone='warn' or @data-tone='danger' or @role='status' or contains(@class,'p1') or contains(@class,'destructive') or contains(@class,'warn')][1]",
  );
  await expect(warning, "Ô độ phủ tỉ lệ thấp phải ở trạng thái cảnh báo").toHaveCount(1);

  // Bấm dòng đó: thẻ "Rà soát hộ" thay chỗ hàng đợi sự vụ trong cùng khung.
  await footer.click();
  const card = page.getByRole("region", { name: "Rà soát hộ" });
  await expect(card).toBeVisible();
  await expect(card.getByRole("listbox", { name: "Danh sách sự vụ" })).toHaveCount(0);

  // Đủ hai hàng, nhận bằng lý do của chính hai hộ trong dữ liệu giả; hàng im lặng ghi số phút.
  await expect(card.getByText(/chưa từng liên lạc được/i)).toBeVisible();
  await expect(card.getByText(/im lặng 45 phút/i)).toBeVisible();

  // Quay lại hàng đợi: thấy lại danh sách sự vụ.
  await card.getByRole("button", { name: "Về hàng đợi" }).click();
  await expect(card).toHaveCount(0);
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
