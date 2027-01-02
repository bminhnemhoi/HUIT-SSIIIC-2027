import { expect, test, type Page } from "@playwright/test";
import { E2E_MAP_KEY } from "../src/lib/test-hook";

/**
 * Sa bàn 3D trên bàn trực (#41). Các ca này chặn những lỗi mà kiểm thử đơn vị không thấy được vì chúng nằm ở chỗ
 * MapLibre, React và hai bảng bên gặp nhau: `map.setPadding` chạy `jumpTo` nên LUÔN dừng hoạt cảnh đang chạy, và
 * effect "đưa sự vụ đang chọn vào khung nhìn" cũng gọi `easeTo`. Hễ bị cắt, camera dừng ở góc nhìn phẳng (pitch ≈ 0)
 * dù sa bàn đã mở. Cần máy chủ có móc kiểm thử bản đồ (NEXT_PUBLIC_E2E=1, playwright.config.ts đã đặt cho `pnpm dev`)
 * và backend; thiếu một trong hai thì bỏ qua như kiểm thử khói.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const SANDBOX_PITCH = 55;
const SANDBOX_BEARING = -18;

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    backendUp = (await request.get(`${API}/health`, { timeout: 3000 })).ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
});

type Camera = { pitch: number; bearing: number; zoom: number; maxZoom: number; rotate: boolean };

async function openDesk(page: Page, request: import("@playwright/test").APIRequestContext) {
  // Một tin TỔNG HỢP để luôn có sự vụ có tọa độ (không phụ thuộc dữ liệu đang có trong backend).
  const posted = await request.post(`${API}/api/messages`, {
    data: { text: "Kiểm thử sa bàn: nước lên tới mái, 3 người kẹt trên nóc nhà ở thôn 2 xã Hòa Thịnh" },
  });
  expect(posted.ok()).toBeTruthy();
  await page.goto("/");
  await page.locator("canvas.maplibregl-canvas").waitFor();
  const hooked = await page
    .waitForFunction((key) => Boolean((window as unknown as Record<string, unknown>)[key]), E2E_MAP_KEY, { timeout: 15_000 })
    .then(() => true)
    .catch(() => false);
  test.skip(!hooked, "Máy chủ không bật móc kiểm thử bản đồ (NEXT_PUBLIC_E2E=1); bỏ qua.");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").first()).toBeVisible();
  // Phiếu của sự vụ đứng đầu hàng đợi tự mở; nút sa bàn chỉ bật khi sự vụ đó có tọa độ.
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toBeVisible();
}

const camera = (page: Page): Promise<Camera> =>
  page.evaluate((key) => {
    const m = (window as unknown as Record<string, any>)[key]; // eslint-disable-line @typescript-eslint/no-explicit-any
    return { pitch: m.getPitch(), bearing: m.getBearing(), zoom: m.getZoom(), maxZoom: m.getMaxZoom(), rotate: m.dragRotate.isEnabled() };
  }, E2E_MAP_KEY);

/** Hai bảng bên thu lại khi sa bàn mở: ẩn hẳn (display: none) hoặc `inert`, đều không nhận tab và không vào cây trợ năng. */
const isInert = (page: Page) =>
  page.getByRole("listbox", { name: "Danh sách sự vụ", includeHidden: true }).evaluate((el) => Boolean(el.closest("[inert]")) || el.getClientRects().length === 0);

/** Mã phiếu của sự vụ đang mở ở bảng phải (nhãn «Phiếu sự vụ XXXXXX»). */
const selectedTicket = (page: Page) =>
  page.locator("aside[aria-label^='Phiếu sự vụ']").first().getAttribute("aria-label");

/** Chờ camera đạt góc nhìn mong muốn (chuyến bay 600 ms) thay vì ngủ cố định, và dừng hẳn: đủ nghiêng rồi vẫn còn phóng. */
async function expectTilted(page: Page) {
  await expect.poll(async () => (await camera(page)).pitch, { timeout: 8000 }).toBeGreaterThan(SANDBOX_PITCH - 3);
  await page.waitForFunction((key) => !(window as unknown as Record<string, { isMoving(): boolean }>)[key].isMoving(), E2E_MAP_KEY);
  const c = await camera(page);
  expect(c.pitch).toBeLessThan(SANDBOX_PITCH + 3);
  expect(c.bearing).toBeCloseTo(SANDBOX_BEARING, -1);
  expect(c.rotate).toBe(true);
}

async function expectFlat(page: Page, maxZoom: number) {
  await expect.poll(async () => (await camera(page)).pitch, { timeout: 8000 }).toBeLessThan(3);
  const c = await camera(page);
  expect(Math.abs(c.bearing)).toBeLessThan(3);
  await expect.poll(async () => (await camera(page)).rotate, { timeout: 4000 }).toBe(false);
  expect(c.maxZoom).toBe(maxZoom);
}

test("Nút «Mở sa bàn 3D» bay camera tới góc nghiêng và Esc trả về như cũ", async ({ page, request }) => {
  await openDesk(page, request);
  const before = await camera(page);
  expect(before.pitch).toBeLessThan(3);
  expect(await isInert(page)).toBe(false);

  const button = page.getByRole("button", { name: /^Mở sa bàn 3D/ });
  await expect(button).toBeEnabled();
  await button.click();
  await expect(page.getByRole("region", { name: "Sa bàn 3D" })).toBeVisible();
  // Chuyến bay không bị cắt khi hai bảng bên thu lại.
  await expectTilted(page);
  await expect.poll(() => isInert(page)).toBe(true);
  await expect(page.getByRole("button", { name: /Mở rộng|Thu lại/ })).toHaveCount(0);
  await page.screenshot({ path: "test-results/sa-ban-3d-mo.png" });

  // Phím tắt của bàn trực không được tác động lên hai bảng bên đang thu lại: M lặng lẽ đổi trạng thái "mở rộng" bị ẩn
  // (sau Esc hai bảng không hiện lại), J/K đổi sự vụ đang chọn, G bật chế độ ghim.
  const label = await selectedTicket(page);
  await page.keyboard.press("m");
  await page.keyboard.press("j");
  await page.keyboard.press("g");

  await page.keyboard.press("Escape");
  await expect(page.getByRole("region", { name: "Sa bàn 3D" })).toHaveCount(0);
  // Đóng: camera về phẳng, KHÔNG kẹt giữa chừng vì trần thu phóng hay hai bảng bên trả lại quá sớm.
  await expectFlat(page, before.maxZoom);
  await expect.poll(() => isInert(page)).toBe(false);
  await expect(page.getByRole("button", { name: "Mở rộng" })).toBeVisible();
  expect(await selectedTicket(page)).toBe(label);
});

test("Chế độ 3D: bấm một sự vụ vừa chọn vừa mở sa bàn, camera không bị hiệu ứng chọn sự vụ đè", async ({ page, request }) => {
  await openDesk(page, request);
  const toggle = page.getByRole("button", { name: /chế độ 3D/i });
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-pressed", "true");

  // Tìm một sự vụ đứng riêng (không nằm trong dấu nhóm) rồi bấm đúng điểm đó. Lớp biểu tượng truy vấn theo lần bố trí
  // gần nhất, nên sau khi dịch camera phải chờ bố trí xong như người dùng thật.
  const target = await page.evaluate(async ({ key, api }) => {
    const m = (window as unknown as Record<string, any>)[key]; // eslint-disable-line @typescript-eslint/no-explicit-any
    const settle = () => new Promise<void>((res) => setTimeout(res, 450));
    const incidents: { incident_id: string; location: { lat: number | null; lon: number | null } }[] = await (
      await fetch(`${api}/api/incidents`, { headers: { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" } })
    ).json();
    for (const inc of incidents) {
      const { lat, lon } = inc.location;
      if (lat == null || lon == null) continue;
      m.jumpTo({ center: [lon, lat], zoom: 16.5, pitch: 0, bearing: 0 });
      await settle();
      const p = m.project([lon, lat]);
      const hits = m.queryRenderedFeatures([p.x, p.y], { layers: ["inc-p1-tag", "inc-clusters", "inc-points"] });
      if (hits.length === 1 && hits[0].properties.id === inc.incident_id && !hits[0].properties.cluster) return { x: p.x, y: p.y, id: inc.incident_id };
    }
    return null;
  }, { key: E2E_MAP_KEY, api: API });
  test.skip(!target, "Không có sự vụ đứng riêng trên bản đồ để bấm thử.");

  const box = await page.locator("canvas.maplibregl-canvas").boundingBox();
  await page.mouse.click(box!.x + target!.x, box!.y + target!.y);
  await expect(page.getByRole("region", { name: "Sa bàn 3D" })).toBeVisible();
  await expectTilted(page);
  // Con trỏ vừa rê lên dấu đó nên chú thích 2D («P1 · mã phiếu») đã hiện trước khi sa bàn mở: phải được gỡ khi sa bàn
  // mở, chứ không nằm lại trên cảnh 3D cho tới lần di chuột kế tiếp.
  await expect(page.locator(".maplibregl-popup")).toHaveCount(0);
  // Chuyến bay kết thúc đúng tại sự vụ vừa bấm, không phải tại sự vụ chọn trước đó.
  const center = await page.evaluate(
    (key) => {
      const c = (window as unknown as Record<string, any>)[key].getCenter(); // eslint-disable-line @typescript-eslint/no-explicit-any
      return [c.lng, c.lat] as [number, number];
    },
    E2E_MAP_KEY,
  );
  const incident = await (
    await request.get(`${API}/api/incidents`, { headers: { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" } })
  ).json();
  const picked = (incident as { incident_id: string; location: { lat: number; lon: number } }[]).find((i) => i.incident_id === target!.id)!;
  expect(Math.abs(center[0] - picked.location.lon)).toBeLessThan(0.002);
  expect(Math.abs(center[1] - picked.location.lat)).toBeLessThan(0.002);
});

test("Sa bàn mở bằng nút: nhấn lên dấu 2D nằm dưới cảnh không kéo camera ra khỏi cảnh", async ({ page, request }) => {
  await openDesk(page, request);
  await page.getByRole("button", { name: /^Mở sa bàn 3D/ }).click();
  await expectTilted(page);
  // Điểm sa bàn nằm ngay dưới tâm khung nhìn, nơi dấu sự vụ 2D (hoặc dấu nhóm chứa nó) vẫn đang bấm được.
  const spot = await page.evaluate((key) => {
    const m = (window as unknown as Record<string, any>)[key]; // eslint-disable-line @typescript-eslint/no-explicit-any
    const c = m.getCenter();
    const p = m.project([c.lng, c.lat]);
    return { x: p.x, y: p.y, zoom: m.getZoom() };
  }, E2E_MAP_KEY);
  const box = await page.locator("canvas.maplibregl-canvas").boundingBox();
  await page.mouse.click(box!.x + spot.x, box!.y + spot.y);
  await page.waitForTimeout(900); // dài hơn mọi easeTo của bản đồ (450 đến 700 ms)
  const after = await camera(page);
  expect(Math.abs(after.zoom - spot.zoom)).toBeLessThan(0.05);
  expect(after.pitch).toBeGreaterThan(SANDBOX_PITCH - 3);
  // Nhóm gồm các sự vụ cùng tâm xã không tách được bằng cách phóng to, nên nhấn vào nó sẽ nổi danh sách «Sự vụ tại vị
  // trí này» (role=dialog) của bản đồ 2D. Danh sách đó không được nằm đè lên cảnh 3D.
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("Đổi cỡ cửa sổ qua mốc 860 px khi sa bàn đang mở không kẹt hai bảng bên ở trạng thái thu", async ({ page, request }) => {
  await openDesk(page, request);
  await page.getByRole("button", { name: /^Mở sa bàn 3D/ }).click();
  await expectTilted(page);
  await expect.poll(() => isInert(page)).toBe(true);
  // Dưới 860 px bố cục khác nhưng bản đồ giữ nguyên, sa bàn vẫn mở; đóng bằng Esc thì hai bảng phải trở lại.
  await page.setViewportSize({ width: 820, height: 768 });
  await page.waitForTimeout(600);
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.waitForTimeout(600);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("region", { name: "Sa bàn 3D" })).toHaveCount(0);
  await expect.poll(() => isInert(page)).toBe(false);
  await expect(page.getByRole("button", { name: "Mở rộng" })).toBeVisible();
});
