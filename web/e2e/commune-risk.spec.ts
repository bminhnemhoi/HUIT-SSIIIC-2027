import { expect, test, type Page } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";
import { API, blockExternal } from "./helpers";

/**
 * Lớp nguy cơ theo xã trên bàn trực (F22 T005, T021), chặn mọi yêu cầu ra ngoài máy. Ca đầu dùng đúng dữ liệu máy chủ đang
 * phục vụ (máy chủ thật: `data/reference/commune_risk_static.json` ghép ranh giới xã; máy chủ giả: cùng dạng). Các ca sau
 * thay phản hồi của điểm đọc để dựng lớp đã tính, lớp quá hạn, lớp bị từ chối và lớp chỉ có tâm xã: những trạng thái này
 * không bật tắt được trên một máy chủ đang chạy.
 */
const HOA_THINH: [number, number] = [109.257, 12.8896];
const RISK_FILL = "commune-risk-fill";
const RISK_POINT = "commune-risk-point";

type Win = { __cuunanMap?: MLMap };

let apiUp = false;
test.beforeAll(async ({ request }) => {
  try {
    apiUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    apiUp = false;
  }
});
test.beforeEach(() => {
  test.skip(!apiUp, `Không với tới API ở ${API}; bỏ qua lớp nguy cơ.`);
});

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

/** Phần điều kiện: mọi điểm ảnh của lớp nguy cơ quanh Xã Hòa Thịnh, và các lớp theo thứ tự vẽ từ dưới lên. */
const layerIds = (page: Page) =>
  page.evaluate(() => (window as unknown as Required<Win>).__cuunanMap.getStyle().layers.map((l) => l.id));
const paint = (page: Page, layer: string, prop: string) =>
  page.evaluate(
    ([id, p]) => JSON.stringify((window as unknown as Required<Win>).__cuunanMap.getPaintProperty(id, p as never)),
    [layer, prop] as const,
  );

/** Bấm vào Xã Hòa Thịnh, ở chỗ không có sự vụ, đội hay nhóm nào nằm trên. */
async function clickHoaThinh(page: Page, layer = RISK_FILL): Promise<void> {
  await page.evaluate((c) => {
    (window as unknown as Required<Win>).__cuunanMap.jumpTo({ center: c, zoom: 12.5 });
  }, HOA_THINH);
  await mapReady(page);
  const at = await page.evaluate(
    ([c, id]) => {
      const m = (window as unknown as Required<Win>).__cuunanMap;
      const box = m.getCanvas().getBoundingClientRect();
      const mid = m.project(c as [number, number]);
      const above = ["inc-clusters", "inc-points", "inc-p1-tag", "inc-selected-dot", "inc-selected-tag", "teams"].filter((l) => m.getLayer(l));
      for (const [dx, dy] of [[0, 0], [10, 0], [0, 10], [60, 40], [-60, 40], [60, -40], [-60, -40], [0, 90], [90, 0]]) {
        const p: [number, number] = [mid.x + dx, mid.y + dy];
        const hit = m.queryRenderedFeatures(p, { layers: [id as string] }).some((f) => f.properties.commune_code === "22276");
        const near = m.queryRenderedFeatures([[p[0] - 4, p[1] - 4], [p[0] + 4, p[1] + 4]], { layers: above });
        if (hit && near.length === 0) return { x: box.left + p[0], y: box.top + p[1] };
      }
      return null;
    },
    [HOA_THINH, layer] as const,
  );
  expect(at, "Phải có chỗ trống trong Xã Hòa Thịnh để bấm").not.toBeNull();
  await page.mouse.click(at!.x, at!.y);
}

const popup = (page: Page) => page.locator(".maplibregl-popup").filter({ hasText: "Hòa Thịnh" });

async function openLegend(page: Page): Promise<void> {
  const button = page.getByRole("button", { name: "Chú giải" });
  if ((await button.getAttribute("aria-expanded")) !== "true") await button.click();
}
async function closeLegend(page: Page): Promise<void> {
  const button = page.getByRole("button", { name: "Chú giải" });
  if ((await button.getAttribute("aria-expanded")) === "true") await button.click();
}

interface RiskBody {
  type: "FeatureCollection";
  layer: Record<string, unknown>;
  features: { type: "Feature"; geometry: unknown; properties: Record<string, unknown> }[];
}

const box = (lon: number, lat: number, half: number) => ({
  type: "Polygon",
  coordinates: [[[lon - half, lat - half], [lon + half, lat - half], [lon + half, lat + half], [lon - half, lat + half], [lon - half, lat - half]]],
});
const LAYER = {
  status: "ok",
  version: "tong-hop-s1-mua-kiem-thu",
  kind: "da_tinh",
  source_label: "cached",
  source: "Bảng mưa do đội dựng để thử, không phải số đo",
  license: "CC-BY-4.0",
  attribution: "Số mưa do đội dựng để diễn tập, không phải số đo hay dự báo.",
  data_time: "2025-11-19T18:00:00+07:00",
  valid_from: "2025-11-19T18:00:00+07:00",
  valid_to: "2025-11-21T06:00:00+07:00",
  in_validity: true,
  geometry: "da_giac",
};
const HOA_THINH_PROPS = {
  commune_code: "22276",
  commune_name: "Xã Hòa Thịnh",
  old_names: ["Xã Hòa Thịnh, huyện Tây Hòa"],
  p: 0.55,
  p_kind: "xap_xi",
  e: 0.8,
  n: 3,
  raw: 1.76,
  score: 1,
  capped: true,
  no_data: false,
  band: "cao",
};
const computed = (over: { layer?: object; props?: object; geometry?: unknown } = {}): RiskBody => ({
  type: "FeatureCollection",
  layer: { ...LAYER, ...over.layer },
  features: [
    {
      type: "Feature",
      geometry: over.geometry ?? box(HOA_THINH[0], HOA_THINH[1], 0.035),
      properties: { ...HOA_THINH_PROPS, ...over.props },
    },
    {
      type: "Feature",
      geometry: box(109.05, 12.95, 0.03),
      properties: { commune_code: "22045", commune_name: "Phường Bình Kiến", old_names: [], no_data: true, n: 0, score: null, band: "chua_co_du_lieu" },
    },
  ],
});

/** Thay phản hồi của điểm đọc lớp nguy cơ; phần còn lại của API giữ nguyên. */
async function serveRisk(page: Page, body: unknown): Promise<void> {
  await page.route(`${API}/api/reference/commune-risk`, (route) =>
    route.fulfill({ status: 200, contentType: "application/geo+json", headers: { "Access-Control-Allow-Origin": "*" }, body: JSON.stringify(body) }),
  );
}

test("lop nguy co minh hoa: nam duoi su vu, chu giai that tha, bat tat khong ghi gi", async ({ page }) => {
  const external = await blockExternal(page);
  const writes: string[] = [];
  page.on("request", (r) => {
    if (r.url().startsWith(API) && !["GET", "HEAD", "OPTIONS"].includes(r.method())) writes.push(`${r.method()} ${r.url()}`);
  });
  await page.goto("/");
  await mapReady(page);

  await test.step("mac dinh bat, nam duoi vung ngap, doi va moi lop su vu", async () => {
    await expect.poll(async () => (await layerIds(page)).includes(RISK_FILL)).toBe(true);
    const ids = await layerIds(page);
    const risk = ids.map((id, i) => (id.startsWith("commune-risk") ? i : -1)).filter((i) => i >= 0);
    const above = ["flood-fill", "teams", "inc-clusters", "inc-points", "inc-selected-dot"].map((id) => ids.indexOf(id));
    expect(Math.min(...above)).toBeGreaterThan(-1);
    expect(Math.max(...risk)).toBeLessThan(Math.min(...above));
    // Dòng nguồn ở góc bản đồ nói ngay cả khi chưa mở chú giải.
    await expect(page.locator(".maplibregl-ctrl-attrib")).toContainText("Nguy cơ theo xã: minh họa, không phải dự báo");
  });

  await test.step("bam Xa Hoa Thinh: ten moi, ten cu, phien ban, thoi diem, cached; khong co chu an toan", async () => {
    await clickHoaThinh(page);
    const p = popup(page);
    await expect(p).toContainText("Xã Hòa Thịnh (cũ: xã Hòa Thịnh, huyện Tây Hòa)");
    await expect(p).toContainText("Mức minh họa");
    await expect(p).toContainText("cao (0,8)");
    await expect(p).toContainText("18:00 19/11/2025");
    await expect(p).toContainText("cached");
    await expect(p).toContainText(/minh-hoa-/);
    await expect(p).toContainText("không phải dự báo");
    await expect(p).not.toContainText(/an toàn/i);
  });

  await test.step("mot sac do cam, khong xanh la", async () => {
    const color = JSON.parse(await paint(page, RISK_FILL, "fill-color")) as string;
    expect(typeof color, "Mọi bậc dùng đúng một màu, chỉ khác độ đậm").toBe("string");
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
    expect(r).toBeGreaterThan(g);
    expect(g).toBeGreaterThan(b);
  });

  await test.step("chu giai va cong tac", async () => {
    await openLegend(page);
    const legend = page.locator("#desk-legend");
    await expect(legend).toContainText("Lớp nguy cơ minh họa · dữ liệu tổng hợp, không phải dự báo");
    await expect(legend).not.toContainText(/an toàn/i);
    const toggle = legend.getByRole("switch", { name: /^Nguy cơ theo xã/ });
    await expect(toggle).toHaveAttribute("aria-checked", "true");
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-checked", "false");
    await expect
      .poll(() => page.evaluate((id) => (window as unknown as Required<Win>).__cuunanMap.getLayoutProperty(id, "visibility"), RISK_FILL))
      .toBe("none");
    await expect(page.locator(".maplibregl-popup")).toHaveCount(0);
    await expect(page.locator(".maplibregl-ctrl-attrib")).not.toContainText("Nguy cơ theo xã");
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-checked", "true");
    await mapReady(page);
    await expect
      .poll(() => page.evaluate((id) => (window as unknown as Required<Win>).__cuunanMap.queryRenderedFeatures({ layers: [id] }).length, RISK_FILL))
      .toBeGreaterThan(0);
  });
  expect(writes, "Bật tắt lớp không được ghi gì lên máy chủ").toEqual([]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("lop da tinh: cua so chi tiet du thanh phan, p xap xi khong goi la xac suat", async ({ page }) => {
  const external = await blockExternal(page);
  await serveRisk(page, computed());
  await page.goto("/");
  await mapReady(page);
  await clickHoaThinh(page);
  const row = (label: string) => popup(page).locator("dt", { hasText: label }).locator("xpath=following-sibling::dd[1]");
  await expect(row("Điểm nguy cơ")).toHaveText("1 (cao)");
  await expect(row("Mưa so với ngưỡng (p)")).toHaveText("0,55, xấp xỉ");
  await expect(row("Phơi nhiễm (e)")).toHaveText("0,8");
  await expect(row("Sự vụ đang mở (n)")).toHaveText("3");
  await expect(row("Giá trị thô")).toHaveText("1,76, đã chạm trần 1");
  await expect(row("Phiên bản")).toHaveText("tong-hop-s1-mua-kiem-thu");
  await expect(row("Dữ liệu lúc")).toHaveText("18:00 19/11/2025");
  await expect(row("Nguồn")).toHaveText("lưu sẵn (cached)");
  await expect(popup(page)).toContainText("Số mưa do đội dựng để diễn tập, không phải số đo hay dự báo.");
  await expect(popup(page)).not.toContainText(/xác suất/i);
  await expect(popup(page)).not.toContainText("Chưa có tin báo");

  await test.step("xa chua co du lieu: vien xam dut, khong to", async () => {
    await page.evaluate(() => {
      (window as unknown as Required<Win>).__cuunanMap.jumpTo({ center: [109.05, 12.95], zoom: 11 });
    });
    await mapReady(page);
    const seen = await page.evaluate(() => {
      const m = (window as unknown as Required<Win>).__cuunanMap;
      const codes = (layer: string) => [...new Set(m.queryRenderedFeatures({ layers: [layer] }).map((f) => f.properties.commune_code))];
      return { dashed: codes("commune-risk-nodata"), solid: codes("commune-risk-line"), dash: m.getPaintProperty("commune-risk-nodata", "line-dasharray") };
    });
    expect(seen.dash).toBeTruthy();
    expect(seen.dashed).toEqual(["22045"]);
    expect(seen.solid).not.toContain("22045");
    // Bậc không có trong bảng độ đậm thì rơi về 0: xã chưa có dữ liệu không được tô.
    expect(JSON.parse(await paint(page, RISK_FILL, "fill-opacity"))).toEqual(["match", ["get", "band"], "thap", 0.08, "trung_binh", 0.22, "cao", 0.42, 0]);
    await openLegend(page);
    await expect(page.locator("#desk-legend").getByRole("list", { name: "Bậc nguy cơ" })).toContainText("chưa có dữ liệu");
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("o ONLINE lop van doc tu tep luu san: 0 yeu cau ra ngoai may, nhan cached", async ({ page }) => {
  const external = await blockExternal(page);
  await page.route(`${API}/health`, async (route) => {
    const res = await route.fetch();
    await route.fulfill({ response: res, json: { ...(await res.json()), mode: "ONLINE" } });
  });
  await serveRisk(page, computed());
  await page.goto("/");
  await mapReady(page);
  await expect(page.getByText("Trực tuyến", { exact: true }).first(), "Màn phải đang ở ONLINE").toBeVisible();
  await clickHoaThinh(page);
  await expect(popup(page)).toContainText("lưu sẵn (cached)");
  await expect(popup(page)).toContainText("Số mưa do đội dựng để diễn tập, không phải số đo hay dự báo.");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("xa chua co tin bao: khong co nghia la an toan", async ({ page }) => {
  await blockExternal(page);
  await serveRisk(page, computed({ props: { n: 0, raw: 0.44, score: 0.44, capped: false, band: "trung_binh" } }));
  await page.goto("/");
  await mapReady(page);
  await clickHoaThinh(page);
  await expect(popup(page).getByText("Chưa có tin báo — không có nghĩa là an toàn", { exact: true })).toBeVisible();
});

test("ngoai thoi han: lop mo di va noi ro thoi diem du lieu", async ({ page }) => {
  await blockExternal(page);
  await serveRisk(page, computed());
  await page.goto("/");
  await mapReady(page);
  await expect.poll(() => paint(page, RISK_FILL, "fill-opacity")).toContain('"cao",0.42');

  await page.unroute(`${API}/api/reference/commune-risk`);
  await serveRisk(page, computed({ layer: { in_validity: false } }));
  await page.reload();
  await mapReady(page);
  await expect.poll(() => paint(page, RISK_FILL, "fill-opacity"), { message: "Quá hạn thì độ đậm còn một nửa" }).toContain('"cao",0.21');
  await clickHoaThinh(page);
  await expect(popup(page)).toContainText(/ngoài thời hạn/i);
  await expect(popup(page)).toContainText("18:00 19/11/2025");
  await openLegend(page);
  await expect(page.locator("#desk-legend")).toContainText("Ngoài thời hạn, dữ liệu lúc 18:00 19/11/2025");
});

test("lop bi tu choi: ban truc noi ly do va van chay", async ({ page }) => {
  await blockExternal(page);
  await serveRisk(page, {
    type: "FeatureCollection",
    layer: { status: "tu_choi", reason_vi: "xã 22276: điểm 1,4 nằm ngoài [0, 1]", source_label: "cached" },
    features: [],
  });
  await page.goto("/");
  await mapReady(page);
  const line = "Lớp nguy cơ không dùng được: xã 22276: điểm 1,4 nằm ngoài [0, 1]";
  await expect(page.getByText(line).first()).toBeVisible();
  expect((await layerIds(page)).filter((id) => id.startsWith("commune-risk"))).toEqual([]);
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  await openLegend(page);
  await expect(page.locator("#desk-legend")).toContainText(line);
});

test("chua co ranh gioi xa: ve o tam xa va chu giai noi ro", async ({ page }) => {
  await blockExternal(page);
  // Lớp ngập vệ tinh của S1 phủ đúng tâm xã và nhận cú bấm trước; ca này chỉ kiểm vòng tròn ở tâm xã.
  await page.route("**/api/reference/flood-zones", (route) => route.fulfill({ json: { type: "FeatureCollection", features: [] } }));
  await serveRisk(
    page,
    computed({ layer: { geometry: "tam_xa" }, geometry: { type: "Point", coordinates: HOA_THINH } }),
  );
  await page.goto("/");
  await mapReady(page);
  await clickHoaThinh(page, RISK_POINT);
  await expect(popup(page)).toContainText("Xã Hòa Thịnh");
  // Vòng tròn chỉ vẽ cho xã có tâm, không vẽ ở đỉnh của xã có đa giác.
  await page.evaluate(() => {
    (window as unknown as Required<Win>).__cuunanMap.jumpTo({ center: [109.15, 12.92], zoom: 10 });
  });
  await mapReady(page);
  const polygons = await page.evaluate(
    () => (window as unknown as Required<Win>).__cuunanMap.queryRenderedFeatures({ layers: ["commune-risk-nodata"] }).length,
  );
  expect(polygons, "Xã có đa giác phải nằm trong khung nhìn thì phép so dưới mới có nghĩa").toBeGreaterThan(0);
  const codes = await page.evaluate(
    (id) => (window as unknown as Required<Win>).__cuunanMap.queryRenderedFeatures({ layers: [id] }).map((f) => f.properties.commune_code),
    RISK_POINT,
  );
  expect([...new Set(codes)]).toEqual(["22276"]);
  await openLegend(page);
  await expect(page.locator("#desk-legend")).toContainText("Vị trí theo tâm xã");
  await closeLegend(page);
});
