import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { API, assignIncident } from "./helpers";
import { blockExternal, makeIncident, mockEmit, mockReset } from "./fixtures/console";

/**
 * F26 T018 (AC-F26-16, AC-F26-17), F12 T059: đăng nhập, phiên hết hạn giữa chừng, nhập lại mật khẩu trước khi duyệt. Chạy
 * với MÁY CHỦ GIẢ ở chế độ đăng nhập (`/__mock/auth`): máy chủ thật chỉ đổi chế độ lúc khởi động.
 *
 * Mật khẩu ở đây là chuỗi tổng hợp của máy chủ giả, không phải mật khẩu thật.
 */
const PASSWORD = "chuoi-thu-nghiem";

const mockAuth = async (request: APIRequestContext, data: Record<string, unknown>) =>
  expect((await request.post(`${API}/__mock/auth`, { data })).ok()).toBeTruthy();
/** Những yêu cầu bị máy chủ giả từ chối vì thiếu cookie phiên. */
const refused = async (request: APIRequestContext) =>
  ((await (await request.get(`${API}/__mock/auth`)).json()) as { refused: string[] }).refused;

test.beforeEach(async ({ request }) => {
  await mockReset(request);
  await mockAuth(request, { mode: "login" });
});
test.afterEach(async ({ request }) => mockReset(request));

async function signIn(page: Page, user: string) {
  await page.getByLabel("Mã người dùng").fill(user);
  await page.getByLabel("Mật khẩu").fill(PASSWORD);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
}

const status = (page: Page) => page.getByLabel("Trạng thái hệ thống");
const expiredDialog = (page: Page) => page.getByRole("dialog", { name: "Phiên đăng nhập đã hết hạn" });

test("dang nhap roi ve dung man dang mo", async ({ page, request }) => {
  const external = await blockExternal(page);
  await page.goto("/bao-cao?muc=nhat-ky");
  await expect(page).toHaveURL(/\/dang-nhap\?tiep=%2Fbao-cao%3Fmuc%3Dnhat-ky$/);

  await page.getByLabel("Mã người dùng").fill("truc-xa-a");
  await page.getByLabel("Mật khẩu").fill("sai");
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "không đúng" })).toHaveText("Mã người dùng hoặc mật khẩu không đúng");
  await expect(page.getByLabel("Mật khẩu"), "sai thì xóa mật khẩu, giữ mã người dùng").toHaveValue("");
  await expect(page.getByLabel("Mã người dùng")).toHaveValue("truc-xa-a");

  const before = await refused(request);
  await signIn(page, "truc-xa-a");
  await expect(page).toHaveURL(/\/bao-cao\?muc=nhat-ky$/);

  // Ai và vai gì hiện trên dải trạng thái; ô chọn vai demo biến mất vì vai lấy từ tài khoản.
  await expect(status(page).getByRole("button", { name: "Tài khoản Trực xã A, vai Cán bộ trực xã" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Vai trò demo" })).toHaveCount(0);
  await expect(status(page)).toContainText("Luồng trực tiếp đang mở");
  expect(await refused(request), "sau khi đăng nhập, mọi yêu cầu và luồng sự kiện đều mang cookie").toEqual(before);

  // Tải lại trang vẫn còn phiên; đăng xuất thì về trang đăng nhập và không vào lại được bằng nút quay lại.
  await page.reload();
  await page.getByRole("button", { name: /^Tài khoản Trực xã A/ }).click();
  await expect(page.getByLabel("Tài khoản", { exact: true })).toContainText("truc-xa-a");
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page, "tự đăng xuất thì không giữ đường về của người cũ").toHaveURL(/\/dang-nhap$/);
  await page.goto("/dieu-dong");
  await expect(page).toHaveURL(/\/dang-nhap\?tiep=%2Fdieu-dong$/);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("mo so nhat ky khong tu goi viec vai do khong duoc lam", async ({ page }) => {
  await blockExternal(page);
  const verified: string[] = [];
  page.on("request", (r) => r.url().endsWith("/api/ledger/verify") && verified.push(r.method()));
  // Máy chủ ghi mỗi lần gọi trái vai vào chính sổ nhật ký, nên chỉ mở màn thôi thì không được gọi.
  await page.goto("/dang-nhap?tiep=/bao-cao?muc=nhat-ky");
  await signIn(page, "truc-xa-a");
  await expect(page.getByText("Người chỉ huy và quản trị kiểm tra được chuỗi.")).toBeVisible();
  await expect(status(page)).toContainText("Luồng trực tiếp đang mở");
  await expect(page.getByRole("button", { name: "Kiểm tra chuỗi" })).toHaveCount(0);
  expect(verified).toEqual([]);
  // Cũng không bảo đổi "vai trò demo" khi ô đó không còn trên màn.
  await page.goto("/dien-tap");
  await expect(page.getByText("Nhờ người có vai đó thao tác.")).toBeVisible();

  await page.getByRole("button", { name: /^Tài khoản Trực xã A/ }).click();
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await signIn(page, "chi-huy-a");
  await page.goto("/bao-cao?muc=nhat-ky");
  await expect(page.getByRole("button", { name: "Kiểm tra chuỗi" })).toBeVisible();
  await expect.poll(() => verified.length, "người chỉ huy vẫn thấy đầu chuỗi mà không phải bấm").toBeGreaterThan(0);
});

test("dien truoc khi ma trang tai xong: chu con nguyen, mat khau khong len dia chi", async ({ page }) => {
  await blockExternal(page);
  let release: () => void = () => undefined;
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/_next/static/**/*.js", async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/dang-nhap", { waitUntil: "commit" });
  await expect(page.locator("form")).toHaveAttribute("method", "post");
  await page.getByLabel("Mã người dùng").fill("truc-xa-a");
  await page.getByLabel("Mật khẩu").fill("sai-chuoi");
  release();
  // Trang chưa gắn xong thì nút gửi theo cách của trình duyệt; đợi tới khi mã trang đang chạy.
  await expect(page.getByText("Quên mật khẩu hay chưa có tài khoản")).toBeVisible();
  await page.waitForLoadState("networkidle");
  await expect(page.getByLabel("Mã người dùng")).toHaveValue("truc-xa-a");
  await expect(page.getByLabel("Mật khẩu")).toHaveValue("sai-chuoi");
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.getByText("Mã người dùng hoặc mật khẩu không đúng")).toBeVisible();
  await expect(page.getByLabel("Mã người dùng")).toHaveValue("truc-xa-a");
});

test("duong quay lai tro sang trang khac thi dang nhap xong van o trong he thong", async ({ page }) => {
  const external = await blockExternal(page);
  // Trình duyệt bỏ ký tự tab: "/<tab>/xau.example" thành "//xau.example", tức một trang khác.
  await page.goto("/dang-nhap?tiep=/%09/xau.example/dang-nhap");
  await signIn(page, "truc-xa-a");
  await expect(status(page)).toBeVisible();
  expect(external).toEqual([]);
});

test("trang khac khong nhung duoc ban truc vao khung", async ({ request }) => {
  for (const path of ["/", "/dang-nhap", "/gui-yeu-cau"]) {
    const headers = (await request.get(path)).headers();
    expect(headers["content-security-policy"], path).toBe("frame-ancestors 'none'");
    expect(headers["x-content-type-options"], path).toBe("nosniff");
  }
});

test("tai khoan nhieu vai phai chon vai", async ({ page }) => {
  await blockExternal(page);
  await page.goto("/dang-nhap");
  await signIn(page, "hai-vai");
  const role = page.getByLabel("Tài khoản này có nhiều vai. Chọn vai cho ca này");
  await role.selectOption({ label: "Đội trưởng" });
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "không nhận vai đó" })).toBeVisible();
  await role.selectOption({ label: "Người chỉ huy" });
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(status(page).getByRole("button", { name: /vai Người chỉ huy$/ })).toBeVisible();
});

/** Đánh dấu trang đang mở: còn dấu nghĩa là trang chưa được tải lại, nên dữ liệu và chữ của người trước còn trong đó. */
const mark = (page: Page) => page.evaluate(() => void Object.assign(window, { nguoiTruoc: true }));
const marked = (page: Page) => page.evaluate(() => "nguoiTruoc" in window).catch(() => true);

test("nguoi sau khong thay man cua nguoi truoc", async ({ page, context, request }) => {
  await blockExternal(page);
  await page.goto("/dang-nhap?tiep=/dieu-dong");
  await signIn(page, "chi-huy-a");
  await expect(page).toHaveURL(/\/dieu-dong$/);
  const other = await context.newPage();
  await blockExternal(other);
  await other.goto("/bao-cao");
  const account = (p: Page, name: string) => status(p).getByRole("button", { name: new RegExp(`^Tài khoản ${name}`) });
  await expect(account(other, "Chỉ huy A")).toBeVisible();
  await mark(page);
  await mark(other);

  // Hết phiên rồi người khác dùng máy: thẻ còn lại không được đổi tên ngay trên màn hình của người trước.
  await mockAuth(request, { expire: true });
  await expect(expiredDialog(page)).toBeVisible();
  await page.getByRole("link", { name: "Dùng tài khoản khác" }).click();
  await signIn(page, "truc-xa-a");
  await expect(account(page, "Trực xã A")).toBeVisible();
  await expect(account(other, "Trực xã A")).toBeVisible();
  expect(await marked(other), "thẻ kia phải tải lại").toBe(false);

  // Tự đăng xuất: mọi thẻ đóng màn, người sau vào trang đầu của vai mình.
  await mark(page);
  await mark(other);
  await account(page, "Trực xã A").click();
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page).toHaveURL(/\/dang-nhap$/);
  await expect(other).toHaveURL(/\/dang-nhap$/);
  await expect.poll(async () => [await marked(page), await marked(other)]).toEqual([false, false]);
});

test("het phien giua chung khong mat chu dang go", async ({ page, request }) => {
  await blockExternal(page);
  await page.goto("/dang-nhap");
  await signIn(page, "truc-xa-a");
  await expect(status(page)).toContainText("Luồng trực tiếp đang mở");

  const call = page.getByRole("alertdialog", { name: "Nhập cuộc gọi" });
  await expect(async () => {
    await page.keyboard.press("c");
    await expect(call).toBeVisible({ timeout: 1000 });
  }).toPass({ timeout: 15_000 });
  const text = "Cuộc gọi tổng hợp: nước lên tới mái, 3 người ở thôn 2 xã Hòa Thịnh";
  await call.getByLabel("Nội dung cuộc gọi").fill(text);

  // Phiên hết đúng lúc bấm gửi: máy chủ chưa ghi gì, hộp nhập lại mật khẩu phủ lên và biểu mẫu nằm nguyên bên dưới.
  await mockAuth(request, { expire: true });
  await call.getByRole("button", { name: "Ghi cuộc gọi" }).click();
  await expect(expiredDialog(page)).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(expiredDialog(page), "hết phiên thì không bỏ qua hộp này được").toBeVisible();
  const messages = async () => ((await (await request.get(`${API}/health`)).json()) as { messages: number }).messages;
  expect(await messages(), "không ghi gì khi phiên đã hết").toBe(0);

  await expiredDialog(page).getByLabel("Mật khẩu của truc-xa-a").fill("sai");
  await expiredDialog(page).getByRole("button", { name: "Đăng nhập lại" }).click();
  await expect(expiredDialog(page).getByRole("alert")).toHaveText("Mật khẩu không đúng");
  await expiredDialog(page).getByLabel("Mật khẩu của truc-xa-a").fill(PASSWORD);
  await page.keyboard.press("Enter");
  await expect(expiredDialog(page)).toHaveCount(0);

  await expect(call.getByLabel("Nội dung cuộc gọi")).toHaveValue(text);
  await expect(status(page)).toContainText("Luồng trực tiếp đang mở");
  await call.getByRole("button", { name: "Ghi cuộc gọi" }).click();
  await expect(call.getByTestId("ticket-code")).toBeVisible();
  expect(await messages(), "bấm lại thì ghi đúng một lần").toBe(1);
});

test("het phien khi dang ngoi xem thi man hinh giu nguyen", async ({ page, request }) => {
  await blockExternal(page);
  await page.goto("/dang-nhap");
  await signIn(page, "truc-xa-a");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option")).toHaveCount(2);
  // Không bấm gì: lần đọc nền kế tiếp bị từ chối là đủ để hỏi lại, và hàng đợi không bị thay bằng câu báo lỗi.
  await mockAuth(request, { expire: true });
  await expect(expiredDialog(page)).toBeVisible();
  await expect(page.locator('[data-id="inc-mock-1"]')).toBeAttached();
  await expect(page.getByText("Thiếu danh tính demo")).toHaveCount(0);
});

test("doi truong dang nhap thi bam xem duoc so nguoi bao", async ({ page, request }) => {
  const external = await blockExternal(page);
  // Dựng lệnh ở chế độ demo rồi mới bật đăng nhập: phương án của máy chủ giả đòi nhập lại mật khẩu khi duyệt.
  await mockAuth(request, { mode: "demo" });
  const inc = await assignIncident(request, { text: "Nước ngập tới mái, 3 người kẹt trên nóc nhà", phone: "0900000111" });
  await mockAuth(request, { mode: "login" });
  await page.goto("/dang-nhap?tiep=/doi");
  await signIn(page, "doi-truong-a");
  // Tài khoản đã gắn đội: mở ra là đúng đội mình, không chọn được đội khác.
  const own = page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio");
  await expect(own).toHaveCount(1);
  await expect(own).toBeChecked();
  const contact = page.getByRole("article", { name: `Nhiệm vụ ${inc.ticket_code}` }).getByRole("region", { name: "Liên lạc" });
  await expect(contact.getByText("Gọi qua bàn trực")).toHaveCount(0);
  await expect(page.getByText("0900000111")).toHaveCount(0);
  await contact.getByRole("button", { name: "Xem số" }).click();
  await expect(contact.getByRole("link", { name: "Gọi 0900000111" })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nhap lai mat khau truoc khi duyet dieu dong", async ({ page, request }) => {
  await blockExternal(page);
  await mockEmit(request, "incident.upserted", makeIncident("inc-mock-2", "MOCK02", { state: "PROPOSED" }));
  await mockAuth(request, {
    mode: "login",
    plan: {
      plan_id: "plan-mock-phien",
      solver: "greedy",
      solver_version: "mock",
      objective: "",
      closures_snapshot: "",
      assignments: [
        { incident_id: "inc-mock-2", team_id: "team-mock-1", mode: "ca_no", eta_minutes: 12, route_ref: null },
      ],
      unassigned: [],
      status: "DE_XUAT",
      approver_id: null,
      created_at: new Date().toISOString(),
    },
  });
  const decision = async () =>
    ((await (await request.get(`${API}/__mock/auth`)).json()) as { plan: { status: string; approver_id: string | null } }).plan;

  await page.goto("/dang-nhap?tiep=/dieu-dong");
  await signIn(page, "chi-huy-a");
  await expect(status(page)).toContainText("Luồng trực tiếp đang mở");
  await page.getByRole("button", { name: /^Phê duyệt 1 lệnh$/ }).click();
  const confirm = page.getByRole("alertdialog");
  const send = confirm.getByRole("button").last();
  await send.click();
  const ask = page.getByRole("dialog", { name: "Nhập lại mật khẩu để quyết định" });
  await expect(ask).toBeVisible();

  // Đóng hộp mật khẩu: nói rõ là chưa gửi, phương án giữ nguyên.
  await ask.getByRole("button", { name: "Quay lại" }).click();
  await expect(confirm).toContainText("Chưa nhập lại mật khẩu nên phương án giữ nguyên.");
  expect((await decision()).status).toBe("DE_XUAT");

  await send.click();
  await ask.getByLabel("Mật khẩu của chi-huy-a").fill("sai");
  await ask.getByRole("button", { name: "Gửi quyết định" }).click();
  await expect(ask.getByRole("alert")).toHaveText("Mật khẩu không đúng");
  await ask.getByLabel("Mật khẩu của chi-huy-a").fill(PASSWORD);
  await ask.getByRole("button", { name: "Gửi quyết định" }).click();
  await expect(ask).toHaveCount(0);
  await expect.poll(decision).toMatchObject({ status: "DA_DUYET", approver_id: "chi-huy-a" });
});
