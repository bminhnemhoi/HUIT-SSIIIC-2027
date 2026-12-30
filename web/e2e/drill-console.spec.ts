import { readFileSync } from "node:fs";
import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, blockExternal } from "./helpers";

/**
 * Màn Diễn tập với máy chủ giả (F04 T015, T049; F35; F16 T042), chạy trong CI: những tình huống máy chủ thật không dựng
 * được theo ý, như dừng mà còn xử lý nốt một tin, bấm đúp, hay tin gửi mãi không được. Bản với máy chủ thật: `dien-tap.spec.ts`.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };

const mock = async (request: APIRequestContext, data: Record<string, unknown>) =>
  expect((await request.post(`${API}/__mock/van-hanh`, { data })).ok()).toBe(true);
const status = async (request: APIRequestContext) =>
  (await (await request.get(`${API}/api/replay`)).json()) as { running: boolean; paused: boolean; sent: number; clock_now: string };
const as = (page: Page, role: string) =>
  page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: `e2e-${role.replace("_", "-")}` }),
  );

let external: string[] = [];
test.beforeEach(async ({ page, request }) => {
  await request.post(`${API}/__mock/reset`);
  external = await blockExternal(page);
});
test.afterEach(() => expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]));

const button = (page: Page, name: string | RegExp) => page.getByRole("button", { name });
/** Dòng nói buổi đang ở bước nào. Lọc theo vai trò vì câu "Đang phát lại: bấm..." ở cuối trang cũng mở đầu giống vậy. */
const playing = (page: Page) => page.getByRole("status").filter({ hasText: /^Đang phát/ });
async function play(page: Page, speed = "600") {
  await as(page, "chi_huy");
  await page.goto("/dien-tap");
  await page.getByLabel("Tốc độ tùy chọn").fill(speed);
  await button(page, "Bắt đầu phát").click();
  await expect(playing(page)).toBeVisible();
}

test("bam nham khong doi buoi phat: nut dung yen, bam dup chi gui mot lenh", async ({ page, request }) => {
  const sent: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/api/replay/")) sent.push(new URL(r.url()).pathname.split("/").at(-1)!);
  });
  await as(page, "chi_huy");
  await page.goto("/dien-tap");
  const pause = button(page, "Tạm dừng");
  await page.getByLabel("Tốc độ tùy chọn").fill("60");
  const spot = (await pause.boundingBox())!;
  await button(page, "Bắt đầu phát").dblclick();
  await expect(playing(page)).toBeVisible();
  await pause.dblclick();
  await expect(page.getByText("Đang tạm dừng", { exact: true })).toBeVisible();
  expect(await pause.boundingBox(), "Nút không được dời chỗ khi đổi trạng thái").toEqual(spot);
  await expect(pause).toBeDisabled();
  await expect(button(page, "Bắt đầu phát")).toBeDisabled();
  expect(sent).toEqual(["start", "pause"]);
  expect((await status(request)).paused).toBe(true);

  await button(page, "Chạy tiếp").dblclick();
  await expect(playing(page)).toBeVisible();
  expect(sent).toEqual(["start", "pause", "resume"]);

  // Dừng hẳn không phát tiếp lại được: hỏi trước, tiêu điểm nằm ở "Quay lại", Esc là thôi.
  await button(page, "Dừng hẳn").click();
  const dialog = page.getByRole("alertdialog", { name: "Dừng hẳn buổi phát?" });
  await expect(dialog.getByRole("button", { name: "Quay lại" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  expect((await status(request)).running).toBe(true);
  expect(sent).toEqual(["start", "pause", "resume"]);
});

test("dung ma con xu ly not mot tin: noi ro va khoa nut bat dau", async ({ page, request }) => {
  await mock(request, { slowStop: true });
  await play(page, "60");
  await button(page, "Dừng hẳn").click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Dừng hẳn" }).click();
  const waiting = page.getByText("Chưa dừng xong: đang xử lý nốt một tin", { exact: true });
  await expect(waiting).toBeVisible();
  for (const name of ["Bắt đầu phát", "Tạm dừng", "Chạy tiếp", "Dừng hẳn", "Làm mới dữ liệu demo"]) {
    await expect(button(page, name), name).toBeDisabled();
  }
  await page.reload(); // tab khác, hay tải lại trang, vẫn phải thấy đúng trạng thái của máy chủ
  await expect(waiting).toBeVisible();
  await mock(request, { slowStop: false });
  await expect(page.getByText("Đã dừng giữa chừng", { exact: true })).toBeVisible();

  await button(page, "Bắt đầu phát").click();
  await expect(page.locator("form").getByRole("alert")).toContainText("Làm mới dữ liệu demo");
});

test("tua bang ban phim: chon moc roi moi tua, noi truoc so tin vao ngay", async ({ page, request }) => {
  await play(page, "1");
  await button(page, "Tạm dừng").click();
  await expect(page.getByText("Đang tạm dừng", { exact: true })).toBeVisible();
  const slider = page.getByRole("slider", { name: "Chọn mốc giờ kịch bản để tua tới" });
  await slider.focus();
  for (let i = 0; i < 4; i += 1) await page.keyboard.press("ArrowRight");
  await page.keyboard.press("Enter"); // Enter trên thanh kéo không được bắt đầu hay tua gì cả
  const said = page.getByText(/tin trước mốc sẽ vào bàn trực ngay.*không lùi lại được/);
  await expect(said).toBeVisible();
  const before = await status(request);
  const incoming = Number(/^(\d+)/.exec(await said.innerText())![1]);
  expect(incoming).toBeGreaterThan(0);
  const go = button(page, /^Tua tới \d/);
  await go.focus();
  await page.keyboard.press("Enter");
  await expect.poll(async () => (await status(request)).sent).toBe(before.sent + incoming);
  expect((await status(request)).paused).toBe(true);
  await expect(button(page, "Tua tới mốc đã chọn")).toBeDisabled();

  // Mốc đã qua (tab khác vừa tua xa hơn): máy chủ từ chối, màn nói phải làm gì.
  await button(page, "Thêm 1 giờ").click();
  await request.post(`${API}/api/replay/seek`, { headers: CHI_HUY, data: { to: "2025-11-19T11:30:00+07:00" } });
  await button(page, /^Tua tới \d/).click();
  await expect(page.getByRole("alert").filter({ hasText: "Mốc này đã qua" })).toContainText("mở phiên mới để phát lại từ đầu");
});

test("bao cao sau buoi dien tap: chua co, dang phat, da co va tai ve", async ({ page, request }) => {
  await as(page, "chi_huy");
  await page.goto("/dien-tap");
  const report = page.getByRole("region", { name: "Báo cáo sau diễn tập" });
  await expect(report.getByText(/Chưa có buổi diễn tập nào/)).toBeVisible();
  await page.getByLabel("Tốc độ tùy chọn").fill("100000");
  await button(page, "Bắt đầu phát").click();
  await expect(page.getByText("Đã phát xong", { exact: true })).toBeVisible();
  await expect(page.getByText(/12\s*\/\s*12\s*tin đã phát/)).toBeVisible();
  await page.getByRole("link", { name: "Xem báo cáo" }).click();
  await expect(report).toBeInViewport();

  const p1 = report.getByRole("table").first().getByRole("row", { name: /^P1/ });
  await expect(p1.getByRole("cell")).toHaveText(["3", "1 phút 35 giây", "4 phút 21 giây", "1", "0"]);
  const facts = report.getByLabel("Lỗi xếp mức, lỗi gộp và lần sửa");
  await expect(facts).toContainText("1 trên 4 sự vụ");
  await expect(facts).toContainText("Đổi mức ưu tiên 2, gộp tay hai sự vụ 1.");
  await report.getByText("Xem 2 ca").click();
  await expect(report.getByRole("table", { name: "Từng ca của buổi diễn tập" })).toContainText("Chờ người duyệt");
  await expect(report, "Không hiện mã mức nội bộ").not.toContainText("CHO_NGUOI_DUYET");

  for (const [name, file, has] of [
    ["Tải báo cáo", "bao-cao-dien-tap-KB1-lu-mau.md", "# DIỄN TẬP: báo cáo sau buổi"],
    ["Tải số liệu", "bao-cao-dien-tap-KB1-lu-mau.json", '"under_triage"'],
  ] as const) {
    const waiting = page.waitForEvent("download");
    await report.getByRole("button", { name }).click();
    const got = await waiting;
    expect(got.suggestedFilename()).toBe(file);
    expect(readFileSync(await got.path(), "utf8")).toContain(has);
  }
  expect((await status(request)).running).toBe(false);
});

test("vai khong dieu khien duoc: thay trang thai, van dung han duoc, khong thay dap an kich ban", async ({ page, request }) => {
  await request.post(`${API}/api/replay/start`, { headers: CHI_HUY, data: { scenario: "KB1-lu-mau", speed: 60 } });
  await as(page, "truc_xa");
  await page.goto("/dien-tap");
  await expect(playing(page)).toBeVisible();
  for (const name of ["Bắt đầu phát", "Tạm dừng", "Chạy tiếp", "Mô phỏng mất mạng"]) {
    await expect(button(page, name), name).toBeDisabled();
  }
  await expect(page.getByText(/Ai cũng dừng hẳn được/)).toBeVisible();
  await expect(page.getByText(/vì báo cáo có đáp án của kịch bản/)).toBeVisible();
  await button(page, "Dừng hẳn").click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Dừng hẳn" }).click();
  await expect(page.getByText("Đã dừng giữa chừng", { exact: true })).toBeVisible();
});

test("doc kich ban: vai tro tap va kenh goc mo phong doi theo kich ban", async ({ page }) => {
  await as(page, "chi_huy");
  await page.goto("/dien-tap");
  const info = page.getByLabel("Thông tin kịch bản");
  await expect(info).toContainText("Tập phát triển");
  await expect(info).toContainText("Zalo 6, SMS 3");
  await expect(page.getByText(/nhãn chưa rà; không dùng làm kết quả/)).toBeVisible();
  await page.getByLabel("Kịch bản", { exact: true }).selectOption({ label: "Kịch bản mẫu 2: sạt lở sau mưa" });
  await expect(info).toContainText("Tập hiệu chuẩn");
  await expect(page.getByText(/không dùng làm kết quả/)).toHaveCount(0);
});
