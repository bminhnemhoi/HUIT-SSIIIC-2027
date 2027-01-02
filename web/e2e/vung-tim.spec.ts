import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";
import { makeIncident, mockEmit, mockReset } from "./fixtures/console";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Nên tìm ở đâu trước (F08 T048, AC-F08-34). Chạy được với cả máy chủ giả lẫn máy chủ thật: máy chủ thật nhận một tin chỉ
 * nêu tên xã cũ, máy chủ giả nhận thẳng một sự vụ có vị trí cấp xã. Lời trên màn hình so với đúng phản hồi của máy chủ.
 */
type Win = { __cuunanMap?: MLMap };
interface Area {
  available: boolean;
  why_not_vi: string | null;
  note_vi: string;
  ask_vi: string;
  first_km2: number;
  next_km2: number;
  places: { name_vi: string; plus_code: string; lat: number; lon: number; houses: number; share: number }[];
}

let mock = false;
let apiUp = false;
test.beforeAll(async ({ request }) => {
  try {
    apiUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
    mock = (await request.get(`${API}/__mock`, { timeout: 3000 })).ok();
  } catch {
    apiUp = false;
  }
});
test.beforeEach(() => {
  test.skip(!apiUp, `Không với tới API ở ${API}; bỏ qua vùng nên tìm trước.`);
});

async function newCase(request: APIRequestContext): Promise<string> {
  if (!mock) {
    const text = "Nhà tôi ở xã Hòa Thịnh, huyện Tây Hòa, nước lên tới mái, 4 người kẹt trên gác";
    return (await postMessage(request, { text })).incident_id;
  }
  await mockReset(request);
  const inc = makeIncident("inc-vung-tim", "TIM01", {
    location: { ...makeIncident("x", "x").location, lat: 12.8896, lon: 109.257, resolution: "xa", commune_code: "22276", uncertainty_m: 5000 },
  });
  await mockEmit(request, "incident.upserted", inc);
  return inc.incident_id;
}

async function mapReady(page: Page): Promise<void> {
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = (window as unknown as Win).__cuunanMap;
          return m !== undefined && m.isStyleLoaded() && m.areTilesLoaded() && m.loaded() && !m.isMoving();
        }),
      { timeout: 45_000, message: "Chờ bản đồ tải xong" },
    )
    .toBe(true);
}

const drawn = (page: Page, layer: string) =>
  page.evaluate((id) => {
    const m = (window as unknown as Required<Win>).__cuunanMap;
    return m.getLayer(id) ? m.queryRenderedFeatures({ layers: [id] }).map((f) => f.properties) : [];
  }, layer);

test("su vu chi biet xa: ban do ve hai phan khac nhau, nguyen van cau gioi han, tat duoc", async ({ page, request }) => {
  const external = await blockExternal(page);
  const id = await newCase(request);
  const area = (await (await request.get(`${API}/api/incidents/${id}/search-area`)).json()) as Area;
  expect(area.available, "Ca kiểm thử cần một sự vụ có vùng nên tìm trước").toBe(true);

  await page.goto(`/?id=${id}`);
  await mapReady(page);
  const block = page.getByRole("region", { name: "Nên tìm ở đâu trước" });

  await test.step("phieu su vu: nguyen van cau gioi han, nguon so nha, danh sach noi nen tim", async () => {
    await expect(block.getByText(area.note_vi, { exact: true })).toBeVisible();
    await expect(block.getByText(area.ask_vi, { exact: true })).toBeVisible();
    await expect(block).toContainText("Microsoft Building Footprints");
    const items = block.getByRole("list", { name: "Nơi nên tìm trước" }).getByRole("listitem");
    await expect(items).toHaveCount(area.places.length);
    for (const [i, p] of area.places.entries()) {
      await expect(items.nth(i)).toContainText(p.name_vi);
      await expect(items.nth(i)).toContainText(p.plus_code);
    }
    // `share` không phải xác suất đã kiểm: không được hiện thành phần trăm.
    await expect(block).not.toContainText("%");
    await expect(block).not.toContainText(/xác suất/i);
  });

  await test.step("ban do: hai phan khac do dam, so thu tu trung danh sach, duoi doi va su vu", async () => {
    await expect.poll(async () => (await drawn(page, "search-first")).length).toBeGreaterThan(0);
    await expect.poll(async () => (await drawn(page, "search-next")).length).toBeGreaterThan(0);
    const look = await page.evaluate(() => {
      const m = (window as unknown as Required<Win>).__cuunanMap;
      const ids = m.getStyle().layers.map((l) => l.id);
      return {
        first: Number(m.getPaintProperty("search-first", "fill-opacity")),
        next: Number(m.getPaintProperty("search-next", "fill-opacity")),
        order: ["search-next", "search-first", "areas-line", "search-places", "teams", "inc-points"].map((l) => ids.indexOf(l)),
      };
    });
    expect(look.first, "Phần tìm trước phải đậm hơn hẳn phần tìm tiếp").toBeGreaterThanOrEqual(look.next * 2);
    expect(look.next).toBeGreaterThan(0.1);
    expect(look.order).toEqual([...look.order].sort((a, b) => a - b));
    expect(Math.min(...look.order)).toBeGreaterThan(-1);
    // Mỗi phần chỉ chứa đúng ô của mình.
    expect(new Set((await drawn(page, "search-first")).map((p) => p?.part))).toEqual(new Set(["tim_truoc"]));
    expect(new Set((await drawn(page, "search-next")).map((p) => p?.part))).toEqual(new Set(["tim_tiep"]));
    const numbers = (await drawn(page, "search-places")).map((p) => Number(p?.n));
    expect(numbers).toContain(1);
    expect(Math.max(...numbers)).toBeLessThanOrEqual(area.places.length);
    await expect(page.locator(".maplibregl-ctrl-attrib")).toContainText("Microsoft Building Footprints");
  });

  await test.step("tat lop: ban do sach, phieu van con loi", async () => {
    await page.getByRole("button", { name: "Chú giải" }).click();
    const toggle = page.locator("#desk-legend").getByRole("switch", { name: /^Vùng nên tìm trước/ });
    await expect(toggle).toHaveAttribute("aria-checked", "true");
    await toggle.click();
    await expect.poll(async () => (await drawn(page, "search-first")).length + (await drawn(page, "search-places")).length).toBe(0);
    await expect(block.getByText(area.note_vi, { exact: true })).toBeVisible();
    await toggle.click();
    await expect.poll(async () => (await drawn(page, "search-first")).length).toBeGreaterThan(0);
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("su vu da co toa do: khong ve vung nao va khong hoi may chu", async ({ page, request }) => {
  await blockExternal(page);
  test.info().annotations.push({ type: "du-lieu", description: mock ? "máy chủ giả" : "máy chủ thật" });
  let id = "inc-toa-do";
  if (mock) {
    await mockReset(request);
    await mockEmit(request, "incident.upserted", makeIncident(id, "TOADO", { location: { ...makeIncident("x", "x").location, resolution: "toa_do", commune_code: "22276" } }));
  } else {
    id = (await postMessage(request, { text: "ghim 12.8896, 109.2570 cuu voi, 3 nguoi tren mai" })).incident_id;
  }
  const asked: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes(`${id}/search-area`)) asked.push(r.url());
  });
  await page.goto(`/?id=${id}`);
  await mapReady(page);
  await expect(page.getByRole("complementary", { name: /^Phiếu sự vụ/ })).toBeVisible();
  await expect(page.getByRole("region", { name: "Nên tìm ở đâu trước" })).toHaveCount(0);
  expect(await page.evaluate(() => (window as unknown as Required<Win>).__cuunanMap.getLayer("search-first") === undefined)).toBe(true);
  expect(asked).toEqual([]);
});
