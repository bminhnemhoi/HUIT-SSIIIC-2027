import { expect, type APIRequestContext, type Page } from "@playwright/test";
import type { IncidentDetail, IncidentView } from "../../src/lib/api/types";

/**
 * Tiện ích cho các ca chạy bằng MÁY CHỦ GIẢ (F12 T016): lối điều khiển `POST /__mock/*` của
 * `web/e2e/mock-api/server.mjs`, dựng một `IncidentView` đủ trường, và bộ chặn mạng ra ngoài máy.
 * Mọi dữ liệu ở đây là TỔNG HỢP; tên, số điện thoại thật không có.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

/**
 * Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2):
 * yêu cầu ra Internet bị hủy ngay, nên trang không thể "chạy được nhờ mạng" mà kiểm thử vẫn qua.
 * Chép nguyên từ smoke.spec.ts.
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

async function postMock(request: APIRequestContext, path: string, data: unknown = {}): Promise<void> {
  const res = await request.post(`${API}${path}`, { data });
  expect(res.ok(), `Máy chủ giả từ chối ${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
}

/** Về dữ liệu đầu; giữ nguyên phiên (boot_id) của máy chủ giả. Gọi ở `beforeEach` để mỗi ca tự lo dữ liệu. */
export async function mockReset(request: APIRequestContext): Promise<void> {
  await postMock(request, "/__mock/reset");
}

/** Giả máy chủ khởi động lại: phiên mới, history rỗng, kho sự vụ thay bằng danh sách này, mọi luồng SSE đứt. */
export async function mockRestart(request: APIRequestContext, incidents: IncidentView[]): Promise<void> {
  await postMock(request, "/__mock/restart", { incidents });
}

/** Phát một sự kiện SSE; `incident.upserted` cũng được ghi vào kho của máy chủ giả. */
export async function mockEmit(request: APIRequestContext, event: string, data: unknown): Promise<void> {
  await postMock(request, "/__mock/emit", { event, data });
}

/** Đặt trước phần chỉ có ở chi tiết của một sự vụ (bằng chứng, tin gộp, nguồn lời lý do…); về rỗng khi reset hay restart. */
export async function mockDetail(request: APIRequestContext, id: string, fields: Partial<IncidentDetail>): Promise<void> {
  await postMock(request, "/__mock/detail", { incident_id: id, ...fields });
}

/** Số đo của máy chủ giả sau `POST /__mock/burst`, đọc bằng `GET /__mock/load-status` (F12 T064). */
export interface MockLoadStatus {
  /** Số sự vụ đang có trong kho của máy chủ giả. */
  incidents: number;
  /** Số sự vụ đã nạp bằng `POST /__mock/load`. */
  loaded: number;
  /** Lần phát nền còn đang chạy. */
  running: boolean;
  /** Số sự kiện đã phát trong lần này. */
  emitted: number;
  /** Tổng số sự kiện của lần này. */
  total: number;
  /** Sự kiện thứ mấy là sự vụ P1 mới. */
  p1At: number;
  /** Giờ máy chủ phát sự vụ P1 mới (ISO); `null` khi chưa phát. */
  p1EmittedAt: string | null;
}

/**
 * Thay kho sự vụ của máy chủ giả bằng `count` sự vụ TỔNG HỢP sinh tất định theo `seed` (F12 T064).
 * Trả về số sự vụ đã nạp.
 */
export async function mockLoad(
  request: APIRequestContext,
  body: { count: number; seed?: number },
): Promise<{ count: number }> {
  const res = await request.post(`${API}/__mock/load`, { data: body });
  expect(res.ok(), `Máy chủ giả từ chối /__mock/load: ${res.status()} ${await res.text()}`).toBeTruthy();
  return (await res.json()) as { count: number };
}

/** Phát `events` sự kiện `incident.upserted` với nhịp đều; máy chủ trả 202 ngay rồi phát ở nền (F12 T064). */
export async function mockBurst(
  request: APIRequestContext,
  body: { events: number; ratePerSec: number; p1At: number },
): Promise<void> {
  const res = await request.post(`${API}/__mock/burst`, { data: body });
  expect(res.status(), `Máy chủ giả từ chối /__mock/burst: ${await res.text()}`).toBe(202);
}

/** Trạng thái lần phát nền, gồm mốc máy chủ phát sự vụ P1 mới (F12 T064). */
export async function mockLoadStatus(request: APIRequestContext): Promise<MockLoadStatus> {
  const res = await request.get(`${API}/__mock/load-status`);
  expect(res.ok(), `Máy chủ giả từ chối /__mock/load-status: ${res.status()}`).toBeTruthy();
  return (await res.json()) as MockLoadStatus;
}

/** Một `IncidentView` đủ mọi trường bắt buộc của `src/lib/api/types.ts`, dữ liệu tổng hợp. */
export function makeIncident(id: string, ticket: string, overrides: Partial<IncidentView> = {}): IncidentView {
  const at = new Date(Date.now() - 60_000).toISOString();
  return {
    incident_id: id,
    ticket_code: ticket,
    state: "TRIAGED",
    priority: "P1",
    urgency: 0.9,
    credibility: 0.8,
    actionability: 0.7,
    abstained: false,
    decided_by: "system",
    rule_hits: ["R-TINH-MANG-01"],
    rationale_vi: `Tin tổng hợp cho kiểm thử: ${ticket}.`,
    location: {
      lat: 13.06,
      lon: 109.19,
      resolution: "thon_to",
      confidence: 0.8,
      commune: "Hòa Thịnh",
      commune_code: null,
      province: "Đắk Lắk",
      old_admin: "Hòa Thịnh, Tây Hòa, Phú Yên",
      uncertainty_m: 50,
      in_area: true,
    },
    people_count: 3,
    vulnerable: [],
    hazards: ["nuoc_dang"],
    water_trend: "dang_len",
    reports: 1,
    independent_sources: 1,
    result_sources: ["rules"],
    verification: "chua_xac_minh",
    assigned_team_id: null,
    first_reported_at: at,
    last_update_at: at,
    ...overrides,
  };
}
