import { expect, test } from "@playwright/test";
import { blockExternal } from "./helpers";

test("F16 T042 lọc các lần gửi thất bại kể cả khi trùng mã phiếu và mẫu tin", async ({ page }) => {
  const external = await blockExternal(page);
  const item = { ticket_code: "TEST02", template_id: "HOI_PIN", channel: "sms", attempts: 2 };
  const failed = { ...item, item_id: "out-2", status: "chua_gui_duoc", simulated: true };
  const sent = { ...item, item_id: "out-1", status: "da_gui", attempts: 1 };
  const filters: (string | null)[] = [];
  await page.route("**/api/outbox/delivery**", (route) => {
    const filter = new URL(route.request().url()).searchParams.get("status");
    filters.push(filter);
    return route.fulfill({ json: { items: filter === "chua_gui_duoc" ? [failed] : [sent, failed],
      counts: { da_gui: 1, chua_gui_duoc: 1 } } });
  });
  await page.goto("/bao-cao");
  await page.getByRole("tab", { name: "Tin tự động" }).click();
  const table = page.getByRole("table", { name: "Trạng thái gửi" });
  await expect(table.getByText("Hỏi mức pin")).toHaveCount(2);
  await expect(table.getByText("Đã gửi", { exact: true })).toBeVisible();
  await page.getByRole("checkbox", { name: /Chỉ hiện tin chưa gửi được/ }).check();
  await expect(table.getByText("Hỏi mức pin")).toHaveCount(1);
  await expect(table.getByText("Đã gửi", { exact: true })).toHaveCount(0);
  await expect(table.getByText("Chưa gửi được", { exact: true })).toBeVisible();
  await expect(table.getByText(/mô phỏng/)).toBeVisible();
  expect(filters).toContain("chua_gui_duoc");
  expect(external).toEqual([]);
});
