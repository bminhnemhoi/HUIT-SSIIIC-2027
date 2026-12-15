import { expect, test, type Page } from "@playwright/test";

/**
 * F41 T057 — demo chạy OFFLINE: không có yêu cầu ra ngoài máy, tối đa hai họ phông, chữ số đều.
 *
 * Chặn mạng như `web/e2e/smoke.spec.ts`: yêu cầu ra Internet bị hủy ngay nên trang không thể
 * "chạy được nhờ mạng" mà kiểm thử vẫn qua.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const ROUTES = ["/", "/dieu-dong", "/doi", "/bao-cao", "/dien-tap", "/ca-nuoc", "/tinh", "/gui-yeu-cau"];
const GALLERY = "/he-thiet-ke";

test.beforeAll(async ({ request }) => {
  const res = await request.get(`${API}/health`, { timeout: 5_000 });
  expect(res.ok(), `Cần máy chủ thật ở ${API} (xem phiếu E6b, bước 0)`).toBeTruthy();
});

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

async function openRoute(page: Page, route: string) {
  const res = await page.goto(route);
  expect(res, `Không mở được ${route}`).not.toBeNull();
  expect(res!.status(), `${route} trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.locator("main"), `${route} không có vùng nội dung`).toBeVisible();
}

/** Họ phông giao diện đã nạp; bỏ phông glyph của nhãn nền bản đồ ("Noto Sans Regular"), như T057 ghi. */
async function loadedFamilies(page: Page): Promise<string[]> {
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  return page.evaluate(() => {
    const families = new Set<string>();
    document.fonts.forEach((face) => {
      if (face.status !== "loaded") return;
      const name = face.family.replace(/^["']|["']$/g, "").trim();
      if (name && name !== "Noto Sans Regular") families.add(name);
    });
    return [...families].sort();
  });
}

/** Phần tử bảng, thời gian và `.tabular` có chữ số nhưng chưa dùng chữ số đều. */
async function tabularViolations(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const bad: string[] = [];
    const nodes = Array.from(document.querySelectorAll<HTMLElement>("table td, table th, time, .tabular"));
    for (const el of nodes) {
      const text = (el.textContent ?? "").replace(/\s+/g, " ").trim();
      if (!/\d/.test(text)) continue;
      if (!getComputedStyle(el).fontVariantNumeric.includes("tabular-nums")) {
        bad.push(`${el.tagName.toLowerCase()} "${text.slice(0, 40)}"`);
      }
    }
    return bad;
  });
}

test("no external requests on any route", async ({ page }) => {
  const external = await blockExternal(page);

  // Phần đã có: mọi màn nội bộ và trang công khai mở được, không gọi ra Internet.
  for (const route of ROUTES) {
    await openRoute(page, route);
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T055: /he-thiet-ke (trang mẫu thành phần) chưa có");

  await openRoute(page, GALLERY);
  await expect(page.getByRole("heading").first(), "trang mẫu thành phần phải có nội dung").toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("font families at most two", async ({ page }) => {
  const external = await blockExternal(page);
  const perRoute: { route: string; families: string[]; tabular: string[] }[] = [];

  // Phần đã có: trang mở được và trình duyệt đọc được danh sách phông đã nạp.
  for (const route of ROUTES) {
    await openRoute(page, route);
    const families = await loadedFamilies(page);
    expect(families.length, `${route}: không đọc được phông nào`).toBeGreaterThan(0);
    perRoute.push({ route, families, tabular: await tabularViolations(page) });
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T064: giao diện đang nạp ba họ phông (Be Vietnam Pro, Lora, IBM Plex Mono)");

  for (const { route, families, tabular } of perRoute) {
    expect(families.length, `${route}: tối đa hai họ phông; đang nạp ${families.join(", ")}`).toBeLessThanOrEqual(2);
    expect(tabular, `${route}: chữ số chưa đều`).toEqual([]);
  }
});
