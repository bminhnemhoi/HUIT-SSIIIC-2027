import { expect, test, type Browser, type Page } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * F05 T033 (AC-F05-16): nút "Gửi vị trí của tôi". Cần backend (thật, hoặc máy chủ giả ở CI); tự bỏ qua khi không với tới.
 * Nhãn và chữ theo giao diện form người dân hiện tại (ô "Bạn ở đâu…", thẻ "Mã phiếu của bạn").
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

/** Bao lâu sau khi mở trang (chưa có bộ đệm, 3G giả lập, khung 360 px) thì form bấm được. */
async function usableAfterMs(browser: Browser, baseURL: string | undefined): Promise<number> {
  const context = await browser.newContext({ baseURL, viewport: { width: 360, height: 740 } });
  const page = await context.newPage();
  await blockExternal(page);
  await emulate3G(page);
  const t0 = Date.now();
  await page.goto("/gui-yeu-cau");
  // Nút vị trí chỉ mở khi mã của form đã chạy: đây là lúc bấm được, không chỉ là lúc nhìn thấy.
  await expect(page.getByRole("button", { name: "Gửi vị trí của tôi" })).toBeEnabled();
  const ms = Date.now() - t0;
  await context.close();
  return ms;
}

const TEXT = "Kiểm thử vị trí: nước lên tới mái, 3 người kẹt ở thôn 2 xã Hòa Thịnh";

// PNG tổng hợp 1 × 1, không có dữ liệu cá nhân.
const PIXEL = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";
const PHOTO = { name: "anh-thu.png", mimeType: "image/png", buffer: Buffer.from(PIXEL, "base64") };

test.describe("ảnh không bắt buộc (F05 T038, F21 T034)", () => {
  test.use({ viewport: { width: 360, height: 740 } });

  test("gửi lại giữ ảnh và khóa, bản nháp không lưu ảnh, gửi tin khác bỏ ảnh", async ({ page }) => {
    const external = await blockExternal(page);
    const sent: { key?: string; body: unknown }[] = [];
    await page.route("**/api/messages", (route) => {
      const request = route.request();
      if (request.method() !== "POST") return route.continue();
      sent.push({ key: request.headers()["idempotency-key"], body: request.postDataJSON() });
      return sent.length === 1 ? route.abort("connectionreset") : route.continue();
    });
    await page.goto("/gui-yeu-cau");
    const message = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await message.fill(TEXT);
    await page.getByLabel(/ảnh không bắt buộc/i).setInputFiles(PHOTO);
    await send.click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();
    const draft = await page.evaluate(() => sessionStorage.getItem("ban-truc.citizen-draft"));
    expect(draft).toContain(TEXT);
    expect(draft).not.toContain(PIXEL);
    expect(draft).not.toContain(PHOTO.name);
    await page.getByRole("button", { name: "Gửi lại" }).click();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(sent).toHaveLength(2);
    expect(sent[0].key).toBeTruthy();
    expect(sent[0].body).toMatchObject({ text: TEXT, images: [{ mime: "image/png", data_b64: PIXEL }] });
    expect(sent[1]).toEqual(sent[0]);
    await page.getByRole("button", { name: "Gửi tin khác" }).click();
    await message.fill(TEXT + " (không kèm ảnh)");
    await send.click();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(sent[2].body).not.toHaveProperty("images");
    expect(external).toEqual([]);
  });

  test("máy chủ trả 413 thì phần chữ vẫn đến nơi và phiếu ghi rõ đã bỏ ảnh", async ({ page }) => {
    await blockExternal(page);
    const keys: (string | undefined)[] = [];
    await page.route("**/api/messages", (route) => {
      const request = route.request();
      if (request.method() !== "POST") return route.continue();
      keys.push(request.headers()["idempotency-key"]);
      return request.postDataJSON().images
        ? route.fulfill({ status: 413, json: { detail: "Ảnh quá lớn" } })
        : route.continue();
    });
    await page.goto("/gui-yeu-cau");
    await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(TEXT);
    await page.getByLabel(/ảnh không bắt buộc/i).setInputFiles(PHOTO);
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    await expect(page.getByText(/đã được gửi không kèm ảnh/i)).toBeVisible();
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBeTruthy();
    expect(keys[1]).toEqual(keys[0]);
  });

  test("không có GPS và chọn quá số ảnh vẫn gửi được chữ cùng đường dẫn bản đồ", async ({ page }) => {
    const external = await blockExternal(page);
    await page.addInitScript(() => Object.defineProperty(navigator, "geolocation", { value: undefined }));
    await page.goto("/gui-yeu-cau");
    const photos = page.getByLabel(/ảnh không bắt buộc/i);
    await expect(photos).toBeEnabled();
    await expect(page.getByRole("button", { name: "Gửi vị trí của tôi" })).toHaveCount(0);
    await expect(page.getByText(/thôn, xã và một mốc gần nhà/i)).toBeVisible();
    const text = TEXT + " https://maps.google.com/?q=13.0912,109.2345";
    await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(text);
    await photos.setInputFiles([PHOTO, PHOTO, PHOTO, PHOTO]);
    await expect(page.locator("form").getByRole("alert")).toContainText("3 ảnh");
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    const body = (await posted).postDataJSON();
    expect(body.text).toBe(text);
    expect(body.images).toBeUndefined();
    expect(body.location).toBeUndefined();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(external).toEqual([]);
  });
});

test.describe("cấp quyền vị trí", () => {
  test.use({
    permissions: ["geolocation"],
    geolocation: { latitude: 12.889, longitude: 109.257, accuracy: 35 },
  });

  test("tin gửi đi có tọa độ, độ chính xác và nguồn device (máy chủ gán nguồn)", async ({ page }) => {
    const external = await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();

    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    const body = (await posted).postDataJSON() as { location?: Record<string, number> };
    expect(body.location).toEqual({ lat: 12.889, lon: 109.257, accuracy_m: 35 });
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });

  test("yêu cầu mới không gửi vị trí của yêu cầu trước", async ({ page }) => {
    await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    const message = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await message.fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();
    await send.click();
    await page.getByRole("button", { name: "Gửi tin khác" }).click();
    await message.fill(TEXT + " (yêu cầu mới)");
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await send.click();
    expect((await posted).postDataJSON().location).toBeUndefined();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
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
    const message = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await message.fill(TEXT + " (mất phản hồi)");
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/độ chính xác khoảng 35 m/i)).toBeVisible();
    await send.click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();

    await page.reload();
    await expect(message).toHaveValue(TEXT + " (mất phản hồi)");
    await send.click();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(requests).toHaveLength(2);
    expect(requests[0].key).toBeTruthy();
    expect(requests[0].ticket).toMatch(/^[A-Z0-9]{6}$/); // máy chủ giả cấp mã dạng MOCK06
    expect(requests[1]).toEqual(requests[0]);
  });
});

test.describe("từ chối quyền vị trí", () => {
  test.use({ permissions: [] });

  test("vẫn gửi được và thấy gợi ý ghi thôn, xã, mốc gần nhà", async ({ page }) => {
    await blockExternal(page);
    await page.goto("/gui-yeu-cau");
    await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(TEXT);
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/thôn, xã và một mốc gần nhà/i)).toBeVisible();

    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    const body = (await posted).postDataJSON() as { location?: unknown };
    expect(body.location).toBeUndefined();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
  });
});

test.describe("mạng yếu (AC-F05-19)", () => {
  test.use({ viewport: { width: 360, height: 740 } });

  test("form dùng được trong 3 giây trên 3G giả lập", async ({ browser, baseURL }) => {
    const times: number[] = [];
    for (let run = 0; run < 3; run++) times.push(await usableAfterMs(browser, baseURL));
    test.info().annotations.push({ type: "form dùng được sau (ms)", description: times.join(", ") });
    // Mạng giả lập luôn như nhau, máy bận chỉ làm chậm thêm: lần nhanh nhất là thời gian của chính trang.
    expect(Math.min(...times), `ba lần đo: ${times.join(", ")} ms`).toBeLessThan(3000);
  });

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
    await page.goto("/gui-yeu-cau");
    const box = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    await box.fill(TEXT + " (mạng yếu)");
    await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();
    await expect(box).toHaveValue(TEXT + " (mạng yếu)");
    await page.getByRole("button", { name: "Gửi lại" }).click();
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBeTruthy();
    expect(keys[1]).toBe(keys[0]);
    expect(firstTicket).toBeTruthy();
    await expect(page.getByText(firstTicket as string, { exact: true })).toBeVisible();
  });

  test("chữ gõ trước khi mã trang tải xong không bị xóa và gửi được", async ({ page }) => {
    await blockExternal(page);
    let release: () => void = () => undefined;
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route("**/_next/static/**/*.js", async (route) => {
      await held;
      await route.continue();
    });
    await page.goto("/gui-yeu-cau", { waitUntil: "commit" });
    const box = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    await box.fill(TEXT + " (gõ sớm)");
    await page.getByLabel("Thôn/xóm, xã (tên cũ cũng được)").fill("thôn Mỹ Xuân, xã Hòa Thịnh");
    await page.getByLabel("Tôi báo giúp người thân").check();
    const send = page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
    await expect(send).toBeDisabled();
    release();
    await expect(send).toBeEnabled();
    await expect(box).toHaveValue(TEXT + " (gõ sớm)");
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages") && r.method() === "POST");
    await send.click();
    expect((await posted).postDataJSON()).toMatchObject({
      text: TEXT + " (gõ sớm)",
      address: "thôn Mỹ Xuân, xã Hòa Thịnh",
      sender_kind: "nguoi_than",
    });
    await expect(page.getByText("Mã phiếu của bạn")).toBeVisible();
  });

  test("trang người dân không nạp mã hay kiểu bản đồ của bàn trực", async ({ page }) => {
    await blockExternal(page);
    const urls: string[] = [];
    page.on("request", (request) => urls.push(request.url()));
    await page.goto("/gui-yeu-cau");
    await expect(page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?")).toBeVisible();
    expect(urls.filter((url) => /maplibre|\/tiles\/|basemaps-assets/i.test(url))).toEqual([]);
    const mapRules = await page.evaluate(() =>
      Array.from(document.styleSheets).reduce((count, sheet) => {
        try {
          return count + Array.from(sheet.cssRules).filter((rule) => rule.cssText.startsWith(".maplibregl-")).length;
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
    const box = page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
    await box.fill("bản nháp giữ qua tải lại");
    await page.reload();
    await expect(box).toHaveValue("bản nháp giữ qua tải lại");
  });
});
