"use client";

import { useSyncExternalStore } from "react";
import { ApiError, NetworkError, StoppedByUserError, setSessionGate, toApiError, type Identity } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { API_BASE } from "@/lib/config";

type SessionOut = components["schemas"]["SessionOut"];
type ReauthOut = components["schemas"]["ReauthOut"];
type Role = SessionOut["role"];

/**
 * Phiên đăng nhập của bàn trực (F26 T024; `specs/026-auth-rbac/contracts/auth-api.md`).
 *
 * Máy chủ có hai chế độ, web hỏi một lần ở `/api/meta`. Chế độ demo: không có gì ở đây chạy thêm, danh tính vẫn là hai
 * tiêu đề tự khai (`identity.ts`). Chế độ đăng nhập: mọi yêu cầu và luồng sự kiện mang cookie phiên. Hết phiên giữa
 * chừng thì lệnh ghi báo lỗi ngay (máy chủ chưa làm gì), còn yêu cầu đọc đứng chờ rồi tự gọi lại sau khi đăng nhập, để
 * màn hình và chữ đang gõ giữ nguyên (AC-F26-17).
 */
export type AuthPhase =
  /** Chưa hỏi được máy chủ. Coi như demo, lần gọi sau hỏi lại. */
  | "unknown"
  | "demo"
  | "signedIn"
  /** Chưa đăng nhập, hoặc vừa bấm đăng xuất. */
  | "signedOut"
  /** Đang làm dở thì hết phiên: giữ `session` để biết phải nhập lại mật khẩu của ai. */
  | "expired";

export interface Session {
  identity: Identity;
  displayName: string;
  communes: string[];
  /** Đội mà tài khoản đội trưởng thuộc về; vai khác thì null. */
  teamId: string | null;
  expiresAt: string;
}

export interface AuthState {
  phase: AuthPhase;
  session: Session | null;
  /**
   * Người ngồi trước đã rời máy, nên phải tải lại cả trang: dữ liệu đã đọc, chữ đang gõ và thông báo của họ không được ở
   * lại cho người sau. `login`: vừa bấm đăng xuất, về trang đăng nhập. `reload`: cookie đã là của người khác.
   */
  leave?: "login" | "reload";
}

const INITIAL: AuthState = { phase: "unknown", session: null };
/** Báo cho các thẻ khác của cùng trình duyệt: cookie phiên vừa đổi. Chỉ chứa `vao` hoặc `ra` và một mốc giờ. */
const TAB_KEY = "ban-truc.phien";
const MAX_TIMER_MS = 2 ** 31 - 1;

let state = INITIAL;
let resolving: Promise<void> | null = null;
let expiryTimer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();

export function authState(): AuthState {
  return state;
}

export function subscribeAuth(cb: () => void): () => void {
  listeners.add(cb);
  return () => void listeners.delete(cb);
}

export function useAuth(): AuthState {
  return useSyncExternalStore(subscribeAuth, authState, () => INITIAL);
}

function setState(next: AuthState): void {
  state = next;
  clearTimeout(expiryTimer);
  if (next.phase === "signedIn" && next.session) {
    // Đồng hồ máy trực có thể lệch máy chủ, nên tới giờ thì hỏi lại chứ không tự kết luận.
    const left = Date.parse(next.session.expiresAt) - Date.now() + 1000;
    expiryTimer = setTimeout(() => void checkSession(), Math.min(Math.max(left, 5000), MAX_TIMER_MS));
  }
  listeners.forEach((l) => l());
}

/** Gọi thẳng máy chủ, không qua cửa phiên của `api()`: chính các lời gọi này dựng nên cửa đó. */
async function call<T>(path: string, body?: unknown, credentials: RequestCredentials = "include"): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: { Accept: "application/json", ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials,
      cache: "no-store",
    });
  } catch {
    throw new NetworkError();
  }
  if (!res.ok) throw await toApiError(res);
  return (res.status === 204 ? undefined : await res.json()) as T;
}

async function fetchSession(): Promise<Session> {
  const me = await call<SessionOut>("/api/auth/me");
  return {
    identity: { actorId: me.user_id, role: me.role },
    displayName: me.display_name || me.user_id,
    communes: me.communes,
    teamId: me.team_id ?? null,
    expiresAt: me.expires_at,
  };
}

/** Hỏi lại máy chủ xem phiên còn dùng được không. Mất mạng thì giữ nguyên trạng thái đang có. */
export async function checkSession(): Promise<void> {
  try {
    const session = await fetchSession();
    const before = state.session?.identity;
    const same = !before || (before.actorId === session.identity.actorId && before.role === session.identity.role);
    setState(same ? { phase: "signedIn", session } : { phase: "signedOut", session: null, leave: "reload" });
  } catch (err) {
    if (!(err instanceof ApiError && err.status === 401)) return;
    setState(state.session ? { phase: "expired", session: state.session } : { phase: "signedOut", session: null });
  }
}

/** Biết chế độ xác thực của máy chủ; gọi nhiều lần cùng lúc vẫn chỉ hỏi một lần. */
export function resolveAuth(): Promise<void> {
  if (state.phase !== "unknown") return Promise.resolve();
  resolving ??= call<{ auth_mode?: string }>("/api/meta", undefined, "same-origin")
    // Máy chủ cũ không gửi `auth_mode`: chỉ có chế độ demo.
    .then((meta) => (meta.auth_mode === "login" ? checkSession() : setState({ phase: "demo", session: null })))
    .catch(() => undefined)
    .finally(() => {
      resolving = null;
    });
  return resolving;
}

/** Đăng nhập đúng mà trình duyệt không giữ cookie: trang và máy chủ API đang khác tên máy (localhost với 127.0.0.1). */
export class CookieBlockedError extends Error {}

export async function signIn(userId: string, password: string, role?: Role): Promise<Session> {
  await call("/api/auth/login", { user_id: userId.trim().toLowerCase(), password, ...(role ? { role } : {}) });
  let session: Session;
  try {
    session = await fetchSession();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) throw new CookieBlockedError();
    throw err;
  }
  setState({ phase: "signedIn", session });
  notifyTabs("vao");
  return session;
}

export async function signOut(): Promise<void> {
  await call("/api/auth/logout", {});
  setState({ phase: "signedOut", session: null, leave: "login" });
  notifyTabs("ra");
}

function notifyTabs(what: "vao" | "ra"): void {
  try {
    localStorage.setItem(TAB_KEY, `${what} ${Date.now()}`);
  } catch {
    /* trình duyệt chặn bộ nhớ: thẻ khác biết khi lần gọi kế tiếp bị từ chối */
  }
}

/**
 * Thẻ khác vừa đăng nhập: cookie dùng chung nên phải đọc lại, kẻo màn hiện tên người này mà ghi tên người kia. Thẻ khác vừa
 * đăng xuất: người đó rời máy, nên thẻ này cũng đóng màn.
 */
export function watchOtherTabs(): () => void {
  const onStorage = (e: StorageEvent) => {
    if (e.key !== TAB_KEY || state.phase === "demo" || state.phase === "unknown") return;
    if (state.session && e.newValue?.startsWith("ra ")) setState({ phase: "signedOut", session: null, leave: "login" });
    else void checkSession();
  };
  window.addEventListener("storage", onStorage);
  return () => window.removeEventListener("storage", onStorage);
}

/**
 * Đường quay lại sau khi đăng nhập: chỉ nhận đường dẫn trong trang. Đọc bằng `URL` như trình duyệt sẽ đọc: nó bỏ tab và
 * xuống dòng, nên "/<tab>/xau.example" là một trang khác; và "/..//xau.example" rút gọn thành "//xau.example".
 */
export function safeNext(raw: string | null | undefined): string | null {
  const here = "http://trang-nay.invalid";
  if (!raw?.startsWith("/") || !URL.canParse(raw, here)) return null;
  const { origin, pathname, search, hash } = new URL(raw, here);
  if (origin !== here || pathname.startsWith("//") || pathname.startsWith("/dang-nhap")) return null;
  return pathname + search + hash;
}

/* ------------------------------------------------------------------ cửa phiên của `api()` */

function signedInAgain(signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    const settle = () => {
      if (signal?.aborted) reject(new DOMException("Đã thôi chờ", "AbortError"));
      else if (state.phase === "signedIn" || state.phase === "demo") resolve();
      else return;
      off();
      signal?.removeEventListener("abort", settle);
    };
    const off = subscribeAuth(settle);
    signal?.addEventListener("abort", settle);
    settle();
  });
}

export const sessionGate = {
  async credentials(): Promise<RequestCredentials> {
    await resolveAuth();
    return state.phase === "demo" || state.phase === "unknown" ? "same-origin" : "include";
  },
  /** 401 giữa chừng. Trả `true` khi gọi lại được: chỉ với yêu cầu đọc, sau khi người dùng đã đăng nhập lại. */
  async unauthorized(method: string, signal?: AbortSignal): Promise<boolean> {
    if (state.phase === "demo" || state.phase === "unknown") return false;
    if (state.phase === "signedIn") await checkSession();
    if (method !== "GET") return false;
    await signedInAgain(signal);
    return true;
  },
  signedMode: () => state.phase !== "demo" && state.phase !== "unknown",
};

/** Bàn trực gọi một lần khi nạp mã. Trang người dân không gọi, nên không phải hỏi chế độ trước khi gửi tin. */
export function installSessionGate(): void {
  setSessionGate(sessionGate);
}

/* ------------------------------------------------------------------ xác thực lại trước khi duyệt điều động (FR-013) */

export interface ReauthAsk {
  planId: string;
  settle: (token: string | null) => void;
}

let ask: ReauthAsk | null = null;
const askListeners = new Set<() => void>();

function setAsk(next: ReauthAsk | null): void {
  ask = next;
  askListeners.forEach((l) => l());
}

export function useReauthAsk(): ReauthAsk | null {
  return useSyncExternalStore(
    (cb) => {
      askListeners.add(cb);
      return () => void askListeners.delete(cb);
    },
    () => ask,
    () => null,
  );
}

/**
 * Tiêu đề kèm theo lệnh duyệt phương án. Chế độ demo và vai không được duyệt: không hỏi gì (máy chủ tự từ chối vai sai
 * và ghi nhật ký). Người chỉ huy đã đăng nhập: hỏi mật khẩu, mã nhận được dùng một lần cho đúng phương án này.
 */
export async function reauthHeaders(planId: string): Promise<Record<string, string>> {
  if (state.session?.identity.role !== "chi_huy") return {};
  ask?.settle(null);
  const token = await new Promise<string | null>((resolve) => {
    setAsk({
      planId,
      settle: (value) => {
        setAsk(null);
        resolve(value);
      },
    });
  });
  if (!token) throw new StoppedByUserError("Chưa nhập lại mật khẩu nên phương án giữ nguyên.");
  return { "X-Reauth-Token": token };
}

export async function reauthenticate(password: string, planId: string): Promise<string> {
  return (await call<ReauthOut>("/api/auth/reauth", { password, plan_id: planId })).reauth_token;
}
