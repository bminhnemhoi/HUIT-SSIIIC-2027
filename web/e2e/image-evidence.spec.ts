import { expect, test, type Page } from "@playwright/test";

import { API, blockExternal } from "./helpers";
import { actorOf, detailOf, HOW_TO_RUN, incidentOf, openEvidence, resetDesk, serverKind } from "./media-desk";
import { photo, type UploadFile, withCaptureTime } from "./media-fixtures";

/**
 * F21 T031 (AC-F21-10, AC-F21-14, AC-F21-15, AC-F21-16): người dân gửi tin kèm ảnh trên form, cán bộ trực thấy khối Ảnh, cờ và ghi kết
 * luận. Đi qua máy chủ THẬT: kho ảnh xóa EXIF, quyền xem ảnh, cờ, nhật ký. Ảnh là hình màu có chữ do ca kiểm thử vẽ.
 * Riêng bản quan sát do bộ mô tả GIẢ trả về (`tests/media_fakes_server.py`), không nói gì về độ chính xác đọc ảnh.
 */
const DAY = 24 * 3600 * 1000;
let server: Awaited<ReturnType<typeof serverKind>> = "down";

test.beforeAll(async ({ request }) => {
  server = await serverKind(request);
});
test.beforeEach(async ({ request }) => {
  test.skip(server === "down", `Không với tới backend ở ${API}; bỏ qua.`);
  await resetDesk(request);
});

/** Gửi một tin kèm ảnh bằng form người dân; trả mã phiếu. */
async function sendFromForm(page: Page, text: string, files: UploadFile[]): Promise<string> {
  await page.goto("/gui-yeu-cau");
  await expect(page.getByRole("button", { name: "Gửi vị trí của tôi" })).toBeEnabled();
  await page.getByRole("group", { name: "Ảnh nơi bạn ở" }).locator("input[type=file]").setInputFiles(files);
  await expect(page.getByText("Đã tải", { exact: true })).toHaveCount(files.length);
  await page.getByLabel("Bạn ở đâu, chuyện gì đang xảy ra?").fill(text);
  await page.getByRole("button", { name: "Gửi yêu cầu", exact: true }).click();
  await expect(page.getByText(`Đã gửi kèm ${files.length} ảnh.`)).toBeVisible();
  const code = await page.locator("p.font-mono").textContent();
  return code!.trim();
}

const TEXT = "Nước ngập nửa nhà, 2 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh";

test("ảnh từ form hiện trên bàn trực; ảnh chụp ba ngày trước bị gắn cờ dù đã thu nhỏ; ghi kết luận không đổi mức", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/gui-yeu-cau");
  // Ảnh nặng nên form thu nhỏ trước khi gửi: giờ chụp trong EXIF phải còn thì máy chủ mới nhận ra ảnh cũ
  const old = withCaptureTime(await photo(page, "ANH THU CHUP BA NGAY TRUOC", { width: 3200, height: 2400, noisy: true }), new Date(Date.now() - 3 * DAY));
  const id = await incidentOf(request, await sendFromForm(page, TEXT, [old]));
  const before = await detailOf(request, id);

  const panel = await openEvidence(page, "truc_xa", id);
  await expect(panel.getByRole("heading", { name: "Ảnh kèm tin (1)" })).toBeVisible();
  const card = panel.getByRole("listitem", { name: "Ảnh 1" });
  const img = card.getByRole("img", { name: "Ảnh 1 người dân gửi" });
  await expect(img).toBeVisible();
  expect(await img.evaluate((el: HTMLImageElement) => [el.naturalWidth, el.naturalHeight])).toEqual([1600, 1200]);
  await expect(card.getByText(/^Chụp lúc \d\d:\d\d \d\d\/\d\d\/\d{4}/)).toBeVisible();
  // Nhãn chế độ vận hành nằm ở dải trạng thái của cùng màn hình
  await expect(page.locator("[data-design-component=mode]").first()).toBeVisible();

  const flag = card.getByRole("listitem").filter({ hasText: "Ảnh chụp trước sự vụ" });
  await expect(flag).toBeVisible();
  await flag.getByRole("button", { name: "Ghi kết luận" }).click();
  const record = flag.getByRole("button", { name: "Ghi kết luận" });
  await expect(record).toBeDisabled(); // chưa chọn kết luận nào
  await flag.getByRole("radio", { name: "Ảnh cũ hoặc nơi khác" }).check();
  await flag.getByLabel("Ghi chú (không bắt buộc)").fill("Gọi lại: ảnh của trận lũ trước");
  await record.dblclick();
  await expect(page.getByText("Đã ghi kết luận: ảnh cũ hoặc nơi khác")).toBeVisible();
  await expect(flag.getByText("Ảnh cũ hoặc nơi khác")).toBeVisible();
  await expect(flag.getByText("Gọi lại: ảnh của trận lũ trước")).toBeVisible();
  await expect(flag.getByRole("button")).toHaveCount(0);

  const after = await detailOf(request, id);
  for (const key of ["priority", "state", "credibility", "urgency"]) expect(after[key], key).toEqual(before[key]);
  const reviewed = after.ledger.filter((e: { action: string }) => e.action === "IMAGE:FLAG_REVIEWED");
  expect(reviewed).toHaveLength(1);
  expect(reviewed[0].actor_kind).toBe("human");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("bản quan sát bằng tiếng Việt, có câu cảnh báo và nhãn nguồn live, cached", async ({ page, request }) => {
  test.skip(server !== "fakes", HOW_TO_RUN);
  await page.goto("/gui-yeu-cau");
  const same = await photo(page, "ANH THU MAI NHA", { hue: 200 });
  const firstCode = await sendFromForm(page, TEXT, [same]);
  const first = await incidentOf(request, firstCode);
  // Cùng một ảnh gửi cho một nơi khác: máy dùng lại mô tả đã lưu và gắn cờ trùng ảnh
  const secondCode = await sendFromForm(page, "Sạt lở sau nhà, 1 người bị thương ở xã Xuân Lãnh", [same]);
  const second = await incidentOf(request, secondCode);
  expect(second).not.toBe(first);

  let panel = await openEvidence(page, "chi_huy", first);
  let card = panel.getByRole("listitem", { name: "Ảnh 1" });
  await expect(card.getByText("Mô tả do máy tạo, có thể sai")).toBeVisible();
  await expect(card.getByText("live", { exact: true })).toBeVisible();
  await expect(card.getByText("Nhà một tầng ngập tới mái, hai người ngồi trên mái tôn.")).toBeVisible();
  for (const [name, value] of [["Mức nước", "ngập tới mái"], ["Số người thấy", "2"], ["Có người trên mái", "có"], ["Có xuồng, ghe", "không"], ["Nhà hư hại", "không rõ"]]) {
    await expect(card.locator("dt", { hasText: name }).locator("+ dd")).toHaveText(value);
  }
  await expect(card.getByText("Không rõ thời điểm chụp")).toBeVisible();
  // AC-F21-09: cả hai sự vụ cùng nói ảnh trùng với sự vụ nào
  await expect(card.getByText(`Ảnh trùng với sự vụ ${secondCode}`)).toBeVisible();

  panel = await openEvidence(page, "chi_huy", second);
  card = panel.getByRole("listitem", { name: "Ảnh 1" });
  await expect(card.getByText("cached", { exact: true })).toBeVisible();
  await expect(card.getByText("Trùng ảnh của sự vụ khác")).toBeVisible();
  await expect(card.getByText(`Ảnh trùng với sự vụ ${firstCode}`)).toBeVisible();
  // Không mã nào của máy chủ lọt ra màn hình
  expect(await card.innerText()).not.toMatch(/[a-z]+_[a-z]+/);
  // Hai sự vụ chỉ nối với nhau bằng liên kết, không tự gộp (AC-F21-09); cờ ở sự vụ này dẫn tới đúng sự vụ kia, và ngược lại
  const twin = card.getByRole("link", { name: "Mở sự vụ có ảnh trùng" });
  await expect(twin).toHaveAttribute("href", `/?id=${first}`);
  await twin.click();
  await expect(page.locator(`#q-${first}`)).toHaveAttribute("aria-selected", "true");
  await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
  await expect(page.getByRole("link", { name: "Mở sự vụ có ảnh trùng" })).toHaveAttribute("href", `/?id=${second}`);
});

test("chỉ ảnh cho thấy người trên mái: hàng đợi báo cần xem ảnh, mức không đổi (AC-F21-07)", async ({ page, request }) => {
  test.skip(server !== "fakes", HOW_TO_RUN);
  await page.goto("/gui-yeu-cau");
  const words = "Nhà em ở thôn Mỹ Xuân xã Hòa Thịnh, nước đang lên ngoài sân";
  const id = await incidentOf(request, await sendFromForm(page, words, [await photo(page, "MAI NHA CO NGUOI", { hue: 30 })]));
  const level = (await detailOf(request, id)).priority;
  expect(level).not.toBe("P1");

  const panel = await openEvidence(page, "truc_xa", id);
  const row = page.locator(`#q-${id}`);
  await expect(row.getByText("Ảnh cần xem", { exact: true })).toBeVisible();
  const card = panel.getByRole("listitem", { name: "Ảnh 1" });
  const flag = card.getByRole("listitem").filter({ hasText: "Dấu hiệu nguy hiểm tính mạng trong ảnh" });
  await expect(flag).toBeVisible();
  expect((await detailOf(request, id)).priority, "Ảnh không được tự đổi mức").toBe(level);

  await flag.getByRole("button", { name: "Ghi kết luận" }).click();
  await flag.getByRole("radio", { name: "Đúng hiện trường" }).check();
  await flag.getByRole("button", { name: "Ghi kết luận" }).click();
  await expect(page.getByText("Đã ghi kết luận: đúng hiện trường")).toBeVisible();
  await expect(row.getByText("Ảnh cần xem", { exact: true })).toHaveCount(0);
});

test("người khác vừa ghi kết luận: nói rõ và hiện kết luận đó", async ({ page, request }) => {
  await page.goto("/gui-yeu-cau");
  const old = withCaptureTime(await photo(page, "ANH THU CU"), new Date(Date.now() - 5 * DAY));
  const id = await incidentOf(request, await sendFromForm(page, TEXT, [old]));
  const panel = await openEvidence(page, "truc_xa", id);
  const flag = panel.getByRole("listitem").filter({ hasText: /^Ảnh chụp trước sự vụ/ });
  await flag.getByRole("button", { name: "Ghi kết luận" }).click();
  await flag.getByRole("radio", { name: "Đúng hiện trường" }).check();
  // Kết luận của bàn khác tới máy chủ ngay trước kết luận này
  const open = (await (await request.get(`${API}/api/image-flags?status=mo&incident_id=${id}`, { headers: actorOf("chi_huy") })).json()) as { flag_id: string; kind: string }[];
  const target = open.find((f) => f.kind === "anh_chup_truoc_su_vu")!;
  await page.route("**/api/image-flags/*/review", async (route) => {
    await request.post(`${API}/api/image-flags/${target.flag_id}/review`, { data: { conclusion: "khong_ket_luan_duoc" }, headers: actorOf("chi_huy") });
    await route.continue();
  });
  await flag.getByRole("button", { name: "Ghi kết luận" }).click();
  await expect(flag.getByText("Không kết luận được")).toBeVisible();
  await expect(flag.getByText("người chỉ huy ghi", { exact: false })).toBeVisible();
});

test("ảnh có ghi tọa độ: bàn trực chỉ thấy lời gợi ý, không thấy tọa độ và vị trí sự vụ không đổi theo ảnh", async ({ page, request }) => {
  await page.goto("/gui-yeu-cau");
  // Tọa độ bịa, cách xã trong tin vài trăm kilômét
  const placed = withCaptureTime(await photo(page, "ANH THU CO VI TRI"), new Date(), 1, { lat: 10.654321, lon: 106.123456 });
  const id = await incidentOf(request, await sendFromForm(page, TEXT, [placed]));
  const panel = await openEvidence(page, "truc_xa", id);
  const card = panel.getByRole("listitem", { name: "Ảnh 1" });
  await expect(card.getByText("Vị trí ghi trong ảnh — gợi ý, cần hỏi lại")).toBeVisible();
  await expect(panel.getByText(/10[.,]65|106[.,]12/)).toHaveCount(0);

  const detail = await detailOf(request, id);
  expect(JSON.stringify(detail)).not.toMatch(/10\.65\d|106\.12\d/);
  const stored = await request.get(`${API}${detail.images[0].media_url}`, { headers: actorOf("truc_xa") });
  expect((await stored.body()).includes("Exif")).toBe(false);
});

test("đội trưởng không xem được ảnh và không ghi được kết luận; phiếu tra cứu của người dân không có ảnh", async ({ page, request }) => {
  await page.goto("/gui-yeu-cau");
  const ticket = await sendFromForm(page, TEXT, [withCaptureTime(await photo(page, "ANH THU"), new Date(Date.now() - 2 * DAY))]);
  const id = await incidentOf(request, ticket);
  // Cờ do việc nền ghi, có thể tới sau biên nhận
  await expect.poll(async () => (await detailOf(request, id)).images[0].flags.length).toBeGreaterThan(0);
  const [image] = (await detailOf(request, id)).images;

  const wanted: string[] = [];
  page.on("request", (r) => r.url().includes("/api/media/") && wanted.push(r.url()));
  const panel = await openEvidence(page, "doi_truong", id);
  await expect(panel.getByText("Chỉ cán bộ trực xã và người chỉ huy xem được ảnh của người dân.")).toBeVisible();
  await expect(panel.getByRole("img", { name: /người dân gửi/ })).toHaveCount(0);
  expect(wanted).toEqual([]);

  // Ẩn trên màn hình chưa đủ: máy chủ cũng từ chối
  expect((await request.get(`${API}${image.media_url}`, { headers: actorOf("doi_truong") })).status()).toBe(403);
  expect((await request.get(`${API}${image.media_url}`)).status()).toBe(401);
  const refused = await request.post(`${API}/api/image-flags/${image.flags[0].flag_id}/review`, { data: { conclusion: "dung_hien_truong" }, headers: actorOf("doi_truong") });
  expect(refused.status()).toBe(403);

  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill(ticket);
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText(ticket)).toBeVisible();
  await expect(page.locator("main img")).toHaveCount(0);
});
