import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";

/**
 * F41 T069 — atlas cả nước nét mực (màn `/ca-nuoc`).
 *
 * Dữ liệu cấp độ rủi ro là tệp tĩnh `web/src/design/atlas/province-risk.json`; danh sách 34 mã tỉnh
 * lấy từ bộ ranh giới đã commit (`public/geo/vn-provinces.geojson`) để biết tỉnh nào phải có dữ liệu.
 * Phần đã có (trang mở được, không gọi ra ngoài) kiểm TRƯỚC `test.fail`; nội dung atlas đặt SAU.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const ATLAS_PATH = "/ca-nuoc";

type RiskEntry = { province_code: string; hazard: string; level: number };
type ProvinceProperties = { code: string; name: string; isArchipelago: boolean };

const RISK = JSON.parse(
  readFileSync(resolve(__dirname, "../src/design/atlas/province-risk.json"), "utf8"),
) as { entries: RiskEntry[] };
const GEO = JSON.parse(readFileSync(resolve(__dirname, "../public/geo/vn-provinces.geojson"), "utf8")) as {
  features: { properties: ProvinceProperties }[];
};
const PROVINCES = GEO.features.map((f) => f.properties).filter((p) => !p.isArchipelago);
const RISK_CODES = new Set(RISK.entries.map((e) => e.province_code));
const NO_DATA_CODES = PROVINCES.filter((p) => !RISK_CODES.has(p.code)).map((p) => p.code);

const PROVINCE_SHAPE = "svg [data-province]";
const RISK_SHAPE = "svg [data-province][data-risk-level]";
const PROVINCE_ITEM = "[data-province-item]";
const NO_DATA_MARK = "svg .prov.pattern-no-data";
const PAINTED = "svg .prov[data-lvl]";

test.beforeAll(async ({ request }) => {
  const res = await request.get(`${API}/health`, { timeout: 5_000 });
  expect(res.ok(), `Cần máy chủ thật ở ${API} (xem phiếu E6b, bước 0)`).toBeTruthy();
});

test.beforeAll(() => {
  expect(RISK.entries.length, "tệp province-risk.json phải có dòng cho kịch bản S1").toBeGreaterThan(0);
  expect(PROVINCES.length, "bộ ranh giới phải có 34 tỉnh sau sáp nhập").toBe(34);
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

async function openAtlas(page: Page): Promise<string[]> {
  const external = await blockExternal(page);
  const res = await page.goto(ATLAS_PATH);
  expect(res, `Không mở được ${ATLAS_PATH}`).not.toBeNull();
  expect(res!.status(), `${ATLAS_PATH} trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.locator("main")).toBeVisible();
  return external;
}

/** Đi Tab tới dòng tỉnh có tên `name` trong danh sách văn bản; trả về false nếu không tới được. */
async function tabToProvince(page: Page, name: string): Promise<boolean> {
  for (let i = 0; i < 160; i++) {
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null;
      const item = el?.closest<HTMLElement>("[data-province-item]");
      return item?.textContent?.replace(/\s+/g, " ").trim() ?? "";
    });
    if (focused.includes(name)) return true;
  }
  return false;
}

test("atlas complete", async ({ page }) => {
  const external = await openAtlas(page);

  // Phần đã có: trang mở được và không gọi ra Internet.
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T074: atlas nét mực dựng từ vn34.json chưa có");

  await expect(page.getByText(/Hoàng Sa/).first()).toBeVisible();
  await expect(page.getByText(/Trường Sa/).first()).toBeVisible();
  await expect(page.getByText(/Biển Đông/).first()).toBeVisible();
  await expect(page.getByText(/Sơ đồ minh họa, không phải bản đồ chính thức/).first()).toBeVisible();
  await expect(page.locator(PROVINCE_SHAPE), "phải có đủ 34 hình tỉnh").toHaveCount(PROVINCES.length);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("risk levels with numbers", async ({ page }) => {
  const external = await openAtlas(page);

  // Phần đã có: trang mở được và không gọi ra Internet.
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T074: atlas chưa tô cấp độ rủi ro kèm số cấp và loại thiên tai");

  // Mỗi tỉnh có dòng trong tệp được tô; tỉnh vắng mặt không tô màu cấp nào.
  await expect(page.locator(RISK_SHAPE), "số tỉnh được tô phải bằng số dòng trong tệp").toHaveCount(RISK.entries.length);
  await expect(page.getByText(/cấp độ rủi ro do lũ/i).first()).toBeVisible();
  await expect(
    page.locator("[data-design-component]").filter({ hasText: "mô phỏng" }).first(),
    "atlas phải mang nhãn mô phỏng",
  ).toBeVisible();

  for (const entry of RISK.entries) {
    const name = PROVINCES.find((p) => p.code === entry.province_code)?.name;
    expect(name, `mã tỉnh ${entry.province_code} phải thuộc 34 tỉnh`).toBeTruthy();
    const item = page.locator(PROVINCE_ITEM).filter({ hasText: name! });
    await expect(item, `danh sách phải có dòng ${name}`).toHaveCount(1);
    await expect(item, `${name} phải ghi số cấp ${entry.level}`).toContainText(String(entry.level));
    await expect(item, `${name} phải ghi loại thiên tai`).toContainText(/lũ/i);
  }
});

test("no data pattern", async ({ page }) => {
  const external = await openAtlas(page);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  await expect(page.locator(NO_DATA_MARK), "mỗi tỉnh không có dòng mang họa tiết riêng").toHaveCount(NO_DATA_CODES.length);
  await expect(page.locator(NO_DATA_MARK).first()).toHaveCSS("fill", /pattern-no-data/);
  await expect(page.locator(".legend").getByText("chưa có dữ liệu")).toBeVisible();
  // Tỉnh vắng mặt không được tô màu của cấp nào, và không chỗ nào gọi nó là "cấp 0" hay "chưa có cảnh báo".
  await expect(page.locator(PAINTED)).toHaveCount(RISK.entries.length);
  const missing = PROVINCES.find((p) => p.code === NO_DATA_CODES[0])!;
  await page.getByRole("button", { name: /Xem cả 34 tỉnh/ }).click();
  await page.locator(`.zone-list button[data-code="${missing.code}"]`).click();
  await expect(page.locator(".panel .lvl-chip")).toHaveText("–Chưa có dữ liệu cấp rủi ro");
  await expect(page.locator("main")).not.toContainText(/cấp 0|chưa có cảnh báo/i);
});

test("invalid risk file rejected whole", async ({ page }) => {
  const external = await blockExternal(page);
  let intercepted = false;
  const badFile = {
    scenario_id: "S1-dong-dak-lak-2025-11",
    version: "kiem-thu-sai",
    kind: "mo_phong",
    source: "kiểm thử",
    attribution: "kiểm thử",
    data_time: "2025-11-19T18:00:00+07:00",
    entries: [{ province_code: "99", hazard: "lu", level: 3 }],
  };
  await page.route("**/*province-risk*", async (route) => {
    intercepted = true;
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(badFile) });
  });

  const res = await page.goto(ATLAS_PATH);
  expect(res, `Không mở được ${ATLAS_PATH}`).not.toBeNull();
  await expect(page.locator("main")).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "CHƯA RÕ cách tiêm tệp province-risk.json nếu atlas nhập tệp lúc dựng (không tải qua mạng)");

  // Bộ nạp từ chối cả tệp: hiện reason_vi và không tô tỉnh nào.
  await expect(page.getByText(/không thuộc 34 tỉnh|province_code 99/).first()).toBeVisible();
  await expect(page.locator(RISK_SHAPE)).toHaveCount(0);
  expect(intercepted, "CHƯA RÕ cách tiêm tệp province-risk.json: atlas không tải tệp qua mạng").toBe(true);
});

test("keyboard list", async ({ page }) => {
  const external = await openAtlas(page);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T074: danh sách tỉnh dạng văn bản chưa có");

  const items = page.locator(PROVINCE_ITEM);
  await expect(items, "danh sách tỉnh phải có đủ 34 dòng").toHaveCount(PROVINCES.length);
  expect(await tabToProvince(page, "Hà Nội"), "Tab phải tới được dòng Hà Nội").toBe(true);

  const before = page.url();
  await page.keyboard.press("Enter");
  await expect
    .poll(async () => page.url() !== before || (await page.getByText(/Chưa có bàn trực/).count()) > 0, {
      message: "Enter trên một dòng tỉnh phải mở tỉnh đó",
      timeout: 5_000,
    })
    .toBe(true);
});

test("click opens desk", async ({ page }) => {
  const external = await openAtlas(page);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T074: danh sách tỉnh bấm được chưa có");

  const dakLak = page.locator(PROVINCE_ITEM).filter({ hasText: "Đắk Lắk" });
  await expect(dakLak, "danh sách phải có dòng Đắk Lắk").toHaveCount(1);
  await dakLak.click();
  await expect(page, "bấm Đắk Lắk phải mở bàn trực xã demo").toHaveURL(/\/$/);
});

test.describe("atlas with reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("reduced motion", async ({ page }) => {
    const external = await openAtlas(page);
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

    test.fail(true, "chờ F41 T074: atlas chưa có nên chưa kiểm được hiệu ứng vẽ nét");

    await expect(page.locator(PROVINCE_SHAPE), "phải có đủ 34 hình tỉnh").toHaveCount(PROVINCES.length);
    const running = await page.evaluate(() =>
      document.getAnimations().filter((animation) => {
        const target = (animation.effect as KeyframeEffect | null)?.target ?? null;
        return Boolean(target?.closest("svg"));
      }).length,
    );
    expect(running, "giảm chuyển động: atlas không được chạy hoạt ảnh vẽ nét").toBe(0);
    // GSAP vẽ nét bằng cách đổi strokeDashoffset mỗi khung hình; hai khung liền nhau phải đứng yên.
    const drawing = await page.evaluate(async () => {
      const paths = Array.from(document.querySelectorAll("[data-province]"));
      const read = () => paths.map((el) => getComputedStyle(el).strokeDashoffset);
      const before = read();
      await new Promise<void>((done) => requestAnimationFrame(() => requestAnimationFrame(() => done())));
      const after = read();
      return before.filter((value, i) => value !== after[i]).length;
    });
    expect(drawing, "giảm chuyển động: nét tỉnh phải hiện ngay, không bị cắt để vẽ dần").toBe(0);
  });
});

test("full province list keeps the heading and the collapse button in view", async ({ page }) => {
  await openAtlas(page);
  await page.getByRole("button", { name: /Xem cả 34 tỉnh/ }).click();
  await expect(page.locator(".zone-list button")).toHaveCount(PROVINCES.length);

  // Đi tới tỉnh cuối bằng bàn phím: danh sách cuộn bên trong, khung trang đứng yên.
  await page.locator(".zone-list button").last().focus();
  await expect(page.locator(".zone-list button").last()).toBeInViewport();
  expect(await page.locator(".home-page").evaluate((e) => e.scrollTop), "khung trang bị cuộn lệch").toBe(0);
  await expect(page.locator("#hero-title")).toBeInViewport();

  await page.getByRole("button", { name: "Thu gọn" }).click();
  await expect(page.getByRole("button", { name: /Xem cả 34 tỉnh/ })).toBeInViewport();
});
