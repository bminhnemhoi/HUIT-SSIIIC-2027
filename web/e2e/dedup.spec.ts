import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { IncidentView, PossibleDuplicate } from "../src/lib/api/types";
import { makeIncident, mockRestart } from "./fixtures/console";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * F09 T015, T027 (AC-F09-14, AC-F09-18): cờ "có thể trùng" ở hàng đợi và phiếu, mở sự vụ kia bằng mã phiếu, và gộp tay
 * ngay từ cờ. Máy chỉ gắn cờ: không gì đổi cho tới khi người trực bấm gộp và ghi lý do.
 *
 * Chạy được ở CẢ HAI chế độ: `E2E_MOCK=1` dựng cặp cờ ở máy chủ giả; máy chủ thật thì gửi đúng cặp tin vùng biên của
 * `backend/tests/test_center_flow.py`. Mọi tin đều TỔNG HỢP.
 */
const MOCK = process.env.E2E_MOCK === "1";
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const FIRST = "Cứu với nhà bà H. ở thôn Mỹ Xuân xã Hòa Thịnh, nước lên tới mái, bà 85 tuổi nằm liệt";
const SECOND = "xa Hoa Thinh co ba cu nam liet can ca no";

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

const incidents = async (request: APIRequestContext) => (await (await request.get(`${API}/api/incidents`)).json()) as IncidentView[];

/** Hai sự vụ đang chờ điều động mang cờ trỏ tới nhau. */
async function pair(request: APIRequestContext): Promise<{ kept: IncidentView; other: IncidentView; flag: PossibleDuplicate }> {
  if (MOCK) {
    const flag = (id: string, ticket: string): PossibleDuplicate => ({
      incident_id: id,
      ticket_code: ticket,
      score: 0.58,
      kind: "VUNG_BIEN",
      reasons: ["cùng Xã Hòa Thịnh", "văn bản giống 0.42"],
    });
    await mockRestart(request, [
      makeIncident("inc-trung-1", "TRUNG1", { possible_duplicates: [flag("inc-trung-2", "TRUNG2")] }),
      makeIncident("inc-trung-2", "TRUNG2", { urgency: 0.5, priority: "P2", possible_duplicates: [flag("inc-trung-1", "TRUNG1")] }),
      makeIncident("inc-rieng", "RIENG1", { urgency: 0.2, priority: "P3" }),
    ]);
  } else {
    await postMessage(request, { text: FIRST });
    await postMessage(request, { text: SECOND });
    await postMessage(request, { text: "Kiểm thử cờ trùng: thôn Lạc Mỹ xã Hòa Phú cần nước uống và mì gói cho 5 người" });
  }
  const rows = await incidents(request);
  const kept = rows.find((r) => (r.possible_duplicates ?? []).length > 0)!;
  expect(kept, "Phải có cặp sự vụ mang cờ").toBeTruthy();
  const flag = kept.possible_duplicates![0];
  return { kept, other: rows.find((r) => r.incident_id === flag.incident_id)!, flag };
}

const panelOf = (page: Page, i: IncidentView) => page.getByRole("complementary", { name: `Phiếu sự vụ ${i.ticket_code}` });
const flagsOf = (page: Page, i: IncidentView) => panelOf(page, i).getByRole("region", { name: "Có thể trùng" });

test("AC-F09-14: hang doi va phieu neu co the trung, ma phieu kia bam duoc", async ({ page, request }) => {
  test.setTimeout(120_000);
  const { kept, other, flag } = await pair(request);
  const external = await blockExternal(page);
  await page.goto(`/?id=${encodeURIComponent(kept.incident_id)}`);

  // Hàng đợi: nhãn kèm mã phiếu ở cả hai dòng; sự vụ không có cờ thì không có nhãn.
  const row = (id: string) => page.locator(`[data-id="${id}"]`);
  await expect(row(kept.incident_id)).toContainText(`Có thể trùng ${other.ticket_code}`);
  await expect(row(other.incident_id)).toContainText(`Có thể trùng ${kept.ticket_code}`);
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").filter({ hasText: "Có thể trùng" })).toHaveCount(2);

  // Phiếu: mã phiếu kia, điểm gộp và từng lý do của máy chủ.
  const flags = flagsOf(page, kept);
  await expect(flags.getByText(`Điểm gộp ${new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 }).format(flag.score)}`, { exact: false })).toBeVisible();
  expect(flag.reasons.length).toBeGreaterThan(0);
  for (const reason of flag.reasons) await expect(flags).toContainText(reason);

  // Bấm mã phiếu thì mở đúng sự vụ kia, và cờ của nó trỏ ngược lại.
  await flags.getByRole("button", { name: `Mở sự vụ ${other.ticket_code}` }).click();
  await expect(panelOf(page, other)).toBeVisible();
  await expect(flagsOf(page, other).getByRole("button", { name: `Mở sự vụ ${kept.ticket_code}` })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("AC-F09-18: gop tay tu co, khong co ly do thi khong gop", async ({ page, request }) => {
  test.setTimeout(120_000);
  const { kept, other } = await pair(request);
  const before = kept.reports + other.reports;
  const external = await blockExternal(page);
  await page.goto(`/?id=${encodeURIComponent(kept.incident_id)}`);
  const sent: unknown[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith("/merge")) sent.push(r.postDataJSON());
  });

  await flagsOf(page, kept).getByRole("button", { name: `Gộp vào sự vụ này, mã ${other.ticket_code}` }).click();
  const form = panelOf(page, kept).getByRole("region", { name: "Gộp sự vụ khác vào đây" });
  // Sự vụ kia đã chọn sẵn, con trỏ ở ô lý do; bấm từ cờ chưa gộp gì cả.
  await expect(form).toContainText(other.ticket_code!);
  const reason = form.getByLabel("Lý do (bắt buộc)");
  await expect(reason).toBeFocused();
  const submit = form.getByRole("button", { name: `Gộp vào ${kept.ticket_code}` });
  await expect(submit).toBeDisabled();
  expect(sent).toEqual([]);

  await reason.fill("Kiểm thử: đã gọi lại, cùng một nhà");
  await submit.click();
  await expect(page.getByText("Đã gộp sự vụ").first()).toBeVisible();
  expect(sent).toEqual([{ absorb_incident_id: other.incident_id, reason: "Kiểm thử: đã gọi lại, cùng một nhà" }]);

  // Cờ hết ở phiếu và ở hàng đợi; sự vụ bị gộp rời hàng đợi, sự vụ giữ lại mang đủ tin của cả hai.
  await expect(flagsOf(page, kept)).toHaveCount(0);
  await expect(page.locator(`[data-id="${other.incident_id}"]`)).toHaveCount(0);
  await expect(page.locator(`[data-id="${kept.incident_id}"]`)).not.toContainText("Có thể trùng");
  await expect(page.locator(`[data-id="${kept.incident_id}"]`)).toContainText(`${before} tin`);
  const after = await incidents(request);
  expect(after.find((i) => i.incident_id === kept.incident_id)!.reports).toBe(before);
  expect(after.find((i) => i.incident_id === other.incident_id)!.state).toBe("REJECTED");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("doi truong thay co nhung khong co nut gop", async ({ page, request }) => {
  const { kept, other } = await pair(request);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "doi_truong", actorId: "doi-truong-demo" })),
  );
  await page.goto(`/?id=${encodeURIComponent(kept.incident_id)}`);
  await expect(flagsOf(page, kept).getByRole("button", { name: `Mở sự vụ ${other.ticket_code}` })).toBeVisible();
  await expect(flagsOf(page, kept).getByRole("button", { name: /^Gộp/ })).toHaveCount(0);
});
