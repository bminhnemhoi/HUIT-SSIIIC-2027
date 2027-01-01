import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * F18 T063 (AC-F18-19) với máy chủ thật ở OFFLINE: người chỉ huy đọc đủ nội dung sẽ gửi ngay trong hộp duyệt, và thứ được
 * gửi đúng là thứ đã đọc. Hai loại việc: thẻ gửi bàn 113 mô phỏng, và tin gửi người dân.
 *
 * Mọi mẫu tin trong repo đã duyệt nên tin dân không vào hàng chờ. Các ca tin dân cần máy chủ đọc một bản chép của `data/`
 * (biến `CUUNAN_DATA_DIR`), trong đó mẫu `TIEP_NHAN` của `reference/mau-tin-nguoi-dan.toml` không có `approved_by` và
 * `approved_on`; không có thì các ca đó tự bỏ qua. Dữ liệu TỔNG HỢP. Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };
const PHONE = "0900000123";
const THEFT = `Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước ngập 1 mét. Gọi ${PHONE}`;

interface Field {
  name: string;
  label_vi: string;
  value_vi: string;
}
interface Pending {
  action_id: string;
  action: string;
  status: string;
  preview: { kind: string; body_vi: string; ticket_code: string; fields: Field[] } | null;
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
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua bản xem trước khi duyệt.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

async function get<T>(request: APIRequestContext, path: string): Promise<T> {
  const res = await request.get(`${API}${path}`, { headers: CHI_HUY });
  expect(res.ok(), await res.text()).toBeTruthy();
  return (await res.json()) as T;
}

const waiting = async (request: APIRequestContext, action: string) =>
  (await get<Pending[]>(request, "/api/policy/pending")).filter((p) => p.action === action && p.status === "CHO");

const deskReceived = async (request: APIRequestContext) =>
  (await get<{ received: { body: { incident_id: string; people_count: number | null; commune_name: string } }[] }>(request, "/api/interop/desk"))
    .received;

const outbox = (request: APIRequestContext) => get<{ template_id: string; body_vi: string }[]>(request, "/api/outbox");

async function openQueue(page: Page) {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" }),
  );
  await page.goto("/dieu-dong");
  const panel = page.getByRole("region", { name: /^Chờ người có thẩm quyền/ });
  await expect(panel).toBeVisible();
  return panel;
}

async function proposeCard(request: APIRequestContext) {
  const { incident_id } = await postMessage(request, { text: THEFT, phone: PHONE });
  const res = await request.post(`${API}/api/interop/handoffs`, { headers: TRUC_XA, data: { incident_id, kind: "trom_cuop" } });
  expect(res.status(), await res.text()).toBe(202);
  return incident_id;
}

test("the gui 113: doc du tung truong roi duyet, ban kia nhan dung the do", async ({ page, request }) => {
  const external = await blockExternal(page);
  const incidentId = await proposeCard(request);
  const [item] = await waiting(request, "GUI_DOI_TAC");
  const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi thẻ chuyển giao sang tổng đài 113" });
  await row.getByRole("button", { name: "Duyệt" }).click();

  const dialog = page.getByRole("alertdialog");
  const card = dialog.getByRole("group", { name: /Nội dung thẻ gửi Bàn 113 \(mô phỏng\)/ });
  expect(item.preview?.fields.map((f) => f.name)).toEqual([
    "incident_id", "security_kind", "priority", "people_count", "location", "commune_name", "first_report_at",
  ]);
  for (const f of item.preview?.fields ?? []) {
    await expect(card.getByRole("term").filter({ hasText: f.label_vi }).first()).toBeVisible();
    await expect(card.getByRole("definition").filter({ hasText: f.value_vi }).first()).toBeVisible();
  }
  await expect(dialog).not.toContainText(PHONE);
  expect(await deskReceived(request), "mới xem thì chưa gửi gì").toHaveLength(0);

  await dialog.getByRole("button", { name: "Duyệt và gửi thẻ" }).click();
  await expect(dialog).toHaveCount(0);
  const received = await deskReceived(request);
  expect(received).toHaveLength(1);
  expect(received[0].body.incident_id).toBe(incidentId);
  expect(item.preview?.fields.find((f) => f.name === "commune_name")?.value_vi).toBe(received[0].body.commune_name);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("the gui 113: du lieu su vu da doi thi khong duyet duoc, van tu choi duoc", async ({ page, request }) => {
  const incidentId = await proposeCard(request);
  const pin = await request.post(`${API}/api/incidents/${incidentId}/location`, {
    headers: TRUC_XA,
    data: { lat: 12.95, lon: 109.2, note: "Ghim lại (TỔNG HỢP)" },
  });
  expect(pin.ok(), await pin.text()).toBeTruthy();
  const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi thẻ chuyển giao sang tổng đài 113" });
  await expect(row).toContainText("Dữ liệu sự vụ đã đổi sau khi đề xuất.");
  await expect(row.getByRole("button", { name: "Duyệt" })).toBeDisabled();
  await row.getByRole("button", { name: "Từ chối" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Từ chối yêu cầu" }).click();
  await expect(row).toHaveCount(0);
  expect(await deskReceived(request)).toHaveLength(0);
});

test.describe("tin gui nguoi dan", () => {
  let item: Pending;

  test.beforeEach(async ({ request }) => {
    await postMessage(request, { text: THEFT, phone: PHONE });
    const [found] = await waiting(request, "GUI_TIN_DAN");
    test.skip(!found, "Máy chủ đang dùng bộ mẫu đã duyệt hết; xem đầu tệp để chạy các ca tin dân.");
    item = found;
  });

  test("doc nguyen van tin roi duyet, hop thu di co dung cau do", async ({ page, request }) => {
    const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi tin cho người dân" });
    await row.getByRole("button", { name: "Duyệt" }).click();
    const dialog = page.getByRole("alertdialog");
    const body = item.preview?.body_vi ?? "";
    expect(body).toContain(item.preview?.ticket_code);
    await expect(dialog.getByRole("group").getByText(body, { exact: true })).toBeVisible();
    await expect(dialog.getByRole("group")).toContainText("chỉ lưu ở hộp thư đi"); // kênh web không đẩy tin tới máy ai
    await expect(dialog).not.toContainText(PHONE);
    expect((await outbox(request)).filter((m) => m.template_id === "TIEP_NHAN")).toHaveLength(0);

    await dialog.getByRole("button", { name: "Duyệt và gửi tin" }).click();
    await expect(dialog).toHaveCount(0);
    expect((await outbox(request)).filter((m) => m.template_id === "TIEP_NHAN").map((m) => m.body_vi)).toEqual([body]);
  });

  test("tu choi thi tin khong vao hop thu di", async ({ page, request }) => {
    const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi tin cho người dân" });
    await row.getByRole("button", { name: "Từ chối" }).click();
    await page.getByRole("alertdialog").getByRole("button", { name: "Từ chối yêu cầu" }).click();
    await expect(row).toHaveCount(0);
    expect((await outbox(request)).filter((m) => m.template_id === "TIEP_NHAN")).toHaveLength(0);
  });

  test("kenh SMS hien ban khong dau, kenh Zalo hien them ban SMS du phong; thieu ban xem thi khoa nut", async ({ page }) => {
    // Form web là kênh duy nhất ở OFFLINE, nên đổi kênh ngay trong câu trả lời; nội dung từng kênh do pytest kiểm.
    let change: Record<string, unknown> | null = { channel: "sms", pushed: true, sms: "Ban SMS khong dau" };
    await page.route("**/api/policy/pending", async (route) => {
      const res = await route.fetch();
      const rows = (await res.json()) as Pending[];
      await route.fulfill({ response: res, json: rows.map((p) => ({ ...p, preview: change && { ...p.preview, ...change } })) });
    });
    const open = async () => {
      const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi tin cho người dân" });
      await row.getByRole("button", { name: "Duyệt" }).click();
      return page.getByRole("alertdialog").getByRole("group");
    };
    const sms = await open();
    await expect(sms).toContainText("qua SMS");
    await expect(sms).toContainText("Ban SMS khong dau");
    await expect(sms).not.toContainText(item.preview?.body_vi.split("\n")[0] ?? "-");

    change = { channel: "zalo", pushed: true, sms: "Ban SMS khong dau" };
    const zalo = await open();
    await expect(zalo).toContainText("qua Zalo");
    await expect(zalo).toContainText(item.preview?.body_vi.split("\n")[0] ?? "-");
    await expect(zalo).toContainText("Nếu kênh trên hỏng, SMS gửi bản này");

    change = null;
    const row = (await openQueue(page)).getByRole("listitem").filter({ hasText: "Gửi tin cho người dân" });
    await expect(row).toContainText("Chưa đọc được nội dung sẽ gửi");
    await expect(row.getByRole("button", { name: "Duyệt" })).toBeDisabled();
  });
});
