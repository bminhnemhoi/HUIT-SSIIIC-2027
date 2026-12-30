import { expect, test, type Page } from "@playwright/test";
import { API, blockExternal } from "./helpers";

const commander = { "X-Actor-Id": "checkin-e2e", "X-Actor-Role": "chi_huy" };
const open = async (page: Page) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Điểm danh an toàn", exact: true }).click({ timeout: 6000 });
  return page.getByRole("region", { name: "Điểm danh an toàn" });
};

test("Vẽ, sửa và xóa vùng điểm danh trên bản đồ bàn trực", async ({ page }) => {
  const external = await blockExternal(page);
  const panel = await open(page);
  await panel.getByRole("button", { name: "Soạn đợt" }).click();
  await panel.getByRole("button", { name: "Vẽ trên bản đồ" }).click();
  const canvas = page.locator(".maplibregl-canvas").first();
  await expect(canvas).toBeVisible();
  for (const [x, y] of [[550, 280], [700, 435], [560, 515]]) await canvas.click({ position: { x, y } });
  await panel.getByRole("button", { name: "Khép vùng" }).click();
  await panel.getByRole("button", { name: "Sửa đỉnh 2", exact: true }).click();
  await canvas.click({ position: { x: 845, y: 440 } });
  const body = page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/api/checkins"));
  await panel.getByRole("button", { name: "Xem trước" }).click();
  const area = (await body).postDataJSON().area;
  expect(area.kind).toBe("polygon");
  expect(area.polygon).toHaveLength(4);
  expect(area.polygon[0]).toEqual(area.polygon[3]);
  expect(area.polygon[1][0]).toBeGreaterThan(area.polygon[0][0]);
  await expect(panel.getByText("Hộ trong vùng", { exact: true })).toBeVisible();
  await panel.getByRole("button", { name: "Soạn đợt" }).click();
  await panel.getByRole("button", { name: "Vẽ trên bản đồ" }).click();
  await canvas.click({ position: { x: 560, y: 515 } });
  await panel.getByRole("button", { name: "Xóa vùng" }).click();
  await expect(panel.getByRole("button", { name: "Khép vùng" })).toBeDisabled();
  await expect(panel.getByRole("button", { name: "Xem trước" })).toBeDisabled();
  expect(external).toEqual([]);
});

test("Cán bộ soạn, chỉ huy duyệt đợt mô phỏng và theo dõi đủ sáu nhóm", async ({ page, request }) => {
  test.setTimeout(125_000);
  const external = await blockExternal(page);
  expect((await (await request.get(API + "/health")).json()).mode).toBe("OFFLINE");
  const post = async (path: string, data?: object) => {
    const response = await request.post(API + path, { headers: commander, data });
    expect(response.ok(), await response.text()).toBeTruthy();
    return response.json();
  };
  await post("/api/demo/reset");
  const { scenario_time } = await post("/api/replay/start", { scenario: "S1-dong-dak-lak-2025-11", speed: 1 });
  const time = (min: number) => new Date(Date.parse(scenario_time) + min * 60_000).toISOString();
  const seek = async (min: number) => {
    await post("/api/replay/seek", { to: time(min) });
    await expect.poll(async () => Date.parse((await (await request.get(API + "/api/replay", { headers: commander })).json()).scenario_time),
      { timeout: 45_000 }).toBeGreaterThanOrEqual(Date.parse(time(min)));
  };
  try {
    await seek(180);
    const panel = await open(page);
    await panel.getByRole("button", { name: "Soạn đợt" }).click();
    for (const n of [1, 2, 3, 4]) await panel.getByLabel("Thôn " + n, { exact: true }).check();
    await panel.getByRole("button", { name: "Xem trước" }).click();
    await expect(panel.getByText("Hộ trong vùng", { exact: true })).toBeVisible();
    await expect(panel.getByText("Mô phỏng", { exact: true })).toBeVisible();
    const total = Number(await panel.getByTestId("recipients").textContent());
    expect(total).toBeGreaterThan(0);
    const approve = panel.getByRole("button", { name: "Duyệt và gửi" });
    await expect(approve).toHaveCount(0);
    await page.getByRole("combobox", { name: "Vai trò demo" }).first().click();
    await page.getByRole("option", { name: "Người chỉ huy" }).click();
    await approve.click();
    await panel.getByRole("button", { name: "Giả lập trả lời" }).click();
    await expect(panel.getByText(/Đã lên lịch/)).toBeVisible();
    const numbers = panel.getByTestId("checkin-count");
    const read = async () => (await numbers.allTextContents()).map(Number);
    await expect(numbers).toHaveCount(6);
    // Máy chủ xử lý phản hồi theo nhịp riêng. Chỉ đo độ trễ hiển thị khi API đã nhận câu trả lời.
    const counts = async () => {
      const c = (await (await request.get(API + "/api/checkins", { headers: commander })).json()).at(-1).counts;
      return [c.on, c.can_giup, c.da_so_tan, c.tra_loi_khac, c.chua_tra_loi, c.chua_gui_duoc + c.cho_gui + c.da_huy] as number[];
    };
    const initial = await counts();
    await expect.poll(read, { timeout: 2000, intervals: [100] }).toEqual(initial);
    await seek(215);
    await expect.poll(counts, { timeout: 38_000, intervals: [200] }).not.toEqual(initial);
    // Nhiều câu trả lời có thể tới trong cùng một lượt. So với số mới nhất, không giữ ảnh chụp giữa lượt.
    await expect.poll(async () => {
      const server = await counts();
      const screen = await read();
      return screen.length === 6 && screen.every((n, i) => n === server[i]);
    }, { timeout: 2000, intervals: [100] }).toBe(true);
    const updated = await read();
    expect(updated.reduce((a, b) => a + b, 0)).toBe(total);
    expect(updated[4]).toBeLessThan(initial[4]);
    await panel.getByRole("button", { name: "Đóng sớm" }).click();
    await panel.getByRole("button", { name: "Xác nhận đóng" }).click();
    await expect(panel.locator("p").filter({ hasText: "Đã đóng" })).toBeVisible();
    const summary = panel.getByRole("region", { name: "Tổng kết đợt" });
    await expect(summary).toContainText("Hộ cần giúp");
    await expect(summary).toContainText("Hộ chưa trả lời");
    await expect(summary.getByRole("code")).toHaveCount(2);
    await expect(summary.getByRole("code").first()).toHaveText(/^[a-f0-9]{64}$/);
    await expect(summary.getByRole("code").last()).toHaveText(/^[a-f0-9]{64}$/);
    expect(external).toEqual([]);
  } finally {
    await post("/api/replay/stop");
  }
});

test("Trên điện thoại, chỉ huy hủy được bản nháp có lý do", async ({ page }) => {
  const external = await blockExternal(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => {
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ actorId: "checkin-e2e", role: "chi_huy" }));
  });
  const panel = await open(page);
  await panel.getByRole("button", { name: "Soạn đợt" }).click();
  await panel.getByLabel("Thôn 1", { exact: true }).check();
  await panel.getByRole("button", { name: "Xem trước" }).click();
  await panel.getByRole("button", { name: "Hủy đợt" }).click();
  const cancel = panel.getByRole("button", { name: "Xác nhận hủy" });
  await expect(cancel).toBeDisabled();
  await panel.getByLabel(/Lý do hủy/).fill("Thay đổi vùng diễn tập");
  await cancel.click();
  await expect(panel.locator("p").filter({ hasText: "Đã hủy" })).toBeVisible();
  expect(await panel.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
  expect(external).toEqual([]);
});
