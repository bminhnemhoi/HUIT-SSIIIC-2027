import { expect, test, type Page } from "@playwright/test";

import { postMessage } from "./helpers";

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
    const { incident_id } = await postMessage(
      request,
      { text: "Kiểm thử ghim: nước ngập tới ngực, 2 người kẹt trong nhà ở thôn 3 xã Hòa Thịnh, Đắk Lắk" },
      { api: API },
    );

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

    // Phần giao diện: đặt đúng điểm đó trong thẻ Ghim vị trí; điểm vẫn hiện và sự vụ không đổi.
    const actions = await openIncidentAs(page, incident_id, "truc_xa", "truc-xa-demo");
    await actions.getByRole("tab", { name: "Ghim vị trí" }).click();
    const panel = actions.getByRole("tabpanel");
    await expect(panel.getByText("Bấm vào bản đồ để đặt điểm")).toBeVisible();
    await waitMapReady(page);
    await pickOnMap(page, [105.8542, 21.0285], 14);
    await expect(panel.getByText("Điểm đã chọn")).toBeVisible();
    await panel.getByRole("button", { name: "Xác nhận vị trí" }).click();
    await expect(actions.getByText("Điểm nằm ngoài địa bàn: chọn lại")).toBeVisible();
    await expect(panel.getByText(/105\.85/)).toBeVisible();

    const afterUi = await readIncident();
    expect(afterUi.priority).toBe(before.priority);
    expect(afterUi.location.lat).toBe(before.location.lat);
    expect(afterUi.location.lon).toBe(before.location.lon);
  });
});

/**
 * Thao tác trong menu "⋯" và ghi chú của thẻ Gọi lại (F13 T019, T042, T048). Mọi tin là TỔNG HỢP.
 */
test.describe("Gọi lại, sửa thông tin, trả về hàng chờ xã", () => {
  const CHI_HUY_HEADERS = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
  interface Row {
    state: string;
    priority: string | null;
    people_count: number | null;
    vulnerable: string[];
    requests: { text: string }[];
  }
  interface Entry {
    action: string;
    actor_id: string;
    incident_id: string | null;
    payload: Record<string, unknown>;
  }

  test("tin sai, sua thong tin, tra ve hang cho xa", async ({ page, request, context }) => {
    const external = await blockExternal(page);
    const text = "Kiểm thử thao tác: nước ngập tới ngực, 2 người kẹt trong nhà ở thôn Phú Diễn xã Hòa Xuân, Đắk Lắk";
    const { incident_id: id } = await postMessage(request, { text }, { api: API });
    const read = async () => {
      const res = await request.get(`${API}/api/incidents/${id}`, { headers: CHI_HUY_HEADERS });
      expect(res.ok(), `Đọc sự vụ thất bại: ${res.status()}`).toBeTruthy();
      return (await res.json()) as Row;
    };
    const trail = async (action: string) => {
      const res = await request.get(`${API}/api/ledger?limit=5000`, { headers: CHI_HUY_HEADERS });
      return ((await res.json()) as Entry[]).filter((e) => e.incident_id === id && e.action === action);
    };
    const inMenu = async (on: Page, name: string) => {
      await on.getByRole("button", { name: "Thao tác khác" }).click();
      return on.getByRole("menuitem", { name });
    };

    const actions = await openIncidentAs(page, id, "truc_xa", "truc-xa-demo");
    await test.step("AC-F13-12: chon Tin sai thi noi ro chuyen gi se xay ra", async () => {
      await actions.getByRole("tab", { name: "Gọi lại" }).click();
      const note = actions.getByText("Sự vụ sẽ vào hàng chờ duyệt để bác bỏ.");
      await expect(note).toHaveCount(0);
      await actions.getByRole("radio", { name: "Tin sai" }).check({ force: true });
      await expect(note).toBeVisible();
      await actions.getByRole("tab", { name: "Gọi lại" }).click(); // đóng thẻ, không ghi gì
    });

    await test.step("AC-F13-25: sua so nguoi va nhom can uu tien, tin goc khong doi", async () => {
      expect((await read()).people_count).toBe(2);
      await (await inMenu(page, "Sửa thông tin")).click();
      const save = actions.getByRole("button", { name: "Lưu thay đổi" });
      await expect(actions.getByText("Tin gốc của người dân không bị sửa.")).toBeVisible();
      await actions.getByLabel("Số người").fill("5");
      await actions.getByRole("checkbox", { name: "Người già" }).check({ force: true });
      await expect(save).toBeDisabled(); // chưa có lý do
      await actions.getByLabel("Lý do sửa (bắt buộc)").fill("gọi lại: 5 người, có ông 80 tuổi");
      await save.click();
      await expect.poll(async () => (await read()).people_count, { timeout: 15_000 }).toBe(5);
      const now = await read();
      expect(now.vulnerable).toContain("nguoi_gia");
      expect(now.requests.map((r) => r.text)).toEqual([text]);
      // Mỗi trường sửa là một bản ghi: giá trị cũ, giá trị mới, lý do, người sửa.
      const reason = "gọi lại: 5 người, có ông 80 tuổi";
      expect((await trail("EDIT_FIELDS")).map((e) => [e.actor_id, e.payload])).toEqual([
        ["truc-xa-demo", { field: "people_count", from: 2, to: 5, reason, role: "truc_xa" }],
        ["truc-xa-demo", { field: "vulnerable", from: [], to: ["nguoi_gia"], reason, role: "truc_xa" }],
      ]);
    });

    await test.step("AC-F13-24: chi nguoi chi huy tra ve hang cho xa", async () => {
      const up = await request.post(`${API}/api/incidents/${id}/escalate`, {
        headers: CHI_HUY_HEADERS,
        data: { reason: "Kiểm thử: hết đội" },
      });
      expect(up.ok(), await up.text()).toBeTruthy();
      // Chờ màn hình của cán bộ trực nhận trạng thái mới rồi mới mở menu: mở sớm thì "không thấy nút" luôn đúng.
      await expect(page.getByRole("main").getByText("Đề nghị cấp trên", { exact: true }).first()).toBeVisible();
      await expect(await inMenu(page, "Sửa thông tin")).toBeVisible();
      await expect(page.getByRole("menuitem", { name: "Trả về hàng chờ xã" })).toHaveCount(0);

      const chief = await context.newPage();
      await blockExternal(chief);
      const his = await openIncidentAs(chief, id, "chi_huy", "chi-huy-demo");
      await (await inMenu(chief, "Trả về hàng chờ xã")).click();
      const back = his.getByRole("button", { name: "Trả về hàng chờ" });
      await expect(back).toBeDisabled();
      await his.getByLabel("Lý do (bắt buộc)").fill("Đội xã đã về, xã tự xử lý");
      await back.click();
      await expect(chief.getByText("Đã trả về hàng chờ xã")).toBeVisible();
      await expect.poll(async () => (await read()).state, { timeout: 15_000 }).toBe("TRIAGED");
      expect((await trail("STATE:ESCALATED->TRIAGED")).map((e) => e.actor_id)).toEqual(["chi-huy-demo"]);
    });
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });
});
