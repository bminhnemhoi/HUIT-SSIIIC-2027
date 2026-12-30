import { API_BASE } from "@/lib/config";
import type { Role } from "./types";

export interface Identity {
  actorId: string;
  role: Role;
}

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
  /** F18 T045: máy chủ đã đưa yêu cầu vào hàng "Chờ người có thẩm quyền". */
  readonly queued: boolean;

  constructor(
    status: number,
    detail: string,
    opts: { verdict?: string; rules?: string[]; fields?: string[]; queued?: boolean } = {},
  ) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.verdict = opts.verdict;
    this.rules = opts.rules ?? [];
    this.fields = opts.fields ?? [];
    this.queued = opts.queued ?? false;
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

/**
 * Cửa phiên của chế độ đăng nhập (F26 T024, `lib/auth.ts`). Bàn trực gắn vào lúc nạp mã; trang người dân không gắn nên gọi
 * thẳng. Ở chế độ demo cửa luôn mở và không đổi gì.
 */
export interface SessionGate {
  /** Chờ biết chế độ xác thực rồi cho biết có gửi cookie phiên không. */
  credentials(): Promise<RequestCredentials>;
  /** Máy chủ trả 401. `true`: đã đăng nhập lại, gọi lại được (chỉ yêu cầu đọc). */
  unauthorized(method: string, signal?: AbortSignal): Promise<boolean>;
  signedMode(): boolean;
}

let gate: SessionGate | null = null;

export function setSessionGate(next: SessionGate | null): void {
  gate = next;
}

/** Cho lời gọi không đi qua `api()` (phương thức DELETE). */
export async function requestCredentials(): Promise<RequestCredentials> {
  return gate ? gate.credentials() : "same-origin";
}

/** Người dùng tự dừng một bước trước khi gửi (đóng hộp nhập mật khẩu): không phải lỗi, nhưng phải nói rõ là chưa gửi. */
export class StoppedByUserError extends Error {}

interface ValidationItem {
  loc?: (string | number)[];
  msg?: string;
}

export async function toApiError(res: Response): Promise<ApiError> {
  const type = res.headers.get("content-type") ?? "";
  if (type.includes("json")) {
    try {
      const body = (await res.json()) as {
        detail?: unknown;
        message_vi?: string;
        verdict?: string;
        rules?: string[];
        action_id?: string;
      };
      if (Array.isArray(body.detail)) {
        const items = body.detail as ValidationItem[];
        const fields = items.map((d) => `${(d.loc ?? []).filter((p) => p !== "body").join(".")}: ${d.msg ?? ""}`);
        return new ApiError(res.status, "Dữ liệu nhập chưa hợp lệ.", { fields });
      }
      return new ApiError(res.status, String(body.message_vi ?? body.detail ?? res.statusText), {
        verdict: body.verdict,
        rules: body.rules,
        queued: Boolean(body.action_id),
      });
    } catch {
      /* rơi xuống đọc văn bản */
    }
  }
  const text = await res.text().catch(() => "");
  return new ApiError(res.status, text || res.statusText);
}

interface ApiOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  identity?: Identity | null;
  signal?: AbortSignal;
  headers?: Record<string, string>;
}

/** Các lệnh ghi chưa có trả lời, theo nội dung. */
const inFlight = new Map<string, Promise<unknown>>();

/**
 * Gọi API. Hai lệnh ghi giống hệt nhau khi lệnh đầu chưa có trả lời là một lần bấm đúp: chỉ gửi một, cả hai chỗ gọi nhận cùng
 * kết quả. Khóa nút bằng `isPending` không đủ, vì React vẽ lại sau cú bấm thứ hai.
 */
export function api<T>(path: string, opts: ApiOptions = {}): Promise<T> {
  const method = opts.method ?? "GET";
  if (method === "GET") return call<T>(path, opts);
  const key = JSON.stringify([method, path, opts.body ?? null, opts.identity ?? null]);
  const same = inFlight.get(key);
  if (same) return same as Promise<T>;
  const sent = call<T>(path, opts).finally(() => inFlight.delete(key));
  inFlight.set(key, sent);
  return sent;
}

async function call<T>(path: string, opts: ApiOptions, retried = false): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  Object.assign(headers, opts.headers);
  if (opts.identity) {
    headers["X-Actor-Id"] = opts.identity.actorId;
    headers["X-Actor-Role"] = opts.identity.role;
  }
  const method = opts.method ?? "GET";
  const credentials = await requestCredentials();
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      credentials,
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
      cache: "no-store",
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError();
  }
  if (res.status === 401 && gate && !retried && (await gate.unauthorized(method, opts.signal))) return call<T>(path, opts, true);
  if (!res.ok) throw await toApiError(res);
  const type = res.headers.get("content-type") ?? "";
  return (type.includes("json") ? await res.json() : await res.text()) as T;
}

/** Câu tiếng Việt ngắn gọn cho mọi lỗi, để hiện trong thông báo. */
export function describeError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError) {
    switch (err.status) {
      case 401:
        if (gate?.signedMode()) {
          return { title: "Phiên đăng nhập đã hết hạn", lines: ["Chưa có gì được ghi. Đăng nhập lại rồi bấm lại."] };
        }
        return { title: "Thiếu danh tính demo", lines: ["Chọn vai trò ở thanh trên rồi thử lại.", err.detail] };
      case 403:
        if (err.isPolicy) {
          const verdict = err.verdict === "HOI_NGUOI" ? "cần người có thẩm quyền" : "chặn";
          return {
            title: `Lá chắn chính sách: ${verdict}`,
            lines: [
              ...(err.rules.length ? err.rules : [err.detail]),
              ...(err.queued ? ["Yêu cầu đã vào hàng “Chờ người có thẩm quyền” ở màn Điều động."] : []),
            ],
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
  if (err instanceof StoppedByUserError) return { title: "Chưa gửi", lines: [err.message] };
  return { title: "Lỗi không xác định", lines: [err instanceof Error ? err.message : String(err)] };
}
