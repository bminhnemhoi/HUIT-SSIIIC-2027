// Chụp lại ảnh màn hình cho báo cáo Chung kết trên máy chủ THẬT, chế độ OFFLINE.
// Lệnh này XÓA dữ liệu demo của máy chủ đang chạy rồi phát lại S1, nên chỉ chạy trên máy của mình.
//   1. cd backend && uv run --no-sync python -X utf8 ../tools/chung_ket.py
//   2. cd web && pnpm build && pnpm start -H 127.0.0.1
//   3. cd web && node ../docs/HUIT-SSIIC-2026/bao-cao/hinh/src/chup-chung-ket.mjs <thư mục ảnh ra>
// Sau đó chạy copy_shots.py với biến SHOTS trỏ tới thư mục ảnh ra. Mọi yêu cầu ra ngoài 127.0.0.1 bị chặn và đếm.
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";

const { chromium } = createRequire(join(process.cwd(), "package.json"))("@playwright/test");
const OUT = resolve(process.argv[2] ?? "shots");
const WEB = "http://127.0.0.1:3000";
// Cổng 8000 bận thì đặt CUUNAN_API_PORT cho máy chủ, NEXT_PUBLIC_API_BASE lúc dựng web và API_BASE cho lệnh này
const API = process.env.API_BASE ?? "http://127.0.0.1:8000";
const CHIEF = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const OLD_NAME = "nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi";
const FAR_AWAY = "Nhà tôi ở phố Hàng Bông, Hà Nội, nước ngập vào nhà, cần giúp";
mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1366, height: 768 }, deviceScaleFactor: 1.5, locale: "vi-VN", timezoneId: "Asia/Ho_Chi_Minh" });
// Giao diện sáng: in ra giấy dễ đọc hơn giao diện tối mặc định
await context.addInitScript(() => localStorage.setItem("theme.console", "light"));
const outside = [];
let asked = 0;
await context.route("**/*", (route) => {
  const url = new URL(route.request().url());
  asked += 1;
  if (["127.0.0.1", "localhost"].includes(url.hostname) || !url.protocol.startsWith("http")) return route.continue();
  outside.push(url.href);
  return route.abort();
});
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
async function shot(name, on = page) {
  await on.waitForTimeout(900);
  await on.screenshot({ path: join(OUT, `${name}.png`) });
  console.log("anh", name);
}
async function becomes(role) {
  const box = page.getByRole("combobox", { name: "Vai trò demo" }).first();
  await box.click();
  await page.getByRole("option", { name: role }).click();
}
async function openTicket(code) {
  const box = page.getByRole("searchbox").or(page.getByPlaceholder(/mã/i)).first();
  if (!(await box.isVisible())) await page.getByRole("button", { name: /^Tìm/ }).first().click();
  await box.fill(code);
  await page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option", { name: new RegExp(code) }).click();
  const panel = page.getByRole("complementary", { name: `Phiếu sự vụ ${code}` });
  await panel.waitFor();
  return panel;
}
/** Chụp trọn phiếu: kéo cao khung nhìn để không phần nào nằm dưới mép cuộn. */
async function panelShot(name, panel) {
  await page.setViewportSize({ width: 1366, height: 2300 });
  await page.waitForTimeout(1200);
  await panel.screenshot({ path: join(OUT, `${name}.png`) });
  await page.setViewportSize({ width: 1366, height: 768 });
  console.log("anh", name);
}
/** Đóng thông báo nổi đang che bản đồ, như người trực bấm dấu ×. */
async function closeToasts() {
  const close = page.locator("[data-sonner-toast] [data-close-button]");
  for (let n = await close.count(); n > 0; n -= 1) await close.first().click({ timeout: 2000 }).catch(() => {});
  await page.waitForTimeout(500);
}

// Cổng có thể đang là chương trình khác: chỉ gửi lệnh xóa dữ liệu khi đúng máy chủ này đang chạy OFFLINE
const health = await get("/health").catch(() => ({}));
if (health.mode !== "OFFLINE") throw new Error(`${API} không phải máy chủ Chung kết đang chạy OFFLINE`);

// 0. Dữ liệu sạch, phát S1
await page.goto(`${WEB}/dien-tap`);
await becomes("Người chỉ huy");
await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: "Làm mới dữ liệu" }).click();
await until("kho trống", async () => (await incidents()).length === 0, 20_000);
await page.getByLabel("Kịch bản", { exact: true }).selectOption("S1-dong-dak-lak-2025-11");
await page.getByRole("button", { name: "2000×" }).click();
await page.getByRole("button", { name: "Bắt đầu phát" }).click();
await until("phát đủ 77 tin", async () => (await get("/api/replay")).sent === 77, 180_000);
await page.waitForTimeout(2500);
await shot("dien-tap");
await page.getByRole("link", { name: /Bàn trực/ }).first().click();
await page.waitForTimeout(3000);
await shot("ban-truc");
const s1 = await incidents();
const count = (rows, key) => rows.reduce((m, r) => ({ ...m, [r[key]]: (m[r[key]] ?? 0) + 1 }), {});
const facts = { s1: { incidents: s1.length, priority: count(s1, "priority"), state: count(s1, "state") } };

// 1. Tin dùng tên xã cũ, qua cổng người dân
const phone = await context.newPage();
await phone.setViewportSize({ width: 420, height: 860 });
async function send(text, before, after) {
  await phone.goto(`${WEB}/gui-yeu-cau`);
  await phone.getByLabel(/Bạn ở đâu, chuyện gì đang xảy ra/).fill(text);
  if (before) await shot(before, phone);
  await phone.getByRole("button", { name: "Gửi yêu cầu", exact: true }).last().click();
  await phone.getByText("Đây chưa phải xác nhận cứu hộ.").waitFor();
  const code = (await phone.locator("p.font-mono").first().innerText()).trim();
  if (after) await shot(after, phone);
  await until(`sự vụ ${code}`, async () => (await incidents()).some((i) => i.ticket_code === code), 20_000);
  return code;
}
const old = await send(OLD_NAME, "cong-a", "cong-b");
let panel = await openTicket(old);
await panel.getByRole("tab", { name: "Lý do" }).click();
await panelShot("phieu-ten-cu", panel);

// 2. Sự vụ gộp nhiều tin nhất
const most = (await incidents()).reduce((a, b) => (b.reports > a.reports ? b : a));
panel = await openTicket(most.ticket_code);
await panel.getByRole("tab", { name: "Bằng chứng" }).click();
await panelShot("phieu-bang-chung", panel);

// 3. Tin ngoài địa bàn
const far = await send(FAR_AWAY);
panel = await openTicket(far);
await panelShot("phieu-ngoai-dia-ban", panel);
const all = await incidents();
facts.old = all.find((i) => i.ticket_code === old);
facts.most = all.find((i) => i.ticket_code === most.ticket_code);
facts.far = all.find((i) => i.ticket_code === far);

// 4. Điều động: đề xuất, bị chặn khi là cán bộ trực, rồi người chỉ huy duyệt
await page.getByRole("link", { name: /Điều động/ }).first().click();
await page.getByRole("button", { name: "Đề xuất phương án" }).click();
await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).waitFor({ timeout: 60_000 });
await page.waitForTimeout(1500);
await closeToasts();
await shot("phuong-an");
await becomes("Cán bộ trực xã");
await page.getByRole("button", { name: "Gửi thử để xem lá chắn chính sách" }).click();
const go = page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ });
await page.waitForTimeout(600);
if (await go.isVisible()) await go.click();
await page.getByText(/POL-004/).first().waitFor();
await closeToasts();
await page.getByText(/POL-004/).first().scrollIntoViewIfNeeded();
await shot("pol-004");
await becomes("Người chỉ huy");
await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
await page.getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();
await page.getByText("ĐÃ DUYỆT", { exact: true }).waitFor();
await closeToasts();
await shot("da-duyet");

// 5. Đội nhận nhiệm vụ
const assigned = (await incidents()).find((i) => i.state === "ASSIGNED");
const team = (await get("/api/teams")).find((t) => t.team_id === assigned.assigned_team_id);
const shown = team.name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
await page.goto(`${WEB}/doi`);
await becomes("Đội trưởng");
await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
const card = page.getByRole("article", { name: `Nhiệm vụ ${assigned.ticket_code}` });
await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
await card.getByRole("button", { name: "Đã tới", exact: true }).waitFor();
await closeToasts();
await page.setViewportSize({ width: 1366, height: 1500 });
await shot("doi");
await page.setViewportSize({ width: 1366, height: 768 });

// 6. Nhật ký, báo cáo và các màn mở rộng
await page.goto(`${WEB}/bao-cao`);
await becomes("Người chỉ huy");
await shot("bao-cao");
await page.getByRole("tab", { name: "Nhật ký quyết định" }).click();
await page.getByRole("button", { name: "Kiểm tra chuỗi" }).click();
await page.getByText(/Chuỗi hợp lệ, \d+ dòng/).waitFor();
facts.ledger = await page.getByText(/Chuỗi hợp lệ, \d+ dòng/).first().innerText();
await shot("nhat-ky");
await page.goto(`${WEB}/tinh`);
await page.waitForTimeout(2500);
await shot("tinh");
facts.health = await get("/health");
facts.network = { asked, outside };
writeFileSync(join(OUT, "so-lieu.json"), JSON.stringify(facts, null, 2));
console.log(JSON.stringify({ s1: facts.s1, outside: outside.length, asked, ledger: facts.ledger }));
await browser.close();
