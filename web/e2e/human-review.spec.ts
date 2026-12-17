import { expect, test, type Page } from "@playwright/test";

/**
 * F13 T011: thẻ "Đổi mức" và "Duyệt" chỉ dành cho cán bộ trực xã và người chỉ huy (T013).
 * Cần backend đang chạy (`cd backend && uv run cuunan-api`); không với tới thì bỏ qua như smoke.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
/** Khóa và dạng lưu danh tính demo, như web/src/lib/identity.ts. */
const IDENTITY_KEY = "ban-truc.demo-identity";

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử duyệt của người.`);
});

async function openFirstIncidentAs(page: Page, role: string, actorId: string) {
  await page.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role, actorId })] as const,
  );
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("j");
  const actions = page.getByRole("region", { name: "Thao tác của người trực" });
  await expect(actions).toBeVisible();
  return actions;
}

test.describe("Duyệt và đổi mức theo vai", () => {
  test.beforeEach(async ({ request }) => {
    // Một tin TỔNG HỢP (số điện thoại dải thử 0900000xxx không có) để hàng đợi luôn có sự vụ.
    const posted = await request.post(`${API}/api/messages`, {
      data: { text: "Kiểm thử duyệt: nước ngập tới ngực, 2 người kẹt trong nhà ở thôn 3 xã Hòa Thịnh" },
    });
    expect(posted.ok()).toBeTruthy();
  });

  // `quan_tri` không có trong danh sách vai demo của web (identity.ts) nên chỉ được kiểm ở permissions.test.mjs.
  test("Đội trưởng chỉ xem: không có thẻ nào, vì máy chủ từ chối cả bốn thao tác", async ({ page }) => {
    const actions = await openFirstIncidentAs(page, "doi_truong", "doi-truong-demo");
    await expect(actions.getByRole("tab")).toHaveCount(0);
    await expect(actions.getByText("chỉ xem sự vụ")).toBeVisible();
    await expect(actions.getByText("Vai trò Đội trưởng")).toBeVisible();
  });

  test("Người trực thấy lời nhắc dữ liệu cá nhân; lý do toàn khoảng trắng thì không gửi được", async ({ page }) => {
    const actions = await openFirstIncidentAs(page, "truc_xa", "truc-xa-demo");
    await actions.getByRole("tab", { name: "Đổi mức" }).click();
    const panel = actions.getByRole("tabpanel");
    await expect(panel.getByText("Không ghi họ tên, số điện thoại")).toBeVisible();
    // Chọn mức khác mức hiện tại của sự vụ đầu hàng đợi (mức hiện tại bị `disabled`).
    // "Mức mới" là nhóm nút chọn một (radio); mức hiện tại bị `disabled`.
    await panel.getByRole("group", { name: "Mức mới" }).getByRole("radio", { disabled: false }).first().check();
    const reason = panel.getByLabel("Lý do (bắt buộc)");
    await reason.fill("     ");
    await expect(panel.getByRole("button", { name: "Đổi mức" })).toBeDisabled();
    await reason.fill("Đã gọi lại xác nhận");
    await expect(panel.getByRole("button", { name: "Đổi mức" })).toBeEnabled();
    await expect(reason).toHaveAttribute("aria-describedby", "pr-reason-hint");
  });

  test("Người chỉ huy thấy thẻ Đổi mức", async ({ page }) => {
    const actions = await openFirstIncidentAs(page, "chi_huy", "chi-huy-demo");
    await expect(actions.getByRole("tab", { name: "Đổi mức" })).toBeVisible();
  });
});

/**
 * F13 T021: ghim điểm 21.0285, 105.8542 (Hà Nội) khi địa bàn hoạt động là Đắk Lắk.
 *
 * Phần đã có ở máy chủ: kiểm tra vùng của F01 từ chối bằng 409 và sự vụ không đổi. Phần còn chờ giao diện
 * (F13 T022): thẻ Ghim vị trí hiện đúng câu "Điểm nằm ngoài địa bàn: chọn lại" và giữ điểm vừa chọn. Mọi phép
 * kiểm dựng dữ liệu và các vế đã có đặt TRƯỚC `test.fail`; mọi tin là TỔNG HỢP.
 */
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const TRUC_XA_HEADERS = { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" };

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (chép từ web/e2e/fixtures/console.ts, như smoke.spec.ts). */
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

/** Mở trang bàn trực bằng danh tính demo rồi chọn đúng sự vụ trong hàng đợi. */
async function openIncidentAs(page: Page, incidentId: string, role: string, actorId: string) {
  await page.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role, actorId })] as const,
  );
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  const row = queue.locator(`#q-${incidentId}`);
  await expect(row).toBeVisible();
  await row.click();
  const actions = page.getByRole("region", { name: "Thao tác của người trực" });
  await expect(actions).toBeVisible();
  return actions;
}

/** Chờ bản đồ dựng xong style (móc F12 T002, chỉ gắn khi NEXT_PUBLIC_E2E=1) để bấm vào bản đồ. */
async function waitMapReady(page: Page): Promise<void> {
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = (window as unknown as { __cuunanMap?: { loaded(): boolean; isStyleLoaded(): boolean } })
            .__cuunanMap;
          return m !== undefined && m.loaded() && m.isStyleLoaded();
        }),
      { timeout: 45_000, message: "Chờ bản đồ dựng xong (móc T002)" },
    )
    .toBe(true);
}

/** Đưa bản đồ tới `center` rồi bấm đúng tâm khung vẽ: điểm ghim nhận đúng tọa độ cần thử. */
async function pickOnMap(page: Page, center: [number, number], zoom: number): Promise<void> {
  await page.evaluate(
    ([c, z]) =>
      (window as unknown as { __cuunanMap: { jumpTo(o: { center: [number, number]; zoom: number }): void } })
        .__cuunanMap.jumpTo({ center: c as [number, number], zoom: z as number }),
    [center, zoom] as const,
  );
  const point = await page.evaluate(() => {
    const m = (window as unknown as { __cuunanMap: { getCanvas(): HTMLCanvasElement } }).__cuunanMap;
    const r = m.getCanvas().getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  });
  await page.mouse.click(point.x, point.y);
}

test.describe("Ghim điểm ngoài địa bàn (F13 GĐ1)", () => {
  test("ghim ngoai dia ban", async ({ page, request }) => {
    const external = await blockExternal(page);

    // Tin TỔNG HỢP trong địa bàn Đắk Lắk (không có số điện thoại).
    const posted = await request.post(`${API}/api/messages`, {
      data: { text: "Kiểm thử ghim: nước ngập tới ngực, 2 người kẹt trong nhà ở thôn 3 xã Hòa Thịnh, Đắk Lắk" },
    });
    expect(posted.ok(), `Gửi tin thất bại: ${posted.status()} ${await posted.text()}`).toBeTruthy();
    const { incident_id } = (await posted.json()) as { incident_id: string };

    const readIncident = async () => {
      const res = await request.get(`${API}/api/incidents/${incident_id}`, { headers: TRUC_XA_HEADERS });
      expect(res.ok(), `Đọc sự vụ thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
      return (await res.json()) as {
        priority: string | null;
        location: { lat: number | null; lon: number | null };
      };
    };
    const before = await readIncident();

    // AC-F13-16: điểm ghim ngoài địa bàn hoạt động bị từ chối, sự vụ không đổi.
    const pinned = await request.post(`${API}/api/incidents/${incident_id}/location`, {
      headers: TRUC_XA_HEADERS,
      data: { lat: 21.0285, lon: 105.8542, note: "Kiểm thử ghim ngoài địa bàn" },
    });
    const pinnedBody = await pinned.text();
    expect(pinned.status(), `Máy chủ phải từ chối điểm ngoài địa bàn: ${pinnedBody}`).toBe(409);
    expect(pinnedBody).toContain("ngoài địa bàn");

    const rejected = await readIncident();
    expect(rejected.priority).toBe(before.priority);
    expect(rejected.location.lat).toBe(before.location.lat);
    expect(rejected.location.lon).toBe(before.location.lon);
    expect(external).toEqual([]);

    test.fail(true, "chờ F13 T022: báo ghim ngoài địa bàn");

    // Phần giao diện: đặt đúng điểm đó trong thẻ Ghim vị trí; điểm vẫn hiện và sự vụ không đổi.
    const actions = await openIncidentAs(page, incident_id, "truc_xa", "truc-xa-demo");
    await actions.getByRole("tab", { name: "Ghim vị trí" }).click();
    const panel = actions.getByRole("tabpanel");
    await panel.getByRole("button", { name: "Chọn trên bản đồ" }).click();
    await waitMapReady(page);
    await pickOnMap(page, [105.8542, 21.0285], 14);
    await expect(panel.getByText("Điểm đã chọn")).toBeVisible();
    await panel.getByRole("button", { name: "Xác nhận vị trí" }).click();
    await expect(actions.getByText("Điểm nằm ngoài địa bàn: chọn lại")).toBeVisible();
    await expect(panel.getByText(/105\.8542/)).toBeVisible();

    const afterUi = await readIncident();
    expect(afterUi.priority).toBe(before.priority);
    expect(afterUi.location.lat).toBe(before.location.lat);
    expect(afterUi.location.lon).toBe(before.location.lon);
  });
});
