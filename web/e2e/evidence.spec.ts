import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { CallbackQueueRow } from "../src/lib/api/queries-callback-queue";
import type { IncidentDetail } from "../src/lib/api/types";
import { makeIncident, mockDetail, mockRestart } from "./fixtures/console";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * F10 T050 (cùng T011, T018, T041, T045): nhãn xác minh ở hàng đợi và phiếu, ghi gọi lại theo bốn câu cố định, sổ bằng chứng
 * nói rõ lớp ngập là tổng hợp, và danh sách cần gọi lại (AC-F10-04, AC-F10-08, AC-F10-17, AC-F10-20).
 *
 * Chạy được ở CẢ HAI chế độ: `E2E_MOCK=1` (CI) dựng sự vụ ở máy chủ giả; máy chủ thật thì gửi tin qua cổng người dân, vị trí
 * nằm trong đa giác ngập tổng hợp của S1. Mọi tin đều TỔNG HỢP.
 */
const MOCK = process.env.E2E_MOCK === "1";
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
/** Trong vùng ngập tổng hợp S1-FZ-01 (xã Hòa Thịnh cũ). */
const IN_ZONE = { lat: 12.876, lon: 109.256 };

let backendUp = MOCK;

test.beforeAll(async ({ request }) => {
  backendUp = await request
    .get(`${API}/health`, { timeout: 3000 })
    .then((r) => r.ok())
    .catch(() => false);
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua.`);
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

/** Ba sự vụ chưa xác minh: hai ca P1 và một ca nhẹ hơn. Ca đầu nằm trong vùng ngập tổng hợp. */
async function seed(request: APIRequestContext): Promise<{ id: string; ticket: string }> {
  if (!MOCK) {
    const p1 = await postMessage(request, {
      text: "Kiểm thử gọi lại: nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn 2 xã Hòa Thịnh, có cháu bé 2 tháng, điện thoại còn 5% pin",
      location: { ...IN_ZONE, accuracy_m: 20 },
    });
    await postMessage(request, { text: "Kiểm thử gọi lại: nhà sập, 2 người mắc kẹt ở khu phố 4 Hòa Hiệp Trung, có người bị thương nặng" });
    await postMessage(request, { text: "Kiểm thử gọi lại: thôn Lạc Mỹ xã Hòa Phú cần nước uống và mì gói cho 5 người" });
    return { id: p1.incident_id, ticket: p1.ticket_code };
  }
  await mockRestart(request, [
    makeIncident("inc-goi-1", "GOI001", { urgency: 0.9, credibility: 0.3 }),
    makeIncident("inc-goi-2", "GOI002", { urgency: 0.95, credibility: 0.8 }),
    makeIncident("inc-goi-3", "GOI003", { priority: "P3", urgency: 0.2, credibility: 0.5 }),
  ]);
  await mockDetail(request, "inc-goi-1", {
    evidence: [
      {
        evidence_id: "ev-vung-1",
        type: "vung_ngap",
        // Chép đúng câu của `fusion/evidence.py:_zone_evidence` cho vùng minh họa.
        detail:
          "Vùng ngập minh họa (dữ liệu tổng hợp): vị trí nằm trong đa giác S1-FZ-01 (độ sâu giả định trên 2 m). Không phải quan trắc nên không tính vào độ tin cậy, không phải nguồn độc lập hay xác nhận.",
        source: "Vùng ngập minh họa (dữ liệu tổng hợp) [mock]",
        at: new Date().toISOString(),
        callback_result: null,
        weight: 0,
      } as IncidentDetail["evidence"][number],
    ],
  });
  return { id: "inc-goi-1", ticket: "GOI001" };
}

const queueOf = (page: Page) => page.getByRole("listbox", { name: "Danh sách sự vụ" });
const actionsOf = (page: Page) => page.getByRole("region", { name: "Thao tác của người trực" });
const order = (page: Page) =>
  queueOf(page).getByRole("option").evaluateAll((els) => els.map((el) => (el as HTMLElement).dataset.id));

test("ca P1 chua xac minh: goi lai roi nhan doi o hang doi va phieu", async ({ page, request }) => {
  test.setTimeout(150_000);
  const { id, ticket } = await seed(request);
  const external = await blockExternal(page);
  await page.goto(`/?id=${encodeURIComponent(id)}`);
  const row = page.locator(`[data-id="${id}"]`);
  const panel = page.getByRole("complementary", { name: `Phiếu sự vụ ${ticket}` });
  const actions = actionsOf(page);

  await test.step("AC-F10-04: ca P1 chưa xác minh mang nhãn ở cả hàng đợi và phiếu, tông cảnh báo", async () => {
    await expect(row).toContainText("Mức P1");
    await expect(row.getByText("chưa xác minh", { exact: true })).toBeVisible();
    await expect(panel.getByText("Chưa xác minh", { exact: true })).toBeVisible();
    // Tông cảnh báo: nền của nhãn P1 khác nền trong suốt của nhãn ở ca không phải P1.
    const bg = (el: Element) => getComputedStyle(el).backgroundColor;
    expect(await row.getByText("chưa xác minh", { exact: true }).locator("..").evaluate(bg)).not.toBe("rgba(0, 0, 0, 0)");
  });

  await test.step("sổ bằng chứng nói rõ lớp ngập từ đâu ra, hoặc vì sao tin này không có bằng chứng ngập", async () => {
    await panel.getByRole("tab", { name: /^Bằng chứng/ }).click();
    const book = panel.getByRole("tabpanel", { name: /^Bằng chứng/ });
    const zones = (await (await request.get(`${API}/api/reference/flood-zones`)).json()) as { features: { properties: { source: string } }[] };
    // Lớp vệ tinh thật chỉ làm bằng chứng cho tin gần giờ chụp; tin vừa gửi phải được nói rõ là chưa biết có ngập.
    const observed = zones.features.some((z) => z.properties.source.includes("emsr848"));
    const told = observed
      ? /^Ảnh vệ tinh lúc .* chụp cách tin này quá \d+ giờ nên không dùng\. Chưa biết ở đây có ngập hay không\.$/
      : /Vùng ngập minh họa \(dữ liệu tổng hợp\): .*Không phải quan trắc/;
    await expect(book.getByText(told)).toBeVisible();
  });

  await test.step("AC-F10-17: bốn câu cố định; chưa gọi được thì ẩn bốn câu và chỉ ghi số lần gọi", async () => {
    await actions.getByRole("tab", { name: "Gọi lại" }).click();
    const questions = actions.getByRole("group", { name: "Bốn câu hỏi khi gọi lại" });
    await expect(questions.getByRole("textbox")).toHaveCount(4);
    await expect(actions.getByText("Chỉ kết quả còn nguy hiểm mới đánh dấu sự vụ là đã xác minh bằng gọi lại.")).toBeVisible();
    await expect(actions.getByText(/Đã gọi \d+ lần chưa được/)).toHaveCount(0);

    await actions.getByText("Chưa gọi được", { exact: true }).click();
    await expect(questions).toHaveCount(0);
    await actions.getByRole("button", { name: "Ghi kết quả" }).click();
    await expect(page.getByText("Đã ghi kết quả gọi lại").first()).toBeVisible();
    await actions.getByRole("tab", { name: "Gọi lại" }).click();
    await expect(actions.getByText(/^Đã gọi 1 lần chưa được, lần gần nhất lúc \d{2}:\d{2}\.$/)).toBeVisible();
    // Gọi không được không phải là xác minh.
    await expect(panel.getByText("Chưa xác minh", { exact: true })).toBeVisible();
  });

  await test.step("AC-F10-08: còn nguy hiểm thì nhãn đổi sang đã xác minh bằng gọi lại", async () => {
    await actions.getByLabel("Ai đang gặp nạn?").fill("chị Lan và hai con");
    await actions.getByLabel("Ở đâu, theo mốc gần nhà?").fill("sau trường mẫu giáo thôn 2");
    await actions.getByLabel("Mấy người?").fill("3");
    await actions.getByLabel("Nguy hiểm gì ngay lúc này?").fill("nước sắp tới mái");
    await actions.getByText("Còn nguy hiểm", { exact: true }).click();
    const [sent] = await Promise.all([
      page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/callback")),
      actions.getByRole("button", { name: "Ghi kết quả" }).click(),
    ]);
    expect(sent.postDataJSON()).toEqual({
      result: "xac_nhan",
      note: "",
      answers: { who: "chị Lan và hai con", where: "sau trường mẫu giáo thôn 2", people: 3, danger: "nước sắp tới mái" },
    });
    await expect(panel.getByText("Đã xác minh bằng gọi lại", { exact: true })).toBeVisible();
    await expect(panel.getByText("Chưa xác minh", { exact: true })).toHaveCount(0);
    await expect(row).toContainText("đã xác minh bằng gọi lại");
    await expect(row.getByText("chưa xác minh", { exact: true })).toHaveCount(0);
    await panel.getByRole("tab", { name: /^Bằng chứng/ }).click();
    // Máy chủ che tên trước khi ghi vào sổ bằng chứng (F02)
    await expect(panel.getByText(/Ai: chị \[TÊN\] và hai con; Ở đâu: sau trường mẫu giáo thôn 2; 3 người; Nguy hiểm: nước sắp tới mái/)).toBeVisible();
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("danh sach can goi lai: dung thu tu may chu, goi xong thi roi danh sach, hang doi khong doi thu tu", async ({ page, request }) => {
  test.setTimeout(150_000);
  await seed(request);
  const external = await blockExternal(page);
  const res = await request.get(`${API}/api/callback-queue`, { headers: CHI_HUY });
  expect(res.ok()).toBe(true);
  const wanted = (await res.json()) as CallbackQueueRow[];
  expect(wanted.length).toBeGreaterThanOrEqual(3);

  await page.goto("/");
  await expect(queueOf(page).getByRole("option").first()).toBeVisible();
  const before = await order(page);
  await page.getByRole("button", { name: `${wanted.length} nơi cần gọi lại` }).click();
  const list = page.getByRole("list", { name: "Danh sách cần gọi lại" });
  const rows = list.getByRole("button");
  await expect(rows).toHaveCount(wanted.length);
  // AC-F10-20: đúng thứ tự máy chủ; mỗi dòng có mức, độ tin cậy, thời gian chờ và nhãn xác minh.
  expect(await rows.evaluateAll((els) => els.map((el) => (el as HTMLElement).dataset.callbackId))).toEqual(wanted.map((r) => r.incident_id));
  const first = rows.first();
  await expect(first).toContainText(/P1, độ tin cậy (thấp|vừa|cao)/);
  await expect(first).toContainText("chưa xác minh");
  await expect(first).toContainText(/Chờ (\d+|chưa)/);

  // Bấm một dòng: phiếu mở với bốn câu bung sẵn, danh sách vẫn còn đó để gọi ca kế tiếp.
  await first.click();
  await expect(first).toHaveAttribute("aria-current", "true");
  const actions = actionsOf(page);
  await expect(actions.getByRole("group", { name: "Bốn câu hỏi khi gọi lại" })).toBeVisible();
  await actions.getByText("Còn nguy hiểm", { exact: true }).click();
  await actions.getByRole("button", { name: "Ghi kết quả" }).click();
  await expect(list.locator(`[data-callback-id="${wanted[0].incident_id}"]`)).toHaveCount(0);
  await expect(rows).toHaveCount(wanted.length - 1);

  await page.getByRole("button", { name: "Về hàng đợi" }).click();
  await expect(queueOf(page)).toBeVisible();
  expect(await order(page), "Danh sách cần gọi lại không được đổi thứ tự hàng đợi chính").toEqual(before);
  await expect(page.getByRole("button", { name: `${wanted.length - 1} nơi cần gọi lại` })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("doi truong khong thay loi vao va khong hoi danh sach can goi lai", async ({ page, request }) => {
  await seed(request);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "doi_truong", actorId: "doi-truong-demo" })),
  );
  // Vai này sẽ nhận 403, nên trang không được hỏi bằng vai này. (Khung hình đầu dựng ở máy chủ web dùng vai mặc định, trước
  // khi đọc được vai trong trình duyệt: chuyện chung của mọi thẻ, không phải của danh sách này.)
  const asked: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/callback-queue")) asked.push(r.headers()["x-actor-role"] ?? "thiếu vai");
  });
  await page.goto("/");
  await expect(queueOf(page).getByRole("option").first()).toBeVisible();
  // Nhãn vẫn phải thấy: đội trưởng cần biết ca nào chưa ai gọi xác minh.
  await expect(queueOf(page).getByRole("option").first()).toContainText("chưa xác minh");
  await expect(page.getByRole("button", { name: /nơi cần gọi lại/ })).toHaveCount(0);
  expect(asked).not.toContain("doi_truong");
});
