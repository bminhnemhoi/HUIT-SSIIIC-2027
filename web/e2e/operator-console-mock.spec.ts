import { expect, test, type Page } from "@playwright/test";
import type { IncidentLocation } from "../src/lib/api/types";
import { blockExternal, makeIncident, mockEmit, mockReset, mockRestart } from "./fixtures/console";

/**
 * F12 T016: ba ca của bàn trực chỉ có nghĩa với MÁY CHỦ GIẢ (`E2E_MOCK=1`, `web/e2e/mock-api/server.mjs`):
 * nối lại sau khởi động lại, gỡ nhãn P1 quá hạn khi sự vụ có đội, và thứ tự hàng đợi cập nhật ngay theo sự kiện.
 * Các lối điều khiển `POST /__mock/*` chỉ có ở máy chủ giả nên tệp này bị `testIgnore` khi chạy với backend thật.
 *
 * Mọi tin đều TỔNG HỢP. Không dùng chờ cứng: chỉ chờ trạng thái của luồng/hàng đợi.
 */

test.beforeEach(async ({ request }) => {
  // Về dữ liệu đầu trước mỗi ca: các ca dùng chung MỘT máy chủ giả (workers = 1).
  await mockReset(request);
});

test("noi lai sau khoi dong lai", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  // Dữ liệu đầu có đúng hai sự vụ; đợi chúng hiện trước khi khởi động lại.
  await expect(queue.getByRole("option")).toHaveCount(2);
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Dấu sống của tài liệu hiện tại: tải lại trang sẽ xóa biến này, nên còn nó nghĩa là KHÔNG tải lại.
  await page.evaluate(() => {
    (window as unknown as Record<string, unknown>).__k4PageMarker = "same-document";
  });

  // Máy chủ giả khởi động lại với đúng một sự vụ mới; luồng SSE đang mở bị đứt.
  await mockRestart(request, [makeIncident("inc-restart-1", "MOCKR1", { urgency: 0.99 })]);

  // Trong 10 giây, web tự nối lại và hàng đợi chỉ còn sự vụ mới, không cần nạp lại trang.
  await expect(queue.getByRole("option")).toHaveCount(1, { timeout: 10_000 });
  await expect(queue.getByRole("option").first()).toContainText("MOCKR1");
  const marker = await page.evaluate(() => (window as unknown as Record<string, unknown>).__k4PageMarker ?? null);
  expect(marker, "Trang không được tải lại trong ca này").toBe("same-document");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("go nhan qua han tat dinh", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // inc-mock-2 là P1 chưa có đội trong dữ liệu đầu.
  const row = page.locator('[data-id="inc-mock-2"]');
  await expect(row).toBeVisible();
  await expect(row.getByText("Quá hạn", { exact: true })).toBeHidden();

  // Đúng dạng payload `src/lib/live-stream.ts` đọc cho cảnh báo P1 quá hạn.
  await mockEmit(request, "alert", {
    kind: "P1_QUA_HAN",
    incident_id: "inc-mock-2",
    message_vi: "Kiểm thử: P1 quá hạn chưa có đội.",
  });
  await expect(row.getByText("Quá hạn", { exact: true })).toBeVisible();

  // Cùng sự vụ nay đã có đội: nhãn quá hạn phải biến mất ở đúng dòng đó.
  await mockEmit(
    request,
    "incident.upserted",
    makeIncident("inc-mock-2", "MOCK02", { state: "ASSIGNED", assigned_team_id: "team-mock-1" }),
  );
  await expect(row.getByText("Quá hạn", { exact: true })).toBeHidden();
  // Dòng vẫn còn: nếu cả dòng biến mất thì phép kiểm "nhãn ẩn" ở trên sẽ xanh một cách vô nghĩa.
  await expect(row).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("thu tu ngay khi co su kien", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Sau khi trang tải xong, giữ treo mọi lần đọc lại danh sách: thứ tự dưới đây chỉ có thể đến từ sự kiện SSE.
  await page.route(/\/api\/incidents(\?.*)?$/, () => {
    /* Cố ý không continue/fulfill: yêu cầu treo để chứng minh hàng đợi không nhờ lần đọc lại. */
  });

  // P1 khẩn cấp hơn mọi sự vụ đang có (urgency 1,0 so với 0,8 và 0,5 của dữ liệu đầu).
  await mockEmit(request, "incident.upserted", makeIncident("inc-urgent", "MOCKU1", { urgency: 1 }));

  await expect(queue.getByRole("option").first()).toHaveAttribute("data-id", "inc-urgent", { timeout: 2_000 });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("ket noi dau khong phat lai lich su", async ({ page, request }) => {
  const external = await blockExternal(page);
  // Ghi lại mọi yêu cầu tới luồng sự kiện để kiểm `since` có mặt hay không.
  const streamUrls: string[] = [];
  page.on("request", (req) => {
    if (new URL(req.url()).pathname === "/api/events") streamUrls.push(req.url());
  });

  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  // Kết nối đầu không có `since`: máy chủ bắt đầu từ số cuối, không phát lại cả bộ đệm lịch sử.
  expect(streamUrls.length).toBeGreaterThan(0);
  expect(streamUrls[0]).not.toContain("since=");

  // Khởi động lại máy chủ: web nối lại; yêu cầu định vị lại sau đó cũng không có `since`.
  await mockRestart(request, [makeIncident("inc-restart-1", "MOCKR1", { urgency: 0.99 })]);
  await expect(queue.getByRole("option")).toHaveCount(1, { timeout: 10_000 });
  await expect.poll(() => streamUrls.at(-1) ?? "").not.toContain("since=");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
/* ------------------------------------------------------------------ GĐ1: chờ giao diện (T031, T039, T061) */

/** Móc bản đồ T002 (`window.__cuunanMap`, chỉ gắn khi `NEXT_PUBLIC_E2E=1`). */
interface MapProbe {
  isStyleLoaded(): boolean;
  isMoving(): boolean;
  getCenter(): { lat: number; lng: number };
  getSource(id: string): { serialize?: () => { data?: unknown } } | undefined;
}

type HookWindow = Window & { __cuunanMap?: MapProbe };

async function waitMapSettled(page: Page): Promise<void> {
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = (window as unknown as HookWindow).__cuunanMap;
          return Boolean(m?.isStyleLoaded() && !m.isMoving());
        }),
      { timeout: 45_000, message: "Chờ bản đồ dựng xong" },
    )
    .toBe(true);
}

async function mapCenter(page: Page): Promise<{ lat: number; lng: number }> {
  return page.evaluate(() => {
    const c = (window as unknown as HookWindow).__cuunanMap!.getCenter();
    return { lat: c.lat, lng: c.lng };
  });
}

/** Nguồn "incidents" có đúng điểm này không; đọc qua `serialize()` như ca "vong bat dinh" của offline-map. */
async function mapHasPoint(page: Page, lat: number, lon: number): Promise<boolean> {
  return page.evaluate(
    ([la, lo]) => {
      type Feature = { geometry: { coordinates: number[] } };
      const m = (window as unknown as HookWindow).__cuunanMap!;
      const src = m.getSource("incidents") as { serialize?: () => { data?: { features?: Feature[] } } } | undefined;
      const features = src?.serialize?.().data?.features ?? [];
      return features.some(
        (f) => Math.abs(f.geometry.coordinates[1] - la) < 1e-6 && Math.abs(f.geometry.coordinates[0] - lo) < 1e-6,
      );
    },
    [lat, lon] as const,
  );
}

/** Vị trí tổng hợp; `commune` rỗng để dựng sự vụ chưa gán xã (AC-F12-17). */
function locationAt(commune: string | null): IncidentLocation {
  return {
    lat: 13.02,
    lon: 109.2,
    resolution: "xa",
    confidence: 0.7,
    commune,
    commune_code: null,
    province: "Đắk Lắk",
    old_admin: null,
    uncertainty_m: 3_000,
    in_area: true,
  };
}

test("ngoai dia ban", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await waitMapSettled(page);

  // AC-F12-15: tọa độ Hà Nội trong khi địa bàn vận hành là Đông Đắk Lắk.
  const point = { lat: 21.0285, lon: 105.8542 };
  const label = page.getByText(/chưa có vị trí dùng được/i);
  const beforeCount = await label.count();

  await mockEmit(
    request,
    "incident.upserted",
    makeIncident("inc-ngoai-dia-ban", "MOCKHN", {
      urgency: 0.1,
      location: { ...locationAt("Hà Nội"), ...point, province: "Hà Nội", resolution: "so_nha", in_area: false },
    }),
  );

  // Phần đã có: sự vụ vẫn có mặt ở hàng đợi, và bản đồ không tự bay tới tọa độ đó.
  await expect(page.locator('[data-id="inc-ngoai-dia-ban"]')).toBeVisible();
  await waitMapSettled(page);
  // Không so với tâm lúc đầu: máy chậm thì bản đồ còn bay tới sự vụ tự mở đầu tiên. Hà Nội cách địa bàn 8 độ vĩ.
  expect((await mapCenter(page)).lat, "Bản đồ tự bay tới tọa độ ngoài địa bàn").toBeLessThan(point.lat - 5);

  // Điểm Hà Nội không được đưa vào nguồn dữ liệu bản đồ.
  await expect
    .poll(() => mapHasPoint(page, point.lat, point.lon), { timeout: 10_000, message: "Chờ nguồn sự vụ cập nhật" })
    .toBe(false);
  // Đếm vào "chưa có vị trí dùng được": tăng đúng một chỗ so với trước khi có sự vụ.
  await expect(label).toHaveCount(beforeCount + 1);
  // F12 T057: mở phiếu thì nhãn nói phải hỏi lại, và khung vị trí dặn gọi xác minh trước khi điều động.
  await page.locator('[data-id="inc-ngoai-dia-ban"]').click();
  const panel = page.getByRole("complementary", { name: "Phiếu sự vụ MOCKHN" });
  await expect(panel.getByText("Ngoài địa bàn, hỏi lại")).toBeVisible();
  await panel.getByRole("tab", { name: /^Bằng chứng/ }).click();
  await expect(panel.getByText(/Gọi lại xác minh trước khi điều động/)).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("su vu moi toi luc dang doc lai danh sach", async ({ page, request }) => {
  await blockExternal(page);
  // Giữ câu trả lời của mọi lần đọc danh sách: máy chủ đã chốt nội dung, nhưng trang nhận trễ, như khi mạng chậm.
  let held = 0;
  let release = () => {};
  const gate = new Promise<void>((done) => (release = done));
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await waitMapSettled(page);
  await page.route("**/api/incidents", async (route) => {
    const answer = await route.fetch();
    held += 1;
    await gate;
    await route.fulfill({ response: answer });
  });
  // Có phương án mới thì trang đọc lại danh sách.
  await mockEmit(request, "plan.proposed", {});
  await expect.poll(() => held, { message: "Chờ trang đọc lại danh sách" }).toBeGreaterThan(0);

  const row = page.locator('[data-id="inc-den-giua-chung"]');
  await mockEmit(request, "incident.upserted", makeIncident("inc-den-giua-chung", "MOCKGIUA", { location: locationAt("Hòa Thịnh") }));
  await expect(row).toBeVisible();

  // Danh sách cũ về sau không được xóa sự vụ vừa tới.
  const late = page.waitForResponse("**/api/incidents");
  release();
  await (await late).finished();
  await page.waitForTimeout(500);
  await expect(row).toBeVisible({ timeout: 1_000 });
});

test("loc nhieu xa", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");

  // AC-F12-17: ba xã và một sự vụ chưa gán xã (chỉ có tọa độ).
  await mockEmit(request, "incident.upserted", makeIncident("inc-xa-thinh", "MOCKXA1", { location: locationAt("Hòa Thịnh") }));
  await mockEmit(request, "incident.upserted", makeIncident("inc-xa-my", "MOCKXA2", { location: locationAt("Hòa Mỹ") }));
  await mockEmit(request, "incident.upserted", makeIncident("inc-xa-son", "MOCKXA3", { location: locationAt("Sơn Thành") }));
  await mockEmit(
    request,
    "incident.upserted",
    makeIncident("inc-chua-ro-xa", "MOCKXA0", { location: { ...locationAt(null), lat: 13.05, lon: 109.15 } }),
  );

  // Phần đã có: cả bốn sự vụ đều có mặt ở hàng đợi trước khi lọc.
  for (const id of ["inc-xa-thinh", "inc-xa-my", "inc-xa-son", "inc-chua-ro-xa"]) {
    await expect(page.locator(`[data-id="${id}"]`)).toBeVisible();
  }

  // Chọn hai xã trong ô chọn xã (nằm trong ô tìm, mở bằng icon kính lúp).
  await page.getByRole("button", { name: "Tìm", exact: true }).click();
  const filter = page.getByRole("combobox", { name: /xã/i });
  await expect(filter, "Ô chọn xã của bộ lọc nhiều xã").toBeVisible();
  await filter.click();
  await filter.fill("hoa my");
  await page.getByRole("option", { name: /Xã Hòa Mỹ/ }).first().click();
  await filter.fill("son thanh");
  await page.getByRole("option", { name: /Xã Sơn Thành/ }).first().click();

  // Gõ tên cũ không dấu thì thấy gợi ý tên xã mới tương ứng.
  await filter.fill("hoa thinh");
  await expect(page.getByRole("option", { name: /Xã Hòa Thịnh/ }).first()).toBeVisible();
  await filter.fill("");

  // Sự vụ chưa gán xã vẫn hiện trong nhóm "Chưa rõ xã", không bị bộ lọc ẩn.
  await expect(page.locator('[data-id="inc-chua-ro-xa"]')).toBeVisible();
  await expect(page.locator('[data-id="inc-chua-ro-xa"]')).toContainText("Chưa rõ xã");

  // Tải lại trang vẫn giữ hai xã đã chọn: chỉ còn hai xã đó cộng nhóm "Chưa rõ xã".
  await page.reload();
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(queue.getByRole("option")).toHaveCount(3);
  await expect(page.locator('[data-id="inc-xa-my"]')).toBeVisible();
  await expect(page.locator('[data-id="inc-xa-son"]')).toBeVisible();
  await expect(page.locator('[data-id="inc-xa-thinh"]')).toBeHidden();
  await expect(page.locator('[data-id="inc-chua-ro-xa"]')).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("phim tat", async ({ page, request }) => {
  test.setTimeout(120_000);
  // Ba sự vụ; ZZZ3 nằm ngoài bộ lọc để chứng minh J/K đi theo thứ tự ĐANG HIỂN THỊ.
  await mockRestart(request, [
    makeIncident("inc-phim-1", "PHT1", { urgency: 0.9 }),
    makeIncident("inc-phim-2", "PHT2", { urgency: 0.8 }),
    makeIncident("inc-phim-3", "ZZZ3", { urgency: 0.7 }),
  ]);
  const external = await blockExternal(page);
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  await expect(queue.getByRole("option")).toHaveCount(3);

  // Ô tìm mở bằng kính lúp ở hàng chip (H-05).
  await page.getByRole("button", { name: "Tìm", exact: true }).click();
  const search = page.getByLabel("Tìm theo mã phiếu hoặc địa danh");
  await search.fill("PHT");
  await expect(queue.getByRole("option")).toHaveCount(2);
  await queue.getByRole("option").first().click();
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-phim-1");

  // Phần đã có (AC-F12-21): J/K theo danh sách đang lọc, "/" vào ô tìm, gõ trong ô nhập không chuyển dòng.
  await page.keyboard.press("j");
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-phim-2");
  await page.keyboard.press("k");
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-phim-1");
  await page.keyboard.press("/");
  await expect(search).toBeFocused();
  await search.fill("");
  await page.keyboard.type("j");
  await expect(search).toHaveValue("j");
  // Gõ "j" trong ô tìm không đổi sự vụ đang mở. Không dòng nào khớp chữ "j" nên danh sách rỗng, và F12 T056: danh sách rỗng
  // không được trỏ `aria-activedescendant` tới một dòng không còn trên trang.
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toHaveAccessibleName("Phiếu sự vụ PHT1");
  await expect(queue.getByRole("option")).toHaveCount(0);
  await expect(queue).not.toHaveAttribute("aria-activedescendant");

  // Dựng chỗ đã có cho bảng phím tắt: bỏ lọc, chọn dòng đầu. F12 T056: dòng không còn nút, tiêu điểm đứng ở danh sách và
  // `aria-activedescendant` chỉ dòng đang chọn.
  await search.fill("");
  await queue.getByRole("option").first().click();
  await expect(queue).toBeFocused();

  await page.keyboard.press("Shift+Slash");
  const help = page.getByRole("dialog", { name: /Phím tắt/ });
  await expect(help).toBeVisible();
  await expect(help).toContainText("chuyển sự vụ");
  await page.keyboard.press("Escape");
  await expect(help).toBeHidden();
  await expect(queue).toBeFocused();
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-phim-1");

  // Esc đóng phiếu: tiêu điểm về danh sách, con trỏ còn ở dòng vừa đóng; Enter mở lại, ↓ đi tiếp từ đó.
  await page.keyboard.press("ArrowDown");
  const panel = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await expect(panel).toHaveAccessibleName("Phiếu sự vụ PHT2");
  await page.keyboard.press("Escape"); // ô tìm đang mở: lùi một bước
  await expect(search).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await expect(queue).toBeFocused();
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-phim-2");
  await page.keyboard.press("Enter");
  await expect(panel).toHaveAccessibleName("Phiếu sự vụ PHT2");
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await page.keyboard.press("ArrowDown");
  await expect(panel).toHaveAccessibleName("Phiếu sự vụ ZZZ3");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("the chuyen giao", async ({ page, request }) => {
  // AC-F12-20: gợi ý nơi nhận, người trực tự gọi rồi bấm; hệ thống không gọi thay và không đổi mức.
  await mockRestart(request, [makeIncident("inc-chuyen-1", "CHG1", { priority: "P1" })]);
  const external = await blockExternal(page);
  await page.goto("/?id=inc-chuyen-1");
  const panel = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  const openCard = async () => {
    await panel.getByRole("button", { name: "Thao tác khác" }).click();
    await page.getByRole("menuitem", { name: "Chuyển 113, 114, 115" }).click();
    return panel.getByRole("region", { name: "Chuyển 113, 114, 115" });
  };

  let card = await openCard();
  await expect(card.getByText("Cấp cứu 115", { exact: true })).toBeVisible();
  await expect(card.getByText("Ca nhẹ báo trạm y tế xã.", { exact: false })).toBeVisible();
  await expect(card.getByRole("link", { name: "Gọi Cấp cứu 115, số 115" })).toHaveAttribute("href", "tel:115");
  await expect(card.getByText("Hệ thống không tự gọi.", { exact: false })).toBeVisible();
  await expect(card.getByRole("list", { name: "Đã chuyển giao" })).toHaveCount(0);

  // Chọn nơi khác thì số gọi đổi theo.
  await card.getByLabel("Nơi nhận").selectOption("114");
  await expect(card.getByRole("link", { name: "Gọi Cứu nạn, cứu hộ 114, số 114" })).toHaveAttribute("href", "tel:114");
  await card.getByLabel("Nơi nhận").selectOption("115");
  await card.getByRole("button", { name: "Đã chuyển" }).click();
  await expect(page.getByText("Đã ghi nhận chuyển giao")).toBeVisible();
  await expect(card).toHaveCount(0);

  // Mở lại (hay người trực khác mở): thấy 115 đã được gọi, không bấm lại được, vẫn chuyển thêm nơi khác được.
  card = await openCard();
  await expect(card.getByRole("list", { name: "Đã chuyển giao" })).toContainText(/Đã chuyển Cấp cứu 115 lúc \d{2}:\d{2}/);
  await expect(card.getByRole("button", { name: "Đã ghi nhận" })).toBeDisabled();
  await card.getByLabel("Nơi nhận").selectOption("114");
  await expect(card.getByRole("button", { name: "Đã chuyển" })).toBeEnabled();
  await expect(panel.getByText("P1", { exact: true }).first()).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

// Danh sách ĐẦU TIÊN chụp trước khi luồng trực tiếp nối, về sau khi nối: sự vụ tới ở giữa không nằm trong cả hai.
test("su vu toi luc trang vua mo", async ({ page, request }) => {
  await blockExternal(page);
  await mockRestart(request, [makeIncident("inc-co-san", "MOCKSAN", { priority: "P2" })]);
  let streams = 0;
  page.on("request", (r) => (streams += Number(r.url().includes("/api/events"))));
  let emitted = () => {};
  const beforeStream = new Promise<void>((done) => (emitted = done));
  await page.route("**/api/events*", async (route) => {
    await beforeStream;
    await route.continue();
  });
  let first = true;
  await page.route("**/api/incidents", async (route) => {
    if (!first) return route.continue();
    first = false;
    const snapshot = await route.fetch();
    await mockEmit(request, "incident.upserted", makeIncident("inc-luc-mo", "MOCKMO", { priority: "P1" }));
    emitted();
    await expect.poll(() => streams).toBeGreaterThan(0);
    await page.waitForTimeout(1_000);
    return route.fulfill({ response: snapshot }).catch(() => undefined); // trang đã bỏ lượt đọc này
  });
  await page.goto("/");
  await expect(page.locator('[data-id="inc-co-san"]')).toBeVisible();
  await expect(page.locator('[data-id="inc-luc-mo"]')).toBeVisible({ timeout: 5_000 });
  await page.unrouteAll({ behavior: "ignoreErrors" }); // trang không chờ lượt đọc bị giữ 1 giây ở trên
});

test("hang loc muc uu tien hien tron bon muc khi so dem co hai chu so", async ({ page, request }) => {
  const external = await blockExternal(page);
  // Đúng bốn số đếm sau khi phát hết S1.
  const counts = { P1: 21, CHO_NGUOI_DUYET: 15, P2: 12, P3: 11 } as const;
  const incidents = (Object.keys(counts) as (keyof typeof counts)[]).flatMap((priority) =>
    Array.from({ length: counts[priority] }, (_, i) =>
      makeIncident(`inc-${priority}-${i}`, `${priority.slice(0, 2)}${String(i).padStart(4, "0")}`, { priority }),
    ),
  );
  await mockRestart(request, incidents);
  await page.goto("/");
  const row = page.getByRole("group", { name: "Lọc theo mức ưu tiên" });
  await expect(row.getByRole("button")).toHaveCount(4);
  await expect(row.getByRole("button").last()).toHaveText(/P3\s*11/);
  for (const width of [1280, 1440, 1920]) {
    await page.setViewportSize({ width, height: 800 });
    await expect
      .poll(() => row.evaluate((el) => el.scrollWidth - el.clientWidth), { message: `Hàng lọc bị cắt ở bề rộng ${width}` })
      .toBeLessThanOrEqual(0);
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
