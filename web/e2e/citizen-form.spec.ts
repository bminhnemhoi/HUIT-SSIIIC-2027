import { expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * F05 T033 (AC-F05-16): nút "Gửi vị trí của tôi". Cần backend đang chạy; tự bỏ qua khi không với tới.
 * Bắt yêu cầu POST /api/messages để kiểm đúng trường `location` mà trình duyệt gửi đi.
 */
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

const TEXT = "Kiểm thử vị trí: nước lên tới mái, 3 người kẹt ở thôn 2 xã Hòa Thịnh";

test.describe("cấp quyền vị trí", () => {
  test.use({
    permissions: ["geolocation"],
    geolocation: { latitude: 12.889, longitude: 109.257, accuracy: 35 },
  });

  test("tin gửi đi có tọa độ, độ chính xác và nguồn device (máy chủ gán nguồn)", async ({ page }) => {
    const external = await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    await page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?").fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();

    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    const body = (await posted).postDataJSON() as { location?: Record<string, number> };
    expect(body.location).toEqual({ lat: 12.889, lon: 109.257, accuracy_m: 35 });
    await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });
});

test.describe("từ chối quyền vị trí", () => {
  test.use({ permissions: [] });

  test("vẫn gửi được và thấy gợi ý ghi thôn, xã, mốc gần nhà", async ({ page }) => {
    await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    await page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?").fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/thôn, xã và một mốc gần nhà/i)).toBeVisible();

    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    const body = (await posted).postDataJSON() as { location?: unknown };
    expect(body.location).toBeUndefined();
    await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
  });
});
