import { expect, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * F32 AC-F32-20, 21 với MÁY CHỦ THẬT và bộ giả lập trả lời thật, theo thời gian của kịch bản S1: số trên màn hình theo kịp
 * số của máy chủ trong 2 giây. Từng bước bấm, vai và chữ trên màn đã có `checkin.spec.ts` lo bằng máy chủ giả.
 * Ca của Hiếu Nguyễn (#291), viết lại cho màn `/diem-danh`. XÓA dữ liệu demo.
 */
test.skip(Boolean(process.env.E2E_MOCK), "Cần trình phát lại S1 và bộ giả lập trả lời thật");

const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
/** Theo thứ tự ô đếm trên màn. */
const COUNTS = ["can_giup", "chua_tra_loi", "tra_loi_khac", "on", "da_so_tan", "chua_gui_duoc"] as const;
type Round = { round: { round_id: string }; counts: Record<(typeof COUNTS)[number] | "cho_gui" | "da_huy", number> };

// Để ở đây, không để trong ca: ca hết giờ thì trình phát lại vẫn phải dừng, nếu không mọi tệp sau bị 409 khi làm mới dữ liệu.
test.afterEach(async ({ request }) => {
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
});

test("bo gia lap that: sau so tren man theo kip may chu, cong lai van bang so ho nhan tin", async ({ page, request }) => {
  test.setTimeout(150_000);
  const external = await blockExternal(page);
  const call = async (path: string, data: object = {}) => {
    const res = await request.post(API + path, { headers: CHI_HUY, data });
    expect(res.ok(), await res.text()).toBeTruthy();
    return res.json();
  };
  await call("/api/demo/reset");
  const { scenario_time } = (await call("/api/replay/start", { scenario: "S1-dong-dak-lak-2025-11", speed: 1 })) as { scenario_time: string };
  const at = (minutes: number) => Date.parse(scenario_time) + minutes * 60_000;
  const seek = async (minutes: number) => {
    await call("/api/replay/seek", { to: new Date(at(minutes)).toISOString() });
    const now = async () => Date.parse(((await (await request.get(`${API}/api/replay`, { headers: CHI_HUY })).json()) as { scenario_time: string }).scenario_time);
    await expect.poll(now, { timeout: 45_000 }).toBeGreaterThanOrEqual(at(minutes));
  };
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  await seek(180);
  await page.goto("/diem-danh");
  await page.getByRole("button", { name: "Soạn đợt mới" }).click();
  await page.getByLabel("Xã", { exact: true }).selectOption({ label: "Xã Hòa Thịnh" });
  for (const n of [1, 2, 3, 4]) await page.getByRole("checkbox", { name: new RegExp(`^Thôn ${n}\\b`) }).check();
  await page.getByRole("button", { name: "Xem trước người nhận" }).click();
  const title = page.getByRole("heading", { name: /^\d+ hộ sẽ nhận tin$/ });
  await expect(title).toBeVisible();
  const total = Number((await title.textContent())?.match(/^\d+/)?.[0]);
  expect(total).toBeGreaterThan(3);
  await page.getByRole("button", { name: "Duyệt và gửi" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: `Gửi cho ${total} hộ` }).click();
  await page.getByRole("button", { name: "Cho hộ giả trả lời (mô phỏng)" }).click();
  await expect(page.getByText("Câu trả lời đang tới là mô phỏng, không phải người thật.")).toBeVisible();

  const server = async () => {
    const { counts } = ((await (await request.get(`${API}/api/checkins`, { headers: CHI_HUY })).json()) as Round[]).at(-1)!;
    return COUNTS.map((k) => counts[k]);
  };
  const shown = async () => (await page.getByLabel("Kết quả điểm danh").locator("dd").allTextContents()).map(Number);
  const before = await server();
  // Bộ giả lập trả lời theo nhịp máy chủ; chỉ đo phần của màn hình, từ lúc máy chủ đã có số mới.
  await seek(215);
  await expect.poll(server, { timeout: 40_000, intervals: [200] }).not.toEqual(before);
  const same = async () => JSON.stringify(await server()) === JSON.stringify(await shown());
  await expect.poll(same, { message: "màn hình phải theo kịp trong 2 giây", timeout: 2_000, intervals: [100] }).toBe(true);
  const after = await shown();
  expect(after.reduce((a, b) => a + b, 0), "sáu số cộng lại bằng số hộ nhận tin").toBe(total);
  expect(after[1], "số hộ chưa trả lời phải giảm").toBeLessThan(before[1]);

  await page.getByRole("button", { name: "Đóng đợt" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Đóng đợt" }).click();
  await expect(page.getByText("do người chỉ huy đóng sớm")).toBeVisible();
  await page.getByText("Dấu trong nhật ký, để kiểm lại sau này").click();
  // Hai dấu băm trên màn là của đúng đợt này, máy chủ tính, không phải chữ dựng sẵn.
  const rounds = (await (await request.get(`${API}/api/checkins`, { headers: CHI_HUY })).json()) as Round[];
  const summary = await request.get(`${API}/api/checkins/${rounds.at(-1)!.round.round_id}/summary`, { headers: CHI_HUY });
  const { approval_hash, close_hash } = (await summary.json()) as { approval_hash: string; close_hash: string };
  for (const hash of [approval_hash, close_hash]) {
    expect(hash).toMatch(/^[a-f0-9]{64}$/);
    await expect(page.getByText(hash.slice(0, 8))).toBeVisible();
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
