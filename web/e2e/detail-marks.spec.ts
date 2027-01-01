import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { IncidentDetail } from "../src/lib/api/types";
import { makeIncident, mockRestart } from "./fixtures/console";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Các dấu trên phiếu chi tiết: câu báo vị trí còn chưa chắc kèm lối ghim lại (F08 T038), pin yếu và lần cuối thấy (F16 T048),
 * ai viết lời lý do (F11 T023), máy đọc tin không dấu thành gì (F06), quyết định trích bằng chứng nào (F12). Chạy được ở CẢ HAI
 * chế độ; phần máy chủ OFFLINE không tự sinh được (pin do dân trả lời qua kênh nhắn tin, lời lý do do mô hình viết) thì sửa đúng
 * trường đó trong phản hồi chi tiết. Mọi tin đều TỔNG HỢP.
 */
const MOCK = process.env.E2E_MOCK === "1";
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const DOUBT_MOCK =
  "Xã Hòa Trị cũ nay chia giữa Xã Phú Hòa 2 và Phường Tuy Hòa, chưa rõ nhà nằm bên nào. Hỏi lại tên thôn.";

let backendUp = MOCK;

test.beforeAll(async ({ request }) => {
  backendUp = await request
    .get(`${API}/health`, { timeout: 3000 })
    .then((r) => r.ok())
    .catch(() => false);
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

/** Một sự vụ ở xã cũ bị chia hai: máy chủ thật tự ghi câu báo, máy chủ giả đặt sẵn câu đó. */
async function doubtful(request: APIRequestContext): Promise<IncidentDetail> {
  let id = "inc-ngo-1";
  if (MOCK) {
    const base = makeIncident(id, "NGO001");
    await mockRestart(request, [{ ...base, location: { ...base.location, doubt_vi: DOUBT_MOCK } }]);
  } else {
    id = (await postMessage(request, { text: "Kiểm thử vị trí: nhà ở xã Hòa Trị, huyện Phú Hòa, nước lên tới mái, 3 người kẹt trên nóc" })).incident_id;
  }
  return (await (await request.get(`${API}/api/incidents/${id}`, { headers: CHI_HUY })).json()) as IncidentDetail;
}

/** Sửa vài trường trong phản hồi chi tiết của một sự vụ, phần còn lại giữ nguyên của máy chủ. */
async function patchDetail(page: Page, id: string, fields: Partial<IncidentDetail>) {
  await page.route(`**/api/incidents/${id}`, async (route) => {
    const res = await route.fetch();
    await route.fulfill({ response: res, json: { ...((await res.json()) as IncidentDetail), ...fields } });
  });
}

const panelOf = (page: Page, d: IncidentDetail) => page.getByRole("complementary", { name: `Phiếu sự vụ ${d.ticket_code}` });

test("cau bao vi tri con chua chac hien nguyen van, bam mot lan la sang ghim lai", async ({ page, request }) => {
  const d = await doubtful(request);
  const said = d.location.doubt_vi;
  expect(said, "Máy chủ phải ghi câu báo cho xã cũ bị chia").toBeTruthy();
  expect(said).toContain("Phú Hòa 2");
  expect(said).toContain("Tuy Hòa");
  const external = await blockExternal(page);
  await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
  const panel = panelOf(page, d);
  await expect(panel.getByText(said!, { exact: true })).toBeVisible();
  // Đang đọc bằng chứng mà bấm ghim lại: tab thu lại nhường chỗ cho ô ghim, bản đồ chờ bấm điểm ngay.
  const evidence = panel.getByRole("tab", { name: /^Bằng chứng/ });
  await evidence.click();
  await expect(evidence).toHaveAttribute("aria-selected", "true");
  await panel.getByRole("button", { name: "Ghim lại vị trí" }).click();
  await expect(evidence).toHaveAttribute("aria-selected", "false");
  await expect(panel.getByRole("tab", { name: "Ghim vị trí" })).toHaveAttribute("aria-selected", "true");
  await expect(panel.getByRole("status").getByText("Bấm vào bản đồ để đặt điểm.", { exact: false })).toBeVisible();
  await expect(panel.getByRole("region", { name: "Tìm vị trí chi tiết" })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("doi truong doc duoc cau bao vi tri nhung khong co loi ghim", async ({ page, request }) => {
  const d = await doubtful(request);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "doi_truong", actorId: "doi-truong-demo" })),
  );
  await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
  await expect(panelOf(page, d).getByText(d.location.doubt_vi!, { exact: true })).toBeVisible();
  await expect(panelOf(page, d).getByRole("button", { name: "Ghim lại vị trí" })).toHaveCount(0);
});

test("AC-F16-21: pin yeu co nhan, lan cuoi thay ghi gio; pin con nhieu thi khong bao dong", async ({ page, request }) => {
  const d = await doubtful(request);
  const at = "2026-12-30T09:07:00+07:00";
  await patchDetail(page, d.incident_id, { last_seen: { at, battery_pct: 15, low_battery: true } });
  await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
  const panel = panelOf(page, d);
  await expect(panel.getByText("Pin yếu, còn 15%", { exact: true })).toBeVisible();
  await expect(panel.getByText("Lần cuối thấy lúc 09:07", { exact: true })).toBeVisible();

  await page.unrouteAll({ behavior: "ignoreErrors" });
  await patchDetail(page, d.incident_id, { last_seen: { at, battery_pct: 60, low_battery: false } });
  await page.reload();
  await expect(panel.getByText("Lần cuối thấy lúc 09:07, pin còn 60%", { exact: true })).toBeVisible();
  await expect(panel.getByText(/Pin yếu/)).toHaveCount(0);
  await page.unrouteAll({ behavior: "ignoreErrors" });
});

for (const [source, text] of [
  ["rules", "Lời lý do viết theo quy tắc."],
  ["live", "Lời lý do do mô hình viết, chạy trực tiếp."],
  ["cached", "Lời lý do do mô hình viết, lấy từ bản lưu sẵn."],
] as const) {
  test(`AC-F11-11: nhan nguon canh loi ly do, ${source}`, async ({ page, request }) => {
    const d = await doubtful(request);
    // Máy chủ OFFLINE luôn trả "rules": với nguồn đó thì đọc thẳng, không sửa phản hồi.
    if (MOCK || source !== "rules") await patchDetail(page, d.incident_id, { rationale_source: source });
    await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
    const panel = panelOf(page, d);
    await panel.getByRole("tab", { name: /^Lý do/ }).click();
    await expect(panel.getByText(text, { exact: true })).toBeVisible();
    await page.unrouteAll({ behavior: "ignoreErrors" });
  });
}

test("may chu tu choi mot su vu thi hien dung ly do, khong bao di kiem tra may chu", async ({ page, request }) => {
  const external = await blockExternal(page);
  const { incident_id } = await doubtful(request);
  let reply = { status: 403, detail: "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách" };
  await page.route(`**/api/incidents/${incident_id}`, (route) =>
    route.fulfill({ status: reply.status, json: { detail: reply.detail }, headers: { "Access-Control-Allow-Origin": "*" } }),
  );
  await page.goto(`/?id=${incident_id}`);
  await expect(page.getByText(reply.detail)).toBeVisible();
  await expect(page.getByText(/Kiểm tra máy chủ/)).toHaveCount(0);

  reply = { status: 500, detail: "lỗi nội bộ" };
  await page.reload();
  await expect(page.getByText("Không tải được chi tiết sự vụ. Kiểm tra máy chủ rồi chọn lại sự vụ.")).toBeVisible();
  await expect(page.getByText(reply.detail)).toHaveCount(0);
  expect(external).toEqual([]);
});

test("AC-F06-17: nguyen van giu nguyen, ben duoi la cac cum may doc ra theo quy tac", async ({ page, request }) => {
  const d = await doubtful(request);
  const text = "Kiem thu: nha o thon 2 xa Hoa Thinh, nuoc len toi mai, co ba ngoai 80t, goi [SĐT]";
  const row = { ...(d.requests[0] ?? { report_id: "r1", channel: "web_form", received_at: new Date().toISOString(), sender_kind: "nan_nhan", hazards: [], vulnerable: [], missing_fields: [], says_already_safe: false, source: "rules", has_contact: true }), text };
  let sent = { ...row, normalised: { source: "rules", key_phrases: [{ surface: "nuoc len toi mai", restored: "nước lên tới mái" }, { surface: "ba ngoai 80t", restored: "bà ngoại 80 tuổi" }] } };
  if (!MOCK) {
    const { incident_id } = await postMessage(request, { text: text.replace("[SĐT]", "0900000123") });
    const real = (await (await request.get(`${API}/api/incidents/${incident_id}`, { headers: CHI_HUY })).json()) as IncidentDetail;
    sent = real.requests.at(-1) as typeof sent;
    await page.goto(`/?id=${encodeURIComponent(incident_id)}`);
  } else {
    await patchDetail(page, d.incident_id, { requests: [sent as IncidentDetail["requests"][number]] });
    await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
  }
  await page.getByRole("complementary").getByRole("tab", { name: /^Bằng chứng/ }).click();
  const message = page.getByRole("listitem").filter({ has: page.getByText(text, { exact: true }) }).last();
  await expect(message.getByText("Máy đọc theo quy tắc: “nước lên tới mái”, “bà ngoại 80 tuổi”")).toBeVisible();
  await expect(page.getByText("0900000123")).toHaveCount(0);
});

test("AC-F12-10: dung hai tren ba bang chung mang dau duoc trich, kem phien ban cua chinh quyet dinh do", async ({ page, request }) => {
  const d = await doubtful(request);
  const at = new Date().toISOString();
  const evidence = [0, 1, 2].map((i) => ({
    ...(d.evidence[0] ?? { type: "doc_lap", detail: "Nguồn thử", source: "nguon", at, weight: 0.2, callback_result: null }),
    evidence_id: `ev-trich-${i}`,
  })) as IncidentDetail["evidence"];
  await patchDetail(page, d.incident_id, { evidence, evidence_ids: ["ev-trich-0", "ev-trich-2"], ruleset_version: "rules-thu.1", model_version: "mcda-thu" });
  await page.goto(`/?id=${encodeURIComponent(d.incident_id)}`);
  const panel = panelOf(page, d);
  await panel.getByRole("tab", { name: /^Bằng chứng/ }).click();
  const marked = panel.getByRole("listitem").filter({ has: page.getByText("được trích trong lý do", { exact: true }) });
  await expect(panel.getByText("Bằng chứng · 3")).toBeVisible();
  await expect(marked).toHaveCount(2);
  await expect(panel.getByText("Quyết định xếp mức theo bộ luật rules-thu.1 · mô hình mcda-thu")).toBeVisible();
  await panel.getByRole("tab", { name: /^Lý do/ }).click();
  await expect(panel.getByText("rules-thu.1")).toBeVisible();
  await page.unrouteAll({ behavior: "ignoreErrors" });
});
