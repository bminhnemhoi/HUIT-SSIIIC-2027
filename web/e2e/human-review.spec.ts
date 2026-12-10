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

  test("Đội trưởng không thấy thẻ Đổi mức và Duyệt, vẫn có Gọi lại và Ghim vị trí", async ({ page }) => {
    const actions = await openFirstIncidentAs(page, "doi_truong", "doi-truong-demo");
    await expect(actions.getByRole("tab", { name: "Gọi lại" })).toBeVisible();
    await expect(actions.getByRole("tab", { name: "Ghim vị trí" })).toBeVisible();
    await expect(actions.getByRole("tab", { name: "Đổi mức" })).toHaveCount(0);
    await expect(actions.getByRole("tab", { name: "Duyệt" })).toHaveCount(0);
    await expect(actions.getByText("với vai trò Đội trưởng")).toBeVisible();
  });

  test("Người trực thấy lời nhắc dữ liệu cá nhân; lý do toàn khoảng trắng thì không gửi được", async ({ page }) => {
    const actions = await openFirstIncidentAs(page, "truc_xa", "truc-xa-demo");
    await actions.getByRole("tab", { name: "Đổi mức" }).click();
    const panel = actions.getByRole("tabpanel");
    await expect(panel.getByText("Không ghi họ tên, số điện thoại")).toBeVisible();
    await panel.getByLabel("Mức mới").selectOption("P2");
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
