import { expect, test, type Page, type Request } from "@playwright/test";

import { blockExternal } from "./helpers";
import { photo, tone } from "./media-fixtures";

/**
 * F05 T038, F21 T034, F20: ảnh và tin thoại của form người dân. Nguyên tắc phải giữ: ảnh không bao giờ chặn lời kêu cứu.
 * Chạy được cả với máy chủ giả (CI) lẫn backend thật. Ảnh là hình vẽ có chữ, âm thanh là một nốt nhạc.
 */
test.use({ viewport: { width: 390, height: 844 } });

const TEXT = "Kiểm thử ảnh: nước ngập nửa nhà, 2 người kẹt ở thôn 2 xã Hòa Thịnh";

const box = (page: Page) => page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?");
const send = (page: Page) => page.getByRole("button", { name: "Gửi yêu cầu", exact: true });
const picker = (page: Page) => page.getByRole("group", { name: "Ảnh nơi bạn ở" }).locator("input[type=file]");
const uploaded = (page: Page) => page.getByText("Đã tải", { exact: true });
const ticket = (page: Page) => page.getByText("Mã phiếu của bạn");
const isMessage = (r: Request) => r.method() === "POST" && r.url().endsWith("/api/messages");
const isUpload = (r: Request) => r.method() === "POST" && r.url().endsWith("/api/attachments");

/** Mở form, ghi lại mọi tin đã gửi và mọi lần tải ảnh. */
async function openForm(page: Page): Promise<{ messages: Request[]; uploads: Request[] }> {
  await blockExternal(page);
  const seen = { messages: [] as Request[], uploads: [] as Request[] };
  page.on("request", (r) => {
    if (isMessage(r)) seen.messages.push(r);
    if (isUpload(r)) seen.uploads.push(r);
  });
  await page.goto("/gui-yeu-cau");
  await expect(page.getByRole("button", { name: "Gửi vị trí của tôi" })).toBeEnabled();
  return seen;
}

test.describe("ảnh kèm tin", () => {
  test("chọn hai ảnh: tải lên ngay, tin mang hai mã, biên nhận nói đã nhận hai ảnh", async ({ page }) => {
    const seen = await openForm(page);
    await expect(page.getByText("Ảnh nơi bạn ở (không bắt buộc)")).toBeVisible();
    await picker(page).setInputFiles([await photo(page, "ANH THU 1"), await photo(page, "ANH THU 2", { hue: 20 })]);
    await expect(uploaded(page)).toHaveCount(2);
    await expect(page.getByRole("img", { name: "Ảnh 1 bạn vừa chọn" })).toBeVisible();
    expect(seen.uploads).toHaveLength(2); // chưa bấm gửi mà ảnh đã lên máy chủ
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Đã gửi kèm 2 ảnh.")).toBeVisible();
    const ids = seen.messages[0].postDataJSON().attachment_ids as string[];
    expect(ids).toHaveLength(2);
    expect(new Set(ids).size).toBe(2);
    for (const id of ids) expect(id).toMatch(/^[0-9a-f]{64}$/);

    // Tin khác bắt đầu lại từ đầu, không mang ảnh của tin trước
    await page.getByRole("button", { name: "Gửi tin khác" }).click();
    await expect(uploaded(page)).toHaveCount(0);
  });

  test("không có ảnh: tin gửi như cũ, không nhắc gì tới ảnh ở biên nhận", async ({ page }) => {
    const seen = await openForm(page);
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    expect(seen.uploads).toHaveLength(0);
    expect(seen.messages[0].postDataJSON()).not.toHaveProperty("attachment_ids");
    await expect(page.getByText(/kèm \d+ ảnh|không kèm ảnh/)).toHaveCount(0);
  });

  test("ảnh quá 10 MB và ảnh hỏng bị chặn ngay trên máy, có câu nói rõ, tin vẫn gửi được", async ({ page }) => {
    const seen = await openForm(page);
    await picker(page).setInputFiles({ name: "to.jpg", mimeType: "image/jpeg", buffer: Buffer.alloc(10 * 1024 * 1024 + 1) });
    await expect(page.getByText("Ảnh quá lớn (trên 10 MB)")).toBeVisible();
    await picker(page).setInputFiles({ name: "hong.jpg", mimeType: "image/jpeg", buffer: Buffer.from("không phải ảnh") });
    await expect(page.getByText("Không đọc được ảnh này")).toBeVisible();
    await expect(uploaded(page)).toHaveCount(0);
    expect(seen.uploads).toHaveLength(0);
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
  });

  test("ảnh chụp bằng điện thoại được thu nhỏ trước khi tải lên", async ({ page }) => {
    const seen = await openForm(page);
    const big = await photo(page, "ANH LON", { width: 3200, height: 2400, noisy: true });
    expect(big.buffer.length).toBeGreaterThan(1_500_000);
    await picker(page).setInputFiles(big);
    await expect(uploaded(page)).toHaveCount(1);
    const body = seen.uploads[0].postDataBuffer();
    expect(body!.length).toBeLessThan(big.buffer.length / 2);
    expect(body!.subarray(0, 2)).toEqual(Buffer.from([0xff, 0xd8]));
  });

  test("tối đa ba ảnh: lấy ba ảnh đầu, nói rõ, bỏ một ảnh thì thêm lại được", async ({ page }) => {
    await openForm(page);
    const four = await Promise.all([1, 2, 3, 4].map((n) => photo(page, `ANH ${n}`, { hue: n * 70 })));
    await picker(page).setInputFiles(four);
    await expect(uploaded(page)).toHaveCount(3);
    await expect(page.getByText("Mỗi tin kèm tối đa 3 ảnh")).toBeVisible();
    await expect(picker(page)).toHaveCount(0);
    await page.getByRole("button", { name: "Bỏ ảnh 2" }).click();
    await expect(uploaded(page)).toHaveCount(2);
    await expect(picker(page)).toHaveCount(1);
  });

  test("chọn trùng một ảnh: chỉ giữ một, biên nhận không đếm thiếu", async ({ page }) => {
    await openForm(page);
    const same = await photo(page, "ANH TRUNG");
    await picker(page).setInputFiles([same, { ...same, name: "ban-sao.jpg" }]);
    await expect(page.getByText("Ảnh này bạn đã chọn rồi.")).toBeVisible();
    await expect(uploaded(page)).toHaveCount(1);
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.")).toBeVisible();
    await expect(page.getByText(/chưa tới được bàn trực/)).toHaveCount(0);
  });

  test("không tải được ảnh nào: chữ vẫn đi, biên nhận nói thật là không kèm ảnh", async ({ page }) => {
    const seen = await openForm(page);
    await page.route("**/api/attachments", (route) => route.abort("connectionreset"));
    await picker(page).setInputFiles(await photo(page, "ANH ROT MANG"));
    await expect(page.getByRole("button", { name: "Thử tải lại ảnh 1" })).toBeVisible();
    await expect(page.getByText("tin vẫn đi dù thiếu ảnh")).toBeVisible();
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Ảnh chưa tới được bàn trực, tin của bạn đã được gửi không kèm ảnh.")).toBeVisible();
    expect(seen.messages).toHaveLength(1);
    expect(seen.messages[0].postDataJSON()).not.toHaveProperty("attachment_ids");
  });

  test("ảnh tải mãi không xong: chờ vài giây rồi gửi phần chữ, bấm hai lần chỉ một tin", async ({ page }) => {
    const seen = await openForm(page);
    await page.route("**/api/attachments", () => undefined); // không bao giờ trả lời
    await picker(page).setInputFiles(await photo(page, "ANH TREO"));
    await box(page).fill(TEXT);
    const t0 = Date.now();
    await send(page).dblclick();
    await expect(page.getByText("tin sẽ đi sau vài giây kể cả khi ảnh chưa tới")).toBeVisible();
    await expect(ticket(page)).toBeVisible();
    expect(Date.now() - t0).toBeLessThan(12_000);
    expect(seen.messages).toHaveLength(1);
  });

  test("máy chủ từ chối tin có ảnh: tự gửi lại ngay phần chữ, cùng khóa", async ({ page }) => {
    const seen = await openForm(page);
    await page.route("**/api/messages", (route) =>
      route.request().postDataJSON()?.attachment_ids
        ? route.fulfill({ status: 413, json: { detail: "Ảnh quá lớn: hãy gửi lại tin không kèm ảnh" }, headers: { "access-control-allow-origin": "*" } })
        : route.continue(),
    );
    await picker(page).setInputFiles(await photo(page, "ANH BI TU CHOI"));
    await expect(uploaded(page)).toHaveCount(1);
    await box(page).fill(TEXT);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("tin của bạn đã được gửi không kèm ảnh")).toBeVisible();
    expect(seen.messages).toHaveLength(2);
    expect(seen.messages[1].postDataJSON()).toMatchObject({ text: TEXT });
    expect(seen.messages[1].headers()["idempotency-key"]).toBe(seen.messages[0].headers()["idempotency-key"]);
  });

  test("mất mạng: báo ngay, giữ nội dung và ảnh; có mạng lại thì tự gửi một tin duy nhất", async ({ page, context }) => {
    const seen = await openForm(page);
    await picker(page).setInputFiles(await photo(page, "ANH TRUOC KHI MAT MANG"));
    await expect(uploaded(page)).toHaveCount(1);
    await box(page).fill(TEXT);
    await context.setOffline(true);
    await send(page).click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();
    await expect(page.getByText("có mạng lại thì tin tự gửi")).toBeVisible();
    await expect(box(page)).toHaveValue(TEXT);
    const before = seen.messages.length;
    await context.setOffline(false);
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.")).toBeVisible();
    expect(seen.messages.length).toBe(before + 1);
    expect(new Set(seen.messages.map((r) => r.headers()["idempotency-key"])).size).toBe(1);
  });

  test("tải lại trang: ảnh đã lên máy chủ vẫn còn và đi cùng tin", async ({ page }) => {
    const seen = await openForm(page);
    await picker(page).setInputFiles(await photo(page, "ANH QUA TAI LAI"));
    await expect(uploaded(page)).toHaveCount(1);
    await box(page).fill(TEXT);
    await page.reload();
    await expect(uploaded(page)).toHaveCount(1);
    await expect(box(page)).toHaveValue(TEXT);
    await send(page).click();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.")).toBeVisible();
    expect(seen.messages[0].postDataJSON().attachment_ids).toHaveLength(1);
  });
});

test.describe("tin thoại", () => {
  test("chọn bản ghi âm, nghe lại, gửi: nhận mã phiếu; số điện thoại đi ở tiêu đề", async ({ page }) => {
    await openForm(page);
    await page.getByLabel("Tôi đang gặp nạn").check();
    await page.getByLabel(/Số để cán bộ gọi lại/).fill("0900000123");
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    const input = panel.locator("input[type=file]");
    await input.setInputFiles({ name: "trong.wav", mimeType: "audio/wav", buffer: Buffer.alloc(0) });
    await expect(panel.getByRole("alert")).toContainText("Bản ghi âm này trống");
    await input.setInputFiles(tone(2));
    await expect(panel.getByRole("alert")).toHaveCount(0);
    await expect(panel.getByLabel("Nghe lại tin thoại trước khi gửi")).toBeVisible();
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages/audio") && r.method() === "POST");
    await panel.getByRole("button", { name: "Gửi tin thoại" }).click();
    const headers = (await posted).headers();
    expect(headers["content-type"]).toBe("audio/wav");
    expect(headers["x-sender-kind"]).toBe("nan_nhan");
    expect(headers["x-sender-phone"]).toBe("0900000123");
    expect(headers["idempotency-key"]).toBeTruthy();
    await expect(ticket(page)).toBeVisible();
  });

  test("đã viết chữ rồi mới gửi tin thoại: chữ và ảnh còn nguyên để gửi tiếp", async ({ page }) => {
    const seen = await openForm(page);
    await box(page).fill(TEXT);
    await picker(page).setInputFiles(await photo(page, "ANH CON LAI"));
    await expect(uploaded(page)).toHaveCount(1);
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    await panel.locator("input[type=file]").setInputFiles(tone(2, 5));
    await panel.getByRole("button", { name: "Gửi tin thoại" }).click();
    await expect(ticket(page)).toBeVisible();
    expect(seen.messages).toHaveLength(0);
    await page.getByRole("button", { name: "Gửi phần chữ" }).click();
    await expect(box(page)).toHaveValue(TEXT);
    await send(page).click();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.")).toBeVisible();
    expect(seen.messages[0].postDataJSON().text).toBe(TEXT);
  });

  test("có bản ghi âm mà bấm gửi phần chữ trước: biên nhận nói rõ tin thoại chưa gửi, gửi tiếp được ngay", async ({ page }) => {
    await openForm(page);
    await box(page).fill(TEXT);
    await page.getByLabel(/Số để cán bộ gọi lại/).fill("0900000456");
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    await panel.locator("input[type=file]").setInputFiles(tone(2, 7));
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Tin thoại bạn vừa chọn chưa được gửi.")).toBeVisible();
    await page.getByRole("button", { name: "Gửi tin thoại đó" }).click();
    await expect(box(page)).toHaveValue("");
    await expect(panel.getByLabel("Nghe lại tin thoại trước khi gửi")).toBeVisible();
    const posted = page.waitForRequest((r) => r.url().endsWith("/api/messages/audio") && r.method() === "POST");
    await panel.getByRole("button", { name: "Gửi tin thoại" }).click();
    expect((await posted).headers()["x-sender-phone"]).toBe("0900000456");
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Tin thoại bạn vừa chọn chưa được gửi.")).toHaveCount(0);
  });

  test("mất mạng khi gửi tin thoại: bản ghi âm còn, gửi lại cùng khóa", async ({ page, context }) => {
    await openForm(page);
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    await panel.locator("input[type=file]").setInputFiles(tone(2, 3));
    const keys: string[] = [];
    page.on("request", (r) => {
      if (r.url().endsWith("/api/messages/audio") && r.method() === "POST") keys.push(r.headers()["idempotency-key"]);
    });
    await context.setOffline(true);
    await panel.getByRole("button", { name: "Gửi tin thoại" }).click();
    await expect(panel.getByRole("alert")).toContainText("Bản ghi âm vẫn còn");
    await context.setOffline(false);
    await panel.getByRole("button", { name: "Gửi lại tin thoại" }).click();
    await expect(ticket(page)).toBeVisible();
    expect(keys).toHaveLength(2);
    expect(keys[1]).toBe(keys[0]);
  });
});
