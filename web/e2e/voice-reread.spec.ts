import { expect, test, type APIRequestContext, type Locator, type Page } from "@playwright/test";
import type { IncidentDetail } from "../src/lib/api/types";
import type { RereadFlag, VoiceRequest } from "../src/lib/media-evidence";
import { API, blockExternal } from "./helpers";

/**
 * F20 AC-F20-16: người trực đọc lại với người gọi rồi xác nhận đúng giá trị, hoặc sửa trường, thì cờ "Đọc lại" được gỡ.
 * Cần backend thật (`cd backend && uv run cuunan-api`); không với tới thì bỏ qua. Dữ liệu là kịch bản tổng hợp S1: bản ghi
 * cuộc gọi S1-0022 có người gọi tự sửa "năm" thành "sáu". Không có âm thanh hay giọng người.
 */
const COMMANDER = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const OPERATOR = { actorId: "e2e-truc-xa", role: "truc_xa" };

interface LedgerRow {
  action: string;
  actor_id: string;
  incident_id?: string | null;
  payload: Record<string, unknown>;
}

let backendUp = false;

test.beforeAll(async ({ request }) => {
  backendUp = await request
    .get(`${API}/health`, { timeout: 3000 })
    .then((r) => r.ok())
    .catch(() => false);
});

test.beforeEach(async ({ request, page }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử gỡ cờ "Đọc lại".`);
  await clearDemo(request);
  await page.addInitScript((who) => localStorage.setItem("ban-truc.demo-identity", JSON.stringify(who)), OPERATOR);
});

test.afterEach(async ({ request }) => {
  if (backendUp) await clearDemo(request);
});

async function clearDemo(request: APIRequestContext) {
  await request.post(`${API}/api/replay/stop`, { headers: COMMANDER });
  expect((await request.post(`${API}/api/demo/reset`, { headers: COMMANDER })).ok()).toBeTruthy();
}

async function detailOf(request: APIRequestContext, id: string): Promise<IncidentDetail> {
  return (await request.get(`${API}/api/incidents/${id}`, { headers: COMMANDER })).json();
}

function flags(detail: IncidentDetail): RereadFlag[] {
  return (detail.requests as VoiceRequest[]).flatMap((r) => r.reread ?? []);
}

function peopleFlag(detail: IncidentDetail): RereadFlag | undefined {
  return flags(detail).find((f) => f.field === "people_count" && f.reason === "self_correction");
}

/** Phát S1 tới hết tin S1-0022 rồi trả sự vụ có cờ "Số người" do người gọi tự sửa. */
async function flaggedIncident(request: APIRequestContext): Promise<IncidentDetail> {
  const started = await request.post(`${API}/api/replay/start`, {
    headers: COMMANDER,
    data: { scenario: "S1-dong-dak-lak-2025-11", speed: 100_000, limit: 22 },
  });
  expect(started.ok(), await started.text()).toBeTruthy();
  let found: IncidentDetail | undefined;
  await expect
    .poll(
      async () => {
        const rows = (await (await request.get(`${API}/api/incidents`, { headers: COMMANDER })).json()) as {
          incident_id: string;
        }[];
        for (const { incident_id } of rows) {
          const detail = await detailOf(request, incident_id);
          if (peopleFlag(detail)?.status === "open") found = detail;
        }
        return found !== undefined;
      },
      { timeout: 60_000 },
    )
    .toBe(true);
  return found!;
}

async function openIncident(page: Page, ticket: string) {
  await page.goto("/");
  await page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").filter({ hasText: ticket }).click();
  const detail = page.getByRole("complementary", { name: `Phiếu sự vụ ${ticket}` });
  await expect(detail).toBeVisible();
  return detail;
}

async function openEditForm(page: Page, detail: Locator) {
  await detail.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name: "Sửa thông tin" }).click();
  await expect(detail.getByLabel("Lý do sửa (bắt buộc)")).toBeVisible();
}

const rereads = (detail: Locator) => detail.getByRole("region", { name: /với người gọi$/ });

async function confirmPeople(page: Page, detail: Locator) {
  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();
  await rereads(detail).getByRole("listitem").filter({ hasText: "Số người" }).getByRole("button", { name: "Người gọi nói đúng" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Ghi là đúng" }).click();
}

async function edits(request: APIRequestContext, id: string): Promise<LedgerRow[]> {
  const rows = (await (await request.get(`${API}/api/ledger?limit=5000`, { headers: COMMANDER })).json()) as LedgerRow[];
  return rows.filter((r) => r.action === "EDIT_FIELDS" && r.incident_id === id);
}

test("AC-F20-16: đọc lại thấy đúng, xác nhận trên bàn trực thì cờ Số người được gỡ, giá trị giữ nguyên", async ({
  page,
  request,
}) => {
  const external = await blockExternal(page);
  const before = await flaggedIncident(request);
  const detail = await openIncident(page, before.ticket_code!);

  await confirmPeople(page, detail);
  await expect(page.getByText("Số người: đã ghi là đúng theo người gọi")).toBeVisible();

  const after = await detailOf(request, before.incident_id);
  expect(peopleFlag(after)?.status).toBe("confirmed");
  expect(after.people_count).toBe(before.people_count);
  expect(after.priority).toBe(before.priority);
  expect(after.requests.map((r) => r.text)).toEqual(before.requests.map((r) => r.text));
  const [entry, ...more] = await edits(request, before.incident_id);
  expect(more).toEqual([]);
  expect(entry.actor_id).toBe(OPERATOR.actorId);
  expect(entry.payload).toMatchObject({
    field: "people_count",
    from: 6,
    to: 6,
    role: "truc_xa",
    confirmed: "people_count",
  });
  await expect(rereads(detail)).toContainText("Số người: người gọi nói đúng");
  expect(external).toEqual([]);
});

test("AC-F20-16: sửa số người thì cờ chuyển thành Đã sửa, tin gốc không đổi và P1 không tự hạ", async ({
  page,
  request,
}) => {
  const external = await blockExternal(page);
  const before = await flaggedIncident(request);
  expect(before.priority).toBe("P1");
  const detail = await openIncident(page, before.ticket_code!);

  await openEditForm(page, detail);
  await detail.getByLabel("Số người", { exact: true }).fill("5");
  await detail.getByLabel("Lý do sửa (bắt buộc)").fill("người gọi nói lại là năm người");
  await detail.getByRole("button", { name: "Lưu thay đổi" }).click();
  await expect(page.getByText("Đã sửa thông tin, máy xếp lại mức")).toBeVisible();

  const after = await detailOf(request, before.incident_id);
  expect(peopleFlag(after)?.status).toBe("corrected");
  expect(after.people_count).toBe(5);
  expect(after.priority).toBe("P1");
  expect(after.requests.map((r) => r.text)).toEqual(before.requests.map((r) => r.text));
  const [entry, ...more] = await edits(request, before.incident_id);
  expect(more).toEqual([]);
  expect(entry.payload).toMatchObject({ field: "people_count", from: 6, to: 5, role: "truc_xa" });
  expect(entry.payload).not.toHaveProperty("confirmed");

  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();
  await expect(rereads(detail)).toContainText("Số người: đã sửa theo người gọi");
  expect(external).toEqual([]);
});

test("AC-F20-16: dấu gửi kèm là của lúc mở hộp, dù phiếu đã đọc lại giá trị mới", async ({ page, request }) => {
  await blockExternal(page);
  const before = await flaggedIncident(request);
  const detail = await openIncident(page, before.ticket_code!);
  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();
  await rereads(detail).getByRole("listitem").filter({ hasText: "Số người" }).getByRole("button", { name: "Người gọi nói đúng" }).click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toBeVisible();
  // Hộp đang mở thì phiếu đọc lại từ máy chủ: số người đã là số khác, nên dấu của nó cũng là dấu khác.
  await page.route(`**/api/incidents/${before.incident_id}`, async (route) => {
    const response = await route.fetch();
    const json = (await response.json()) as IncidentDetail;
    for (const flag of flags(json)) if (flag.field === "people_count") flag.heard = ["99"];
    await route.fulfill({ response, json: { ...json, reread_marks: { ...json.reread_marks, people_count: "0000000000000000" } } });
  });
  const noted = await request.post(`${API}/api/incidents/${before.incident_id}/callback`, {
    headers: COMMANDER,
    data: { result: "chua_lien_lac_duoc", note: "Ca thử (TỔNG HỢP)" },
  });
  expect(noted.ok(), await noted.text()).toBeTruthy();
  // Hộp che phiếu khỏi cây trợ năng nên dò bằng bộ chọn thường. Thấy số mới là phiếu đã vẽ lại theo dữ liệu mới.
  await expect(page.locator("li").filter({ hasText: /99.*người gọi tự sửa/ })).toBeVisible();
  const sent = page.waitForRequest((r) => r.method() === "PATCH" && r.url().endsWith(`/api/incidents/${before.incident_id}/fields`));
  await dialog.getByRole("button", { name: "Ghi là đúng" }).click();
  expect(((await sent).postDataJSON() as { confirmed_marks: Record<string, string> }).confirmed_marks.people_count).toBe(
    before.reread_marks?.people_count,
  );
  await page.unrouteAll({ behavior: "ignoreErrors" });
});

test("AC-F20-16: số người đổi trong lúc hộp xác nhận đang mở thì máy chủ không ghi theo giá trị mới", async ({ page, request }) => {
  await blockExternal(page);
  const before = await flaggedIncident(request);
  const detail = await openIncident(page, before.ticket_code!);
  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();
  await rereads(detail).getByRole("listitem").filter({ hasText: "Số người" }).getByRole("button", { name: "Người gọi nói đúng" }).click();
  // Giá trị đã khác thứ người trực đọc lại: dấu gửi kèm là của giá trị cũ.
  await page.route(`**/api/incidents/${before.incident_id}/fields`, async (route) => {
    if (route.request().method() !== "PATCH") return route.fallback();
    const body = route.request().postDataJSON() as { confirmed_marks: Record<string, string> };
    expect(body.confirmed_marks.people_count).toBe(before.reread_marks?.people_count);
    await route.continue({ postData: JSON.stringify({ ...body, confirmed_marks: { people_count: "0000000000000000" } }) });
  });
  const dialog = page.getByRole("alertdialog");
  await dialog.getByRole("button", { name: "Ghi là đúng" }).click();
  await expect(dialog).toContainText("thông tin đã đổi sau khi bạn đọc lại");
  expect(peopleFlag(await detailOf(request, before.incident_id))?.status).toBe("open");
  expect(await edits(request, before.incident_id)).toEqual([]);
});
