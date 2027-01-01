import { type APIRequestContext, expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/** Hộp thư đi (F16 T042, AC-F16-19) với máy chủ giả: trạng thái gửi bằng chữ, lọc "Chưa gửi được", mở phiếu để gọi lại. */
const message = (ticket: string, template: string, channel: string, body: string) => ({
  incident_id: "inc-mock-1",
  ticket_code: ticket,
  template_id: template,
  channel,
  body_vi: body,
  created_at: new Date().toISOString(),
});
const item = (id: string, ticket: string, template: string, status: string, extra: Record<string, unknown> = {}) => ({
  item_id: id,
  incident_id: "inc-mock-1",
  ticket_code: ticket,
  template_id: template,
  channel: "zalo",
  status,
  attempts: 1,
  fallback_used: false,
  next_attempt_at: new Date().toISOString(),
  simulated: true,
  ...extra,
});
const set = (request: APIRequestContext, items: unknown[]) =>
  request.post(`${API}/__mock/van-hanh`, {
    data: {
      outbox: {
        messages: [
          message("MOCK01", "TIEP_NHAN", "zalo", "Đã ghi nhận tin của bạn."),
          message("MOCK02", "TIEP_NHAN", "web", "Đã ghi nhận, xem mã phiếu."),
          message("MOCK01", "DA_GIAO_DOI", "zalo", "Đội xuồng đã nhận việc."),
          message("KB1", "TIEP_NHAN", "replay", "Tin của buổi diễn tập."),
        ],
        items,
      },
    },
  });

test("trang thai gui bang chu, loc chua gui duoc", async ({ page, request }) => {
  await request.post(`${API}/__mock/reset`);
  const old = item("ob-0", "CU001", "TIEP_NHAN", "chua_gui_duoc", { incident_id: null, attempts: 5 });
  const receipt = item("ob-1", "MOCK01", "TIEP_NHAN", "da_thay");
  const failed = item("ob-2", "MOCK01", "DA_GIAO_DOI", "chua_gui_duoc", { channel: "sms", fallback_used: true, attempts: 5 });
  await set(request, [old, receipt, failed, item("ob-3", "KB1", "TIEP_NHAN", "da_gui", { channel: "replay" })]);
  const external = await blockExternal(page);
  await page.goto("/bao-cao");
  await page.getByRole("tab", { name: "Tin tự động" }).click();
  const list = page.getByRole("list", { name: "Tin tự động cho người dân" });
  await expect(list.getByRole("listitem")).toHaveCount(4);
  const row = (text: string) => list.getByRole("listitem").filter({ hasText: text });
  await expect(row("Đội xuồng đã nhận việc.")).toContainText("Chưa gửi được");
  await expect(row("Đội xuồng đã nhận việc.")).toContainText("Kênh SMS, chuyển sang SMS vì kênh đầu không nhận, đã thử 5 lần");
  await expect(row("Đã ghi nhận tin của bạn.")).toContainText("Đã có tin mới hơn thay");
  await expect(row("xem mã phiếu")).toContainText("Hiện ở trang tra mã");
  await expect(row("Tin của buổi diễn tập.")).toContainText("Diễn tập, không gửi ra ngoài");
  await expect(row("Tin của buổi diễn tập."), "Tin phát lại chưa hề rời hệ thống").not.toContainText("Đã gửi");

  const filter = page.getByRole("button", { name: "Chưa gửi được (2)" });
  await filter.click();
  await expect(filter).toHaveAttribute("aria-pressed", "true");
  await expect(list.getByRole("listitem")).toHaveCount(2);
  await expect(row("CU001"), "Tin kẹt lâu vẫn hiện dù lời tin đã rơi khỏi danh sách").toContainText("nằm ngoài 200 tin gần nhất");
  await expect(row("Đội xuồng đã nhận việc.").getByRole("link", { name: "Mở phiếu để gọi lại" })).toHaveAttribute("href", "/?id=inc-mock-1");

  // Gửi lại được thì dòng tự rời bộ lọc, không phải tải lại trang.
  await set(request, [receipt, { ...failed, status: "da_gui" }]);
  await expect(page.getByText("Không có tin nào chưa gửi được.")).toBeVisible({ timeout: 20_000 });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khong doc duoc trang thai gui thi noi ro, khong hien tin la da gui", async ({ page, request }) => {
  await request.post(`${API}/__mock/reset`);
  await set(request, []);
  await page.route("**/api/outbox/delivery**", (route) => route.fulfill({ status: 503, json: { detail: "Kho đang bận" } }));
  await page.goto("/bao-cao");
  await page.getByRole("tab", { name: "Tin tự động" }).click();
  await expect(page.getByRole("tabpanel").or(page.locator("main")).getByRole("alert").first()).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Đã gửi", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Hiện ở trang tra mã")).toHaveCount(0);

  // Không biết thì không ghi 0, và không khẳng định "không có tin nào".
  const filter = page.getByRole("button", { name: /^Chưa gửi được/ });
  await expect(filter).toHaveText("Chưa gửi được");
  await filter.click();
  await expect(page.getByText("Chưa đọc được trạng thái gửi, nên chưa biết tin nào chưa tới người dân.")).toBeVisible();
  await expect(page.getByText("Không có tin nào chưa gửi được.")).toHaveCount(0);
});
