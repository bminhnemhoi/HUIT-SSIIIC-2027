import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { blockExternal, mockReset } from "./fixtures/console";
import { API } from "./helpers";

/**
 * F32 T040 (AC-F32-20, phần màn hình của AC-F32-06, 21, 22): soạn một đợt điểm danh, xem trước, người chỉ huy gửi, sáu số
 * chạy theo từng câu trả lời của bộ giả lập, rồi đóng đợt. Chạy với MÁY CHỦ GIẢ: bộ giả lập thật trả lời sau 1–15 phút,
 * nên ở đây ca kiểm giữ nhịp, gọi từng câu trả lời một. Hành vi của bộ giả lập thật có `test_checkin_simulator.py` lo.
 */
const mock = async (request: APIRequestContext, step: string) => {
  const res = await request.post(`${API}/__mock/quan-tri`, { data: { step } });
  expect(res.ok(), await res.text()).toBeTruthy();
  return (await res.json()) as { result: string };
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

const panel = (page: Page) => page.getByRole("region", { name: /điểm danh/ });
/** Số của một ô đếm: nhãn đứng trước số trong cây trợ năng. */
const number = (page: Page, label: string) =>
  page.getByLabel("Kết quả điểm danh").locator("div").filter({ has: page.getByText(label, { exact: true }) }).locator("dd");

test.beforeEach(async ({ page, request }) => {
  await mockReset(request);
  await blockExternal(page);
});
test.afterEach(async ({ request }) => mockReset(request));

async function draftByHamlet(page: Page) {
  await page.getByRole("button", { name: "Soạn đợt mới" }).click();
  await page.getByLabel("Xã", { exact: true }).selectOption({ label: "Xã Hòa Thịnh" });
  await page.getByRole("checkbox", { name: /Thôn Mỹ Xuân 1/ }).check();
  await page.getByRole("button", { name: "Xem trước người nhận" }).click();
  await expect(page.getByRole("heading", { name: "4 hộ sẽ nhận tin" })).toBeVisible();
}

test("soan, duyet, sau so chay theo tung cau tra loi, dong dot", async ({ page, request }) => {
  test.setTimeout(90_000);
  const external = await blockExternal(page);
  // Tới bằng mục "Việc khác" của thanh icon: màn phải tìm được, không chỉ mở bằng đường dẫn.
  await page.goto("/");
  await page.getByRole("button", { name: "Việc khác" }).click();
  await page.getByRole("link", { name: "Điểm danh an toàn" }).click();
  await expect(page).toHaveURL(/\/diem-danh$/);
  await draftByHamlet(page);

  // Bản xem trước năm loại hộ (AC-F32-06): số ở ngoài, mã hộ sau một lần bấm.
  await expect(panel(page)).toContainText("Trong vùng có 8 hộ. 4 hộ không nhắn được");
  for (const group of ["Chưa có số liên hệ", "Dùng chung một số", "Đang có sự vụ", "Đang ở đợt điểm danh khác", "Sẽ nhận tin"]) {
    await expect(panel(page).locator("summary").filter({ hasText: group })).toBeVisible();
  }
  await panel(page).locator("summary").filter({ hasText: "Sẽ nhận tin" }).click();
  await expect(panel(page)).toContainText("HO-24130-001, HO-24130-002, HO-24130-003, HO-24130-004");
  await expect(panel(page)).toContainText("Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán.");

  // Cán bộ trực soạn được nhưng không gửi được.
  await expect(page.getByRole("button", { name: "Duyệt và gửi" })).toHaveCount(0);
  await expect(panel(page)).toContainText("Báo người chỉ huy mở màn này để xem và gửi.");
  await role(page, "Người chỉ huy");
  await page.getByRole("button", { name: "Duyệt và gửi" }).click();
  const confirm = page.getByRole("alertdialog");
  await expect(confirm).toContainText("Gửi tin điểm danh cho 4 hộ ở Xã Hòa Thịnh?");
  await expect(confirm).toContainText("Đợt mô phỏng");
  let approvals = 0;
  page.on("request", (r) => r.method() === "POST" && r.url().includes(":approve") && approvals++);
  await confirm.getByRole("button", { name: "Gửi cho 4 hộ" }).dblclick();
  await expect(page.getByLabel("Kết quả điểm danh")).toBeVisible();
  expect(approvals, "bấm đúp không gửi hai lần").toBe(1);

  await expect(panel(page).getByText("Mô phỏng", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Cho hộ giả trả lời (mô phỏng)" }).click();
  await expect(panel(page)).toContainText("Câu trả lời đang tới là mô phỏng, không phải người thật.");
  await expect(page.getByRole("button", { name: /Cho hộ giả trả lời/ })).toHaveCount(0);

  // Ba hộ nhận được tin, một hộ không. Mỗi câu trả lời phải lên màn hình trong 2 giây và tổng không đổi.
  const LABEL: Record<string, string> = { on: "Ổn", can_giup: "Cần giúp", tra_loi_khac: "Trả lời khác", da_so_tan: "Đã sơ tán" };
  const tiles = ["Cần giúp", "Chưa trả lời", "Trả lời khác", "Ổn", "Đã sơ tán", "Chưa gửi được"];
  await expect(page.getByLabel("Kết quả điểm danh").locator("dt")).toHaveText(tiles);
  await expect(number(page, "Chưa gửi được")).toHaveText("1");
  for (let left = 2; left >= 1; left--) {
    const { result } = await mock(request, "tra-loi");
    await expect(number(page, LABEL[result]), `${result} phải hiện trong 2 giây`).toHaveText("1", { timeout: 2000 });
    await expect(number(page, "Chưa trả lời")).toHaveText(String(left), { timeout: 2000 });
    const values = (await page.getByLabel("Kết quả điểm danh").locator("dd").allTextContents()).map(Number);
    expect(values.reduce((a, b) => a + b, 0), "sáu số cộng lại bằng số hộ nhận tin").toBe(4);
  }
  await expect(panel(page)).toContainText("Tổng 4 hộ nhận tin.");
  await expect(page.getByRole("heading", { name: "1 hộ cần giúp" })).toBeVisible();

  // Còn một hộ im lặng: đóng đợt phải nói rõ hộ đó vẫn chưa rõ tình trạng, và tổng kết không coi im lặng là an toàn.
  await page.getByRole("button", { name: "Đóng đợt" }).click();
  await expect(confirm).toContainText("1 hộ chưa trả lời vẫn là chưa rõ tình trạng");
  await confirm.getByRole("button", { name: "Đóng đợt" }).click();
  await expect(panel(page)).toContainText("do người chỉ huy đóng sớm");
  await expect(panel(page)).toContainText("Im lặng không phải là an toàn");
  await panel(page).locator("summary").filter({ hasText: "Cần giúp" }).click();
  await expect(panel(page).getByRole("link", { name: "Mở sự vụ" })).toHaveAttribute("href", "/?id=inc-mock-1");
  await expect(page.getByRole("button", { name: "Đóng đợt" })).toHaveCount(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("huy ban nhap phai ghi ly do", async ({ page }) => {
  await page.goto("/diem-danh");
  await role(page, "Người chỉ huy");
  await draftByHamlet(page);
  await page.getByRole("button", { name: "Bỏ nháp này" }).click();
  await expect(page.getByRole("button", { name: "Bỏ nháp này" })).toBeDisabled();
  await page.getByLabel("Lý do hủy").fill("Chọn nhầm thôn");
  await page.getByRole("button", { name: "Bỏ nháp này" }).click();
  await expect(page.getByRole("heading", { name: "Đợt này đã hủy" })).toBeVisible();
});

test("ve vung tren ban do roi soan dot", async ({ page }) => {
  await page.goto("/diem-danh");
  await page.getByRole("button", { name: "Soạn đợt mới" }).click();
  await page.getByText("Vẽ vùng", { exact: true }).click();
  const draw = page.getByRole("region", { name: "Vẽ vùng" });
  const next = page.getByRole("button", { name: "Xem trước người nhận" });
  await expect(next).toBeDisabled();
  await draw.getByRole("button", { name: "Nhập bằng tọa độ" }).click();
  for (const at of ["13,05 109,18", "13,05 109,20", "13,07 109,20", "13,07 109,18"]) {
    await draw.getByPlaceholder("13,05123 109,18234").last().fill(at);
    await draw.getByRole("button", { name: "Thêm đỉnh" }).click();
  }
  await expect(next, "vòng chưa đóng thì chưa thành vùng").toBeDisabled();
  await draw.getByRole("button", { name: "Đóng vòng" }).click();
  const sent = page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/api/checkins"));
  await next.click();
  const body = (await sent).postDataJSON() as { area: { kind: string; polygon: number[][] }; commune_code: string | null };
  expect(body.area.kind).toBe("polygon");
  expect(body.area.polygon.length).toBeGreaterThanOrEqual(4);
  expect(body.commune_code, "vùng vẽ: máy chủ tự chọn xã đông hộ nhất").toBeNull();
  await expect(panel(page)).toContainText("Vùng vẽ còn 2 hộ của xã khác, cần mở đợt riêng.");
});

test("doi truong khong xem duoc diem danh", async ({ page }) => {
  await page.goto("/diem-danh");
  const asked: string[] = [];
  await role(page, "Đội trưởng");
  await expect(page.getByText("Cán bộ trực và người chỉ huy mới xem được đợt điểm danh.")).toBeVisible();
  page.on("request", (r) => r.url().includes("/api/checkins") && asked.push(r.url()));
  await page.waitForTimeout(1500);
  expect(asked, "vai không có quyền thì không gọi, để nhật ký không đầy dòng từ chối").toEqual([]);
});
