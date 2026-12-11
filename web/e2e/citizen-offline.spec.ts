import { expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * F05 T008 (AC-F05-04, AC-F05-01): người dân gửi tin qua form web cục bộ khi máy không có mạng ngoài.
 * Cần backend đang chạy. Mặc định tự bỏ qua khi không với tới backend; đặt CUUNAN_E2E_REQUIRE_BACKEND=1
 * (diễn tập trên laptop demo) thì thiếu backend là lỗi, không bỏ qua.
 */
const REQUIRE_BACKEND = process.env.CUUNAN_E2E_REQUIRE_BACKEND === "1";
let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    backendUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  if (REQUIRE_BACKEND) {
    expect(backendUp, `CUUNAN_E2E_REQUIRE_BACKEND=1 nhưng không với tới backend ở ${API}`).toBe(true);
  } else {
    test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
  }
});

test("Form người dân trả mã phiếu và câu chưa phải xác nhận cứu hộ, không gọi ra Internet", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/gui-yeu-cau");
  await page
    .getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?")
    .fill("Kiểm thử F05 (tin TỔNG HỢP): nước lên tới mái, 3 người ở thôn 2 xã Hòa Thịnh");
  await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
  await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
  await expect(page.getByText(/^[A-Z0-9]{6}$/)).toBeVisible();
  await expect(page.getByText(/chưa phải xác nhận cứu hộ/)).toBeVisible();
  await expect(page.getByText(/Tin tự động/)).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
