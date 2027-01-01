import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { IncidentDetail } from "../src/lib/api/types";
import type { IncidentImage } from "../src/lib/media-evidence";
import { makeIncident, mockDetail, mockEmit, mockReset, mockRestart } from "./fixtures/console";
import { API, blockExternal } from "./helpers";

/**
 * Phiếu đang mở trên bàn trực: lời báo "Tôi vẫn còn nguy hiểm" của người dân (F16), chữ đang gõ không mất khi có sự vụ mới,
 * khi bấm Esc hay khi máy chủ hỏng (F12), và kết quả gọi lại nói đúng điều đã xảy ra (F10). Chỉ chạy với MÁY CHỦ GIẢ.
 * Dữ liệu TỔNG HỢP.
 */
test.beforeEach(async ({ request, page }) => {
  await mockReset(request);
  await blockExternal(page);
});

const rowOf = (page: Page, id: string) => page.locator(`[role="option"][data-id="${id}"]`);
const ticketOf = (page: Page, code: string) => page.getByRole("complementary", { name: `Phiếu sự vụ ${code}` });
const actionsOf = (page: Page) => page.getByRole("region", { name: "Thao tác của người trực" });
const reply = async (request: APIRequestContext, code: string, kind: "an_toan" | "con_nguy_hiem") =>
  expect((await request.post(`${API}/api/tickets/${code}/reply`, { data: { kind } })).ok()).toBe(true);

test("người dân bấm vẫn còn nguy hiểm: báo ngay, ở lại trên hàng đợi, phiếu và danh sách gọi lại tới khi có người gặp được họ", async ({
  page,
  request,
}) => {
  test.setTimeout(120_000);
  await mockRestart(request, [
    makeIncident("inc-dau", "DAU001", { urgency: 0.95, verification: "da_xac_minh" }),
    makeIncident("inc-dan", "DAN001", {
      priority: "P2",
      urgency: 0.4,
      state: "ASSIGNED",
      assigned_team_id: "team-mock-1",
      verification: "da_xac_minh",
    }),
  ]);
  await page.goto("/");
  const row = rowOf(page, "inc-dan");
  await expect(row).toBeVisible();
  await expect(row).not.toContainText("còn nguy hiểm");
  await expect(ticketOf(page, "DAU001")).toBeVisible();

  await reply(request, "DAN001", "con_nguy_hiem");
  const toast = page.locator("[data-sonner-toast]").filter({ hasText: "Dân báo còn nguy hiểm" });
  await expect(toast).toBeVisible();
  await expect(row).toContainText("Dân báo còn nguy hiểm");
  await expect(row).toContainText("Mức P2"); // máy không tự nâng mức

  // Không phải thông báo thoáng qua: mở lại trang vẫn còn.
  await toast.getByRole("button", { name: "Xem" }).click();
  await expect(ticketOf(page, "DAN001")).toBeVisible();
  await page.reload();
  const panel = ticketOf(page, "DAN001");
  const notice = panel.getByText(/^Người dân báo vẫn còn nguy hiểm lúc \d{2}:\d{2}, chưa có ai liên lạc lại\.$/);
  await expect(notice).toBeVisible();
  await expect(row).toContainText("Dân báo còn nguy hiểm");
  await expect(page.getByRole("button", { name: "1 nơi cần gọi lại" })).toBeVisible(); // đã xác minh vẫn phải gọi

  // Gọi không được thì chưa ai biết họ ra sao: lời báo còn đó.
  await panel.getByRole("button", { name: "Ghi kết quả gọi lại" }).click();
  await actionsOf(page).getByText("Chưa gọi được", { exact: true }).click();
  await actionsOf(page).getByRole("button", { name: "Ghi kết quả", exact: true }).click();
  await expect(page.getByText("Đã ghi kết quả gọi lại").first()).toBeVisible();
  await expect(notice).toBeVisible();

  await panel.getByRole("button", { name: "Ghi kết quả gọi lại" }).click();
  await actionsOf(page).getByText("Còn nguy hiểm", { exact: true }).click();
  await actionsOf(page).getByRole("button", { name: "Ghi kết quả", exact: true }).click();
  await expect(notice).toHaveCount(0);
  await expect(row).not.toContainText("còn nguy hiểm");
  await expect(page.getByRole("button", { name: /nơi cần gọi lại/ })).toHaveCount(0);
});

test("đang ghi gọi lại ở phiếu tự mở: sự vụ mới lên đầu hàng không đổi phiếu; Esc đầu tiên không xóa chữ", async ({ page, request }) => {
  await mockRestart(request, [makeIncident("inc-tu-mo", "TUMO01", { urgency: 0.5 })]);
  await page.goto("/");
  const panel = ticketOf(page, "TUMO01");
  await expect(panel).toBeVisible(); // chưa ai chọn dòng nào
  await actionsOf(page).getByRole("tab", { name: "Gọi lại" }).click();
  const where = actionsOf(page).getByLabel("Ở đâu, theo mốc gần nhà?");
  await where.fill("sau trường mẫu giáo");

  await mockEmit(request, "incident.upserted", makeIncident("inc-moi", "MOI001", { urgency: 1 }));
  await expect(page.locator('[role="option"]').first()).toContainText("MOI001");
  await expect(panel).toBeVisible();
  await expect(where).toHaveValue("sau trường mẫu giáo");

  await where.press("Escape");
  await expect(where).toHaveValue("sau trường mẫu giáo");
  await expect(where).not.toBeFocused();
  await page.keyboard.press("Escape"); // không còn ở trong ô: lùi một bước như thường
  await expect(where).toHaveCount(0);
  await expect(panel).toBeVisible();
});

test("máy chủ hỏng lúc đang ghi gọi lại: chữ còn nguyên, phiếu nói đang hiện bản cũ, có lại thì tự hết", async ({ page, request }) => {
  await mockRestart(request, [makeIncident("inc-hong", "HONG01")]);
  await page.goto("/?id=inc-hong");
  const panel = ticketOf(page, "HONG01");
  await actionsOf(page).getByRole("tab", { name: "Gọi lại" }).click();
  const where = actionsOf(page).getByLabel("Ở đâu, theo mốc gần nhà?");
  await where.fill("cạnh chùa thôn 2");
  const detail = (url: URL) => url.pathname === "/api/incidents/inc-hong";
  await page.route(detail, (route) => route.fulfill({ status: 503, json: { detail: "đang khởi động lại" }, headers: { "access-control-allow-origin": "*" } }));
  await mockEmit(request, "incident.upserted", makeIncident("inc-hong", "HONG01", { reports: 2 }));
  await expect(panel.getByText(/^Chưa cập nhật được, đang hiện bản lúc \d{2}:\d{2}\.$/)).toBeVisible({ timeout: 30_000 });
  await expect(where).toHaveValue("cạnh chùa thôn 2");

  await page.unroute(detail);
  await mockEmit(request, "incident.upserted", makeIncident("inc-hong", "HONG01", { reports: 3 }));
  await expect(panel.getByText(/Chưa cập nhật được/)).toHaveCount(0);
  await expect(where).toHaveValue("cạnh chùa thôn 2");
});

test("ghi đã an toàn: form nói trước sự vụ có đóng không, và đúng như vậy sau khi ghi", async ({ page, request }) => {
  await mockRestart(request, [
    makeIncident("inc-thieu", "THIEU1", { state: "NEED_INFO", urgency: 0.9 }),
    makeIncident("inc-lenh", "LENH01", { state: "ASSIGNED", assigned_team_id: "team-mock-1", urgency: 0.5 }),
  ]);
  const record = async (id: string) => {
    await page.goto(`/?id=${id}`);
    await actionsOf(page).getByRole("tab", { name: "Gọi lại" }).click();
    await actionsOf(page).getByText("Đã an toàn", { exact: true }).click();
  };
  await record("inc-thieu");
  await expect(actionsOf(page).getByText("Ghi xong thì sự vụ đóng lại.")).toBeVisible();
  await actionsOf(page).getByRole("button", { name: "Ghi kết quả", exact: true }).click();
  await expect(page.locator("[data-sonner-toast]")).toContainText("Sự vụ đã đóng.");
  await expect(rowOf(page, "inc-thieu")).toHaveCount(0);

  await record("inc-lenh");
  await expect(actionsOf(page).getByText("Sự vụ chưa đóng. Báo người chỉ huy thu hồi lệnh của đội.")).toBeVisible();
  await actionsOf(page).getByRole("button", { name: "Ghi kết quả", exact: true }).click();
  await expect(page.locator("[data-sonner-toast]").first()).toContainText("Sự vụ chưa đóng.");
  await expect(rowOf(page, "inc-lenh")).toContainText("gọi lại: an toàn");
});

test("ảnh có dấu hiệu nguy hiểm chưa ai xem: thấy được ở hàng đợi và trên phiếu, bấm là tới ảnh", async ({ page, request }) => {
  await mockRestart(request, [makeIncident("inc-anh", "ANH001", { priority: "P3", image_count: 1, open_image_flags: 1 })]);
  const image: IncidentImage = {
    image_id: "anh-1",
    msg_id: "tin-1",
    media_url: "/api/media/anh-1",
    status: "khong_mo_ta",
    captured_at: null,
    captured_at_vi: "không rõ giờ chụp",
    geo_hint_vi: null,
    observation: null,
    flags: [
      {
        flag_id: "co-1",
        kind: "dau_hieu_tinh_mang_trong_anh",
        status: "mo",
        reason_vi: "Có người trên mái nhà",
      } as IncidentImage["flags"][number],
    ],
  };
  await mockDetail(request, "inc-anh", { images: [image] } as Partial<IncidentDetail>);
  await page.goto("/?id=inc-anh");
  await expect(rowOf(page, "inc-anh")).toContainText("Ảnh cần xem");
  const panel = ticketOf(page, "ANH001");
  await expect(panel.getByText("Ảnh có dấu hiệu nguy hiểm tính mạng, chưa có người xem.")).toBeVisible();
  await panel.getByRole("button", { name: "Xem ảnh" }).click();
  await expect(panel.getByRole("tab", { name: /^Bằng chứng/ })).toHaveAttribute("aria-selected", "true");
});
