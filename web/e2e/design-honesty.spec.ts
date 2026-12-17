import { expect, test, type APIRequestContext, type Locator, type Page, type Request } from "@playwright/test";

/**
 * F41 T048 — nhãn trung thực và hộp xác nhận cho hành động có hậu quả.
 *
 * Máy chủ chạy OFFLINE (`CUUNAN_MODE=OFFLINE`). Phần đã có của sản phẩm được kiểm TRƯỚC `test.fail`;
 * phần F41 còn thiếu đặt SAU, để ca đỏ vì lỗi chứ không vì bị bỏ qua.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const IDENTITY_KEY = "ban-truc.demo-identity";
const ROUTES = ["/", "/dieu-dong", "/doi", "/bao-cao", "/dien-tap"];

test.beforeAll(async ({ request }) => {
  const res = await request.get(`${API}/health`, { timeout: 5_000 });
  expect(res.ok(), `Cần máy chủ thật ở ${API} (xem phiếu E6b, bước 0)`).toBeTruthy();
  const health = (await res.json()) as { mode?: string };
  expect(health.mode, "máy chủ phải chạy OFFLINE cho ca nhãn trung thực").toBe("OFFLINE");
});

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy, như `web/e2e/smoke.spec.ts`. */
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

/** Danh tính demo, cùng khóa và dạng lưu với `web/src/lib/identity.ts`. Đặt trước lần mở trang đầu tiên. */
async function actAsChief(page: Page) {
  await page.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role: "chi_huy", actorId: "chi-huy-demo" })] as const,
  );
}

async function postSyntheticMessage(request: APIRequestContext, text: string): Promise<string> {
  const res = await request.post(`${API}/api/messages`, { data: { text } });
  expect(res.ok(), `POST /api/messages hỏng: ${res.status()}`).toBeTruthy();
  const body = (await res.json()) as { incident_id: string };
  return body.incident_id;
}

function statusGroup(page: Page) {
  return page.getByRole("group", { name: "Trạng thái hệ thống" });
}

/** Chữ chế độ NHÌN THẤY (bỏ .sr-only), để nhãn ẩn không làm ca "OFFLINE" xanh giả. */
function visibleStatusText(group: Locator): Promise<string> {
  return group.evaluate((el) => {
    const clone = el.cloneNode(true) as HTMLElement;
    clone.querySelectorAll(".sr-only").forEach((node) => node.remove());
    return (clone.textContent ?? "").replace(/\s+/g, " ").trim();
  });
}

async function openIncident(page: Page, incidentId: string) {
  await page.goto(`/?id=${encodeURIComponent(incidentId)}`);
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toBeVisible();
}

test("offline labels on every route", async ({ page, request }) => {
  const external = await blockExternal(page);

  // Phần đã có: mọi đường dẫn mở được, thanh trên có nhãn chế độ, phiếu sự vụ có mục Bằng chứng,
  // màn Hiện trường có danh sách đội. Đây là các phép kiểm phải xanh trước khi F41 làm.
  for (const route of ROUTES) {
    const res = await page.goto(route);
    expect(res, `Không mở được ${route}`).not.toBeNull();
    expect(res!.status(), `${route} trả ${res!.status()}`).toBeLessThan(400);
    await expect(statusGroup(page), `${route} thiếu cụm trạng thái`).toBeVisible();
    await expect(statusGroup(page)).toContainText(/ONLINE|DEGRADED|Suy giảm|Offline|Mất kết nối/i);
  }

  const incidentId = await postSyntheticMessage(
    request,
    "Kiểm thử nhãn trung thực: nước lên tới mái, 3 người kẹt trên nóc nhà ở thôn 2 xã Hòa Thịnh, có cháu bé 2 tháng",
  );
  await openIncident(page, incidentId);
  await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
  const evidencePanel = page.getByRole("tabpanel", { name: /^Bằng chứng/ });
  await expect(evidencePanel).toBeVisible();
  const evidenceBlock = evidencePanel
    .locator("section")
    .filter({ has: page.getByRole("heading", { name: /^Bằng chứng/ }) });
  const evidenceItems = evidenceBlock.locator("ol > li");
  expect(await evidenceItems.count(), "phiếu phải có ít nhất một dòng bằng chứng").toBeGreaterThan(0);
  const mergedBlock = evidencePanel
    .locator("section")
    .filter({ has: page.getByRole("heading", { name: /^Tin đã gộp/ }) });
  const mergedItems = mergedBlock.locator("ol > li");
  expect(await mergedItems.count(), "phiếu phải có ít nhất một tin đã gộp").toBeGreaterThan(0);

  await page.goto("/doi");
  const teamChoices = page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio");
  await expect(teamChoices.first()).toBeVisible();

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  test.fail(true, "chờ F41 T050: nhãn chế độ chưa ghi OFFLINE và các nhãn chưa mang data-design-component");

  // Nhãn chế độ ở thanh trên ghi đúng OFFLINE trên mọi đường dẫn, và là thành phần dùng chung.
  for (const route of ROUTES) {
    await page.goto(route);
    const group = statusGroup(page);
    await expect
      .poll(() => visibleStatusText(group), { message: `${route} chưa ghi OFFLINE` })
      .toMatch(/OFFLINE/);
    await expect(
      group.locator("[data-design-component]").filter({ hasText: /OFFLINE/ }).first(),
      `${route}: nhãn chế độ chưa mang data-design-component`,
    ).toBeVisible();
  }

  // Mỗi trường máy sinh trong bảng bằng chứng có nhãn nguồn dùng chung.
  await openIncident(page, incidentId);
  await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
  const panel = page.getByRole("tabpanel", { name: /^Bằng chứng/ });
  const items = panel.locator("section").filter({ has: page.getByRole("heading", { name: /^Bằng chứng/ }) }).locator("ol > li");
  const itemCount = await items.count();
  expect(itemCount).toBeGreaterThan(0);
  for (let i = 0; i < itemCount; i++) {
    await expect(items.nth(i).locator("[data-design-component]").first(), `bằng chứng ${i} thiếu nhãn nguồn`).toBeVisible();
  }
  const merged = panel.locator("section").filter({ has: page.getByRole("heading", { name: /^Tin đã gộp/ }) }).locator("ol > li");
  const mergedCount = await merged.count();
  for (let i = 0; i < mergedCount; i++) {
    await expect(merged.nth(i).locator("[data-design-component]").first(), `tin đã gộp ${i} thiếu nhãn nguồn`).toBeVisible();
  }

  // Đội tổng hợp mang nhãn "mô phỏng" dùng chung.
  await page.goto("/doi");
  const teams = page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio");
  const teamCount = await teams.count();
  expect(teamCount).toBeGreaterThan(0);
  for (let i = 0; i < teamCount; i++) {
    await expect(
      teams.nth(i).locator("[data-design-component]").filter({ hasText: "mô phỏng" }).first(),
      `đội tổng hợp ${i} thiếu nhãn "mô phỏng"`,
    ).toBeVisible();
  }

  // Số chưa đo mang nhãn "mục tiêu": mọi chữ "mục tiêu" phải nằm trong thành phần dùng chung.
  for (const route of ROUTES) {
    await page.goto(route);
    const bare = await page.evaluate(() => {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      const found: string[] = [];
      while (walker.nextNode()) {
        const node = walker.currentNode as Text;
        if (!node.textContent?.includes("mục tiêu")) continue;
        const parent = node.parentElement;
        if (!parent?.closest("[data-design-component]")) found.push((node.textContent ?? "").trim());
      }
      return found;
    });
    expect(bare, `${route}: chữ "mục tiêu" không đến từ thành phần dùng chung`).toEqual([]);
  }
});

test("consequential actions confirm", async ({ page, request }) => {
  await actAsChief(page);

  // Dựng dữ liệu cho bốn hành động có hậu quả. Phần này chỉ kiểm nút đã tồn tại; chưa bấm nút.
  const p1Id = await postSyntheticMessage(
    request,
    "Kiểm thử xác nhận: nước ngập tới ngực, 2 người kẹt trong nhà ở thôn 3 xã Hòa Thịnh, cần cứu ngay",
  );
  await page.goto("/dieu-dong");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const propose = page.getByRole("button", { name: "Đề xuất phương án" });
  // Nút nằm trong thẻ có số chạy đếm; bấm bằng sự kiện để không phụ thuộc hoạt ảnh của thẻ.
  if ((await propose.count()) > 0) await propose.dispatchEvent("click");
  await expect(page.getByRole("heading", { name: "Duyệt từng lệnh" })).toBeVisible({ timeout: 30_000 });
  const approve = page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ });
  await expect(approve).toBeVisible();
  await expect(approve).toBeEnabled();

  await openIncident(page, p1Id);
  const actions = page.getByRole("region", { name: "Thao tác của người trực" });
  await expect(actions).toBeVisible();
  await actions.getByRole("tab", { name: "Đổi mức" }).click();
  await actions.getByRole("radio", { name: "P2", exact: true }).check();
  await actions.getByLabel("Lý do (bắt buộc)").fill("Kiểm thử: đã gọi lại xác nhận");
  const lower = actions.getByRole("button", { name: "Đổi mức" });
  await expect(lower).toBeVisible();
  await expect(lower).toBeEnabled();

  // Tin chia sẻ lại có dấu hiệu tính mạng → hàng chờ người duyệt (REVIEW), khác xã với sự vụ P1 ở trên.
  const reviewId = await postSyntheticMessage(
    request,
    "Kiểm thử xác nhận: mọi người share giúp, video này quay cảnh nhà ở phường Bình Kiến, nước lên tới mái, 4 người kẹt bên trong!",
  );
  await openIncident(page, reviewId);
  const reviewActions = page.getByRole("region", { name: "Thao tác của người trực" });
  await reviewActions.getByRole("tab", { name: "Duyệt" }).click();
  await reviewActions.getByRole("radio", { name: "Bác bỏ" }).check();
  await reviewActions.getByLabel(/^Lý do \(bắt buộc/).fill("Kiểm thử: thông tin mâu thuẫn");
  const reject = reviewActions.getByRole("button", { name: "Bác bỏ", exact: true });
  await expect(reject).toBeVisible();
  await expect(reject).toBeEnabled();

  await page.goto("/bao-cao");
  const cap = page.getByRole("button", { name: "Tải CAP 1.2" });
  await expect(cap).toBeVisible();
  await expect(cap).toBeEnabled();

  // Hộp xác nhận đã có (F41 T052 giữ hành vi cũ): "Làm mới dữ liệu demo" mở hộp, Esc hủy.
  await page.goto("/dien-tap");
  await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
  const existingDialog = page.getByRole("alertdialog");
  await expect(existingDialog).toBeVisible();
  await expect(existingDialog.getByRole("button", { name: "Quay lại" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(existingDialog).toBeHidden();

  test.fail(true, "chờ F41 T053: duyệt điều động, hạ P1, bác bỏ và xuất CAP chưa mở hộp xác nhận");

  /** Bấm nút, phải mở hộp có nút hủy, và không có POST nào rời trình duyệt trước khi xác nhận. */
  async function expectConfirmation(trigger: Locator) {
    const posts: string[] = [];
    const onRequest = (r: Request) => {
      if (r.method() === "POST") posts.push(r.url());
    };
    page.on("request", onRequest);
    await trigger.click();
    const dialog = page.getByRole("alertdialog").or(page.getByRole("dialog"));
    await expect(dialog, "bấm hành động có hậu quả phải mở hộp xác nhận").toBeVisible();
    await expect(dialog.getByRole("button", { name: /Quay lại|Hủy/ })).toBeVisible();
    expect(posts, `POST rời trình duyệt trước khi xác nhận: ${posts.join(", ")}`).toEqual([]);
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    page.off("request", onRequest);
  }

  await page.goto("/dieu-dong");
  await expect(page.getByRole("heading", { name: "Duyệt từng lệnh" })).toBeVisible();
  await expectConfirmation(page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }));

  await openIncident(page, p1Id);
  const lowerActions = page.getByRole("region", { name: "Thao tác của người trực" });
  await lowerActions.getByRole("tab", { name: "Đổi mức" }).click();
  await lowerActions.getByRole("radio", { name: "P2", exact: true }).check();
  await lowerActions.getByLabel("Lý do (bắt buộc)").fill("Kiểm thử: đã gọi lại xác nhận");
  await expectConfirmation(lowerActions.getByRole("button", { name: "Đổi mức" }));

  await openIncident(page, reviewId);
  const rejectActions = page.getByRole("region", { name: "Thao tác của người trực" });
  await rejectActions.getByRole("tab", { name: "Duyệt" }).click();
  await rejectActions.getByRole("radio", { name: "Bác bỏ" }).check();
  await rejectActions.getByLabel(/^Lý do \(bắt buộc/).fill("Kiểm thử: thông tin mâu thuẫn");
  await expectConfirmation(rejectActions.getByRole("button", { name: "Bác bỏ", exact: true }));

  await page.goto("/bao-cao");
  await expectConfirmation(page.getByRole("button", { name: "Tải CAP 1.2" }));
});
