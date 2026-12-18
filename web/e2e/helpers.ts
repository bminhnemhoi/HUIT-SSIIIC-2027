import { type APIRequestContext, expect, type Page } from "@playwright/test";

export const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

export interface PostedMessage {
  ticket_code: string;
  incident_id: string;
}

/**
 * F05 GĐ1 (contracts/intake-http.md mục 1): `POST /api/messages` chỉ trả biên nhận, tiến trình nền tạo sự vụ sau đó.
 * Gửi một tin rồi chờ sự vụ MỚI mang đúng mã phiếu của tin. Tin gộp vào sự vụ có sẵn giữ mã riêng của nó, nên ca cần
 * sự vụ mới phải dùng nội dung không trùng hộ nào.
 */
export async function postMessage(
  request: APIRequestContext,
  data: Record<string, unknown>,
  { api = API, headers = {} }: { api?: string; headers?: Record<string, string> } = {},
): Promise<PostedMessage> {
  const res = await request.post(`${api}/api/messages`, { data, headers });
  expect(res.ok(), `Gửi tin thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
  const { ticket_code } = (await res.json()) as { ticket_code: string };
  let incident_id = "";
  await expect
    .poll(
      async () => {
        const list = await request.get(`${api}/api/incidents`);
        if (!list.ok()) return "";
        const rows = (await list.json()) as { incident_id: string; ticket_code?: string | null }[];
        incident_id = rows.find((r) => r.ticket_code === ticket_code)?.incident_id ?? "";
        return incident_id;
      },
      { message: `Chưa thấy sự vụ mới mang mã ${ticket_code}`, timeout: 20_000 },
    )
    .not.toBe("");
  return { ticket_code, incident_id };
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
