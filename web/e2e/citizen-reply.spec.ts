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
