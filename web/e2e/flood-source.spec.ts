import { expect, test } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";
import { API, blockExternal } from "./helpers";

/**
 * Nguồn của lớp vùng ngập theo từng vùng (F12 T058, AC-F12-16). Lớp quan trắc EMSR848 chưa có trong repo (F10 T030), nên ca này
 * thay phản hồi bằng hai vùng cùng dạng: một vùng tổng hợp như bản demo, một vùng mang nguồn Copernicus.
 */
type Win = { __cuunanMap?: MLMap };
const zone = (zone_id: string, source: string, lon: number) => ({
  type: "Feature",
  properties: { zone_id, source, depth_class: "1_2m" },
  geometry: {
    type: "Polygon",
    coordinates: [[[lon, 12.8], [lon + 0.1, 12.8], [lon + 0.1, 12.9], [lon, 12.9], [lon, 12.8]]],
  },
});
const SYNTHETIC = zone("z-1", "minh_hoa_tong_hop", 108.9);
const REAL = zone("z-2", "copernicus_emsr848", 109.05);

let apiUp = false;
test.beforeAll(async ({ request }) => {
  try {
    apiUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    apiUp = false;
  }
});

for (const { name, zones, legend } of [
  { name: "chi co vung tong hop", zones: [SYNTHETIC], legend: "dữ liệu tổng hợp" },
  { name: "co ca vung quan trac", zones: [SYNTHETIC, REAL], legend: "dữ liệu tổng hợp và Copernicus EMSR848" },
]) {
  test(`nguon lop ngap ghi theo tung vung: ${name}`, async ({ page }) => {
    test.skip(!apiUp, `Không với tới API ở ${API}; bỏ qua nguồn vùng ngập.`);
    await blockExternal(page);
    await page.route(`${API}/api/reference/flood-zones`, (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        headers: { "Access-Control-Allow-Origin": "*" },
        body: JSON.stringify({ type: "FeatureCollection", features: zones }),
      }),
    );
    await page.goto("/");
    // Khung nhìn mặc định theo sự vụ đang mở, có thể để vùng thử nằm ngoài mép: đưa bản đồ tới hai vùng này.
    await page.waitForFunction(() => (window as unknown as Win).__cuunanMap?.loaded(), undefined, { timeout: 45_000 });
    await page.evaluate(() => (window as unknown as Win).__cuunanMap!.jumpTo({ center: [109.02, 12.85], zoom: 11 }));
    await expect
      .poll(
        () =>
          page.evaluate(() => {
            const m = (window as unknown as Win).__cuunanMap;
            return m !== undefined && m.loaded() && m.areTilesLoaded() && !m.isMoving() && m.queryRenderedFeatures({ layers: ["flood-fill"] }).length > 0;
          }),
        { timeout: 45_000 },
      )
      .toBe(true);
    await expect(page.locator(".maplibregl-ctrl-attrib")).toContainText(`Ngập: ${legend}`);
    await page.getByRole("button", { name: "Chú giải" }).click();
    await expect(page.locator("#desk-legend")).toContainText(`Nguồn: ${legend}.`);
    await page.getByRole("button", { name: "Chú giải" }).click();

    for (const z of zones) {
      const [[[lon, lat]]] = z.geometry.coordinates;
      const p = await page.evaluate((c) => {
        const m = (window as unknown as Required<Win>).__cuunanMap;
        m.jumpTo({ center: c, zoom: 12 });
        const b = m.getCanvas().getBoundingClientRect();
        const q = m.project(c);
        return { x: b.left + q.x, y: b.top + q.y };
      }, [lon + 0.03, lat + 0.03] as [number, number]);
      await expect
        .poll(() => page.evaluate(() => { const m = (window as unknown as Required<Win>).__cuunanMap; return m.loaded() && !m.isMoving(); }))
        .toBe(true);
      await page.mouse.move(p.x - 6, p.y);
      await page.mouse.move(p.x, p.y);
      const want = z === REAL ? "Copernicus EMSR848" : "dữ liệu tổng hợp";
      await expect(page.locator(".maplibregl-popup")).toHaveText(`Vùng ngập · sâu 1–2 m · ${want}`);
    }
  });
}
