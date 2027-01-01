import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";
import type { DispatchPlan } from "../src/lib/api/types";
import { mockReset } from "./fixtures/console";
import { BEND, INCIDENTS, PLAN, ROUTES, TEAMS } from "./fixtures/plan-routes";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Tuyến của phương án và vùng chặn đường (F23 T023, T026, T027; AC-F23-11, AC-F23-12). Chạy được với máy chủ giả và máy chủ
 * thật, chặn mọi yêu cầu ra ngoài.
 *
 * Bộ định tuyến không cài trên máy kiểm thử nên phương án và tuyến ở ca đầu là GIẢ LẬP: thay phản hồi của hai điểm đọc bằng đúng
 * dạng `contracts/routing-api.md` mục 5. Vùng chặn thì vẽ, lưu và gỡ thật qua API. Trên máy chủ thật, phương án và cờ "nên đề
 * xuất lại" cũng là thật; máy chủ giả không lập phương án nên cờ đó được bật sau khi thấy yêu cầu lưu.
 */
type Win = { __cuunanMap?: MLMap };
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const STALE = "Lớp chặn đường đã đổi sau khi lập phương án, nên đề xuất lại.";

let apiUp = false;
let mock = false;
test.beforeAll(async ({ request }) => {
  try {
    apiUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
    mock = (await request.get(`${API}/__mock`, { timeout: 3000 })).ok();
  } catch {
    apiUp = false;
  }
});
test.beforeEach(async ({ request }) => {
  test.skip(!apiUp, `Không với tới API ở ${API}; bỏ qua tuyến và vùng chặn.`);
  if (mock) return mockReset(request);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
  // Làm mới dữ liệu demo không gỡ vùng chặn do người vẽ: gỡ hết để mỗi ca bắt đầu như nhau.
  for (const id of await drawnIds(request)) {
    await request.delete(`${API}/api/closures/${id}`, { headers: CHI_HUY, data: { reason: "Dọn sau kiểm thử" } });
  }
});

async function drawnIds(request: APIRequestContext): Promise<string[]> {
  const body = (await (await request.get(`${API}/api/reference/closures`)).json()) as {
    features: { properties: { closure_id: string; kind: string } }[];
  };
  return body.features.filter((f) => f.properties.kind === "nguoi_ve").map((f) => f.properties.closure_id);
}
const snapshotOf = async (request: APIRequestContext) =>
  ((await (await request.get(`${API}/api/reference/closures`)).json()) as { closures_snapshot: string }).closures_snapshot;

async function become(page: Page, role: string): Promise<void> {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: `e2e-${role}` }),
  );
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

/** Mã sự vụ của các nét đang vẽ ở một lớp. */
const idsIn = (page: Page, layer: string) =>
  page.evaluate(
    (id) => [
      ...new Set((window as unknown as Required<Win>).__cuunanMap.queryRenderedFeatures({ layers: [id] }).map((f) => String(f.properties.id))),
    ].sort(),
    layer,
  );

async function fulfil(page: Page, path: string, body: unknown | (() => unknown)): Promise<void> {
  await page.route(`${API}${path}`, (route) =>
    route.request().method() === "GET"
      ? route.fulfill({ status: 200, contentType: "application/json", headers: CORS, body: JSON.stringify(typeof body === "function" ? (body as () => unknown)() : body) })
      : route.fallback(),
  );
}

test("tuyen cua phuong an: duong bo net lien, ca no net dut, uoc luong co co, kem nguon va phien ban lop chan", async ({ page }) => {
  const external = await blockExternal(page);
  await become(page, "chi_huy");
  await fulfil(page, "/api/incidents", INCIDENTS);
  await fulfil(page, "/api/teams", TEAMS);
  await fulfil(page, "/api/dispatch/plans", [PLAN]);
  await fulfil(page, "/api/dispatch/plan-e2e/routes", ROUTES);
  await page.goto("/dieu-dong");
  await mapReady(page);

  await test.step("moi lenh mot net theo nguon tuyen", async () => {
    await expect.poll(() => idsIn(page, "routes-road")).toEqual(["inc-xe"]);
    await expect.poll(() => idsIn(page, "routes-boat")).toEqual(["inc-ca-no", "inc-uoc"]);
    // Chấm: đường bộ phải ước lượng, và chặng cuối từ mép vùng ngập của đội xe.
    await expect.poll(() => idsIn(page, "routes")).toEqual(["inc-uoc", "inc-xe"]);
    await expect.poll(() => idsIn(page, "routes-cross")).toEqual(["inc-uoc"]);
    const dash = await page.evaluate(() => {
      const m = (window as unknown as Required<Win>).__cuunanMap;
      return ["routes-road", "routes-boat", "routes"].map((id) => m.getPaintProperty(id, "line-dasharray") ?? null);
    });
    expect(dash[0], "Đường bộ tránh ngập phải là nét liền").toBeNull();
    expect(dash[1]).not.toBeNull();
    expect(dash[2]).not.toEqual(dash[1]);
  });

  await test.step("duong bo di theo hinh hoc cua may chu, khong phai duong thang", async () => {
    const hit = await page.evaluate((c) => {
      const m = (window as unknown as Required<Win>).__cuunanMap;
      const p = m.project(c);
      return m.queryRenderedFeatures([[p.x - 4, p.y - 4], [p.x + 4, p.y + 4]], { layers: ["routes-road"] }).length;
    }, BEND);
    expect(hit).toBeGreaterThan(0);
  });

  await test.step("to lenh noi nguon tuyen, chang duong thuy, co cat vung chan va phien ban", async () => {
    const key = page.getByRole("region", { name: "Tuyến trên bản đồ" });
    await expect(key).toContainText("Đường bộ, tránh vùng chặn");
    await expect(key).toContainText("Ca nô, đường thẳng trên mặt nước");
    await expect(key).toContainText("Ước lượng đường chim bay");
    await expect(key).toContainText("Đường thẳng cắt vùng ngập hoặc vùng chặn, kiểm với đội");
    await expect(key).toContainText("lop-chan-S1@3f9a0c1d2e4b");
    const orders = page.getByRole("list", { name: "Các lệnh phân công đề xuất" }).getByRole("listitem");
    await expect(orders.filter({ hasText: "Xã Hòa Mỹ" })).toContainText("chặng cuối phải đi đường thủy");
    await expect(orders.filter({ hasText: "Phường Tuy Hòa" })).toContainText("Ca nô theo mặt nước");
    await expect(orders.filter({ hasText: "Xã Phú Hòa" })).toContainText("Ước lượng, chưa tránh vùng ngập");
    // AC-F23-08: lệnh tới điểm ước lượng phải nói rõ, để đội hỏi lại đường trước khi đi.
    await expect(orders.filter({ hasText: "Xã Hòa Mỹ" })).toContainText("Vị trí: cấp thôn/tổ (ước lượng), chưa phải điểm chính xác");
    await expect(page.getByText(STALE)).toHaveCount(0);
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

/** Một phương án đang chờ duyệt. Máy chủ thật: lập thật. Máy chủ giả: phương án giả, cờ bật khi có yêu cầu đổi lớp chặn. */
async function pendingPlan(page: Page, request: APIRequestContext): Promise<void> {
  if (!mock) {
    await postMessage(request, { text: "Cứu với, nước lên tới mái, 4 người kẹt", location: { lat: 13.05, lon: 109.2, accuracy_m: 10 } });
    const res = await request.post(`${API}/api/dispatch/propose`, { headers: CHI_HUY });
    expect(res.ok(), await res.text()).toBeTruthy();
    expect(((await res.json()) as DispatchPlan).status).toBe("DE_XUAT");
    return;
  }
  let changed = false;
  page.on("request", (r) => {
    if (r.url().startsWith(`${API}/api/closures`) && ["POST", "DELETE"].includes(r.method())) changed = true;
  });
  await fulfil(page, "/api/dispatch/plans", () => [{ ...PLAN, closures_changed: changed }]);
}

/** Bấm lên bản đồ ở một tọa độ. */
async function clickAt(page: Page, lngLat: [number, number]): Promise<void> {
  const p = await page.evaluate((c) => {
    const m = (window as unknown as Required<Win>).__cuunanMap;
    const b = m.getCanvas().getBoundingClientRect();
    const q = m.project(c);
    return { x: b.left + q.x, y: b.top + q.y };
  }, lngLat);
  await page.mouse.click(p.x, p.y);
}

test("ve vung chan tu lien ket: bat buoc ly do, phien ban moi, phuong an cho duyet nen de xuat lai, go duoc", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "truc_xa");
  await pendingPlan(page, request);
  const before = await snapshotOf(request);
  const posted: { polygon: [number, number][]; reason: string }[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url() === `${API}/api/closures`) posted.push(r.postDataJSON());
  });

  await page.goto("/?ve=chan&lat=13.05&lng=109.2");
  await mapReady(page);
  const save = page.getByRole("button", { name: "Lưu vùng chặn" });

  await test.step("lien ket mo san cong cu va dua ban do toi diem duoc bao", async () => {
    await expect(page.getByRole("heading", { name: "Vùng chặn đường" })).toBeVisible();
    await expect(page.getByText("Điểm được báo")).toBeVisible();
    const c = await page.evaluate(() => (window as unknown as Required<Win>).__cuunanMap.getCenter().toArray());
    expect(Math.hypot(c[0] - 109.2, c[1] - 13.05)).toBeLessThan(0.002);
    // Phiếu sự vụ thu lại để có chỗ vẽ.
    await expect(page.getByRole("complementary", { name: /^Phiếu sự vụ/ })).toBeHidden();
  });

  await test.step("dat dinh, hoan tac, dong vong, keo dinh; bam ban do khong chon su vu", async () => {
    for (const c of [[109.19, 13.045], [109.21, 13.045], [109.21, 13.055]] as [number, number][]) await clickAt(page, c);
    await expect(page.getByRole("button", { name: /^Đỉnh \d/ })).toHaveCount(3);
    await clickAt(page, [109.195, 13.048]);
    await expect(page.getByRole("button", { name: /^Đỉnh \d/ })).toHaveCount(4);
    await page.getByRole("button", { name: "Hoàn tác" }).click();
    await expect(page.getByRole("button", { name: /^Đỉnh \d/ })).toHaveCount(3);
    await clickAt(page, [109.19, 13.055]);
    await page.getByRole("button", { name: "Đóng vòng", exact: true }).click();
    await expect(page.getByRole("region", { name: "Vẽ vùng" }).getByRole("status")).toContainText("km², 4 đỉnh");
    const vertex = await page.getByRole("button", { name: /^Đỉnh 3 / }).boundingBox();
    await page.mouse.move(vertex!.x + vertex!.width / 2, vertex!.y + vertex!.height / 2);
    await page.mouse.down();
    await page.mouse.move(vertex!.x + vertex!.width / 2 + 30, vertex!.y + vertex!.height / 2 - 20, { steps: 6 });
    await page.mouse.up();
    await expect(page.getByRole("button", { name: /^Đỉnh \d/ })).toHaveCount(4);
  });

  await test.step("thieu ly do thi khong luu duoc", async () => {
    await expect(save).toBeDisabled();
    await page.getByLabel("Lý do chặn đường").fill("  ");
    await expect(save).toBeDisabled();
    expect(posted).toEqual([]);
    await page.getByLabel("Lý do chặn đường").fill("Đội báo cầu tràn ngập sâu, xe không qua được");
    await save.click();
    await expect(page.getByText("Đã lưu vùng chặn đường.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Hoàn tác" }), "Không dựng lại được vùng vừa lưu").toBeDisabled();
  });

  await test.step("may chu nhan da giac khep kin co dinh vua keo, lop chan co phien ban moi", async () => {
    expect(posted).toHaveLength(1);
    const [{ polygon, reason }] = posted;
    expect(polygon).toHaveLength(5);
    expect(polygon[4]).toEqual(polygon[0]);
    expect(polygon[2][0], "Đỉnh 3 đã được kéo sang phải").toBeGreaterThan(109.2103);
    expect(polygon[2][1], "Đỉnh 3 đã được kéo lên trên").toBeGreaterThan(13.0553);
    expect(reason).toBe("Đội báo cầu tràn ngập sâu, xe không qua được");
    expect(await drawnIds(request)).toHaveLength(1);
    const after = await snapshotOf(request);
    expect(after).not.toBe(before);
    await expect(page.getByText(after, { exact: true })).toBeVisible();
    await expect
      .poll(() => page.evaluate(() => (window as unknown as Required<Win>).__cuunanMap.queryRenderedFeatures({ layers: ["closures-fill"] }).length))
      .toBeGreaterThan(0);
    if (!mock) {
      const rows = (await (await request.get(`${API}/api/ledger?limit=5000`, { headers: CHI_HUY })).json()) as { action: string; payload: unknown }[];
      const added = rows.filter((r) => r.action === "CLOSURE:THEM");
      expect(added).toHaveLength(1);
      expect(JSON.stringify(added[0].payload)).not.toContain("cầu tràn");
    }
  });

  await test.step("bao nen de xuat lai o ban truc va o man Dieu dong", async () => {
    await expect(page.getByText("1 phương án đang chờ duyệt lập trước khi lớp chặn đường đổi, nên đề xuất lại.").first()).toBeVisible();
    await page.getByRole("link", { name: "Mở Điều động" }).click();
    await expect(page.getByRole("list", { name: "Lớp chặn đường" })).toContainText(STALE);
  });

  await test.step("go vung chan cung phai co ly do", async () => {
    await page.goto("/?ve=chan");
    const list = page.getByRole("list", { name: "Vùng chặn do người vẽ" });
    await expect(list.getByRole("listitem")).toHaveCount(1);
    await list.getByRole("button", { name: /^Gỡ / }).click();
    const remove = list.getByRole("button", { name: "Gỡ vùng chặn này" });
    await expect(remove).toBeDisabled();
    await list.getByLabel("Lý do gỡ").fill("Nước đã rút, xe qua được");
    await remove.click();
    await expect(page.getByText("Đã gỡ vùng chặn đường.")).toBeVisible();
    await expect(page.getByText("Chưa có vùng nào do người vẽ.")).toBeVisible();
    expect(await drawnIds(request)).toEqual([]);
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khong dung chuot van ve duoc vung chan: go toa do", async ({ page, request }) => {
  await blockExternal(page);
  await become(page, "chi_huy");
  await page.goto("/");
  await mapReady(page);
  await page.getByRole("button", { name: "Vẽ vùng chặn đường" }).click();
  await expect(page.getByText("Điểm được báo")).toHaveCount(0);
  await page.getByRole("button", { name: "Nhập bằng tọa độ" }).click();
  const add = page.getByRole("textbox", { name: "Thêm đỉnh" });
  await add.fill("không phải tọa độ");
  await add.press("Enter");
  await expect(page.getByRole("alert").filter({ hasText: "Gõ vĩ độ rồi kinh độ" })).toBeVisible();
  for (const c of ["13,03 109,18", "13,03 109,2", "13,05 109,2", "13,05 109,18"]) {
    await add.fill(c);
    await add.press("Enter");
  }
  await page.getByRole("button", { name: "Đóng vòng", exact: true }).press("Enter");
  await page.getByLabel("Lý do chặn đường").fill("Sạt lở chắn ngang đường");
  await page.getByRole("button", { name: "Lưu vùng chặn" }).press("Enter");
  await expect(page.getByText("Đã lưu vùng chặn đường.")).toBeVisible();
  expect(await drawnIds(request)).toHaveLength(1);
});

test("vai khong duoc ve thi chi xem, ban do khong nhan dinh", async ({ page }) => {
  await blockExternal(page);
  await become(page, "quan_tri");
  await page.goto("/?ve=chan&lat=13.05&lng=109.2");
  await mapReady(page);
  await expect(page.getByText("Chỉ cán bộ trực xã và người chỉ huy vẽ được vùng chặn đường.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Vẽ vùng chặn đường" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Lưu vùng chặn" })).toHaveCount(0);
  await clickAt(page, [109.21, 13.055]);
  await expect(page.getByRole("button", { name: /^Đỉnh \d/ })).toHaveCount(0);
});
