import { expect, test } from "@playwright/test";

// F16 T059 (AC-F16-25). Tách khỏi citizen-reply.spec.ts vì cần máy trạng thái thật: tệp này nằm trong testIgnore của máy chủ giả.
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

test.beforeEach(async ({ request }) => {
  const up = await request.get(`${API}/health`, { timeout: 3000 }).then((r) => r.ok(), () => false);
  test.skip(!up, `Không với tới backend ở ${API}; bỏ qua.`);
});

test("Sự vụ đã đóng mà người dân báo vẫn nguy hiểm thì bàn trực thấy một sự vụ mới", async ({ page, request }) => {
  type Row = { incident_id: string; ticket_code: string; state: string };
  const headers = { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" };
  const rows = async () => (await (await request.get(`${API}/api/incidents`, { headers })).json()) as Row[];
  const mark = `ca thử ${Date.now().toString(36)}`;
  const posted = await request.post(`${API}/api/messages`, {
    data: { text: `Nước vào nhà tới gối, 2 người ở thôn Phú Thứ xã Tây Hòa, nhờ xem giúp (${mark})`, channel: "web", phone: "0900000177" },
  });
  const { ticket_code: ticket } = (await posted.json()) as { ticket_code: string };
  let old: Row | undefined;
  await expect
    .poll(async () => (old = (await rows()).find((r) => r.ticket_code === ticket && r.state === "TRIAGED"))?.state, { timeout: 30_000 })
    .toBe("TRIAGED");
  const closed = await request.post(`${API}/api/incidents/${old!.incident_id}/callback`, {
    headers,
    data: { result: "da_an_toan", note: "Kiểm thử: gọi lại, cả nhà đã lên chỗ cao" },
  });
  expect(closed.ok(), await closed.text()).toBe(true);
  const before = new Set((await rows()).map((r) => r.incident_id));

  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill(ticket);
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText("Đã an toàn", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Tôi vẫn còn nguy hiểm" }).click();
  await expect(page.getByRole("status")).toContainText("Cán bộ xã đang xử lý");

  let fresh: Row | undefined;
  await expect
    .poll(async () => (fresh = (await rows()).find((r) => !before.has(r.incident_id)))?.state, { timeout: 30_000 })
    .toBe("TRIAGED");
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText("Đã an toàn", { exact: true })).toHaveCount(0);

  await page.evaluate(() => localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "truc_xa", actorId: "truc-xa-demo" })));
  await page.goto("/");
  const search = page.getByRole("searchbox").or(page.getByPlaceholder(/mã/i)).first();
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();
  if (!(await search.isVisible())) await page.getByRole("button", { name: /^Tìm/ }).first().click();
  await search.fill(fresh!.ticket_code);
  await page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("button", { name: new RegExp(fresh!.ticket_code) }).click();
  await expect(page.getByText(new RegExp(`Trả lời theo mã phiếu ${ticket}, sự vụ đã đóng`)).first()).toBeVisible();
});
