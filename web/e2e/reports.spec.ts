import { type APIRequestContext, expect, type Page, test } from "@playwright/test";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Màn báo cáo (F17 T029) với máy chủ thật ở OFFLINE, mọi yêu cầu ra ngoài bị chặn: nhãn nháp và đã duyệt, cán bộ trực không
 * duyệt được, người chỉ huy duyệt rồi mới xuất được, số liệu đổi thì bản đã duyệt vẫn đứng yên. Ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua màn báo cáo.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

const ledger = async (request: APIRequestContext) => {
  const res = await request.get(`${API}/api/ledger?limit=5000`, { headers: CHI_HUY });
  return (await res.json()) as { action: string; actor_id: string; payload: Record<string, unknown> }[];
};

async function openAs(page: Page, role: "chi_huy" | "truc_xa") {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: role === "chi_huy" ? "e2e-chi-huy" : "e2e-truc-xa" }),
  );
  await page.goto("/bao-cao");
  await expect(page.getByRole("heading", { name: /^Báo cáo nhanh/ })).toBeVisible();
}

async function exported(page: Page): Promise<string> {
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Xuất bản đã duyệt" }).click();
  let xml = "";
  for await (const chunk of await (await download).createReadStream()) xml += String(chunk);
  return xml;
}

const FIRST = "Nước tới ngực, nhà 4 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với, gọi 0900000123";

test("nhap, duyet, xuat", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, { text: FIRST, channel: "web" });
  await openAs(page, "chi_huy");

  await expect(page.getByText(/OFFLINE|ngoại tuyến/i).first()).toBeVisible();
  const exportButton = page.getByRole("button", { name: "Xuất bản đã duyệt" });
  const approve = page.getByRole("button", { name: "Duyệt báo cáo" });
  await expect(exportButton).toBeDisabled();
  await expect(approve).toBeDisabled(); // chưa lưu thì chưa có bản nào để ký

  await page.getByRole("button", { name: "Lưu bản nháp" }).click();
  await expect(page.getByText(/^Bản nháp chưa được duyệt/)).toBeVisible();
  await expect(exportButton).toBeDisabled();

  await approve.click();
  await expect(page.getByText(/^Bản đã duyệt, dấu vết nội dung/)).toBeVisible();
  await expect(approve).toHaveCount(0);
  const signed = (await ledger(request)).filter((e) => e.action === "REPORT:DUYET");
  expect(signed.map((e) => e.actor_id)).toEqual(["e2e-chi-huy"]);

  const first = await exported(page);
  expect(first).toContain("<status>Exercise</status>");
  expect(first).toContain("<language>vi-VN</language>");
  expect(first).not.toMatch(/0900000123/);

  // AC-F17-09: có tin mới thì bản đã duyệt vẫn xuất đúng nội dung cũ.
  await postMessage(request, { text: "Nhà 5 người trên mái, thôn Phú Thứ xã Tây Hòa, nước vẫn lên, cứu với", channel: "web" });
  expect(await exported(page)).toBe(first);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("can bo truc lap nhap, khong duyet duoc", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, { text: FIRST, channel: "web" });
  await openAs(page, "truc_xa");
  await page.getByRole("button", { name: "Lưu bản nháp" }).click();
  await expect(page.getByText(/chỉ người chỉ huy xem và duyệt được bản này/)).toBeVisible();
  // Kiểm sau khi bản nháp đã hiện: kiểm lúc trang chưa vẽ xong thì "không thấy nút" luôn đúng.
  await expect(page.getByRole("button", { name: "Duyệt báo cáo" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Xuất bản đã duyệt" })).toBeDisabled();

  // Màn hình ẩn nút chỉ để đỡ nhầm; chốt thật nằm ở máy chủ (AC-F17-07, AC-F17-08).
  const draft = (await ledger(request)).find((e) => e.action === "REPORT:NHAP")!;
  const id = String(draft.payload.report_id);
  const detail = (await (await request.get(`${API}/api/reports/${id}`, { headers: TRUC_XA })).json()) as { fingerprint: string };
  const approve = await request.post(`${API}/api/reports/${id}/approve`, { headers: TRUC_XA, data: { fingerprint: detail.fingerprint } });
  expect(approve.status()).toBe(403);
  const out = await request.get(`${API}/api/reports/${id}/export?format=cap&audience=ben_ngoai`, { headers: TRUC_XA });
  expect(out.status()).toBe(403);
  expect((await ledger(request)).some((e) => e.action === "REPORT:DUYET")).toBe(false);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("can bo truc thu tai CAP thi thay la chan chinh sach", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, { text: FIRST, channel: "web" });
  await openAs(page, "truc_xa");
  await expect(page.getByRole("button", { name: "Tải CAP 1.2" })).toBeDisabled();
  let downloads = 0;
  page.on("download", () => (downloads += 1));
  await page.getByRole("button", { name: "Gửi thử để xem lá chắn chính sách" }).click();
  const dialog = page.getByRole("dialog").or(page.getByRole("alertdialog"));
  const sent = page.waitForRequest((r) => r.method() === "GET" && r.url().endsWith("/api/reports/cap"));
  await dialog.getByRole("button", { name: /CAP/ }).last().click();

  // F18 T025: yêu cầu mang đúng danh tính đang chọn, máy chủ trả HOI_NGUOI (không phải CHAN) và màn hình nói đúng như vậy.
  const request403 = await sent;
  expect(await request403.allHeaders()).toMatchObject({ "x-actor-id": "e2e-truc-xa", "x-actor-role": "truc_xa" });
  const reply = (await request403.response())!;
  expect(reply.status()).toBe(403);
  expect(((await reply.json()) as { verdict: string }).verdict).toBe("HOI_NGUOI");
  await expect(dialog.getByRole("alert")).toContainText("Lá chắn chính sách: cần người có thẩm quyền");
  await expect(dialog.getByRole("alert")).toContainText("Gửi báo cáo ra ngoài cần chỉ huy ký duyệt");
  await expect(page.getByText("Đã tải tệp CAP 1.2 về máy")).toHaveCount(0);
  expect(downloads).toBe(0);
  const asked = (await ledger(request)).filter((e) => e.action === "POLICY:HOI_NGUOI");
  expect(asked.map((e) => [e.payload.requested, e.payload.by])).toEqual([["XUAT_BAO_CAO", "human:e2e-truc-xa"]]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nguoi chi huy tai CAP: chua duyet thi bi hoi, duyet roi thi tai duoc", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, { text: FIRST, channel: "web" });
  await openAs(page, "chi_huy");
  const dialog = page.getByRole("dialog").or(page.getByRole("alertdialog"));
  const open = page.getByRole("button", { name: "Tải CAP 1.2" });
  await open.click();
  await dialog.getByRole("button", { name: /CAP/ }).last().click();
  await expect(dialog.getByRole("alert")).toContainText("Lá chắn chính sách: cần người có thẩm quyền");
  await expect(dialog.getByRole("alert")).toContainText("Báo cáo chưa được chỉ huy duyệt");
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);

  await page.getByRole("button", { name: "Lưu bản nháp" }).click();
  await page.getByRole("button", { name: "Duyệt báo cáo" }).click();
  await expect(page.getByText(/^Bản đã duyệt, dấu vết nội dung/)).toBeVisible();
  await open.click();
  const sent = page.waitForRequest((r) => r.method() === "GET" && r.url().endsWith("/api/reports/cap"));
  const download = page.waitForEvent("download");
  await dialog.getByRole("button", { name: /CAP/ }).last().click();
  expect(await (await sent).allHeaders()).toMatchObject({ "x-actor-id": "e2e-chi-huy", "x-actor-role": "chi_huy" });
  expect((await download).suggestedFilename()).toMatch(/^cap-.*\.xml$/);
  await expect(page.getByText("Đã tải tệp CAP 1.2 về máy")).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("to in cua ban xem nhanh chi mang mot neo", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, { text: FIRST, channel: "web" });
  await openAs(page, "chi_huy");
  await page.emulateMedia({ media: "print" });
  /** Số thứ tự ở mọi dòng "Neo nhật ký" đang hiện: một dòng trong văn báo cáo, một dòng ở khối in. */
  const seqs = async () =>
    (await page.locator("main").innerText()).match(/Neo nhật ký: #\d+/g)?.map((x) => Number(x.split("#")[1])) ?? [];
  await expect.poll(async () => (await seqs()).length).toBe(2);
  const [first] = await seqs();

  await postMessage(request, { text: "Nhà 5 người trên mái, thôn Phú Thứ xã Tây Hòa, nước vẫn lên, cứu với", channel: "web" });
  // Có tin mới thì bản xem nhanh tự tải lại: số, văn và neo phải cùng một lần chụp.
  await expect.poll(async () => (await seqs())[0], { timeout: 20_000 }).toBeGreaterThan(first);
  const after = await seqs();
  expect(after).toHaveLength(2);
  expect(after[1], "Tờ in mang hai neo khác nhau").toBe(after[0]);

  // Lưu nháp thì tờ in đứng yên, kể cả khi nhật ký có thêm bản ghi.
  await page.emulateMedia({ media: "screen" });
  await page.getByRole("button", { name: "Lưu bản nháp" }).click();
  await expect(page.getByText(/^Bản nháp chưa được duyệt/)).toBeVisible();
  await page.emulateMedia({ media: "print" });
  const saved = await seqs();
  expect(saved).toHaveLength(2); // thiếu một dòng là khối in mất neo
  expect(new Set(saved).size).toBe(1);
  const reloaded = page.waitForResponse((r) => r.url().includes("/api/reports/sitrep") && r.ok()); // trang đã nhận tin mới
  await postMessage(request, { text: "Nhà 2 người ở thôn Phú Diễn xã Hòa Thịnh, nước vào nhà nửa mét", channel: "web" });
  await reloaded;
  await page.waitForTimeout(300); // để trang vẽ lại nếu nó (sai) vẽ theo dữ liệu mới
  expect(await seqs()).toEqual(saved);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
