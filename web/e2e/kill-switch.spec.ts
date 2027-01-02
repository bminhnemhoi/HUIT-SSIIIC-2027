import { expect, test, type BrowserContext } from "@playwright/test";
import { blockExternal } from "./fixtures/console";

/**
 * F13 T034: nút dừng toàn bộ tự động hóa (US6, AC-F13-21..23).
 *
 * Phần đã có ở máy chủ (PR #109): đọc trạng thái, dừng bằng API (truc_xa, có lý do), bật lại (chỉ chi_huy, có lý
 * do), và phát sự kiện SSE `automation`. Phần giao diện (F13 T039): bấm ô chế độ ở dải trạng thái để mở bảng
 * điều khiển, nút "Dừng tự động hóa" có ô lý do và hộp xác nhận, nhãn trạng thái "Tự động hóa: ĐÃ DỪNG" ở thanh đầu.
 *
 * Cần backend THẬT (`cd backend && uv run cuunan-api`); không với tới thì bỏ qua như human-review.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
/** Web của lượt chạy (playwright.config.ts): newContext dựng tay không nhận `use.baseURL`. */
const WEB = "http://127.0.0.1:3000";
/** Khóa và dạng lưu danh tính demo, như web/src/lib/identity.ts. */
const IDENTITY_KEY = "ban-truc.demo-identity";
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" };

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử nút dừng.`);
  // Bảo đảm tự động hóa đang chạy trước mỗi ca (ca trước có thể đã dừng); bật lại khi đang chạy là lệnh rỗng.
  const res = await request.post(`${API}/api/automation/resume`, {
    headers: CHI_HUY,
    data: { reason: "Kiểm thử: bật lại tự động hóa trước ca" },
  });
  expect(res.ok(), `Bật lại thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
});

// Bật lại bằng API (chỉ chi_huy được bật lại, AC-F13-23) kể cả khi ca hỏng, để ca khác không bị ảnh hưởng.
test.afterEach(async ({ request }) => {
  if (!backendUp) return;
  const res = await request.post(`${API}/api/automation/resume`, {
    headers: CHI_HUY,
    data: { reason: "Kiểm thử: bật lại tự động hóa sau ca" },
  });
  expect(res.ok(), `Bật lại thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
});

/** Trang bàn trực với danh tính demo, đã chặn mạng ra ngoài và tải xong hàng đợi. */
async function openDesk(context: BrowserContext) {
  await context.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role: "truc_xa", actorId: "truc-xa-demo" })] as const,
  );
  const page = await context.newPage();
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();
  return { page, external };
}

test.describe("Dừng tự động hóa (F13 GĐ1)", () => {
  test("nhan da dung o ban truc thu hai", async ({ browser, request }) => {
    const ctxA = await browser.newContext({ baseURL: WEB });
    const ctxB = await browser.newContext({ baseURL: WEB });
    try {
      const a = await openDesk(ctxA);
      const b = await openDesk(ctxB);

      const before = await request.get(`${API}/api/automation`);
      expect(before.ok()).toBeTruthy();
      expect(((await before.json()) as { state: string }).state).toBe("DANG_CHAY");
      expect(a.external).toEqual([]);
      expect(b.external).toEqual([]);

      // Dừng bằng API như một bàn trực khác; bàn trực B phải nhận qua luồng sự kiện.
      const stopped = await request.post(`${API}/api/automation/stop`, {
        headers: TRUC_XA,
        data: { reason: "Kiểm thử trình duyệt: dừng từ bàn trực thứ nhất" },
      });
      expect(stopped.ok(), `Dừng thất bại: ${stopped.status()} ${await stopped.text()}`).toBeTruthy();
      expect(((await stopped.json()) as { state: string }).state).toBe("DA_DUNG");

      await expect(b.page.getByText("Tự động hóa: ĐÃ DỪNG")).toBeVisible({ timeout: 5000 });
    } finally {
      await ctxA.close();
      await ctxB.close();
    }
  });

  test("bam dung tren giao dien", async ({ browser, request }) => {
    const ctxA = await browser.newContext({ baseURL: WEB });
    const ctxB = await browser.newContext({ baseURL: WEB });
    try {
      const a = await openDesk(ctxA);
      const b = await openDesk(ctxB);

      const before = await request.get(`${API}/api/automation`);
      expect(before.ok()).toBeTruthy();
      expect(((await before.json()) as { state: string }).state).toBe("DANG_CHAY");
      expect(a.external).toEqual([]);
      expect(b.external).toEqual([]);

      // Mở bảng điều khiển từ ô chế độ trong nhóm "Trạng thái hệ thống".
      const status = a.page.getByRole("group", { name: "Trạng thái hệ thống" });
      await status.getByRole("button", { name: /Offline|Trực tuyến|Suy giảm|Mất kết nối/ }).click();
      const stop = a.page.getByRole("button", { name: "Dừng tự động hóa" });
      await expect(stop).toBeVisible();
      await stop.click();
      const dialog = a.page.getByRole("dialog", { name: /Dừng tự động hóa/ });
      await dialog.getByLabel(/lý do/i).fill("Kiểm thử trình duyệt: dừng trên giao diện");
      await dialog.getByRole("button", { name: /xác nhận/i }).click();

      // Bàn trực thứ hai hiện nhãn trong ≤ 5 giây (AC-F13-21).
      await expect(b.page.getByText("Tự động hóa: ĐÃ DỪNG")).toBeVisible({ timeout: 5000 });
    } finally {
      await ctxA.close();
      await ctxB.close();
    }
  });
});
