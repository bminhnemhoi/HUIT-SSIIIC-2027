import { type APIRequestContext, expect, type Page } from "@playwright/test";

export const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

export interface PostedMessage {
  ticket_code: string;
  incident_id: string;
  /** Tin được gộp vào một sự vụ có sẵn (sự vụ đó giữ mã phiếu của tin đầu, tin này giữ mã riêng). */
  merged: boolean;
}

interface LedgerRow {
  action: string;
  incident_id?: string | null;
  payload: { msg_id?: string; ticket_code?: string };
}

/** Sự vụ đang mang mã phiếu này, hoặc sự vụ đã nhận tin mang mã này qua bản ghi `MERGE`; chưa xử lý xong thì rỗng. */
export async function findIncident(request: APIRequestContext, api: string, code: string): Promise<Omit<PostedMessage, "ticket_code"> | null> {
  const list = await request.get(`${api}/api/incidents`);
  if (!list.ok()) return null;
  const rows = (await list.json()) as { incident_id: string; ticket_code?: string | null }[];
  const own = rows.find((r) => r.ticket_code === code);
  if (own) return { incident_id: own.incident_id, merged: false };
  const ledger = await request.get(`${api}/api/ledger?limit=5000`);
  if (!ledger.ok()) return null;
  const entries = (await ledger.json()) as LedgerRow[];
  const msgId = entries.find((e) => e.action === "MSG:RECEIVED" && e.payload.ticket_code === code)?.payload.msg_id;
  const merge = msgId ? entries.find((e) => e.action === "MERGE" && e.payload.msg_id === msgId) : undefined;
  return merge?.incident_id ? { incident_id: merge.incident_id, merged: true } : null;
}

/**
 * F05 GĐ1 (contracts/intake-http.md mục 1): `POST /api/messages` chỉ trả biên nhận, tiến trình nền lập hoặc gộp sự vụ
 * sau đó. Gửi một tin rồi chờ tới khi tin đã có sự vụ: sự vụ mới mang mã phiếu của tin, còn tin gộp thì tra qua nhật ký.
 */
export async function postMessage(
  request: APIRequestContext,
  data: Record<string, unknown>,
  { api = API, headers = {} }: { api?: string; headers?: Record<string, string> } = {},
): Promise<PostedMessage> {
  const res = await request.post(`${api}/api/messages`, { data, headers });
  expect(res.ok(), `Gửi tin thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
  const { ticket_code } = (await res.json()) as { ticket_code: string };
  let found: Omit<PostedMessage, "ticket_code"> | null = null;
  await expect
    .poll(
      async () => {
        found = await findIncident(request, api, ticket_code);
        return found !== null;
      },
      { message: `Tin mang mã ${ticket_code} chưa có sự vụ`, timeout: 20_000 },
    )
    .toBe(true);
  return { ticket_code, ...found! };
}

/**
 * Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2):
 * yêu cầu ra Internet bị hủy ngay, nên trang không thể "chạy được nhờ mạng" mà kiểm thử vẫn qua.
 */
export async function blockExternal(page: Page): Promise<string[]> {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  return external;
}

export interface AssignedIncident {
  incident_id: string;
  state: string;
  ticket_code: string;
  assigned_team_id: string;
  location: { lat: number; lon: number };
}

/** Gửi một tin, đề xuất rồi duyệt đúng lệnh của tin đó dưới tên người chỉ huy; trả về sự vụ đã giao đội. */
export async function assignIncident(
  request: APIRequestContext,
  data: Record<string, unknown>,
  { beforeDispatch }: { beforeDispatch?: (incidentId: string) => Promise<void> } = {},
): Promise<AssignedIncident> {
  const headers = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
  const { incident_id: id } = await postMessage(request, data);
  await beforeDispatch?.(id);
  const proposed = await request.post(`${API}/api/dispatch/propose`, { headers });
  expect(proposed.ok(), await proposed.text()).toBeTruthy();
  const { plan_id } = (await proposed.json()) as { plan_id: string };
  const decided = await request.post(`${API}/api/dispatch/${plan_id}/decision`, { headers, data: { approve: [id] } });
  expect(decided.ok(), await decided.text()).toBeTruthy();
  const incident = (await (await request.get(`${API}/api/incidents/${id}`, { headers })).json()) as AssignedIncident;
  expect(incident.state, "Sự vụ phải được giao đội").toBe("ASSIGNED");
  return incident;
}

/** Đổi danh tính demo rồi mở màn Đội ở đúng đội. Nút chọn đội hiện tên ngắn như `shortName` trong field-view.tsx. */
export async function openTeam(page: Page, request: APIRequestContext, teamId: string, role = "doi_truong"): Promise<void> {
  const teams = (await (await request.get(`${API}/api/teams`)).json()) as { team_id: string; name: string }[];
  const name = teams.find((t) => t.team_id === teamId)!.name;
  const shown = name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: `e2e-${role.replace("_", "-")}` }),
  );
  await page.goto("/doi");
  await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
}

/** Chọn vai ở chế độ demo. */
export async function chooseRole(page: Page, label: string): Promise<void> {
  const picker = page.getByRole("combobox", { name: "Vai trò demo" }).first();
  // Bấm trước khi mã trang chạy thì danh sách không mở: bấm lại tới khi thấy mục cần chọn. Chờ mỗi lần bấm cho xong:
  // máy CI chậm mà bỏ cuộc sau một giây rồi bấm lại thì lần sau đóng đúng danh sách vừa mở.
  await expect(async () => {
    if ((await picker.getAttribute("aria-expanded")) !== "true") await picker.click({ timeout: 10_000 });
    await expect(page.getByRole("option", { name: label })).toBeVisible({ timeout: 5_000 });
  }).toPass({ timeout: 45_000 });
  await page.getByRole("option", { name: label }).click();
  await expect(picker).toHaveText(label);
}
