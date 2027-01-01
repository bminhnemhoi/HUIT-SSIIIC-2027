import { readFileSync } from "node:fs";
import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * Màn Diễn tập (F04 T015, T042; F35) với máy chủ thật ở OFFLINE và kịch bản thật: phát, tạm dừng, chạy tiếp, tua, mở phiên
 * mới hai bước, lời từ chối, báo cáo sau buổi. Các ca XÓA dữ liệu demo. Phần chỉ dựng được bằng máy chủ giả (dừng chưa
 * xong, bấm đúp, vai không có quyền) nằm ở `drill-console.spec.ts`.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const SCENARIO = "S1-dong-dak-lak-2025-11";

interface Status {
  running: boolean;
  paused: boolean;
  sent: number;
  total: number;
  clock_now: string | null;
}

let up = false;
test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    up = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    up = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!up, `Không có máy chủ OFFLINE ở ${API}; bỏ qua màn Diễn tập.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

const get = async <T>(request: APIRequestContext, path: string): Promise<T> =>
  (await (await request.get(`${API}${path}`, { headers: CHI_HUY })).json()) as T;
const status = (request: APIRequestContext) => get<Status>(request, "/api/replay");
const tickets = async (request: APIRequestContext) =>
  (await get<{ ticket_code: string }[]>(request, "/api/incidents")).map((i) => i.ticket_code).sort();

async function openDrill(page: Page, { limit, speed }: { limit?: string; speed: string }) {
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  await page.goto("/dien-tap");
  await page.getByLabel("Kịch bản", { exact: true }).selectOption(SCENARIO);
  if (limit) await page.getByLabel("Số tin tối đa").fill(limit);
  await page.getByLabel("Tốc độ tùy chọn").fill(speed);
}

test("phat lan hai bi tu choi, lam moi thi phat lai duoc", async ({ page, request }) => {
  const external = await blockExternal(page);
  await openDrill(page, { limit: "5", speed: "100000" });
  const start = page.getByRole("button", { name: "Bắt đầu phát" });
  await start.click();
  await expect(page.getByText(/5\s*\/\s*5\s*tin đã phát/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Đã phát xong", { exact: true })).toBeVisible();
  const before = await tickets(request);
  expect(before.length).toBeGreaterThan(0);

  await start.click();
  const refusal = page.locator("form").getByRole("alert");
  await expect(refusal).toBeVisible();
  await expect(refusal).toContainText(/làm mới dữ liệu demo|Làm mới dữ liệu/i);
  await expect(page.getByText(/thêm tin vào kho hiện tại/i)).toHaveCount(0);
  expect(await tickets(request), "Lần bấm bị từ chối không được đổi kho").toEqual(before);

  const reset = page.getByRole("button", { name: "Làm mới dữ liệu demo" });
  const dialog = page.getByRole("alertdialog").or(page.getByRole("dialog"));
  await test.step("mo phien moi can hai buoc: bam roi moi xac nhan, quay lai thi khong mat gi", async () => {
    await reset.click();
    await expect(dialog.getByRole("button", { name: "Quay lại" })).toBeFocused();
    await dialog.getByRole("button", { name: "Quay lại" }).click();
    expect(await tickets(request)).toEqual(before);
  });
  await reset.click();
  await dialog.getByRole("button", { name: "Làm mới dữ liệu" }).click();
  await expect.poll(async () => (await tickets(request)).length, { timeout: 20_000 }).toBe(0);
  await start.click();
  await expect.poll(async () => (await tickets(request)).length, { timeout: 30_000 }).toBe(before.length);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("tam dung, chay tiep, tua va bao cao sau buoi", async ({ page, request }) => {
  const external = await blockExternal(page);
  await openDrill(page, { speed: "600" });
  const button = (name: string | RegExp) => page.getByRole("button", { name });
  const card = page.getByLabel("Thông tin kịch bản");
  await expect(card).toContainText("Tập phát triển");
  await expect(card).toContainText(/Zalo \d+/);

  await button("Bắt đầu phát").click();
  await expect.poll(async () => (await status(request)).sent, { timeout: 30_000 }).toBeGreaterThan(0);

  const frozen = await test.step("tam dung: khong tin nao vao, gio kich ban dung yen (AC-F04-20)", async () => {
    await button("Tạm dừng").click();
    await expect(page.getByText("Đang tạm dừng", { exact: true })).toBeVisible();
    const first = await status(request);
    await page.waitForTimeout(1500);
    const later = await status(request);
    expect([later.paused, later.sent, later.clock_now]).toEqual([true, first.sent, first.clock_now]);
    return later;
  });

  await test.step("tua: tin truoc moc vao ngay, van dang tam dung (AC-F04-21)", async () => {
    await expect(button("Tua tới mốc đã chọn")).toBeDisabled();
    await button("Thêm 6 giờ").click();
    expect((await status(request)).sent, "Chọn mốc chưa phải là tua").toBe(frozen.sent);
    const said = await page.getByText(/tin trước mốc sẽ vào bàn trực ngay/).innerText();
    const incoming = Number(/^(\d+) tin/.exec(said)?.[1]);
    expect(incoming).toBeGreaterThan(0);
    await button(/^Tua tới \d/).click();
    await expect.poll(async () => (await status(request)).sent, { timeout: 60_000 }).toBe(frozen.sent + incoming);
    const after = await status(request);
    expect(after.paused).toBe(true);
    expect(Date.parse(after.clock_now!) - Date.parse(frozen.clock_now!)).toBeGreaterThanOrEqual(6 * 3_600_000);
    await expect(page.getByText(/Độ trễ lớn nhất [\d,.]+ giây so với lịch/)).toBeVisible();
  });

  await test.step("chay tiep roi dung han", async () => {
    const before = (await status(request)).clock_now!;
    await button("Chạy tiếp").click();
    await expect.poll(async () => Date.parse((await status(request)).clock_now!), { timeout: 15_000 }).toBeGreaterThan(Date.parse(before));
    await expect(page.getByText("Buổi đang phát. Báo cáo mở được khi phát hết hoặc sau khi dừng hẳn.")).toBeVisible();
    await button("Dừng hẳn").click();
    await page.getByRole("alertdialog").getByRole("button", { name: "Dừng hẳn" }).click();
    await expect(page.getByText("Đã dừng giữa chừng", { exact: true })).toBeVisible({ timeout: 20_000 });
  });

  await test.step("F35: bao cao tinh tu nhat ky, tai duoc tep", async () => {
    const report = page.getByRole("region", { name: "Báo cáo sau diễn tập" });
    await expect(report.getByText(/tạm dừng 1 lần, tua 1 lần/)).toBeVisible();
    await expect(report.getByRole("table").first().getByRole("row", { name: /^P1/ })).toBeVisible();
    const download = page.waitForEvent("download");
    await report.getByRole("button", { name: "Tải báo cáo" }).click();
    const file = await download;
    expect(file.suggestedFilename()).toBe(`bao-cao-dien-tap-${SCENARIO}.md`);
    expect(readFileSync(await file.path(), "utf8")).toMatch(/^# DIỄN TẬP: báo cáo sau buổi[\s\S]*Tạm dừng 1 lần, tua 1 lần/);
  });

  await test.step("nhat ky ghi du tung lenh, kem nguoi bam", async () => {
    const rows = (await get<{ action: string; actor_id: string }[]>(request, "/api/ledger?limit=5000")).filter((e) =>
      e.action.startsWith("REPLAY:"),
    );
    const commands = rows.map((e) => e.action).filter((a) => /BAT_DAU|TAM_DUNG|TUA|CHAY_TIEP|DUNG$/.test(a));
    expect(commands).toEqual(["REPLAY:BAT_DAU", "REPLAY:TAM_DUNG", "REPLAY:TUA", "REPLAY:CHAY_TIEP", "REPLAY:DUNG"]);
    expect(new Set(rows.filter((e) => commands.includes(e.action)).map((e) => e.actor_id))).toEqual(new Set(["e2e-chi-huy"]));
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
