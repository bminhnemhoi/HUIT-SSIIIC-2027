import { expect, test } from "@playwright/test";
import { blockExternal, makeIncident, mockEmit, mockReset, mockRestart } from "./fixtures/console";

/**
 * F12 T016: ba ca của bàn trực chỉ có nghĩa với MÁY CHỦ GIẢ (`E2E_MOCK=1`, `web/e2e/mock-api/server.mjs`):
 * nối lại sau khởi động lại, gỡ nhãn P1 quá hạn khi sự vụ có đội, và thứ tự hàng đợi cập nhật ngay theo sự kiện.
 * Các lối điều khiển `POST /__mock/*` chỉ có ở máy chủ giả nên tệp này bị `testIgnore` khi chạy với backend thật.
 *
 * Mọi tin đều TỔNG HỢP. Không dùng chờ cứng: chỉ chờ trạng thái của luồng/hàng đợi.
 */

test.beforeEach(async ({ request }) => {
  // Về dữ liệu đầu trước mỗi ca: các ca dùng chung MỘT máy chủ giả (workers = 1).
  await mockReset(request);
});

test("noi lai sau khoi dong lai", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  // Dữ liệu đầu có đúng hai sự vụ; đợi chúng hiện trước khi khởi động lại.
  await expect(queue.getByRole("option")).toHaveCount(2);
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Dấu sống của tài liệu hiện tại: tải lại trang sẽ xóa biến này, nên còn nó nghĩa là KHÔNG tải lại.
  await page.evaluate(() => {
    (window as unknown as Record<string, unknown>).__k4PageMarker = "same-document";
  });

  // Máy chủ giả khởi động lại với đúng một sự vụ mới; luồng SSE đang mở bị đứt.
  await mockRestart(request, [makeIncident("inc-restart-1", "MOCKR1", { urgency: 0.99 })]);

  // Trong 10 giây, web tự nối lại và hàng đợi chỉ còn sự vụ mới, không cần nạp lại trang.
  await expect(queue.getByRole("option")).toHaveCount(1, { timeout: 10_000 });
  await expect(queue.getByRole("option").first()).toContainText("MOCKR1");
  const marker = await page.evaluate(() => (window as unknown as Record<string, unknown>).__k4PageMarker ?? null);
  expect(marker, "Trang không được tải lại trong ca này").toBe("same-document");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("go nhan qua han tat dinh", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // inc-mock-2 là P1 chưa có đội trong dữ liệu đầu.
  const row = page.locator('[data-id="inc-mock-2"]');
  await expect(row).toBeVisible();
  await expect(row.getByText("Quá hạn", { exact: true })).toBeHidden();

  // Đúng dạng payload `src/lib/live-stream.ts` đọc cho cảnh báo P1 quá hạn.
  await mockEmit(request, "alert", {
    kind: "P1_QUA_HAN",
    incident_id: "inc-mock-2",
    message_vi: "Kiểm thử: P1 quá hạn chưa có đội.",
  });
  await expect(row.getByText("Quá hạn", { exact: true })).toBeVisible();

  // Cùng sự vụ nay đã có đội: nhãn quá hạn phải biến mất ở đúng dòng đó.
  await mockEmit(
    request,
    "incident.upserted",
    makeIncident("inc-mock-2", "MOCK02", { state: "ASSIGNED", assigned_team_id: "team-mock-1" }),
  );
  await expect(row.getByText("Quá hạn", { exact: true })).toBeHidden();
  // Dòng vẫn còn: nếu cả dòng biến mất thì phép kiểm "nhãn ẩn" ở trên sẽ xanh một cách vô nghĩa.
  await expect(row).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("thu tu ngay khi co su kien", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Sau khi trang tải xong, giữ treo mọi lần đọc lại danh sách: thứ tự dưới đây chỉ có thể đến từ sự kiện SSE.
  await page.route(/\/api\/incidents(\?.*)?$/, () => {
    /* Cố ý không continue/fulfill: yêu cầu treo để chứng minh hàng đợi không nhờ lần đọc lại. */
  });

  // P1 khẩn cấp hơn mọi sự vụ đang có (urgency 1,0 so với 0,8 và 0,5 của dữ liệu đầu).
  await mockEmit(request, "incident.upserted", makeIncident("inc-urgent", "MOCKU1", { urgency: 1 }));

  await expect(queue.getByRole("option").first()).toHaveAttribute("data-id", "inc-urgent", { timeout: 2_000 });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("ket noi dau khong phat lai lich su", async ({ page, request }) => {
  const external = await blockExternal(page);
  // Ghi lại mọi yêu cầu tới luồng sự kiện để kiểm `since` có mặt hay không.
  const streamUrls: string[] = [];
  page.on("request", (req) => {
    if (new URL(req.url()).pathname === "/api/events") streamUrls.push(req.url());
  });

  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Kết nối đầu không có `since`: máy chủ bắt đầu từ số cuối, không phát lại cả bộ đệm lịch sử.
  expect(streamUrls.length).toBeGreaterThan(0);
  expect(streamUrls[0]).not.toContain("since=");

  // Khởi động lại máy chủ: web nối lại; yêu cầu định vị lại sau đó cũng không có `since`.
  await mockRestart(request, [makeIncident("inc-restart-1", "MOCKR1", { urgency: 0.99 })]);
  await expect(queue.getByRole("option")).toHaveCount(1, { timeout: 10_000 });
  await expect.poll(() => streamUrls.at(-1) ?? "").not.toContain("since=");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
