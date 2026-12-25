import { expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * Màn Diễn tập (F04 T015) với máy chủ thật ở OFFLINE: phát xong rồi bấm "Bắt đầu phát" lần hai thì bị từ chối và kho
 * không đổi; làm mới dữ liệu thì phát lại được. Ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };

test("phat lan hai bi tu choi, lam moi thi phat lai duoc", async ({ page, request }) => {
  let up = false;
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    up = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    up = false;
  }
  test.skip(!up, `Không có máy chủ OFFLINE ở ${API}; bỏ qua màn Diễn tập.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
  const external = await blockExternal(page);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  const tickets = async () =>
    ((await (await request.get(`${API}/api/incidents`)).json()) as { ticket_code: string }[]).map((i) => i.ticket_code).sort();

  await page.goto("/dien-tap");
  await page.getByLabel("Kịch bản", { exact: true }).selectOption("S1-dong-dak-lak-2025-11");
  await page.getByLabel("Số tin tối đa").fill("5");
  await page.getByLabel("Tốc độ tùy chọn").fill("100000");
  const start = page.getByRole("button", { name: "Bắt đầu phát" });
  await start.click();
  await expect(page.getByText(/5\s*\/\s*5\s*tin đã phát/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Đang dừng")).toBeVisible();
  const before = await tickets();
  expect(before.length).toBeGreaterThan(0);

  await start.click();
  const refusal = page.locator("form").getByRole("alert");
  await expect(refusal).toBeVisible();
  await expect(refusal).toContainText(/làm mới dữ liệu demo|Làm mới dữ liệu/i);
  await expect(page.getByText(/thêm tin vào kho hiện tại/i)).toHaveCount(0);
  expect(await tickets(), "Lần bấm bị từ chối không được đổi kho").toEqual(before);

  await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
  await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: "Làm mới dữ liệu" }).click();
  await expect.poll(async () => (await tickets()).length, { timeout: 20_000 }).toBe(0);
  await start.click();
  await expect.poll(async () => (await tickets()).length, { timeout: 30_000 }).toBe(before.length);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
