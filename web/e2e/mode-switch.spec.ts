import { type APIRequestContext, type BrowserContext, expect, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * Công tắc chế độ vận hành (F19 T010, T017): chỉ hiện với vai được đổi, nhãn đổi trong 2 giây ở mọi bàn trực, nguồn kết quả
 * ghi bằng chữ. Chạy được với cả máy chủ giả lẫn máy chủ thật ở OFFLINE; ca đổi chế độ rồi trả về OFFLINE.
 */
const WEB = "http://127.0.0.1:3000";
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
type Mode = "ONLINE" | "DEGRADED" | "OFFLINE";

const mode = async (request: APIRequestContext) => ((await (await request.get(`${API}/api/mode`)).json()) as { mode: Mode }).mode;
async function setMode(request: APIRequestContext, to: Mode) {
  const from = await mode(request);
  if (from === to) return;
  const res = await request.post(`${API}/api/mode`, { headers: CHI_HUY, data: { from_mode: from, to_mode: to, reason: "Kiểm thử trình duyệt" } });
  expect(res.ok(), await res.text()).toBe(true);
}

/** Mở bàn trực với một vai; trả nút ô chế độ ở dải trạng thái và hàm mở bảng điều khiển. */
async function desk(ctx: BrowserContext, role: string) {
  await ctx.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: `e2e-${role.replace("_", "-")}` }),
  );
  const page = await ctx.newPage();
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();
  const flag = page.getByRole("group", { name: "Trạng thái hệ thống" }).getByRole("button", { name: /Offline|Trực tuyến|Suy giảm/ });
  const panel = page.getByRole("dialog", { name: "Điều khiển ca trực" });
  await flag.click();
  await expect(panel).toBeVisible();
  return { page, external, flag, panel };
}

test.beforeEach(async ({ request }) => setMode(request, "OFFLINE"));
test.afterEach(async ({ request }) => setMode(request, "OFFLINE"));

test("cong tac chi hien voi vai duoc doi", async ({ browser, request }) => {
  const names = async (role: string) => {
    const ctx = await browser.newContext({ baseURL: WEB });
    const { panel, external } = await desk(ctx, role);
    await expect(panel.getByText(/^Chế độ vận hành: /)).toBeVisible();
    const found = await panel.getByRole("button", { name: /^(Hạ xuống|Nâng lên) / }).allInnerTexts();
    const said = await panel.innerText();
    expect(external).toEqual([]);
    await ctx.close();
    return { found, said };
  };

  const captain = await names("doi_truong");
  expect(captain.found, "Đội trưởng không đổi được chế độ nên không thấy nút nào").toEqual([]);
  const clerk = await names("truc_xa");
  expect(clerk.found, "Ở Offline, cán bộ trực không còn gì để hạ và không được nâng").toEqual([]);
  expect(clerk.said).toContain("Chỉ người chỉ huy hoặc quản trị được nâng chế độ.");
  expect((await names("chi_huy")).found).toEqual(["Nâng lên Trực tuyến", "Nâng lên Suy giảm"]);

  await setMode(request, "ONLINE");
  expect((await names("truc_xa")).found, "Cán bộ trực hạ được, vì hạ là hướng an toàn").toEqual(["Hạ xuống Suy giảm", "Hạ xuống Offline"]);
});

test("doi co ly do, nhan doi trong 2 giay o moi ban truc", async ({ browser, request }) => {
  const a = await browser.newContext({ baseURL: WEB });
  const b = await browser.newContext({ baseURL: WEB });
  const chief = await desk(a, "chi_huy");
  const other = await desk(b, "truc_xa");

  await chief.panel.getByRole("button", { name: "Nâng lên Suy giảm" }).click();
  const dialog = chief.page.getByRole("dialog", { name: "Chuyển từ Offline sang Suy giảm?" });
  const confirm = dialog.getByRole("button", { name: "Xác nhận chuyển sang Suy giảm" });
  await expect(confirm, "Chưa có lý do thì chưa đổi được").toBeDisabled();
  await dialog.getByLabel(/lý do/i).fill("Có sóng 4G trở lại");
  expect(await mode(request)).toBe("OFFLINE");
  await confirm.click();
  await Promise.all([
    expect(chief.flag).toContainText("Suy giảm", { timeout: 2000 }),
    expect(other.flag, "Bàn trực khác đổi nhãn qua luồng sự kiện").toContainText("Suy giảm", { timeout: 2000 }),
  ]);
  expect(await mode(request)).toBe("DEGRADED");
  await expect(other.panel, "Ai đổi, vì sao: nói vai, không lộ mã người").toContainText(/Người chỉ huy đổi lúc .*Lý do: Có sóng 4G trở lại\./);
  await expect(other.panel).not.toContainText("e2e-chi-huy");

  await test.step("nguoi khac vua doi truoc: giu ly do, bao dung che do dang chay", async () => {
    await chief.flag.click();
    await chief.panel.getByRole("button", { name: "Nâng lên Trực tuyến" }).click();
    const raise = chief.page.getByRole("dialog", { name: "Chuyển từ Suy giảm sang Trực tuyến?" });
    await raise.getByLabel(/lý do/i).fill("Mạng cáp đã nối lại");
    await setMode(request, "OFFLINE");
    await raise.getByRole("button", { name: "Xác nhận chuyển sang Trực tuyến" }).click();
    const again = chief.page.getByRole("dialog", { name: "Chuyển từ Offline sang Trực tuyến?" });
    await expect(again.getByRole("alert")).toContainText("Chế độ vừa được người khác đổi sang Offline.");
    await expect(again.getByLabel(/lý do/i)).toHaveValue("Mạng cáp đã nối lại");
    expect(await mode(request)).toBe("OFFLINE");
  });
  expect([...chief.external, ...other.external]).toEqual([]);
  await a.close();
  await b.close();
});

test("nguon ket qua live, cached, rules hien bang chu", async ({ page, request }) => {
  const { incident_id } = await postMessage(request, { text: "Nước lên tới mái, 3 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với", channel: "web" });
  const external = await blockExternal(page);
  // Ba nguồn không cùng có ở một máy không mạng, nên chỉ sửa đúng trường nguồn trong lời đáp của máy chủ.
  let sources = ["live", "cached", "rules"];
  await page.route(`**/api/incidents/${incident_id}`, async (route) => {
    const res = await route.fetch({ maxRetries: 2 }); // máy chủ thật đóng kết nối rảnh sau 5 giây
    await route.fulfill({ response: res, json: { ...((await res.json()) as object), result_sources: sources } });
  });
  const labels = page.locator('[data-design-component="source"]');
  await page.goto(`/?id=${incident_id}`);
  await page.getByRole("tab", { name: "Lý do" }).click();
  for (const [text, vi] of [["live", /gọi trực tiếp|trực tiếp/i], ["cached", /bộ đệm|lưu/i], ["rules", /quy tắc|luật/i]] as const) {
    const label = labels.filter({ hasText: text }).first();
    await expect(label).toBeVisible();
    await expect(label).toHaveAttribute("aria-label", vi);
  }
  sources = ["rules"];
  await page.reload();
  await page.getByRole("tab", { name: "Lý do" }).click();
  await expect(labels.filter({ hasText: "rules" }).first()).toBeVisible();
  await expect(labels.filter({ hasText: "live" }), "Không ghi live khi mô hình không chạy").toHaveCount(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  await page.unrouteAll({ behavior: "ignoreErrors" });
});
