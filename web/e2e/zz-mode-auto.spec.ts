import { type APIRequestContext, expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * Máy tự hạ chế độ khi mất mạng (F19 T019, T021, T022; AC-F19-15), dựng bằng công tắc "Mô phỏng mất mạng" của màn Diễn tập
 * nên không cần rút cáp. Chạy được với máy chủ giả và máy chủ thật; máy chủ thật nên đặt nhịp dò ngắn để ca không chờ lâu:
 *
 *   CUUNAN_MODE=OFFLINE CUUNAN_LLM_PROVIDER=none CUUNAN_MODE_PROBE_INTERVAL_S=0.5 CUUNAN_MODE_UPGRADE_STABLE_MIN=0.02
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
interface State {
  mode: string;
  kind: string;
  reason: string;
  upgrade_suggested: boolean;
  simulated_outage: boolean;
}
const state = async (request: APIRequestContext) => (await (await request.get(`${API}/api/mode`)).json()) as State;
async function setMode(request: APIRequestContext, to: string) {
  await request.post(`${API}/api/mode/simulate-outage`, { headers: CHI_HUY, data: { on: false } });
  const { mode } = await state(request);
  if (mode === to) return;
  const res = await request.post(`${API}/api/mode`, { headers: CHI_HUY, data: { from_mode: mode, to_mode: to, reason: "Kiểm thử trình duyệt" } });
  expect(res.ok(), await res.text()).toBe(true);
}

test.afterEach(async ({ request }) => setMode(request, "OFFLINE"));

test("mo phong mat mang: may tu ha, noi che do, gio doi, ly do, roi de nghi nang lai", async ({ page, browser, request }) => {
  test.setTimeout(120_000);
  await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY });
  await setMode(request, "ONLINE");
  const external = await blockExternal(page);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  const clerk = await (await browser.newContext({ baseURL: "http://127.0.0.1:3113" })).newPage();
  const clerkExternal = await blockExternal(clerk);
  await clerk.goto("/bao-cao");
  await page.goto("/dien-tap");
  const notice = page.getByRole("status", { name: "Chế độ vận hành" });
  await expect(page.getByRole("heading", { name: /Mô phỏng mất mạng/ })).toBeVisible();
  await expect(notice, "Người tự đổi chế độ thì không báo").toHaveCount(0);

  await test.step("bat mo phong phai xac nhan; nhan mo phong hien ngay", async () => {
    await page.getByRole("button", { name: "Mô phỏng mất mạng" }).click();
    const dialog = page.getByRole("alertdialog", { name: "Mô phỏng mất mạng?" });
    await expect(dialog).toContainText("Mạng thật không bị ngắt");
    await dialog.getByRole("button", { name: "Bắt đầu mô phỏng" }).click();
    await expect(notice.getByText("mô phỏng", { exact: true })).toBeVisible();
  });

  await test.step("AC-F19-15: may tu ha xuong Offline, noi gio doi va ly do o moi ban truc", async () => {
    for (const screen of [notice, clerk.getByRole("status", { name: "Chế độ vận hành" })]) {
      await expect(screen).toContainText(/Máy tự hạ xuống Offline lúc .*\d{2}:\d{2}/, { timeout: 30_000 });
      await expect(screen).toContainText(/Lý do: \d+ lần dò kết nối lỗi liên tiếp \(mô phỏng diễn tập\)\./);
      await expect(screen.getByText("mô phỏng", { exact: true })).toBeVisible();
    }
    const bar = page.getByRole("group", { name: "Trạng thái hệ thống" });
    await expect(bar.getByRole("button", { name: /Offline/ })).toBeVisible();
    expect(await state(request)).toMatchObject({ mode: "OFFLINE", kind: "tu_dong", simulated_outage: true });
    await expect(notice.getByRole("button"), "Mạng chưa ổn định thì chưa đề nghị nâng").toHaveCount(0);
  });

  await test.step("AC-F19-14: ket thuc mo phong, may chi de nghi, nguoi bam moi nang", async () => {
    await page.getByRole("button", { name: "Kết thúc mô phỏng" }).click();
    const raise = notice.getByRole("button", { name: "Nâng lên Trực tuyến" });
    await expect(raise).toBeVisible({ timeout: 30_000 });
    await expect(notice).toContainText("Máy không tự nâng");
    expect(await state(request)).toMatchObject({ mode: "OFFLINE", upgrade_suggested: true, simulated_outage: false });
    // Cán bộ trực thấy đề nghị nhưng không có nút, vì không được nâng.
    const seen = clerk.getByRole("status", { name: "Chế độ vận hành" });
    await expect(seen).toContainText("Máy không tự nâng", { timeout: 30_000 });
    await expect(seen.getByRole("button")).toHaveCount(0);

    await raise.click();
    const dialog = page.getByRole("dialog", { name: "Chuyển từ Offline sang Trực tuyến?" });
    await dialog.getByLabel(/lý do/i).fill("Mạng đã ổn định lại");
    await dialog.getByRole("button", { name: "Xác nhận chuyển sang Trực tuyến" }).click();
    await expect(notice).toHaveCount(0);
    expect(await state(request)).toMatchObject({ mode: "ONLINE", kind: "tay" });
  });

  await test.step("nhat ky ghi lan bat, lan tat va lan tu ha, bang chu", async () => {
    await page.goto("/bao-cao");
    const ledger = page.getByRole("list").filter({ hasText: "Mô phỏng mất mạng khi diễn tập" });
    await expect(ledger.getByRole("listitem").filter({ hasText: "bắt đầu, mạng thật không bị ngắt" })).toHaveCount(1);
    await expect(ledger.getByRole("listitem").filter({ hasText: "Mô phỏng mất mạng khi diễn tập · kết thúc" })).toHaveCount(1);
    await expect(ledger).not.toContainText("MODE:MO_PHONG");
  });
  expect([...external, ...clerkExternal], "Yêu cầu ra Internet").toEqual([]);
  await clerk.context().close();
});
