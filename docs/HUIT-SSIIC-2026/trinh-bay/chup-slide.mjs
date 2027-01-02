// Chụp ảnh màn hình cho slide Chung kết trên máy chủ THẬT, chế độ OFFLINE.
// Lệnh này XÓA dữ liệu demo của máy chủ đang chạy rồi phát lại S1, nên chỉ chạy trên máy của mình.
//   1. cd backend && uv run --no-sync python -X utf8 ../tools/chung_ket.py
//   2. cd web && pnpm build && pnpm start -H 127.0.0.1
//   3. cd web && node ../docs/HUIT-SSIIC-2026/trinh-bay/chup-slide.mjs <thư mục ảnh ra>
//   4. python docs/HUIT-SSIIC-2026/trinh-bay/build_slides_chung_ket.py --anh <thư mục ảnh ra>
// Cổng 8000 bận thì đặt CUUNAN_API_PORT cho máy chủ, NEXT_PUBLIC_API_BASE lúc dựng web và API_BASE cho lệnh này.
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";

const { chromium } = createRequire(join(process.cwd(), "package.json"))("@playwright/test");
const OUT = resolve(process.argv[2] ?? "anh-slide");
const WEB = "http://127.0.0.1:3000";
const API = process.env.API_BASE ?? "http://127.0.0.1:8000";
const CHIEF = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const JUDGE = "nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi";
const THEFT = "Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh";
mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch();
const outside = [];
async function desk(theme) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 2, locale: "vi-VN", timezoneId: "Asia/Ho_Chi_Minh" });
  await context.addInitScript((t) => localStorage.setItem("theme.console", t), theme);
  await context.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (["127.0.0.1", "localhost"].includes(url.hostname) || !url.protocol.startsWith("http")) return route.continue();
    outside.push(url.href);
    return route.abort();
  });
  return context;
}
const context = await desk("light");
const page = await context.newPage();
const get = async (path) => (await context.request.get(`${API}${path}`, { headers: CHIEF })).json();
const incidents = () => get("/api/incidents");
async function until(what, probe, ms = 60_000) {
  const end = Date.now() + ms;
  for (;;) {
    const v = await probe();
    if (v) return v;
    if (Date.now() > end) throw new Error(`Quá giờ: ${what}`);
    await new Promise((r) => setTimeout(r, 400));
  }
}
/** Đóng thông báo nổi đang che màn, như người trực bấm dấu ×. */
async function closeToasts(on = page) {
  const close = on.locator("[data-sonner-toast] [data-close-button]");
  for (let n = 0; n < 30 && (await close.count()) > 0; n += 1) await close.first().click({ timeout: 2000 }).catch(() => {});
  await on.waitForTimeout(500);
}
async function shot(name, target = page) {
  await page.waitForTimeout(900);
  await target.screenshot({ path: join(OUT, `${name}.png`) });
  console.log("anh", name);
}
async function becomes(role, on = page) {
  await on.getByRole("combobox", { name: "Vai trò demo" }).first().click();
  await on.getByRole("option", { name: role }).click();
}
async function openTicket(code, on = page) {
  const box = on.getByRole("searchbox").or(on.getByPlaceholder(/mã/i)).first();
  if (!(await box.isVisible())) await on.getByRole("button", { name: /^Tìm/ }).first().click();
  await box.fill(code);
  await on.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option", { name: new RegExp(code) }).click();
  const panel = on.getByRole("complementary", { name: `Phiếu sự vụ ${code}` });
  await panel.waitFor();
  const close = on.getByRole("button", { name: "Đóng tìm" });
  if (await close.isVisible()) await close.click();
  return panel;
}
const dialog = () => page.getByRole("alertdialog").or(page.getByRole("dialog"));

// Cổng có thể đang là chương trình khác: chỉ gửi lệnh xóa dữ liệu khi đúng máy chủ này đang chạy OFFLINE
const health = await get("/health").catch(() => ({}));
if (health.mode !== "OFFLINE") throw new Error(`${API} không phải máy chủ Chung kết đang chạy OFFLINE`);

// 0. Dữ liệu sạch, phát S1
await page.goto(`${WEB}/dien-tap`);
await becomes("Người chỉ huy");
await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
await dialog().getByRole("button", { name: "Làm mới dữ liệu" }).click();
await until("kho trống", async () => (await incidents()).length === 0, 20_000);
await page.getByLabel("Kịch bản", { exact: true }).selectOption("S1-dong-dak-lak-2025-11");
await page.getByLabel("Tốc độ tùy chọn").fill("20000");
await page.getByRole("button", { name: "Bắt đầu phát" }).click();
await until("phát đủ 77 tin", async () => (await get("/api/replay")).sent === 77, 120_000);
await page.getByText("Đã phát xong", { exact: true }).waitFor({ timeout: 90_000 });

// 1. Báo cáo sau buổi
await page.getByRole("link", { name: "Xem báo cáo" }).click();
const report = page.getByRole("region", { name: "Báo cáo sau diễn tập" });
await report.getByText(/P1 bị xếp thấp/).first().waitFor();
await closeToasts();
await shot("bao-cao-buoi", report.getByLabel("Lỗi xếp mức, lỗi gộp và lần sửa"));

// 2. Bàn trực, sự vụ gộp nhiều tin nhất; nền tối dùng cho bìa
const most = (await incidents()).reduce((a, b) => (b.reports > a.reports ? b : a));
await page.getByRole("link", { name: /Bàn trực/ }).first().click();
await openTicket(most.ticket_code);
await page.waitForTimeout(3500);
await closeToasts();
await shot("ban-truc");
const night = await desk("dark");
const dark = await night.newPage();
async function darkShot(name, path) {
  await dark.goto(`${WEB}${path}`);
  await dark.waitForTimeout(5000);
  await closeToasts(dark);
  await dark.screenshot({ path: join(OUT, `${name}.png`) });
  console.log("anh", name);
}
await dark.goto(`${WEB}/dien-tap`);
await becomes("Người chỉ huy", dark);
await darkShot("ban-truc-toi", "/");

// 3. Tin của giám khảo: không dấu, tên xã cũ
const phone = await context.newPage();
await phone.setViewportSize({ width: 420, height: 860 });
async function send(text) {
  await phone.goto(`${WEB}/gui-yeu-cau`);
  await phone.getByLabel(/Bạn ở đâu, chuyện gì đang xảy ra/).fill(text);
  await phone.getByRole("button", { name: "Gửi yêu cầu", exact: true }).last().click();
  await phone.getByText("Đây chưa phải xác nhận cứu hộ.").waitFor();
  const code = (await phone.locator("p.font-mono").first().innerText()).trim();
  await until(`sự vụ ${code}`, async () => (await incidents()).some((i) => i.ticket_code === code), 20_000);
  return code;
}
const judged = await send(JUDGE);
let panel = await openTicket(judged);
await panel.getByRole("tab", { name: "Lý do" }).click();
await page.setViewportSize({ width: 1440, height: 1500 });
await page.waitForTimeout(1500);
await closeToasts();
await shot("phieu-giam-khao", panel);
await page.setViewportSize({ width: 1440, height: 810 });

// 4. Điều động, rồi thu hồi một lệnh
await page.getByRole("link", { name: /Điều động/ }).first().click();
await page.getByRole("button", { name: "Đề xuất phương án" }).click();
await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).waitFor({ timeout: 60_000 });
await page.waitForTimeout(1500);
await closeToasts();
await shot("phuong-an");
await darkShot("phuong-an-toi", "/dieu-dong");
await night.close();
await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
await page.getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();
await until("giao đội", async () => (await incidents()).some((i) => i.state === "ASSIGNED"), 20_000);
await page.waitForTimeout(4000);
await closeToasts();
await shot("da-giao");
const given = (await incidents()).find((i) => i.state === "ASSIGNED" && i.priority === "P1");
const row = page.getByRole("list", { name: "Lệnh đã giao" }).getByRole("listitem", { name: `Lệnh ${given.ticket_code}` });
await row.getByRole("button", { name: "Thu hồi lệnh" }).click();
await row.getByLabel("Lý do thu hồi lệnh (bắt buộc)").fill("Đội chưa bấm Nhận, gọi không được");
await shot("thu-hoi", row);

// 5. Thẻ gửi bàn 113 mô phỏng
const theft = await send(THEFT);
await page.getByRole("link", { name: /Bàn trực/ }).first().click();
await becomes("Cán bộ trực xã");
panel = await openTicket(theft);
await panel.getByRole("button", { name: "Thao tác khác" }).click();
await page.getByRole("menuitem", { name: "Chuyển 113, 114, 115" }).click();
const actions = panel.getByRole("region", { name: "Thao tác của người trực" });
await actions.getByLabel("Nơi nhận").selectOption("113");
await actions.getByText("Gửi kèm thẻ điện tử (mô phỏng)").click();
await actions.getByLabel("Việc gì đang xảy ra").selectOption("trom_cuop");
await actions.getByRole("button", { name: "Đề nghị gửi thẻ mô phỏng" }).click();
await becomes("Người chỉ huy");
await page.getByRole("link", { name: /Điều động/ }).first().click();
await page.getByRole("list", { name: "Việc đang chờ quyết" }).getByRole("button", { name: "Duyệt và gửi thẻ" }).first().click();
await dialog().getByRole("button", { name: "Duyệt và gửi thẻ" }).click();
await page.getByRole("button", { name: "Việc khác" }).click();
await page.getByRole("link", { name: "Bàn 113 (mô phỏng)" }).click();
const desk113 = page.getByRole("list", { name: "Các gói đã nhận" }).getByRole("listitem").first();
await desk113.getByText(/MP-113-/).waitFor({ timeout: 20_000 });
await closeToasts();
await shot("ban-113", desk113);

const s1 = await incidents();
writeFileSync(join(OUT, "so-lieu.json"), JSON.stringify({ health: await get("/health"), su_vu: s1.length, gop_nhieu_nhat: most, giam_khao: s1.find((i) => i.ticket_code === judged), ra_ngoai: outside }, null, 2));
console.log(JSON.stringify({ su_vu: s1.length, ra_ngoai: outside.length }));
await browser.close();
