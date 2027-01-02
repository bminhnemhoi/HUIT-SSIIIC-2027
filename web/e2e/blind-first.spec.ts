import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { blockExternal } from "./fixtures/console";
import { postMessage } from "./helpers";

/**
 * F13 T026: đánh giá độc lập trước cho ca có thể là P1 (US5, AC-F13-04, AC-F13-18..20).
 *
 * Phần đã có ở máy chủ (PR #109): bật chế độ lúc đang chạy và che mức, điểm, lý do của máy với người trực chưa
 * chọn mức. Phần giao diện — nhóm "Chờ bạn đánh giá" ở đầu hàng đợi, chọn mức trước rồi mới hiện đề xuất, tô nổi
 * chỗ bất đồng, dòng độ chính xác nền hoặc "chưa đo" — chờ F13 T030, T031.
 *
 * Cần backend THẬT (`cd backend && uv run cuunan-api`); không với tới thì bỏ qua như human-review.spec.ts. Mọi phép
 * kiểm dựng dữ liệu và các vế đã có đặt TRƯỚC `test.fail` để lỗi thật không bị coi là lỗi mong đợi. Tin là TỔNG HỢP.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
/** Khóa và dạng lưu danh tính demo, như web/src/lib/identity.ts. */
const IDENTITY_KEY = "ban-truc.demo-identity";
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" };

/** Ca 30 của eval/cases/tiep-nhan.yaml: "nước tới cổ", hai người — quy tắc xếp P1. */
const P1_TEXT = "Nước lên tới cổ rồi, nhà tôi 2 người, xã Hòa Thịnh";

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
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử đánh giá độc lập.`);
});

/** Mở trang bàn trực bằng danh tính demo rồi chọn đúng sự vụ trong hàng đợi (như human-review.spec.ts). */
async function openIncidentAs(page: Page, incidentId: string, role: string, actorId: string) {
  await page.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role, actorId })] as const,
  );
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  const row = queue.locator(`#q-${incidentId}`);
  await expect(row).toBeVisible();
  await row.click();
  const sheet = page.getByRole("complementary", { name: /^Phiếu sự vụ/ });
  await expect(sheet).toBeVisible();
  return sheet;
}

test.describe("Đánh giá độc lập (F13 GĐ1)", () => {
  // Tắt chế độ kể cả khi ca hỏng, để ca sau không bị ảnh hưởng.
  test.afterEach(async ({ request }) => {
    if (!backendUp) return;
    const res = await request.post(`${API}/api/blind-assessment/mode`, {
      headers: CHI_HUY,
      data: { on: false, reason: "Kiểm thử: tắt đánh giá độc lập sau ca" },
    });
    expect(res.ok(), `Tắt chế độ thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
  });

  test("danh gia doc lap", async ({ page, request }) => {
    const external = await blockExternal(page);

    const mode = await request.get(`${API}/api/blind-assessment/mode`);
    expect(mode.ok()).toBeTruthy();
    const turnedOn = await request.post(`${API}/api/blind-assessment/mode`, {
      headers: CHI_HUY,
      data: { on: true, reason: "Kiểm thử trình duyệt: bật đánh giá độc lập" },
    });
    expect(turnedOn.ok(), `Bật chế độ thất bại: ${turnedOn.status()} ${await turnedOn.text()}`).toBeTruthy();

    // Chế độ chỉ áp cho sự vụ tạo SAU khi bật (AC-F13-29).
    const { incident_id } = await postMessage(request, { text: P1_TEXT }, { api: API });

    // Người trực chưa chọn mức: máy chủ trả cờ chờ đánh giá và KHÔNG có mức của máy (AC-F13-18).
    const detail = await request.get(`${API}/api/incidents/${incident_id}`, { headers: TRUC_XA });
    expect(detail.ok()).toBeTruthy();
    const view = (await detail.json()) as { blind_pending?: boolean; priority?: string | null };
    expect(view.blind_pending).toBe(true);
    expect(view.priority).toBeNull();
    expect(external).toEqual([]);


    // Phần giao diện: nhóm "Chờ bạn đánh giá" đứng đầu hàng đợi (AC-F13-18).
    const sheet = await openIncidentAs(page, incident_id, "truc_xa", "truc-xa-demo");
    const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
    await expect(queue.getByText("Chờ bạn đánh giá")).toBeVisible();

    // Chưa chọn mức thì chưa thấy mức của máy (AC-F13-04).
    // "P1" duy nhất được phép thấy là nút để người trực chọn, không phải đề xuất của máy.
    await expect(sheet.getByText("P1", { exact: true })).toHaveCount(1);
    await expect(sheet.getByRole("button", { name: "P1" })).toBeVisible();
    // Sự vụ chưa có mức vẫn có thể là P1: tiêu đề không được trấn an (chỉ đúng khi chưa có sự vụ P1 nào khác).
    await expect(page.getByText("Không còn nơi cần cứu ngay")).toHaveCount(0);

    // Chọn mức của mình (P2) — nhãn nút của T030: CHƯA RÕ chữ, dùng vai trò nút.
    await sheet.getByRole("button", { name: "P2" }).click();
    await expect(page.getByText("Đã ghi mức P2 bạn chọn")).toBeVisible();

    // Đề xuất của máy (P1) hiện ra và chỗ bất đồng được tô nổi (AC-F13-19). Cách tô nổi của T030: CHƯA RÕ chữ,
    // tạm dùng vùng thông báo (role=status) trong phiếu.
    await expect(sheet.getByText("P1", { exact: true })).toBeVisible();
    await expect(sheet.getByRole("status").filter({ hasText: "P1" })).toBeVisible();

    // Dòng độ chính xác nền: máy chủ không có tệp đo nên ghi "chưa đo", không hiện con số (AC-F13-20).
    await expect(sheet.getByText("Độ chính xác nền trên tập đánh giá")).toBeVisible();
    await expect(sheet.getByText("chưa đo")).toBeVisible();
  });

  /**
   * Bật chế độ, gửi tin P1, mở phiếu bằng vai cán bộ trực rồi chọn P2: máy đề xuất P1 nên hai bên khác nhau. Mỗi ca
   * một xã: trùng xã với ca trước thì tin bị gộp vào sự vụ đã đánh giá rồi.
   */
  async function disagree(page: Page, request: APIRequestContext, text: string) {
    const on = await request.post(`${API}/api/blind-assessment/mode`, {
      headers: CHI_HUY,
      data: { on: true, reason: "Kiểm thử trình duyệt: bật đánh giá độc lập" },
    });
    expect(on.ok(), `Bật chế độ thất bại: ${on.status()} ${await on.text()}`).toBeTruthy();
    const { incident_id } = await postMessage(request, { text }, { api: API });
    const sheet = await openIncidentAs(page, incident_id, "truc_xa", "truc-xa-demo");
    await expect(sheet.getByText("Khẩn, cần giúp trong vài giờ")).toBeVisible();
    await sheet.getByRole("button", { name: "P2" }).click();
    return { sheet, id: incident_id, panel: sheet.getByRole("region", { name: "Đánh giá độc lập" }) };
  }

  const read = async (request: APIRequestContext, id: string) =>
    (await (await request.get(`${API}/api/incidents/${id}`, { headers: TRUC_XA })).json()) as {
      priority: string;
      blind: { final: string | null } | null;
    };

  // Góp ý của bốn người thử ngày 02/01/2027 (specs/013-human-review-override/huong-dan-thu-nguoi-that.md, mục 6).
  test("bat dong: giu muc cua minh, thieu ly do thi noi ro va khong gui", async ({ page, request }) => {
    const { sheet, id, panel } = await disagree(page, request, "Nước lên tới cổ rồi, nhà tôi 3 người, xã Sơn Thành");
    const posts: string[] = [];
    page.on("request", (r) => {
      if (r.method() === "POST" && r.url().endsWith("/blind-assessment/final")) posts.push(r.url());
    });

    // Huy hiệu trên đầu phiếu vẫn là mức đang có hiệu lực (P1), nên phải nói đó chưa phải mức đã chốt.
    await expect(sheet.getByText("mức của máy, chưa chốt")).toBeVisible();
    await expect(panel.getByText("bạn vẫn là người chốt")).toBeVisible();

    // Ô lý do có sẵn, không đợi bấm một lần; hai nút nặng ngang nhau và đều bấm được.
    const reason = panel.getByLabel(/^Lý do giữ mức P2/);
    await expect(reason).toBeVisible();
    const keep = panel.getByRole("button", { name: "Giữ mức của tôi (P2)" });
    const follow = panel.getByRole("button", { name: "Theo máy (P1)" });
    await expect(keep).toBeEnabled();
    const look = (el: Element) => {
      const s = getComputedStyle(el);
      return [s.backgroundColor, s.color, s.borderColor, s.fontWeight].join("|");
    };
    expect(await keep.evaluate(look)).toBe(await follow.evaluate(look));

    // Bấm khi chưa có lý do: báo thiếu gì, con trỏ vào ô, không gửi gì.
    await keep.click();
    await expect(panel.getByRole("alert")).toHaveText("Chưa chốt: ghi hoặc chọn một lý do rồi bấm lại.");
    await expect(reason).toBeFocused();
    expect(posts).toEqual([]);
    expect((await read(request, id)).blind?.final).toBeNull();

    // Lý do gợi sẵn chỉ điền vào ô; vẫn phải bấm giữ mức.
    await panel.getByRole("button", { name: "Tin cũ hoặc đã xong" }).click();
    await expect(reason).toHaveValue("Tin cũ hoặc đã xong");
    await expect(panel.getByRole("alert")).toHaveCount(0);
    expect(posts).toEqual([]);
    await keep.click();
    await expect(page.getByText("Đã chốt mức cuối: P2")).toBeVisible();
    await expect(panel).toHaveCount(0);
    const after = await read(request, id);
    expect([after.priority, after.blind?.final]).toEqual(["P2", "P2"]);
  });

  test("bat dong: theo may thi khong can ly do", async ({ page, request }) => {
    const { id, panel } = await disagree(page, request, "Nước lên tới cổ rồi, nhà tôi 5 người, xã Hòa Mỹ");
    await panel.getByRole("button", { name: "Theo máy (P1)" }).click();
    await expect(page.getByText("Đã chốt mức cuối: P1")).toBeVisible();
    const after = await read(request, id);
    expect([after.priority, after.blind?.final]).toEqual(["P1", "P1"]);
  });
});
