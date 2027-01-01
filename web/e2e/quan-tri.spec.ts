import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { blockExternal, makeIncident, mockEmit, mockReset } from "./fixtures/console";
import { API } from "./helpers";

/**
 * Ba màn ít mở hằng ngày, gom sau nút "Việc khác": tổng quan theo xã (F33, bản chỉ đọc), bàn 113 mô phỏng (F36), phản ánh
 * về dữ liệu cá nhân (F28 T073). Chạy với MÁY CHỦ GIẢ: người chỉ huy duyệt thẻ gửi 113 ở màn khác, nên ở đây ca kiểm
 * duyệt hộ bằng `/__mock/quan-tri`.
 */
const mock = async (request: APIRequestContext, data: Record<string, unknown>) => {
  const res = await request.post(`${API}/__mock/quan-tri`, { data });
  expect(res.ok(), await res.text()).toBeTruthy();
};

const role = async (page: Page, label: string) => {
  const picker = page.getByRole("combobox", { name: "Vai trò demo" }).first();
  // Bấm trước khi mã trang chạy thì danh sách không mở: bấm lại tới khi thấy mục cần chọn.
  await expect(async () => {
    if ((await picker.getAttribute("aria-expanded")) !== "true") await picker.click({ timeout: 1000 });
    await expect(page.getByRole("option", { name: label })).toBeVisible({ timeout: 1000 });
  }).toPass({ timeout: 15_000 });
  await page.getByRole("option", { name: label }).click();
  await expect(picker).toHaveText(label);
};

let external: string[];
test.beforeEach(async ({ page, request }) => {
  await mockReset(request);
  external = await blockExternal(page);
});
test.afterEach(async ({ request }) => {
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  await mockReset(request);
});

test("viec khac chi hien viec cua vai dang ngoi", async ({ page }) => {
  await page.goto("/bao-cao");
  const menu = page.getByRole("dialog", { name: "Việc khác" });
  const seen = async () => {
    await page.getByRole("button", { name: "Việc khác" }).click();
    const links = await menu.getByRole("link").allTextContents();
    await page.keyboard.press("Escape");
    await expect(menu).toHaveCount(0);
    return links;
  };
  expect(await seen()).toEqual(["Điểm danh an toàn", "Tổng quan theo xã", "Bàn 113 (mô phỏng)"]);
  await role(page, "Người chỉ huy");
  expect(await seen()).toEqual(["Điểm danh an toàn", "Tổng quan theo xã", "Bàn 113 (mô phỏng)", "Phản ánh về dữ liệu cá nhân"]);
  await role(page, "Quản trị viên");
  expect(await seen()).toEqual(["Tổng quan theo xã", "Phản ánh về dữ liệu cá nhân"]);
  await role(page, "Đội trưởng");
  await expect(page.getByRole("button", { name: "Việc khác" })).toHaveCount(0);

  // Màn hẹp: cùng nút đó nằm ở thanh đáy.
  await page.setViewportSize({ width: 390, height: 844 });
  await role(page, "Cán bộ trực xã");
  // Sáu mục vẫn nằm trên một dòng và trong màn hình, kể cả máy nhỏ 360.
  for (const width of [390, 360]) {
    await page.setViewportSize({ width, height: 844 });
    const nav = page.getByRole("navigation", { name: "Màn hình" }).filter({ visible: true });
    const spill = await nav.evaluate((el) => {
      const box = el.getBoundingClientRect();
      return [...el.querySelectorAll("a, button")]
        .filter((n) => {
          const range = document.createRange();
          range.selectNodeContents(n);
          const r = range.getBoundingClientRect();
          return r.top < box.top || r.bottom > box.bottom || r.left < 0 || r.right > window.innerWidth || r.height > 40;
        })
        .map((n) => n.textContent);
    });
    expect(spill, `thanh đáy ở ${width}: mục bị cắt`).toEqual([]);
    await expect(nav.locator("a, button")).toHaveCount(6);
  }
  await page.getByRole("button", { name: "Việc khác" }).click();
  await menu.getByRole("link", { name: "Tổng quan theo xã" }).click();
  await expect(page).toHaveURL(/\/tinh$/);
  await expect(menu).toHaveCount(0);
});

test("tong quan theo xa: moi xa mot hang, qua tai len dau, noi ro so tu mot ban truc", async ({ page, request }) => {
  await page.goto("/tinh");
  await expect(page.getByText("chưa phải nhiều xã gửi về")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Chưa xã nào quá tải" })).toBeVisible();
  const rows = page.getByRole("row");
  const cells = (name: string) => rows.filter({ has: page.getByRole("rowheader", { name }) }).getByRole("cell");
  await expect(cells("Xã Hòa Thịnh")).toHaveText(["2", "1", "1"]);
  // Xã không có sự vụ được gấp lại, bấm mới hiện.
  await expect(page.getByRole("rowheader", { name: "Phường Đông Hòa" })).toHaveCount(0);
  await page.getByRole("button", { name: "Hiện cả 3 xã không có sự vụ" }).click();
  await expect(cells("Phường Đông Hòa")).toHaveText(["0", "0", "0"]);
  await page.getByRole("button", { name: "Chỉ hiện xã đang có sự vụ" }).click();

  // Ba sự vụ P1 mới ở Hòa Mỹ chưa có đội: xã đó quá tải và lên đầu, không phải tải lại trang.
  const at = (commune: string) => ({ ...makeIncident("x", "X").location, commune });
  for (const n of [1, 2, 3]) await mockEmit(request, "incident.upserted", makeIncident(`inc-hm-${n}`, `HM${n}`, { location: at("Hòa Mỹ") }));
  await expect(page.getByRole("heading", { name: "1 xã quá tải" })).toBeVisible();
  await expect(rows.nth(1)).toContainText("Xã Hòa MỹQuá tải");
  await expect(cells("Xã Hòa Mỹ")).toHaveText(["3", "3", "3"]);
  await expect(cells("Tổng")).toHaveText(["5", "4", "4"]);

  // Sự vụ chưa rõ xã vẫn có hàng riêng, không lẫn vào xã nào.
  await mockEmit(request, "incident.upserted", makeIncident("inc-kr", "KR1", { priority: "P2", location: at("") }));
  await expect(cells("Chưa rõ xã")).toHaveText(["1", "0", "0"]);

  await role(page, "Đội trưởng");
  await expect(page.getByText("mới xem được tổng quan theo xã")).toBeVisible();
  await expect(page.getByRole("table")).toHaveCount(0);
});

test("ban 113 mo phong: de nghi, ben nhan doc dung goi, tra loi; ban hong thi noi ro", async ({ page, request }) => {
  test.setTimeout(90_000);
  await page.goto("/?id=inc-mock-1");
  await page.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name: "Chuyển 113, 114, 115" }).click();
  await page.getByLabel("Nơi nhận", { exact: true }).selectOption("113");
  const card = page.getByRole("region", { name: "Thẻ điện tử tới bàn 113 mô phỏng" });
  await card.getByText("Gửi kèm thẻ điện tử (mô phỏng)").click();

  // Việc không thuộc 113 thì không có nút gửi, chỉ có số phải gọi.
  await card.getByLabel("Việc gì đang xảy ra").selectOption({ label: "Cháy" });
  await expect(card).toContainText("Cháy không thuộc 113: hãy gọi 114.");
  await expect(card.getByRole("link", { name: "Gọi 114" })).toHaveAttribute("href", "tel:114");
  await expect(card.getByRole("button", { name: /Đề nghị gửi/ })).toHaveCount(0);

  await card.getByLabel("Việc gì đang xảy ra").selectOption({ label: "Trộm cướp" });
  await expect(card).toContainText("Người chỉ huy duyệt thì thẻ mới đi. Vẫn phải gọi 113.");
  let proposed = 0;
  page.on("request", (r) => r.method() === "POST" && r.url().endsWith("/api/interop/handoffs") && proposed++);
  await card.getByRole("button", { name: "Đề nghị gửi thẻ mô phỏng" }).dblclick();
  await expect(card.getByRole("status")).toHaveText("Chờ người chỉ huy duyệt, chưa gửi gì.");
  await expect(card).toContainText("Gọi 113 ngay nếu chưa gọi");
  expect(proposed, "bấm đúp không lập hai thẻ").toBe(1);
  await expect(card.locator("dt"), "thẻ còn chờ duyệt thì ai mở phiếu cũng đọc được nó sẽ gửi gì").toHaveCount(7);

  // Chưa duyệt thì bàn kia chưa nhận gì.
  await card.getByRole("link", { name: "Xem ở bàn 113 mô phỏng" }).click();
  const banner = page.getByText("Mô phỏng. Không có 113 thật ở đây, không gói nào rời khỏi máy này.");
  await expect(banner).toBeVisible();
  await expect(page.getByText("Chưa nhận gói nào.")).toBeVisible();
  await expect(page.getByRole("region", { name: "Chưa tới bàn này" })).toContainText("Chờ người chỉ huy duyệt, chưa gửi gì");

  await mock(request, { step: "duyet-the" });
  const read = page.getByRole("region", { name: "Bên nhận đọc được" });
  await expect(read.locator("dt")).toHaveText(["Mã sự vụ", "Loại việc", "Mức", "Số người", "Vị trí", "Xã", "Báo lần đầu"]);
  await expect(read).toContainText("Trộm cướp");
  const answer = page.getByRole("region", { name: "Bàn 113 mô phỏng trả lời" });
  await expect(answer).toContainText("Nhận gói, cấp mã MP-113-0001");
  await expect(answer).toContainText("Đã nhận");
  await expect(page.getByRole("region", { name: "Chưa tới bàn này" })).toHaveCount(0);
  await page.mouse.wheel(0, 2000);
  await expect(banner, "cuộn tới đâu cũng thấy chữ mô phỏng").toBeInViewport();

  // Người chỉ huy diễn tập lúc bàn kia hỏng: gói sau báo chưa gửi được, không im lặng.
  await expect(page.getByText("Diễn tập lúc bàn nhận trục trặc")).toHaveCount(0);
  await role(page, "Người chỉ huy");
  await page.getByText("Diễn tập lúc bàn nhận trục trặc").click();
  const saved = page.waitForResponse((r) => r.request().method() === "PUT" && r.url().endsWith("/api/interop/desk"));
  await page.getByLabel("Bàn nhận mô phỏng đang").selectOption({ label: "Không trả lời kịp" });
  expect((await saved).status()).toBe(200);
  await request.post(`${API}/api/interop/handoffs`, {
    headers: { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" },
    data: { incident_id: "inc-mock-2", kind: "gay_roi" },
  });
  await mock(request, { step: "duyet-the" });
  await expect(page.getByRole("region", { name: "Chưa tới bàn này" })).toContainText("Chưa gửi được, hãy gọi 113.");

  // Quay lại sự vụ: thẻ đã tới bàn mô phỏng thì vẫn phải nói 113 thật chưa biết gì.
  await page.getByRole("link", { name: "Mở sự vụ ở bàn trực" }).click();
  await page.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name: "Chuyển 113, 114, 115" }).click();
  await page.getByLabel("Nơi nhận", { exact: true }).selectOption("113");
  await expect(card.getByRole("status")).toHaveText("Bàn 113 mô phỏng đã nhận thẻ.");
  await expect(card).toContainText("113 thật chưa biết việc này: gọi 113 nếu chưa gọi");
});

test("the 113 dang cho duyet ma su vu doi: noi ro va de nghi lai duoc ngay", async ({ page, request }) => {
  await page.goto("/?id=inc-mock-1");
  await page.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name: "Chuyển 113, 114, 115" }).click();
  await page.getByLabel("Nơi nhận", { exact: true }).selectOption("113");
  const card = page.getByRole("region", { name: "Thẻ điện tử tới bàn 113 mô phỏng" });
  const propose = async (kind: string) => {
    await card.getByLabel("Việc gì đang xảy ra").selectOption({ label: kind });
    await card.getByRole("button", { name: "Đề nghị gửi thẻ mô phỏng" }).click();
    await expect(card.getByRole("status")).toHaveText("Chờ người chỉ huy duyệt, chưa gửi gì.");
  };
  await card.getByText("Gửi kèm thẻ điện tử (mô phỏng)").click();
  await propose("Trộm cướp");

  // Chọn nhầm loại việc: đổi được khi thẻ còn chờ, và thôi giữa chừng thì thẻ cũ còn nguyên.
  await card.getByRole("button", { name: "Đổi loại việc" }).click();
  await card.getByText("Gửi kèm thẻ điện tử (mô phỏng)").click();
  await expect(card.locator("dd").nth(1)).toHaveText("Trộm cướp");
  await card.getByRole("button", { name: "Đổi loại việc" }).click();
  await propose("Gây rối trật tự");
  await expect(card.locator("dd").nth(1)).toHaveText("Gây rối trật tự");

  // Hỏi lại được số người: thẻ đang chờ không duyệt được nữa, người đề nghị phải biết và có nút để làm.
  await expect(card.locator("dd").nth(3)).toHaveText("3");
  await mockEmit(request, "incident.upserted", makeIncident("inc-mock-1", "MOCK01", { people_count: 7 }));
  await expect(card).toContainText("Thông tin sự vụ đã đổi nên thẻ này không duyệt được nữa.");
  await card.getByRole("button", { name: "Đề nghị lại" }).click();
  await propose("Gây rối trật tự");
  await expect(card.locator("dd").nth(3)).toHaveText("7");
  await expect(card).not.toContainText("không duyệt được nữa");
});

test("nguoi chi huy doc duoc the 113 se gui gi ngay o hang cho duyet va trong hop xac nhan", async ({ page }) => {
  const card = "Mã sự vụ: inc-mock-1\nLoại việc: Trộm cướp\nMức: P1\nVị trí: 13.06000, 109.19000";
  await page.route("**/api/policy/pending", (route) =>
    route.fulfill({
      json: [
        {
          action_id: "act-113",
          action: "GUI_DOI_TAC",
          incident_id: "inc-mock-1",
          requested_by: { kind: "human", id: "truc-xa-demo", role: "truc_xa" },
          requested_at: new Date().toISOString(),
          expires_at: null,
          rules: [{ rule_id: "POL-010", verdict: "HOI_NGUOI", reason_vi: "Gửi thông tin ra ngoài phải có người duyệt." }],
          body_vi: card,
          status: "CHO",
          decided_by: null,
          decided_at: null,
          note: "",
        },
      ],
    }),
  );
  await page.addInitScript(() => localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })));
  await page.goto("/dieu-dong");
  const item = page.getByRole("region", { name: /^Chờ người có thẩm quyền/ }).getByRole("list", { name: "Việc đang chờ quyết" }).getByRole("listitem").first();
  await expect(item.getByLabel("Nội dung sẽ gửi")).toHaveText(card, { useInnerText: true });
  await item.getByRole("button", { name: /^Duyệt/ }).click();
  await expect(page.getByRole("alertdialog")).toContainText("Loại việc: Trộm cướp");
  await expect(page.getByRole("alertdialog")).toContainText("Vị trí: 13.06000, 109.19000");
});

test("dong mo phong cua ban 113 khong bi thanh tren che khi thanh cao them", async ({ page, request }) => {
  const outage = (on: boolean) =>
    request.post(`${API}/api/mode/simulate-outage`, { headers: { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" }, data: { on } });
  await page.setViewportSize({ width: 390, height: 480 });
  expect((await outage(true)).ok()).toBeTruthy();
  for (const kind of ["trom_cuop", "gay_roi", "danh_nhau"])
    for (const incident_id of ["inc-mock-1", "inc-mock-2"])
      await request.post(`${API}/api/interop/handoffs`, { headers: { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" }, data: { incident_id, kind } });
  await page.goto("/ban-113");
  await expect(page.getByRole("status", { name: "Chế độ vận hành" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Chưa tới bàn này" })).toBeVisible();
  const banner = page.getByText("Mô phỏng. Không có 113 thật ở đây");
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(80);
  await expect
    .poll(() =>
      banner.evaluate((el) => {
        const r = el.getBoundingClientRect();
        return [r.top + 3, r.bottom - 3].every((y) => document.elementFromPoint(r.left + r.width / 2, y) === el);
      }),
    )
    .toBe(true);
  await outage(false);
});

test("sua phan anh roi gui lai sau khi rot mang: xa nhan duoc ban sua", async ({ page, request }) => {
  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByText("Phản ánh về dữ liệu của tôi").click();
  // Máy chủ đã lưu nhưng câu trả lời không về tới máy người dân.
  let drop = true;
  const keys: (string | undefined)[] = [];
  await page.route("**/api/messages", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    keys.push(route.request().headers()["idempotency-key"]);
    if (!drop) return route.continue();
    await route.fetch();
    await route.abort("connectionreset");
  });
  const send = page.getByRole("button", { name: "Gửi phản ánh" });
  await page.getByLabel("Bạn muốn gì").fill("tôi muốn xem dữ liệu của mình");
  await send.click();
  await expect(page.getByText("Chưa gửi được. Nội dung của bạn vẫn còn")).toBeVisible();
  await send.click(); // gửi lại y nguyên: vẫn là phản ánh đó
  await expect.poll(() => keys.length).toBe(2);
  await expect(page.getByText("Chưa gửi được. Nội dung của bạn vẫn còn")).toBeVisible();
  expect(keys[1]).toBe(keys[0]);

  drop = false;
  await page.getByLabel("Bạn muốn gì").fill("tôi muốn xóa dữ liệu của mình");
  await page.getByLabel(/Số để cán bộ trả lời/).fill("0900000001");
  await send.click();
  await expect(page.getByRole("status")).toContainText("Đã nhận phản ánh về dữ liệu cá nhân");
  const saved = (await (
    await request.get(`${API}/api/data-requests`, { headers: { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" } })
  ).json()) as { text: string; has_contact: boolean }[];
  expect(saved.map((r) => [r.text, r.has_contact])).toEqual([
    ["Phản ánh: tôi muốn xóa dữ liệu của mình", true],
    ["Phản ánh: tôi muốn xem dữ liệu của mình", false],
  ]);
});

test("phan anh ve du lieu ca nhan: nguoi dan gui, chi huy tra loi roi dong", async ({ page, request }) => {
  test.setTimeout(90_000);
  // Một phản ánh cũ đã quá hạn trả lời, để thấy việc gấp lên đầu.
  await mock(request, { text: "Phản ánh: xin xóa số cũ của tôi", days_ago: 3 });

  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByRole("textbox", { name: "Mã phiếu" }).fill("MOCK01");
  await page.getByRole("button", { name: "Tra cứu" }).click();
  await expect(page.getByText("Cập nhật lúc")).toBeVisible();
  await page.getByText("Phản ánh về dữ liệu của tôi").click();
  await page.getByLabel("Bạn muốn gì").fill("tôi muốn xem dữ liệu của mình");
  await page.getByLabel(/Số để cán bộ trả lời/).fill("0900000001");
  await page.getByRole("button", { name: "Gửi phản ánh" }).dblclick();
  await expect(page.getByRole("status")).toHaveText(
    "Đã nhận phản ánh về dữ liệu cá nhân, mã PA0002. Ban Chỉ huy xã sẽ trả lời trong 2 ngày làm việc. Giữ mã này khi liên hệ lại.",
  );

  await page.goto("/phan-anh");
  await expect(page.getByText("Người chỉ huy và quản trị viên mới xem được các phản ánh này.")).toBeVisible();
  await role(page, "Người chỉ huy");
  const waiting = page.getByRole("list", { name: "Đang chờ" }).locator("> li");
  await expect(waiting).toHaveCount(2);
  await expect(waiting.first()).toContainText("xin xóa số cũ của tôi");
  await expect(waiting.first().locator("summary")).toContainText("Quá hạn 1 ngày");
  await expect(waiting.first()).toContainText("Người này không để lại số.");

  const mine = waiting.filter({ hasText: "tôi muốn xem dữ liệu của mình" });
  await expect(mine.locator("summary")).toContainText("Còn 1 ngày");
  await mine.locator("summary").click();
  await expect(mine).toContainText("MOCK01");
  await mine.getByRole("button", { name: "Xem số để gọi lại" }).click();
  await expect(mine.getByRole("link", { name: "0900000001" })).toBeVisible();
  await expect(mine).toContainText("Lần xem số này đã ghi vào nhật ký.");
  await mine.getByLabel("Người này yêu cầu gì").selectOption({ label: "Xem dữ liệu của mình (hạn 10 ngày)" });
  await mine.getByRole("button", { name: "Ghi là đã trả lời" }).click();
  await expect(mine.locator("summary")).toContainText("Còn 9 ngày");

  // Yêu cầu xem dữ liệu thì không được lấy lý do "đang ứng phó thiên tai"; không làm được thì phải ghi đã báo ra sao.
  await expect(mine.getByRole("radio")).toHaveCount(2);
  await mine.getByLabel("Không làm được").check();
  await expect(mine.getByRole("button", { name: "Đóng phản ánh" })).toBeDisabled();
  await mine.getByLabel("Đã báo người đó thế nào").fill("Đã gọi báo chưa có bản dữ liệu");
  await mine.getByRole("button", { name: "Đóng phản ánh" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Đóng phản ánh" }).click();
  await expect(waiting).toHaveCount(1);
  await page.getByText("1 phản ánh đã đóng").click();
  await expect(page.getByRole("list", { name: "Đã đóng" })).toContainText("Đã gọi báo chưa có bản dữ liệu");

  // Quản trị viên xử lý được nhưng không xem được số.
  await role(page, "Quản trị viên");
  await waiting.first().getByLabel("Người này yêu cầu gì").selectOption({ label: "Xóa dữ liệu (hạn 20 ngày)" });
  await waiting.first().getByRole("button", { name: "Ghi là đã trả lời" }).click();
  await expect(waiting.first().getByLabel("Không áp dụng khi đang ứng phó thiên tai")).toBeVisible();
  await expect(page.getByRole("button", { name: "Xem số để gọi lại" })).toHaveCount(0);
});

test("tin co loi keu cuu gui nham muc phan anh van la tin cau cuu", async ({ page }) => {
  await page.goto("/gui-yeu-cau");
  await page.getByRole("tab", { name: "Tra mã phiếu" }).click();
  await page.getByText("Phản ánh về dữ liệu của tôi").click();
  await page.getByLabel("Bạn muốn gì").fill("chưa ai tới, nhà tôi ngập rồi");
  await page.getByRole("button", { name: "Gửi phản ánh" }).click();
  await expect(page.getByRole("status")).toContainText("Đã ghi nhận, chưa phải xác nhận cứu hộ.");
});
