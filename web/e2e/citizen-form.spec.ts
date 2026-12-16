import { expect, test, type Page } from "@playwright/test";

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

/** Mạng 3G giả lập theo mức "Fast 3G" của Chrome DevTools: trễ 562,5 ms, tải xuống 180 KB/s, tải lên 84 KB/s. */
async function emulate3G(page: Page): Promise<void> {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 562.5,
    downloadThroughput: 180_000,
    uploadThroughput: 84_375,
  });
}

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

  test("yêu cầu mới không gửi vị trí của yêu cầu trước", async ({ page }) => {
    await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    const message = page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?");
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await message.fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();
    await send.click();
    await page.getByRole("button", { name: "Gửi yêu cầu khác" }).click();
    await message.fill(TEXT + " (yêu cầu mới)");
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await send.click();
    expect((await posted).postDataJSON().location).toBeUndefined();
    await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
  });

  test("tải lại sau khi mất phản hồi vẫn gửi lại cùng vị trí và nhận cùng mã phiếu", async ({ page }) => {
    await blockExternal(page);
    const requests: { key?: string; location: unknown; ticket: string }[] = [];
    await page.route("**/api/messages", async (route) => {
      const request = route.request();
      if (request.method() !== "POST") return route.continue();
      const response = await route.fetch();
      const receipt = await response.json();
      requests.push({
        key: request.headers()["idempotency-key"],
        location: request.postDataJSON().location,
        ticket: receipt.ticket_code,
      });
      if (requests.length === 1) return route.abort("connectionreset");
      return route.fulfill({ response });
    });
    await page.goto("/gui-yeu-cau");
    const message = page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?");
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await message.fill(TEXT + " (mất phản hồi)");
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();
    await send.click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();

    await page.reload();
    await expect(message).toHaveValue(TEXT + " (mất phản hồi)");
    await send.click();
    await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
    expect(requests).toHaveLength(2);
    expect(requests[0].key).toBeTruthy();
    expect(requests[0].ticket).toMatch(/^[A-Z2-9]{6}$/);
    expect(requests[1]).toEqual(requests[0]);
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

test.describe("mạng yếu (AC-F05-19)", () => {
  test.use({ viewport: { width: 360, height: 740 } });

  test("mạng rớt khi gửi: nội dung còn, Gửi lại mang cùng Idempotency-Key và chỉ tạo một tin", async ({ page }) => {
    await blockExternal(page);
    const keys: (string | undefined)[] = [];
    // Lần đầu: tin tới máy chủ và được ghi, nhưng phản hồi rớt trên đường về. Lần gửi lại phải nhận đúng phiếu cũ.
    let firstTicket: string | undefined;
    await page.route("**/api/messages", async (route) => {
      if (route.request().method() !== "POST") return route.continue();
      keys.push(route.request().headers()["idempotency-key"]);
      if (firstTicket === undefined) {
        const response = await route.fetch();
        firstTicket = ((await response.json()) as { ticket_code: string }).ticket_code;
        return route.abort("connectionreset");
      }
      return route.continue();
    });
    await emulate3G(page);
    const t0 = Date.now();
    await page.goto("/gui-yeu-cau");
    await expect(page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?")).toBeVisible();
    expect(Date.now() - t0, "form phải tải ≤ 3 giây").toBeLessThan(3000);

    const box = page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?");
    await box.fill(TEXT + " (mạng yếu)");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();
    await expect(box).toHaveValue(TEXT + " (mạng yếu)");
    await page.getByRole("button", { name: "Gửi lại" }).click();
    await expect(page.getByText("Mã theo dõi của bạn")).toBeVisible();
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBeTruthy();
    expect(keys[1]).toBe(keys[0]);
    expect(firstTicket).toBeTruthy();
    await expect(page.getByText(firstTicket as string, { exact: true })).toBeVisible();
  });

  test("trang người dân không nạp mã hay kiểu bản đồ của bàn trực", async ({ page }) => {
    await blockExternal(page);
    const urls: string[] = [];
    page.on("request", (request) => urls.push(request.url()));
    await page.goto("/gui-yeu-cau");
    await expect(page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?")).toBeVisible();
    expect(urls.filter((url) => /maplibre|\/tiles\/|basemaps-assets/i.test(url))).toEqual([]);
    const mapRules = await page.evaluate(() =>
      Array.from(document.styleSheets).reduce((count, sheet) => {
        try {
          return count + Array.from(sheet.cssRules).filter((rule) => rule.cssText.startsWith(".maplibregl-map")).length;
        } catch {
          return count;
        }
      }, 0),
    );
    expect(mapRules, "tệp kiểu maplibre-gl.css không được nạp trên trang người dân").toBe(0);
  });

  test("tải lại trang vẫn còn bản nháp trong phiên", async ({ page }) => {
    await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    const box = page.getByLabel("Bạn đang ở đâu, chuyện gì đang xảy ra?");
    await box.fill("bản nháp giữ qua tải lại");
    await page.reload();
    await expect(box).toHaveValue("bản nháp giữ qua tải lại");
  });
});
