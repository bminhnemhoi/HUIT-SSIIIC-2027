import { API_BASE } from "@/lib/config";
import type { Role } from "./types";

export interface Identity {
  actorId: string;
  role: Role;
}

export const useSessionCookies = process.env.NEXT_PUBLIC_AUTH_MODE === "login";

/**
 * Lỗi từ API, giữ nguyên thông tin để giao diện nói rõ vì sao bị chặn.
 * - 401: thiếu danh tính demo; 403: lá chắn chính sách (kèm `verdict`, `rules`);
 * - 404: không tìm thấy; 409: trạng thái không cho phép; 422: dữ liệu nhập sai.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;
  readonly verdict?: string;
  readonly rules: string[];
  readonly fields: string[];

  constructor(status: number, detail: string, opts: { verdict?: string; rules?: string[]; fields?: string[] } = {}) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.verdict = opts.verdict;
    this.rules = opts.rules ?? [];
    this.fields = opts.fields ?? [];
  }

  get isPolicy(): boolean {
    return this.status === 403 && Boolean(this.verdict);
  }
}

export class NetworkError extends Error {
  constructor() {
    super(`Không kết nối được máy chủ API (${API_BASE}). Kiểm tra backend đã chạy chưa.`);
    this.name = "NetworkError";
  }
}

interface ValidationItem {
  loc?: (string | number)[];
  msg?: string;
}

async function toApiError(res: Response): Promise<ApiError> {
  const type = res.headers.get("content-type") ?? "";
  if (type.includes("json")) {
    try {
      const body = (await res.json()) as { detail?: unknown; message_vi?: string; verdict?: string; rules?: string[] };
      if (Array.isArray(body.detail)) {
        const items = body.detail as ValidationItem[];
        const fields = items.map((d) => `${(d.loc ?? []).filter((p) => p !== "body").join(".")}: ${d.msg ?? ""}`);
        return new ApiError(res.status, "Dữ liệu nhập chưa hợp lệ.", { fields });
      }
      return new ApiError(res.status, String(body.message_vi ?? body.detail ?? res.statusText), {
        verdict: body.verdict,
        rules: body.rules,
      });
    } catch {
      /* rơi xuống đọc văn bản */
    }
  }
  const text = await res.text().catch(() => "");
  return new ApiError(res.status, text || res.statusText);
}

export async function api<T>(
  path: string,
  opts: {
    method?: "GET" | "POST" | "PATCH";
    body?: unknown;
    identity?: Identity | null;
    signal?: AbortSignal;
    headers?: Record<string, string>;
  } = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  Object.assign(headers, opts.headers);
  if (opts.identity && !useSessionCookies) {
    headers["X-Actor-Id"] = opts.identity.actorId;
    headers["X-Actor-Role"] = opts.identity.role;
  }
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method: opts.method ?? "GET",
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
      cache: "no-store",
      credentials: useSessionCookies ? "include" : "same-origin",
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError();
  }
  if (!res.ok) throw await toApiError(res);
  const type = res.headers.get("content-type") ?? "";
  return (type.includes("json") ? await res.json() : await res.text()) as T;
}

/**
 * Tải byte âm thanh gốc của một tin thoại kèm header vai trò (F20 T024, AC-F20-09, AC-F20-21).
 * Luôn đặt `cache: "no-store"` để trình duyệt không lưu âm thanh dữ liệu cá nhân trong bộ đệm HTTP.
 */
export async function fetchAudioBlob(msgId: string, identity: Identity, signal?: AbortSignal): Promise<Blob> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/messages/${encodeURIComponent(msgId)}/audio`, {
      method: "GET",
      headers: useSessionCookies ? {} : {
        "X-Actor-Id": identity.actorId,
        "X-Actor-Role": identity.role,
      },
      credentials: useSessionCookies ? "include" : "same-origin",
      cache: "no-store",
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError();
  }
  if (!res.ok) throw await toApiError(res);
  return await res.blob();
}

/** Câu tiếng Việt ngắn gọn cho mọi lỗi, để hiện trong thông báo. */
export function describeError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError) {
    switch (err.status) {
      case 401:
        return { title: "Thiếu danh tính demo", lines: ["Chọn vai trò ở thanh trên rồi thử lại.", err.detail] };
      case 403:
        if (err.isPolicy) {
          const verdict = err.verdict === "HOI_NGUOI" ? "cần người có thẩm quyền" : "chặn";
          return {
            title: `Lá chắn chính sách: ${verdict}`,
            lines: err.rules.length ? err.rules : [err.detail],
          };
        }
        return { title: "Không có quyền", lines: [err.detail] };
      case 404:
        return { title: "Không tìm thấy", lines: [err.detail] };
      case 409:
        return { title: "Trạng thái hiện tại không cho phép thao tác này", lines: [err.detail] };
      case 422:
        return { title: err.detail, lines: err.fields };
      default:
        return { title: `Lỗi máy chủ (${err.status})`, lines: [err.detail] };
    }
  }
  if (err instanceof NetworkError) return { title: "Mất kết nối API", lines: [err.message] };
  return { title: "Lỗi không xác định", lines: [err instanceof Error ? err.message : String(err)] };
}
