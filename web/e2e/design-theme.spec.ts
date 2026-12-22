import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { E2E_MAP_KEY } from "../src/lib/test-hook";

/**
 * F41 T040 — chủ đề tối "phòng trực đêm", chủ đề sáng và trang công khai theo hệ điều hành.
 *
 * Kiểm thử "đỏ trước": phần đã có của sản phẩm kiểm TRƯỚC `test.fail`, phần chờ F41 đặt SAU. Chạy với backend thật
 * (`cd backend && uv run cuunan-api`, OFFLINE) như smoke.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const THEME_KEY = "theme.console";

test.beforeAll(async ({ request }) => {
  const res = await request.get(`${API}/health`, { timeout: 5_000 });
  expect(res.ok(), `Cần máy chủ thật ở ${API} (xem phiếu E6c, bước 0)`).toBeTruthy();
});

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy, như `web/e2e/smoke.spec.ts`. */
async function blockExternal(page: Page): Promise<string[]> {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  return external;
}

async function postMessage(request: APIRequestContext, text: string) {
  const res = await request.post(`${API}/api/messages`, { data: { text } });
  expect(res.status(), `POST /api/messages: ${await res.text()}`).toBe(201);
  return (await res.json()) as { incident_id: string; ticket_code: string | null; priority: string | null; merged: boolean };
}

/**
 * Độ sáng tương đối (WCAG) của màu nền đã tính của `selector`, đo trong trang. Vẽ một điểm ảnh rồi đọc lại để
 * nhận đúng kênh RGB với mọi không gian màu CSS (tokens.css phát OKLCH sau dự phòng sRGB).
 */
function luminanceOf(page: Page, selector: string): Promise<number> {
  return page.evaluate((sel) => {
    const el = sel === "body" ? document.body : document.querySelector(sel);
    if (!el) throw new Error(`Không thấy ${sel}`);
    const value = getComputedStyle(el).backgroundColor;
    const canvas = document.createElement("canvas");
    canvas.width = 1;
    canvas.height = 1;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("Không tạo được canvas 2d");
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = "#010203";
    ctx.fillStyle = value;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    const channel = (raw: number) => {
      const c = raw / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };
    // Nền trong suốt coi như đen tuyền của sổ đêm: không có gì được vẽ thì không phải nền sáng.
    const alpha = a / 255;
    const rr = channel(r) * alpha;
    const gg = channel(g) * alpha;
    const bb = channel(b) * alpha;
    return 0.2126 * rr + 0.7152 * gg + 0.0722 * bb;
  }, selector);
}

/** Nền của vùng nội dung trang công khai (không phải thân trang, vốn mang nền của bàn trực). */
const PUBLIC_SURFACE = ".theme-auto";

test("dark from first frame", async ({ page }) => {
  // Phần đã có: trang vẫn trả HTML khi các khối JavaScript của ứng dụng không tải được (đoạn chặn chạy trước React).
  await page.route("**/_next/static/chunks/**", (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith(".css")) return route.continue();
    return route.fulfill({ status: 404, body: "chặn trong kiểm thử chủ đề" });
  });
  await page.context().addInitScript(([key]) => window.localStorage.setItem(key, "dark"), [THEME_KEY] as const);
  const res = await page.goto("/");
  expect(res, "Không mở được /").not.toBeNull();
  expect(res!.status(), `/ trả ${res!.status()}`).toBeLessThan(400);


  const classes = await page.evaluate(() => document.documentElement.className);
  expect(classes.split(/\s+/), "<html> phải có lớp dark ngay khung hình đầu").toContain("dark");
  expect(await luminanceOf(page, "body"), "nền thân trang phải tối (độ sáng tương đối < 0,2)").toBeLessThan(0.2);
});

test("public follows OS", async ({ page }) => {
  const external = await blockExternal(page);

  // Phần đã có: trang công khai mở được ở cả hai thiết lập của hệ điều hành.
  await page.emulateMedia({ colorScheme: "light" });
  const lightRes = await page.goto("/gui-yeu-cau");
  expect(lightRes, "Không mở được /gui-yeu-cau").not.toBeNull();
  expect(lightRes!.status(), `/gui-yeu-cau trả ${lightRes!.status()}`).toBeLessThan(400);
  await expect(page.getByRole("heading", { name: /Bạn cần cứu hộ/ })).toBeVisible();
  const light = await luminanceOf(page, PUBLIC_SURFACE);

  await page.emulateMedia({ colorScheme: "dark" });
  const dark = await luminanceOf(page, PUBLIC_SURFACE);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  // Trang công khai theo hệ điều hành: máy sáng thì nền sáng, máy tối thì nền tối.
  expect(light, "hệ điều hành sáng thì nền trang công khai phải sáng").toBeGreaterThan(0.8);
  expect(dark, "hệ điều hành tối thì nền trang công khai phải tối").toBeLessThan(0.2);
});

test("console choice does not reach public page", async ({ page }) => {
  const external = await blockExternal(page);

  // Phần đã có: máy đã chọn tối ở bàn trực, hệ điều hành để sáng, trang công khai vẫn mở được.
  await page.context().addInitScript(([key]) => window.localStorage.setItem(key, "dark"), [THEME_KEY] as const);
  await page.emulateMedia({ colorScheme: "light" });
  const res = await page.goto("/gui-yeu-cau");
  expect(res, "Không mở được /gui-yeu-cau").not.toBeNull();
  expect(res!.status(), `/gui-yeu-cau trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.getByRole("heading", { name: /Bạn cần cứu hộ/ })).toBeVisible();

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  // Lựa chọn "dark" đã lưu cho bàn trực không được áp sang trang công khai.
  expect(
    await luminanceOf(page, PUBLIC_SURFACE),
    "trang công khai phải theo hệ điều hành sáng, bỏ qua theme.console = dark",
  ).toBeGreaterThan(0.8);
});

test("choice persists", async ({ page }) => {
  const external = await blockExternal(page);

  // Phần đã có: bàn trực mặc định tối và có nút đổi chủ đề ở thanh trên.
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  expect(await luminanceOf(page, "body"), "bàn trực phải mặc định tối").toBeLessThan(0.2);
  const toggle = page.getByRole("button", { name: /Chuyển sang chế độ (sáng|tối)/ }).first();
  await expect(toggle, "thiếu nút đổi chủ đề").toBeVisible();

  await toggle.click();
  await expect.poll(() => luminanceOf(page, "body"), { message: "bấm nút đổi chủ đề phải làm nền sáng lên" }).toBeGreaterThan(0.5);
  const stored = await page.evaluate((key) => window.localStorage.getItem(key), THEME_KEY);
  expect(stored, "lựa chọn chủ đề phải được lưu trên máy").toBe("light");

  await page.reload();
  await expect.poll(() => luminanceOf(page, "body"), { message: "tải lại phải giữ chủ đề sáng đã chọn" }).toBeGreaterThan(0.5);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("storage blocked falls back", async ({ page }) => {
  const external = await blockExternal(page);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));

  // Bộ nhớ trình duyệt ném lỗi: chỉ chặn đúng khóa chủ đề, phần còn lại của trang vẫn chạy.
  await page.addInitScript((key) => {
    const original = Storage.prototype.getItem;
    Storage.prototype.getItem = function (this: Storage, name: string) {
      if (name === key) throw new DOMException("bộ nhớ bị chặn", "SecurityError");
      return original.call(this, name);
    };
  }, THEME_KEY);

  const res = await page.goto("/");
  expect(res, "Không mở được /").not.toBeNull();
  expect(res!.status(), `/ trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  // Bộ nhớ hỏng thì dùng chủ đề mặc định (tối), trang không được ném lỗi chưa bắt.
  expect(await luminanceOf(page, "body"), "không đọc được bộ nhớ thì phải về chủ đề tối mặc định").toBeLessThan(0.2);
  expect(errors, `Lỗi trang chưa bắt: ${errors.join(" · ")}`).toEqual([]);
});

test("toggle is fast and keeps incidents", async ({ page, request }) => {
  const external = await blockExternal(page);

  // Phần đã có: hai sự vụ vào hàng đợi, bản đồ dựng xong và có nút đổi chủ đề.
  await postMessage(
    request,
    "Kiểm thử đổi chủ đề: nước lên tới mái, 2 người kẹt trên nóc nhà ở xã Hòa Thịnh, huyện Tây Hòa",
  );
  await postMessage(
    request,
    "Kiểm thử đổi chủ đề: nước ngập tới ngực, 4 người kẹt trong nhà ở xã Xuân Phước, huyện Đồng Xuân",
  );

  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await page.waitForFunction((key) => Boolean((window as unknown as Record<string, unknown>)[key]), E2E_MAP_KEY, {
    timeout: 30_000,
  });
  const toggle = page.getByRole("button", { name: /Chuyển sang chế độ (sáng|tối)/ }).first();
  await expect(toggle, "thiếu nút đổi chủ đề").toBeVisible();

  // Đếm yêu cầu tải lại sự vụ; gắn bộ đo màu và bộ nghe sự kiện idle của bản đồ TRƯỚC khi bấm.
  const reloads: string[] = [];
  const onRequest = (r: { method: () => string; url: () => string }) => {
    const url = new URL(r.url());
    if (r.method() === "GET" && url.pathname === "/api/incidents") reloads.push(url.href);
  };
  page.on("request", onRequest);
  await page.evaluate(() => {
    const w = window as unknown as Record<string, unknown>;
    w.__themeChangeMs = null;
    w.__mapIdleMs = null;
    const start = performance.now();
    // Mốc đo là lúc trình duyệt nhận cú bấm, không phải lúc Playwright bắt đầu chờ nút bấm được.
    w.__clickAt = null;
    document.addEventListener(
      "click",
      () => {
        w.__clickAt = performance.now();
      },
      { once: true, capture: true },
    );
    const before = getComputedStyle(document.body).backgroundColor;
    const observer = new MutationObserver(() => {
      if (w.__themeChangeMs != null) return;
      const now = getComputedStyle(document.body).backgroundColor;
      if (now === before) return;
      const clickedAt = (w.__clickAt as number | null) ?? start;
      w.__themeChangeMs = performance.now() - clickedAt;
    });
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "data-theme", "style"] });
    observer.observe(document.body, { attributes: true, attributeFilter: ["class", "style"] });
    // Bản đồ có thể bị dựng lại khi đổi chủ đề (T046 sẽ đổi bằng setStyle): nghe mọi bản đồ mới xuất hiện.
    const watched = new WeakSet<object>();
    const watch = () => {
      const map = w.__cuunanMap as
        | { once: (this: unknown, event: string, cb: () => void) => void }
        | undefined;
      if (map && !watched.has(map)) {
        watched.add(map);
        map.once.call(map, "idle", () => {
          // Chỉ tính bản đồ đang là bản đồ hiện hành, sau cú bấm: bản đồ cũ bị gỡ không tính.
          if (w.__mapIdleMs == null && w.__clickAt != null && w.__cuunanMap === map) {
            w.__mapIdleMs = performance.now() - (w.__clickAt as number);
          }
        });
      }
      if (w.__mapIdleMs == null && performance.now() - start < 4_000) requestAnimationFrame(watch);
    };
    watch();
  });

  await toggle.click();
  await page.waitForFunction(() => (window as unknown as { __themeChangeMs: number | null }).__themeChangeMs != null, null, {
    timeout: 5_000,
  });
  const themeChangeMs = await page.evaluate(() => (window as unknown as { __themeChangeMs: number }).__themeChangeMs);
  expect(themeChangeMs, "màu nền phải đổi xong trong ≤ 200 ms").toBeLessThanOrEqual(200);

  await expect.poll(() => reloads.length, { message: "đổi chủ đề không được tải lại danh sách sự vụ" }).toBe(0);
  page.off("request", onRequest);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);


  await page.waitForFunction(() => (window as unknown as { __mapIdleMs: number | null }).__mapIdleMs != null, null, {
    timeout: 5_000,
  });
  const idleMs = await page.evaluate(() => (window as unknown as { __mapIdleMs: number }).__mapIdleMs);
  console.log(`[đổi chủ đề] bản đồ vẽ xong sau ${Math.round(idleMs)} ms`);
  // Máy CI dùng chung, không GPU: chỉ ghi số đo, giới hạn áp trên máy thật.
  if (process.env.CI) return;
  expect(idleMs, "bản đồ phải phát idle trong ≤ 1 s sau khi đổi chủ đề").toBeLessThanOrEqual(1_000);
});
