import { expect, test } from "@playwright/test";
import { blockExternal, mockReset } from "./fixtures/console";

/**
 * F12 T044: thẻ "Rà soát hộ" và ô độ phủ (User Story 5, AC-F12-18, AC-F12-19), chạy với MÁY CHỦ GIẢ.
 *
 * Máy chủ giả trả hai hộ tổng hợp trong `/api/households/review`: một hộ chưa từng liên lạc được, một hộ im lặng
 * 45 phút; độ phủ 0/2 (ratio thấp, cảnh báo). Phần đã có (điểm đọc của máy chủ giả) đặt TRƯỚC `test.fail`; phần giao
 * diện chưa có đặt SAU, để khi T048 xong ca "đạt bất ngờ" và nhắc gỡ `test.fail`.
 *
 * Mọi dữ liệu là TỔNG HỢP: không họ tên, không số điện thoại. Không dùng chờ cứng.
 */

const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

test.beforeEach(async ({ request }) => {
  await mockReset(request);
});

test("the ra soat ho", async ({ page, request }) => {
  const external = await blockExternal(page);

  // Phần đã có: máy chủ giả trả đúng hai hộ trong hàng rà soát (dạng `HouseholdReviewPage`).
  const res = await request.get(`${API}/api/households/review`);
  expect(res.ok(), `Đọc hàng rà soát thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
  const data = (await res.json()) as { rows: { reason_vi: string }[]; total: number };
  expect(data.rows, "Hàng rà soát phải có đúng hai hộ").toHaveLength(2);
  expect(data.total, "Tổng số hộ của cả hàng").toBe(2);

  await page.goto("/");

  test.fail(true, "chờ T048: thẻ Rà soát hộ");
  // Vùng tên "Rà soát hộ" tách khỏi danh sách sự vụ: trong thẻ không có hàng đợi sự vụ.
  const card = page.getByRole("region", { name: "Rà soát hộ" });
  await expect(card).toBeVisible();
  await expect(card.getByRole("listbox", { name: "Danh sách sự vụ" })).toHaveCount(0);

  // Đủ hai hàng, nhận bằng lý do của chính hai hộ trong dữ liệu giả; hàng im lặng ghi số phút.
  await expect(card.getByText(/chưa từng liên lạc được/)).toBeVisible();
  await expect(card.getByText(/im lặng 45 phút/)).toBeVisible();

  // Ô độ phủ đặt cạnh bộ đếm, ghi tỉ lệ thấp "Đã rõ X / Y hộ trong vùng ngập" (AC-F12-19) và ở trạng thái cảnh báo.
  const coverage = page.getByText(/Đã rõ 0 \/ 2 hộ trong vùng ngập/);
  await expect(coverage).toBeVisible();
  const warning = coverage.locator(
    "xpath=ancestor-or-self::*[@data-tone='warn' or @data-tone='danger' or @role='status' or contains(@class,'p1') or contains(@class,'destructive') or contains(@class,'warn')][1]",
  );
  await expect(warning, "Ô độ phủ tỉ lệ thấp phải ở trạng thái cảnh báo").toHaveCount(1);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
