import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * Hàng "Chờ người có thẩm quyền" (F18 T042, AC-F18-19) với máy chủ thật ở OFFLINE: cán bộ trực tải bản tin cảnh báo thì bị
 * hỏi người, yêu cầu vào hàng chờ, và chỉ chạy sau khi người chỉ huy duyệt. Không có máy chủ thì tự bỏ qua.
 *
 * Máy chủ đã có đủ (T043, T044, T046). Bảng trên giao diện là T045, chưa có: ca của nó kiểm phần đã có TRƯỚC `test.fail`,
 * phần sau được mong đợi là đỏ. Làm xong T045 thì ca đó "đạt ngoài mong đợi" và báo lỗi, khi đó bỏ dòng `test.fail`.
 * Dữ liệu TỔNG HỢP. Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };
const RULE = { rule_id: "POL-006", verdict: "HOI_NGUOI", reason_vi: "Gửi báo cáo ra ngoài cần chỉ huy ký duyệt" };

interface Pending {
  action_id: string;
  action: string;
  requested_by: string;
  rules: { rule_id: string; verdict: string; reason_vi: string }[];
  status: string;
}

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
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua hàng chờ người có thẩm quyền.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
  await postMessage(request, { text: "Nước tới ngực, nhà 4 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với" });
});

async function queue(request: APIRequestContext): Promise<Pending[]> {
  const res = await request.get(`${API}/api/policy/pending`, { headers: CHI_HUY });
  expect(res.ok(), await res.text()).toBeTruthy();
  return (await res.json()) as Pending[];
}

/** Các bản ghi của cổng chính sách và của lần xuất, theo thứ tự ghi. */
async function trail(request: APIRequestContext): Promise<string[]> {
  const res = await request.get(`${API}/api/ledger?limit=5000`, { headers: CHI_HUY });
  const rows = (await res.json()) as { seq: number; action: string }[];
  return rows
    .sort((a, b) => a.seq - b.seq)
    .map((e) => e.action)
    .filter((a) => /^(POLICY:HOI_NGUOI|POLICY_QUEUE:|REPORT:XUAT_CAP)/.test(a));
}

const decide = (request: APIRequestContext, id: string, approve: boolean, headers: Record<string, string>) =>
  request.post(`${API}/api/policy/pending/${id}/decision`, { headers, data: { approve, note: "Kiểm thử (TỔNG HỢP)" } });

const released = (request: APIRequestContext, id: string) =>
  request.get(`${API}/api/policy/pending/${id}/result`, { headers: TRUC_XA });

async function openAs(page: Page, path: string, role: "chi_huy" | "truc_xa"): Promise<void> {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: role === "chi_huy" ? "e2e-chi-huy" : "e2e-truc-xa" }),
  );
  await page.goto(path);
}

/** Cán bộ trực bấm tải bản tin cảnh báo trên màn Báo cáo; trả về mục vừa vào hàng chờ. */
async function askFromDesk(page: Page, request: APIRequestContext): Promise<Pending> {
  await openAs(page, "/bao-cao", "truc_xa");
  await page.getByRole("button", { name: "Gửi thử để xem lá chắn chính sách" }).click();
  const dialog = page.getByRole("dialog").or(page.getByRole("alertdialog"));
  await dialog.getByRole("button", { name: /CAP/ }).last().click();
  await expect(dialog.getByRole("alert")).toContainText("Lá chắn chính sách: cần người có thẩm quyền");
  await expect(dialog.getByRole("alert")).toContainText(RULE.reason_vi);
  const items = await queue(request);
  expect(items).toHaveLength(1);
  expect(items[0]).toMatchObject({ action: "XUAT_BAO_CAO", requested_by: "human:e2e-truc-xa", status: "CHO", rules: [RULE] });
  return items[0];
}

test("can bo truc bi hoi nguoi, nguoi chi huy duyet thi ban tin moi duoc phat hanh, dung mot lan", async ({ page, request }) => {
  const external = await blockExternal(page);
  const item = await askFromDesk(page, request);
  expect((await released(request, item.action_id)).status(), "chưa duyệt thì chưa có tệp").toBe(404);

  const own = await decide(request, item.action_id, true, TRUC_XA);
  expect(own.status(), "người yêu cầu không tự duyệt được").toBe(403);
  expect((await released(request, item.action_id)).status()).toBe(404);

  const ok = await decide(request, item.action_id, true, CHI_HUY);
  expect(ok.status(), await ok.text()).toBe(200);
  expect(await ok.json()).toMatchObject({ status: "DA_DUYET", decided_by: "e2e-chi-huy" });
  const file = await released(request, item.action_id);
  expect(file.status()).toBe(200);
  expect(await file.text()).toContain("urn:oasis:names:tc:emergency:cap:1.2");

  await decide(request, item.action_id, true, CHI_HUY); // bấm lại không được phát hành lần hai
  expect((await trail(request)).filter((a) => a === "REPORT:XUAT_CAP")).toHaveLength(1);
  expect((await trail(request)).filter((a) => a === "POLICY_QUEUE:DA_DUYET")).toHaveLength(1);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nguoi chi huy tu choi thi khong co ban tin nao duoc phat hanh", async ({ page, request }) => {
  const external = await blockExternal(page);
  const item = await askFromDesk(page, request);
  const no = await decide(request, item.action_id, false, CHI_HUY);
  expect(no.status(), await no.text()).toBe(200);
  expect(await no.json()).toMatchObject({ status: "TU_CHOI" });
  expect((await released(request, item.action_id)).status()).toBe(404);
  expect((await decide(request, item.action_id, true, CHI_HUY)).status(), "đã từ chối thì không duyệt lại được").toBe(409);
  const log = await trail(request);
  expect(log).toContain("POLICY_QUEUE:TU_CHOI");
  expect(log).not.toContain("REPORT:XUAT_CAP");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nguoi chi huy thay bang cho nguoi co tham quyen va duyet tren man hinh", async ({ page, request, context }) => {
  const item = await askFromDesk(page, request);
  const chief = await context.newPage();
  const external = await blockExternal(chief);
  await openAs(chief, "/", "chi_huy");
  await expect(chief.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();

  test.fail(true, "chờ F18 T045: bàn trực chưa có bảng “Chờ người có thẩm quyền”");
  const panel = chief.getByRole("region", { name: "Chờ người có thẩm quyền" });
  await expect(panel).toBeVisible({ timeout: 5_000 });
  await expect(panel).toContainText(RULE.rule_id);
  await expect(panel).toContainText(RULE.reason_vi);
  await expect(panel.getByRole("button", { name: "Từ chối" })).toBeVisible();
  await panel.getByRole("button", { name: "Duyệt" }).click();
  await expect.poll(async () => (await released(request, item.action_id)).status()).toBe(200);
  await expect(panel.getByText(RULE.reason_vi)).toHaveCount(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
