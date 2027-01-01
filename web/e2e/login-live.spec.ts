import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * F26 quickstart bước 3 đến 6 trên giao diện, với MÁY CHỦ THẬT ở chế độ đăng nhập (T027). `login.spec.ts` đã lo từng hộp thoại
 * bằng máy chủ giả; ở đây kiểm hai phía khớp nhau: cookie phiên, phạm vi xã, mật khẩu trước khi duyệt, khóa tạm và nhật ký.
 *
 * Chỉ khai báo khi `NEXT_PUBLIC_AUTH_MODE=login`. Cần bốn tài khoản tổng hợp chung mật khẩu `FIELD_CONTACT_TEST_PASSWORD`:
 * `FIELD_CONTACT_TEST_COMMANDER` (chỉ huy Xã Hòa Thịnh, 22276), `LOGIN_TEST_OTHER_COMMUNE` (chỉ huy xã khác),
 * `LOGIN_TEST_ADMIN` (quản trị) và `LOGIN_TEST_LOCKED` (tài khoản bị khóa ở ca cuối). Không đặt lại dữ liệu của máy chủ này.
 */
const env = (name: string) => process.env[name] ?? "";
const PASSWORD = env("FIELD_CONTACT_TEST_PASSWORD");
const CHIEF = env("FIELD_CONTACT_TEST_COMMANDER");

interface Entry {
  seq: number;
  action: string;
  actor_id: string;
  payload: Record<string, unknown>;
}

const apiLogin = async (on: APIRequestContext, user: string, password = PASSWORD) =>
  on.post(`${API}/api/auth/login`, { data: { user_id: user, password } });
const signIn = async (page: Page, user: string, password = PASSWORD) => {
  await page.getByLabel("Mã người dùng").fill(user);
  await page.getByLabel("Mật khẩu").fill(password);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
};

if (env("NEXT_PUBLIC_AUTH_MODE") === "login") {
  let admin: APIRequestContext;
  const trail = async () => {
    const res = await admin.get(`${API}/api/ledger?limit=5000`);
    expect(res.ok(), await res.text()).toBe(true);
    return (await res.json()) as Entry[];
  };
  const by = (rows: Entry[], actor: string) => rows.filter((e) => e.actor_id === actor).map((e) => e.action);

  test.beforeAll(async ({ playwright }) => {
    admin = await playwright.request.newContext();
    const res = await apiLogin(admin, env("LOGIN_TEST_ADMIN"));
    expect(res.ok(), await res.text()).toBe(true);
  });
  test.afterAll(async () => admin.dispose());

  test("buoc 3: dang nhap that, thanh trang thai noi ai va vai gi, vai tu khai bi bo qua", async ({ page }) => {
    const external = await blockExternal(page);
    await page.goto("/dieu-dong");
    await expect(page).toHaveURL(/\/dang-nhap\?tiep=%2Fdieu-dong$/);
    await signIn(page, CHIEF);
    await expect(page).toHaveURL(/\/dieu-dong$/);
    const bar = page.getByLabel("Trạng thái hệ thống");
    await expect(bar.getByRole("button", { name: /^Tài khoản .*, vai Người chỉ huy$/ })).toBeVisible();
    await expect(bar).toContainText("Luồng trực tiếp đang mở");
    const me = await page.request.get(`${API}/api/auth/me`, { headers: { "X-Actor-Id": "ke-gia", "X-Actor-Role": "quan_tri" } });
    expect(await me.json()).toMatchObject({ user_id: CHIEF, role: "chi_huy" });
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });

  test("buoc 4: chi huy xa khac khong mo duoc su vu cua xa nay, man hinh noi ly do, nhat ky ghi", async ({ page }) => {
    await blockExternal(page);
    const { incident_id: id } = await postMessage(admin, {
      text: `Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với (ca thử ${Date.now().toString(36)})`,
      sender_kind: "nan_nhan",
    });
    const other = env("LOGIN_TEST_OTHER_COMMUNE");
    const before = by(await trail(), other).filter((a) => a === "AUTH:TU_CHOI").length;
    await page.goto(`/dang-nhap?tiep=${encodeURIComponent(`/?id=${id}`)}`);
    await signIn(page, other);
    await expect(page.getByText("Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách").first()).toBeVisible();
    await expect(page.locator(`[data-id="${id}"]`), "hàng đợi cũng không có sự vụ này").toHaveCount(0);
    const rows = (await trail()).filter((e) => e.actor_id === other && e.action === "AUTH:TU_CHOI");
    expect(rows.length).toBeGreaterThan(before);
    expect(JSON.stringify(rows.at(-1)!.payload)).toContain("pham_vi_xa");
  });

  test("buoc 5: duyet dieu dong phai nhap lai mat khau, nhat ky ghi xac thuc lai roi moi ghi duyet", async ({ page }) => {
    test.setTimeout(90_000);
    await blockExternal(page);
    await postMessage(admin, {
      text: `Nhà 4 người có cụ già kẹt trên gác, nước tới ngực ở thôn Mỹ Hòa xã Hòa Thịnh, cứu với (ca thử ${Date.now().toString(36)})`,
      sender_kind: "nan_nhan",
    });
    await page.goto("/dang-nhap?tiep=/dieu-dong");
    await signIn(page, CHIEF);
    await page.getByRole("button", { name: "Đề xuất phương án" }).click();
    await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
    await page.getByRole("alertdialog").getByRole("button").last().click();
    const ask = page.getByRole("dialog", { name: "Nhập lại mật khẩu để quyết định" });
    await ask.getByLabel(`Mật khẩu của ${CHIEF}`).fill(PASSWORD);
    await ask.getByRole("button", { name: "Gửi quyết định" }).click();
    await expect(ask).toHaveCount(0);
    await expect.poll(async () => by(await trail(), CHIEF)).toContain("PLAN:DA_DUYET");
    const mine = by(await trail(), CHIEF);
    const approved = mine.lastIndexOf("PLAN:DA_DUYET");
    expect(mine.slice(0, approved).lastIndexOf("AUTH:XAC_THUC_LAI"), "xác thực lại đứng trước lần duyệt").toBeGreaterThanOrEqual(0);
  });

  test("buoc 6: sai nam lan thi khoa tam, man hinh noi khoa toi luc nao, chuoi nhat ky van hop le", async ({ page }) => {
    await blockExternal(page);
    const user = env("LOGIN_TEST_LOCKED");
    await page.goto("/dang-nhap");
    for (let i = 0; i < 5; i++) {
      await signIn(page, user, "sai-mat-khau");
      await expect(page.getByLabel("Mật khẩu")).toHaveValue("");
      await expect(page.getByRole("alert").filter({ hasText: /không đúng|tạm khóa/ })).toBeVisible();
    }
    await signIn(page, user);
    await expect(page.getByRole("alert").filter({ hasText: /Tài khoản tạm khóa tới \d{2}:\d{2}/ })).toBeVisible();
    expect((await apiLogin(page.request, user)).status()).toBe(423);
    expect((await trail()).some((e) => e.action === "AUTH:KHOA_TAM")).toBe(true);
    const verify = await admin.get(`${API}/api/ledger/verify`);
    expect(await verify.json()).toMatchObject({ valid: true });
    expect((await page.request.get(`${API}/api/ledger/verify`)).status(), "không có phiên thì không đọc được").toBe(401);
  });
}
