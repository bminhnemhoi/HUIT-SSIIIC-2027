import { type APIRequestContext, type Browser, expect, type Page, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * Lá chắn chính sách trên màn hình (F18 T025, T042, T045; AC-F18-19): cán bộ trực xin tải bản tin cảnh báo thì bị giữ lại, người
 * chỉ huy thấy việc đó ở hàng "Chờ người có thẩm quyền" và quyết. Chạy được với cả máy chủ thật (OFFLINE) lẫn máy chủ giả.
 * Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };

let backendUp = false;
let real = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
    real = backendUp && ((await res.json()) as { version: string }).version !== "mock";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua hàng chờ chính sách.`);
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
  await postMessage(request, { text: "Nước tới ngực, nhà 4 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với", channel: "web" });
});

/** Mỗi người một trình duyệt riêng, như hai máy trong phòng trực. */
async function openAs(browser: Browser, role: "chi_huy" | "truc_xa"): Promise<{ page: Page; external: string[] }> {
  const page = await (await browser.newContext()).newPage();
  const external = await blockExternal(page);
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: role === "chi_huy" ? "e2e-chi-huy" : "e2e-truc-xa" }),
  );
  return { page, external };
}

const statuses = async (request: APIRequestContext) => {
  const res = await request.get(`${API}/api/policy/pending`, { headers: CHI_HUY });
  return ((await res.json()) as { action: string; status: string }[])
    .filter((p) => p.action === "XUAT_BAO_CAO")
    .map((p) => p.status);
};

/** Máy chủ thật chỉ xuất được bản tin của một báo cáo đã duyệt. */
async function approveReport(request: APIRequestContext) {
  const draft = await request.post(`${API}/api/reports/drafts`, { headers: CHI_HUY });
  expect(draft.ok(), await draft.text()).toBeTruthy();
  const { report_id, fingerprint } = (await draft.json()) as { report_id: string; fingerprint: string };
  const signed = await request.post(`${API}/api/reports/${report_id}/approve`, { headers: CHI_HUY, data: { fingerprint } });
  expect(signed.ok(), await signed.text()).toBeTruthy();
}

const queueOf = (page: Page) => page.getByRole("region", { name: /^Chờ người có thẩm quyền/ });

test("can bo truc bi chan, nguoi chi huy thay hang cho va duyet duoc", async ({ browser, request }) => {
  if (real) await approveReport(request);
  const desk = await openAs(browser, "truc_xa");
  const chief = await openAs(browser, "chi_huy");

  await test.step("T025: tai ban tin thi thay dung loi cua la chan chinh sach", async () => {
    await desk.page.goto("/bao-cao");
    await desk.page.getByRole("button", { name: "Gửi thử để xem lá chắn chính sách" }).click();
    const dialog = desk.page.getByRole("alertdialog").or(desk.page.getByRole("dialog"));
    await dialog.getByRole("button", { name: "Tải bản tin CAP 1.2" }).click();
    await expect(dialog.getByRole("alert")).toContainText("Lá chắn chính sách: cần người có thẩm quyền");
    await expect(dialog.getByRole("alert")).toContainText("Yêu cầu đã vào hàng “Chờ người có thẩm quyền”");
    await expect(desk.page.getByText("Đã tải tệp CAP 1.2 về máy")).toHaveCount(0);
  });

  await test.step("can bo truc thay viec dang cho nhung khong quyet duoc", async () => {
    await desk.page.goto("/dieu-dong");
    await expect(queueOf(desk.page).getByRole("listitem", { name: "Xuất bản tin cảnh báo CAP" })).toBeVisible();
    await expect(queueOf(desk.page).getByRole("button")).toHaveCount(0);
    await expect(desk.page.getByRole("link", { name: "Điều động", exact: true })).toBeVisible();
  });

  await test.step("T042: so viec cho hien ngay tren loi vao cua nguoi chi huy", async () => {
    await chief.page.goto("/");
    await chief.page.getByRole("link", { name: "Điều động, 1 việc chờ bạn quyết" }).click();
    const item = queueOf(chief.page).getByRole("listitem", { name: "Xuất bản tin cảnh báo CAP" });
    await expect(item).toContainText("e2e-truc-xa yêu cầu lúc");
    await expect(item).toContainText("luật POL-006");
  });

  await test.step("T045: duyet qua hop xac nhan, viec duoc lam dung mot lan", async () => {
    expect(await statuses(request)).toEqual(["CHO"]);
    let sent = 0;
    chief.page.on("request", (r) => (sent += Number(r.method() === "POST" && r.url().endsWith("/decision"))));
    await queueOf(chief.page).getByRole("button", { name: "Duyệt và xuất bản tin" }).click();
    const dialog = chief.page.getByRole("alertdialog");
    await expect(dialog).toContainText("ghi vào nhật ký dưới tên bạn");
    expect(sent, "Mở hộp xác nhận chưa được gửi gì").toBe(0);
    await dialog.getByLabel("Ghi chú vào nhật ký").fill("đã đối chiếu số liệu");
    await dialog.getByRole("button", { name: "Duyệt và xuất bản tin" }).click();
    await expect(chief.page.getByText("Đã xuất bản tin cảnh báo")).toBeVisible();
    expect(await statuses(request)).toEqual(["DA_DUYET"]);
    expect(sent).toBe(1);
    await expect(queueOf(chief.page).getByText("Không có việc nào đang chờ quyết.")).toBeVisible();
    await expect(chief.page.getByRole("link", { name: "Điều động", exact: true })).toBeVisible();
  });

  await test.step("nguoi yeu cau tai dung tep da duyet", async () => {
    await queueOf(desk.page).getByText(/^Đã xử lý/).click();
    const download = desk.page.waitForEvent("download");
    await queueOf(desk.page).getByRole("button", { name: "Tải tệp đã duyệt" }).click();
    let xml = "";
    for await (const chunk of await (await download).createReadStream()) xml += String(chunk);
    expect(xml).toContain("<status>Exercise</status>");
  });
  expect([...desk.external, ...chief.external]).toEqual([]);
});

test("nguoi chi huy tu choi thi viec bi huy; nguoi khac vua quyet thi man hinh noi ro", async ({ browser, request }) => {
  const ask = () => request.get(`${API}/api/reports/cap`, { headers: TRUC_XA });
  expect((await ask()).status()).toBe(403);
  const { page } = await openAs(browser, "chi_huy");
  await page.goto("/dieu-dong");
  await queueOf(page).getByRole("button", { name: "Từ chối" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Từ chối yêu cầu" }).click();
  await expect(page.getByText("Đã từ chối yêu cầu")).toBeVisible();
  expect(await statuses(request)).toEqual(["TU_CHOI"]);

  // Yêu cầu thứ hai: chặn luồng sự kiện để màn hình này chưa biết người khác đã quyết.
  const { action_id } = (await (await ask()).json()) as { action_id: string };
  await page.route("**/api/events**", (route) => route.abort());
  await page.reload();
  await queueOf(page).getByRole("button", { name: "Duyệt và xuất bản tin" }).click();
  const other = await request.post(`${API}/api/policy/pending/${action_id}/decision`, { headers: CHI_HUY, data: { approve: false } });
  expect(other.ok()).toBeTruthy();
  await page.getByRole("alertdialog").getByRole("button", { name: "Duyệt và xuất bản tin" }).click();
  await expect(page.getByText("Việc này không còn chờ quyết")).toBeVisible();
  await expect(page.getByText("Đã xuất bản tin cảnh báo")).toHaveCount(0);
  expect(await statuses(request)).toEqual(["TU_CHOI", "TU_CHOI"]);
});
