import { expect, test } from "@playwright/test";

// F16 T019 (AC-F16-04, AC-F16-09): tra mã thật thì thấy hai nút trả lời; bấm thì đọc được câu của máy chủ.
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    backendUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
});

test("Tra mã thật, bấm 'Tôi vẫn còn nguy hiểm' thì đọc được câu trả về, không gọi ra Internet", async ({ page, request }) => {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) return route.continue();
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  const posted = await request.post(`${API}/api/messages`, {
    data: { text: "Kiểm thử trả lời: nước lên tới mái, 3 người kẹt trên nóc nhà ở thôn 2 xã Hòa Thịnh", channel: "web" },
  });
  expect(posted.ok()).toBeTruthy();
  const { ticket_code: ticket } = (await posted.json()) as { ticket_code: string };
  expect(ticket).toBeTruthy();

  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill(ticket.toLowerCase());
  await page.getByRole("button", { name: "Tra cứu" }).click();
  const safe = page.getByRole("button", { name: "Tôi đã an toàn" });
  const danger = page.getByRole("button", { name: "Tôi vẫn còn nguy hiểm" });
  await expect(safe).toBeVisible();
  await expect(danger).toBeVisible();
  expect((await danger.boundingBox())?.height ?? 0).toBeGreaterThanOrEqual(44);

  await danger.click();
  await expect(page.getByRole("status")).toContainText(/\S+/);

  // Sự vụ đang xử lý nhận "đã an toàn" thì không bị đóng: máy chủ trả câu hẹn gọi lại.
  await safe.click();
  await expect(page.getByRole("status")).toContainText(/gọi lại|Cán bộ/i);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("Mất mạng lúc bấm trả lời thì hiện câu báo lỗi có số 112", async ({ page, request }) => {
  const posted = await request.post(`${API}/api/messages`, {
    data: { text: "Kiểm thử trả lời khi mất mạng: nước lên tới mái, 2 người kẹt trên nóc nhà ở thôn 4 xã Hòa Thịnh", channel: "web" },
  });
  expect(posted.ok()).toBeTruthy();
  const { ticket_code: ticket } = (await posted.json()) as { ticket_code: string };
  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill(ticket);
  await page.getByRole("button", { name: "Tra cứu" }).click();
  const danger = page.getByRole("button", { name: "Tôi vẫn còn nguy hiểm" });
  await expect(danger).toBeVisible();
  await page.route((url) => url.pathname.endsWith("/reply"), (route) => route.abort("internetdisconnected"));
  await danger.click();
  await expect(page.getByRole("alert").filter({ hasText: "112" })).toHaveText(
    "Không gửi được câu trả lời. Hãy gọi 112 nếu khẩn cấp.",
  );
});

test("Sự vụ đã đóng mà người dân báo vẫn nguy hiểm thì bàn trực thấy một sự vụ mới", async ({ page, request }) => {
  // AC-F16-25. Máy chủ giả không có máy trạng thái thật nên ca này chỉ chạy với máy chủ thật.
  test.skip(Boolean(process.env.E2E_MOCK), "Cần máy chủ thật.");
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
