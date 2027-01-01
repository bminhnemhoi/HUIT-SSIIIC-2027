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

test.describe("không gõ được chữ", () => {
  const HERE = { latitude: 13.0123, longitude: 109.1234, accuracy: 25 };
  test.use({ geolocation: HERE, permissions: ["geolocation"] });
  const locate = async (page: Page) => {
    await page.getByRole("button", { name: "Gửi vị trí của tôi" }).click();
    await expect(page.getByText(/Đã lấy vị trí/)).toBeVisible();
  };

  test("chỉ có ảnh và vị trí: gửi được, tin là lời kêu cứu nói rõ không kèm lời nhắn", async ({ page }) => {
    const seen = await openForm(page);
    await expect(send(page)).toBeDisabled();
    await picker(page).setInputFiles(await photo(page, "ANH KHONG CHU"));
    await expect(uploaded(page)).toHaveCount(1);
    await locate(page);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.", { exact: true })).toBeVisible();
    const body = seen.messages[0].postDataJSON();
    expect(body).toMatchObject({ text: "[Không kèm lời nhắn] Cần cứu hộ.", location: { lat: HERE.latitude, lon: HERE.longitude } });
    expect(body.attachment_ids).toHaveLength(1);
  });

  test("chỉ có ảnh: biên nhận nói bàn trực chưa biết ở đâu, gửi tiếp nhắc đúng mã phiếu và còn số gọi lại", async ({ page }) => {
    const seen = await openForm(page);
    await picker(page).setInputFiles(await photo(page, "ANH KHONG NOI O"));
    await expect(uploaded(page)).toHaveCount(1);
    await page.getByLabel(/Số để cán bộ gọi lại/).fill("0900000789");
    await send(page).click();
    await expect(page.getByText("Bàn trực chưa biết bạn ở đâu, hãy gửi thêm vị trí hoặc vài chữ.")).toBeVisible();
    const code = await page.getByText(/^[A-Z0-9]{6}$/).innerText();
    await page.getByRole("button", { name: "Gửi thêm nơi bạn ở" }).click();
    await expect(box(page)).toHaveValue(`Cần cứu hộ. [Gửi thêm cho mã phiếu ${code}]`);
    await locate(page);
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    expect(seen.messages[1].postDataJSON()).toMatchObject({ phone: "0900000789", location: { lat: HERE.latitude } });
    expect(seen.messages[1].postDataJSON()).not.toHaveProperty("attachment_ids"); // ảnh đã tới rồi, không gửi lại
  });

  test("gửi tin thoại khi đã lấy vị trí và ghi địa chỉ: nói rõ phần chưa đi kèm, gửi tiếp được ngay", async ({ page }) => {
    const seen = await openForm(page);
    await locate(page);
    await page.getByLabel("Thôn/xóm, xã (tên cũ cũng được)").fill("thôn Mỹ Xuân, xã Hòa Thịnh");
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    await expect(panel.getByText("Tin thoại đi riêng, chưa kèm vị trí và địa chỉ ở trên. Gửi xong hãy gửi tiếp phần đó.")).toBeVisible();
    await panel.locator("input[type=file]").setInputFiles(tone(2, 9));
    await panel.getByRole("button", { name: "Gửi tin thoại" }).click();
    await expect(page.getByText(/Tin thoại chưa kèm vị trí và địa chỉ bạn đã nhập, hãy gửi tiếp\./)).toBeVisible();
    await page.getByRole("button", { name: "Gửi phần còn lại" }).click();
    await expect(page.getByText(/Đã lấy vị trí/)).toBeVisible();
    await send(page).click();
    await expect(ticket(page)).toBeVisible();
    expect(seen.messages[0].postDataJSON()).toMatchObject({
      address: "thôn Mỹ Xuân, xã Hòa Thịnh",
      location: { lat: HERE.latitude, lon: HERE.longitude },
    });
  });
});

test.describe("mạng chập chờn không làm mất gì, không làm thành hai tin", () => {
  test("mất trả lời rồi ảnh mới tải xong: gửi lại đúng tin cũ, ảnh còn lại gửi tiếp được", async ({ page }) => {
    const seen = await openForm(page);
    const attachments = (url: URL) => url.pathname === "/api/attachments";
    await page.route(attachments, () => undefined); // ảnh treo
    await picker(page).setInputFiles(await photo(page, "ANH LEN SAU"));
    await box(page).fill(TEXT);
    let first: string | undefined;
    const messages = (url: URL) => url.pathname === "/api/messages";
    await page.route(messages, async (route) => {
      if (route.request().method() !== "POST" || first) return route.continue();
      first = ((await (await route.fetch()).json()) as { ticket_code: string }).ticket_code;
      return route.abort("connectionreset"); // máy chủ đã nhận, trả lời rớt trên đường về
    });
    await send(page).click();
    await expect(page.getByText("Chưa gửi được.")).toBeVisible();
    await page.unroute(attachments);
    await page.getByRole("button", { name: "Thử tải lại ảnh 1" }).click();
    await expect(uploaded(page)).toHaveCount(1);

    await page.getByRole("button", { name: "Gửi lại", exact: true }).click();
    await expect(page.getByText(first!, { exact: true })).toBeVisible(); // đúng phiếu cũ
    expect(seen.messages[1].postDataJSON()).toEqual(seen.messages[0].postDataJSON());
    await expect(page.getByText("Ảnh chưa tới được bàn trực, tin của bạn đã được gửi không kèm ảnh.")).toBeVisible();

    await page.getByRole("button", { name: "Gửi ảnh còn lại" }).click();
    await expect(uploaded(page)).toHaveCount(1);
    await expect(box(page)).toHaveValue(`${TEXT} [Gửi thêm cho mã phiếu ${first}]`);
    await send(page).click();
    await expect(page.getByText("Đã gửi kèm 1 ảnh.")).toBeVisible();
    expect(seen.messages[2].postDataJSON().attachment_ids).toHaveLength(1);
  });

  test("sửa nội dung lúc mất mạng: có mạng lại thì chờ bấm Gửi lại, không gửi câu đang sửa dở", async ({ page, context }) => {
    const seen = await openForm(page);
    await box(page).fill(TEXT);
    await context.setOffline(true);
    await send(page).click();
    await expect(page.getByText("có mạng lại thì tin tự gửi")).toBeVisible();
    const before = seen.messages.length;
    await box(page).fill("Nhà số");
    await expect(page.getByText("có mạng lại thì bấm Gửi lại")).toBeVisible();
    await context.setOffline(false);
    await expect(page.getByText("Bạn đã sửa nội dung nên tin chưa tự gửi, hãy bấm Gửi lại.")).toBeVisible();
    expect(seen.messages).toHaveLength(before);
    await box(page).fill("Nhà số 12 thôn 2 xã Hòa Thịnh, nước ngập nửa nhà");
    await page.getByRole("button", { name: "Gửi lại", exact: true }).click();
    await expect(ticket(page)).toBeVisible();
    expect(seen.messages).toHaveLength(before + 1);
    expect(seen.messages.at(-1)!.postDataJSON().text).toBe("Nhà số 12 thôn 2 xã Hòa Thịnh, nước ngập nửa nhà");
  });

  test("sang tab tra mã rồi quay lại: tin thoại đã thu và ảnh chưa tải xong vẫn còn", async ({ page }) => {
    await openForm(page);
    await page.route("**/api/attachments", (route) => route.abort("connectionreset"));
    await picker(page).setInputFiles(await photo(page, "ANH CHUA LEN"));
    await page.getByRole("button", { name: "Không gõ được? Gửi tin thoại" }).click();
    const panel = page.getByRole("region", { name: "Gửi tin thoại" });
    await panel.locator("input[type=file]").setInputFiles(tone(2, 11));
    await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
    await expect(box(page)).toBeHidden();
    await expect(page.getByRole("textbox", { name: "Mã phiếu" })).toBeVisible();
    await page.getByRole("tab", { name: "Gửi yêu cầu" }).click();
    await expect(panel.getByLabel("Nghe lại tin thoại trước khi gửi")).toBeVisible();
    await expect(page.getByRole("img", { name: "Ảnh 1 bạn vừa chọn" })).toBeVisible();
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
