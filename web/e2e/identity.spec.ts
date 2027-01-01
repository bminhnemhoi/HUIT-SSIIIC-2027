import { expect, test } from "@playwright/test";
import { API, blockExternal } from "./helpers";

/** F26 T012 (AC-F26-14): ở chế độ demo có danh tính "Quản trị viên" để chọn, và ô chọn nói rõ đây là danh tính demo. */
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

test("quan tri vien trong danh tinh demo", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  const picker = page.getByRole("combobox", { name: "Vai trò demo" }).first();
  await picker.click();
  await expect(page.getByText("Danh tính demo", { exact: true })).toBeVisible();
  await expect(page.getByRole("option")).toHaveText(["Cán bộ trực xã", "Người chỉ huy", "Đội trưởng", "Quản trị viên"]);

  // Chọn xong thì mọi yêu cầu có danh tính mang đúng vai quản trị, và lựa chọn còn nguyên sau khi tải lại trang.
  const asAdmin = page.waitForRequest((r) => r.url().endsWith("/api/incidents") && r.headers()["x-actor-role"] === "quan_tri");
  await page.getByRole("option", { name: "Quản trị viên" }).click();
  expect((await asAdmin).headers()["x-actor-id"]).toBe("quan-tri-demo");
  await page.reload();
  await expect(page.getByRole("combobox", { name: "Vai trò demo" }).first()).toHaveText("Quản trị viên");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("che do demo khong doi dang nhap", async ({ page }) => {
  await blockExternal(page);
  const auth: string[] = [];
  page.on("request", (r) => r.url().includes("/api/auth/") && auth.push(r.url()));
  await page.goto("/bao-cao");
  await expect(page.getByRole("combobox", { name: "Vai trò demo" })).toBeVisible();
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");
  await expect(page).toHaveURL(/\/bao-cao$/);
  // Mở nhầm trang đăng nhập thì được chỉ về bàn trực, không có ô mật khẩu.
  await page.goto("/dang-nhap");
  await expect(page.getByText("Máy chủ đang chạy chế độ demo, không cần đăng nhập.")).toBeVisible();
  await expect(page.getByLabel("Mật khẩu")).toHaveCount(0);
  await page.getByRole("link", { name: "Về bàn trực" }).click();
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  expect(auth, "chế độ demo không được gọi điểm đăng nhập").toEqual([]);
});
