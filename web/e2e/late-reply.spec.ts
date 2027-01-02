import { type APIRequestContext, expect, type Locator, type Page, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * Câu trả lời của máy chủ về muộn (F12, F13, F14, F38), máy chủ thật ở OFFLINE. Người trực bấm gửi rồi chuyển ngay sang sự vụ
 * khác, hoặc dữ liệu mới về trước và gỡ biểu mẫu khỏi màn. Dù vậy:
 *  - lời xác nhận của việc vừa gửi vẫn phải hiện;
 *  - biểu mẫu đang gõ dở ở sự vụ kế tiếp không được đóng.
 * Tin là dữ liệu TỔNG HỢP. Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TEXT_A = "Nước ngập tới gối, 2 người cần đưa ra, thôn 3 xã Hòa Thịnh";
const TEXT_B = "Nhà bị cô lập, 3 người hết nước uống, thôn Phú Diễn xã Hòa Xuân";
const REASON = "Kiểm thử câu trả lời về muộn (TỔNG HỢP)";

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua ca trả lời muộn.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

const toast = (page: Page, text: string) => page.locator("[data-sonner-toast]").filter({ hasText: text });
const actionsOf = (page: Page) => page.getByRole("region", { name: "Thao tác của người trực" });

async function post(request: APIRequestContext, path: string, data: Record<string, unknown>): Promise<void> {
  const res = await request.post(`${API}${path}`, { headers: CHI_HUY, data });
  expect(res.ok(), `${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
}

async function openDesk(page: Page): Promise<void> {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" }),
  );
  await page.goto("/");
}

async function open(page: Page, incidentId: string, ticket: string): Promise<void> {
  await page.locator(`#q-${incidentId}`).click();
  await expect(page.getByRole("complementary", { name: `Phiếu sự vụ ${ticket}` })).toBeVisible();
}

/** Giữ câu trả lời của mọi lệnh ghi (POST, DELETE) cho tới khi gọi hàm trả về; máy chủ vẫn nhận và ghi ngay. */
async function holdWrites(page: Page): Promise<{ sent: Promise<void>; release: () => void }> {
  let release = () => {};
  let arrived = () => {};
  const gate = new Promise<void>((r) => (release = r));
  const sent = new Promise<void>((r) => (arrived = r));
  await page.route("**/api/incidents/**", async (route) => {
    if (["GET", "OPTIONS"].includes(route.request().method())) return route.fallback();
    const response = await route.fetch();
    expect(response.ok(), `${route.request().url()}: ${response.status()}`).toBeTruthy();
    arrived();
    await gate;
    await route.fulfill({ response });
  });
  return { sent, release };
}

interface Case {
  name: string;
  done: string;
  /** Tin của sự vụ thử, mặc định `TEXT_A`. */
  text?: string;
  /** Chạy trước khi gửi tin. */
  before?: (request: APIRequestContext) => Promise<void>;
  prepare?: (request: APIRequestContext, id: string) => Promise<void>;
  /** Mở biểu mẫu, điền rồi trả về nút gửi. */
  fill: (page: Page, actions: Locator, other: string) => Promise<Locator>;
}

const submitOf = (actions: Locator) => actions.locator("form button[type=submit]");
const fromMenu = async (page: Page, name: string) => {
  await page.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name }).click();
};

const CASES: Case[] = [
  {
    name: "gọi lại",
    done: "Đã ghi kết quả gọi lại",
    fill: async (_p, a) => {
      await a.getByRole("tab", { name: "Gọi lại" }).click();
      await a.getByRole("radio", { name: "Chưa gọi được" }).check({ force: true });
      return submitOf(a);
    },
  },
  {
    name: "ghim vị trí",
    done: "Đã ghim vị trí",
    fill: async (page, a) => {
      // Bản đồ vẽ xong mới nhận điểm bấm.
      await expect
        .poll(() => page.evaluate(() => (window as unknown as { __cuunanMap?: { loaded(): boolean } }).__cuunanMap?.loaded() ?? false))
        .toBe(true);
      await a.getByRole("tab", { name: "Ghim vị trí" }).click();
      const box = (await page.locator(".maplibregl-canvas").first().boundingBox())!;
      await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
      return submitOf(a);
    },
  },
  {
    name: "đổi mức",
    done: "Đã đổi mức sang",
    fill: async (_p, a) => {
      await a.getByRole("tab", { name: "Đổi mức" }).click();
      await a.getByRole("radio", { name: "P1" }).check({ force: true });
      await a.getByLabel("Lý do (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "sửa thông tin",
    done: "Đã sửa thông tin",
    fill: async (page, a) => {
      await fromMenu(page, "Sửa thông tin");
      await a.getByLabel("Số người").fill("5");
      await a.getByLabel("Lý do sửa (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "chuyển giao",
    done: "Đã ghi nhận chuyển giao",
    fill: async (page, a) => {
      await fromMenu(page, "Chuyển 113, 114, 115");
      await a.locator("#ho-target").selectOption({ index: 1 });
      return submitOf(a);
    },
  },
  {
    name: "gộp sự vụ",
    done: "Đã gộp sự vụ",
    fill: async (page, a, other) => {
      await fromMenu(page, "Gộp sự vụ khác vào đây");
      await a.locator("label").filter({ hasText: other }).click();
      await a.getByLabel("Lý do (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "trả về hàng chờ",
    done: "Đã trả về hàng chờ xã",
    prepare: (request, id) => post(request, `/api/incidents/${id}/escalate`, { reason: REASON }),
    fill: async (page, a) => {
      await fromMenu(page, "Trả về hàng chờ xã");
      await a.getByLabel("Lý do (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "duyệt",
    done: "Đã duyệt mức ưu tiên",
    prepare: (request, id) => post(request, `/api/incidents/${id}/callback`, { result: "sai_thong_tin", note: REASON }),
    fill: async (_p, a) => {
      await a.getByRole("tab", { name: "Duyệt" }).click();
      await a.getByRole("radio", { name: "P2" }).check({ force: true }); // sự vụ chờ duyệt chưa có mức để giữ
      await a.getByLabel("Lý do (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "tách tin",
    done: "Đã tách thành sự vụ mới",
    prepare: async (request, id) => {
      const again = await postMessage(request, { text: TEXT_A });
      expect(again.incident_id, "Tin lặp phải gộp vào sự vụ cũ").toBe(id);
    },
    fill: async (page, a) => {
      await fromMenu(page, "Tách tin ra");
      await a.locator("label:has(input[name=split-report])").first().click();
      await a.getByLabel("Lý do (bắt buộc)").fill(REASON);
      return submitOf(a);
    },
  },
  {
    name: "gỡ hộ",
    done: "Đã gỡ gắn hộ",
    prepare: async (request, id) => {
      const res = await request.get(`${API}/api/households/map`, { headers: CHI_HUY });
      const { features } = (await res.json()) as { features: { properties: { household_id: string } }[] };
      await post(request, `/api/incidents/${id}/household-link`, { household_id: features[0].properties.household_id });
    },
    fill: async (page) => {
      await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
      await page.getByRole("button", { name: "Gỡ gắn" }).click();
      await page.getByLabel("Lý do gỡ gắn").fill(REASON);
      return page.locator("form").filter({ has: page.getByLabel("Lý do gỡ gắn") }).locator("button[type=submit]");
    },
  },
  {
    name: "chọn mức độc lập",
    done: "Đã ghi mức P2 bạn chọn",
    text: "Nước lên tới cổ rồi, nhà tôi 2 người, xã Hòa Thịnh",
    before: (request) => post(request, "/api/blind-assessment/mode", { on: true, reason: REASON }),
    fill: async (page) => page.getByRole("region", { name: "Đánh giá độc lập" }).getByRole("button", { name: "P2" }),
  },
];

test.afterEach(async ({ request }) => {
  if (backendUp) await post(request, "/api/blind-assessment/mode", { on: false, reason: REASON });
});

for (const c of CASES) {
  test(`${c.name}: chuyen su vu khi dang gui`, async ({ page, request }) => {
    const external = await blockExternal(page);
    await c.before?.(request);
    const a = await postMessage(request, { text: c.text ?? TEXT_A });
    const b = await postMessage(request, { text: TEXT_B });
    const third = await postMessage(request, { text: "Cây đổ chặn đường, 1 người cần thuốc, thôn 1 xã Sơn Thành" });
    expect(new Set([a.incident_id, b.incident_id, third.incident_id]).size, "Ba tin phải là ba sự vụ").toBe(3);
    await c.prepare?.(request, a.incident_id);
    await openDesk(page);
    await open(page, a.incident_id, a.ticket_code);
    const actions = actionsOf(page);
    const send = await c.fill(page, actions, third.ticket_code);
    const held = await holdWrites(page);
    await send.click();
    await held.sent;

    // Câu trả lời chưa về, người trực đã sang sự vụ kế tiếp và đang ghi kết quả gọi lại.
    await open(page, b.incident_id, b.ticket_code);
    await actions.getByRole("tab", { name: "Gọi lại" }).click();
    const note = actions.getByLabel("Ghi chú (không ghi số điện thoại)");
    await note.fill("Đang gõ dở cho sự vụ kế tiếp");
    held.release();

    await expect(toast(page, c.done)).toBeVisible();
    await expect(note).toHaveValue("Đang gõ dở cho sự vụ kế tiếp");
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });
}

test("may chu tu choi sau khi da chuyen su vu thi van bao loi", async ({ page, request }) => {
  const a = await postMessage(request, { text: TEXT_A });
  const b = await postMessage(request, { text: TEXT_B });
  await openDesk(page);
  await open(page, a.incident_id, a.ticket_code);
  const actions = actionsOf(page);
  await actions.getByRole("tab", { name: "Gọi lại" }).click();
  await actions.getByRole("radio", { name: "Chưa gọi được" }).check({ force: true });
  let release = () => {};
  const gate = new Promise<void>((r) => (release = r));
  await page.route("**/api/incidents/*/callback", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    await gate;
    await route.fulfill({
      status: 409,
      headers: { "access-control-allow-origin": "*" },
      json: { detail: "Sự vụ đã đóng (TỔNG HỢP)" },
    });
  });
  await submitOf(actions).click();
  await open(page, b.incident_id, b.ticket_code);
  release();
  await expect(toast(page, "Chưa ghi được")).toBeVisible();
  await expect(toast(page, "Đã ghi kết quả gọi lại")).toHaveCount(0);
});

test("de nghi kiem tra hai ho lien tiep thi co du hai loi xac nhan", async ({ page }) => {
  let release = () => {};
  const gate = new Promise<void>((r) => (release = r));
  let count = 0;
  await page.route("**/api/households/*/check-request*", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    count += 1;
    const response = await route.fetch();
    expect(response.ok(), `${response.status()}`).toBeTruthy();
    await gate;
    await route.fulfill({ response });
  });
  await openDesk(page);
  await page.getByRole("button", { name: /hộ chưa rõ tình trạng/ }).click();
  const rows = page.getByRole("region", { name: "Rà soát hộ" }).getByRole("listitem");
  const ids = await rows.locator("span.text-ui-md > span").allTextContents();
  for (const id of ids.slice(0, 2)) {
    await rows.filter({ hasText: id }).getByRole("button", { name: "Đề nghị cử người kiểm tra" }).click();
  }
  await expect.poll(() => count).toBe(2);
  release();
  await expect(toast(page, "Đã gửi đề nghị cho người chỉ huy")).toHaveCount(2);
});
