/**
 * Phần MÁY CHỦ GIẢ của cụm quản trị: đăng nhập (F26). Đúng dạng `backend/src/cuunan/api/routes_auth.py`. Dữ liệu tổng
 * hợp, chỉ dùng thư viện chuẩn của Node.
 */
import { randomUUID } from "node:crypto";

const COOKIE = "cuunan_phien";
const EXPIRED = { detail: "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại" };
const PASSWORD = "chuoi-thu-nghiem";
const ACCOUNTS = {
  "truc-xa-a": { display_name: "Trực xã A", roles: ["truc_xa"], communes: ["24130"], team_id: null },
  "chi-huy-a": { display_name: "Chỉ huy A", roles: ["chi_huy"], communes: ["24130"], team_id: null },
  "doi-truong-a": { display_name: "Đội trưởng A", roles: ["doi_truong"], communes: ["24130"], team_id: "team-mock-1" },
  "hai-vai": { display_name: "Người hai vai", roles: ["truc_xa", "chi_huy"], communes: ["24130", "24133"], team_id: null },
};
const PUBLIC = new Set(["/health", "/api/meta", "/api/reference/flood-zones", "/api/messages", "/api/auth/login"]);

let loginMode = false;
/** Phương án chờ duyệt, chỉ có khi ca kiểm bật lên: để thử hộp nhập lại mật khẩu trước khi duyệt. */
let plan = null;
let reauthToken = null;
/** @type {Map<string, {user_id: string, role: string}>} */
const sessions = new Map();
/** @type {Set<import("node:http").ServerResponse>} */
const streams = new Set();
/** Đường dẫn đã bị từ chối vì không có phiên, để ca kiểm chứng minh không yêu cầu nào quên cookie. */
let refused = [];

export const authMode = () => (loginMode ? "login" : "demo");

export function resetQuanTri() {
  setMode(false);
}

function setMode(on) {
  loginMode = on;
  plan = null;
  reauthToken = null;
  refused = [];
  endSessions();
}

/** Hết phiên: cookie cũ không dùng được nữa và luồng sự kiện đang mở bị đóng, như máy chủ thật (F12 T059). */
function endSessions() {
  sessions.clear();
  for (const res of streams) res.end();
  streams.clear();
}

async function readBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    return {};
  }
}

const cookieOf = (req) => (req.headers.cookie ?? "").match(new RegExp(`${COOKIE}=([^;]+)`))?.[1];

function sessionView({ user_id, role }) {
  const { display_name, communes, team_id } = ACCOUNTS[user_id];
  return { user_id, display_name, role, communes, team_id, expires_at: new Date(Date.now() + 8 * 3600_000).toISOString() };
}

/**
 * Gọi trước mọi nhánh khác của `server.mjs`; trả `true` khi đã trả lời. Chế độ demo: chỉ nới tiêu đề CORS. Chế độ đăng
 * nhập: trình duyệt đòi `Allow-Origin` đích danh khi gửi cookie, và mọi đường không công khai đòi phiên.
 */
export async function guardSession(req, res, url, json) {
  const write = res.writeHead.bind(res);
  res.writeHead = (status, headers) =>
    write(status, {
      ...headers,
      "Access-Control-Allow-Headers": "Content-Type, X-Actor-Id, X-Actor-Role, X-Reauth-Token, Idempotency-Key",
      "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
      ...(loginMode
        ? { "Access-Control-Allow-Origin": req.headers.origin ?? "http://127.0.0.1:3000", "Access-Control-Allow-Credentials": "true" }
        : {}),
    });

  const path = url.pathname;
  const method = req.method ?? "GET";
  if (method === "POST" && path === "/__mock/auth") {
    const body = await readBody(req);
    if (body.expire) endSessions();
    else setMode(body.mode === "login");
    if (body.plan) plan = body.plan;
    json(res, 200, { mode: authMode() });
    return true;
  }
  if (method === "GET" && path === "/__mock/auth") {
    json(res, 200, { refused, plan });
    return true;
  }
  if (path.startsWith("/api/auth/") && !loginMode && method !== "OPTIONS") {
    json(res, 404, { detail: "không tìm thấy" });
    return true;
  }
  if (!loginMode || method === "OPTIONS" || path.startsWith("/__mock")) return false;

  if (path === "/api/auth/login") {
    const { user_id, password, role } = await readBody(req);
    const account = ACCOUNTS[user_id];
    if (!account || password !== PASSWORD) json(res, 401, { detail: "Mã người dùng hoặc mật khẩu không đúng" });
    else if (role ? !account.roles.includes(role) : account.roles.length > 1) json(res, 400, { detail: "Vui lòng chọn vai cho phiên này" });
    else {
      const id = randomUUID();
      const session = { user_id, role: role ?? account.roles[0] };
      sessions.set(id, session);
      json(res, 200, sessionView(session), { "Set-Cookie": `${COOKIE}=${id}; Path=/; HttpOnly; SameSite=Lax` });
    }
    return true;
  }
  if (path === "/api/auth/logout") {
    sessions.delete(cookieOf(req));
    res.writeHead(204, { "Set-Cookie": `${COOKIE}=; Path=/; Max-Age=0` });
    res.end();
    return true;
  }
  if (PUBLIC.has(path) || path.startsWith("/api/tickets/")) return false;

  const session = sessions.get(cookieOf(req));
  if (!session) {
    if (path !== "/api/auth/me") refused.push(`${method} ${path}`);
    json(res, 401, EXPIRED);
    return true;
  }
  if (path === "/api/auth/me") {
    json(res, 200, sessionView(session));
    return true;
  }
  if (path === "/api/auth/reauth") {
    const { password, plan_id } = await readBody(req);
    if (password !== PASSWORD) json(res, 401, { detail: "Mật khẩu không đúng" });
    else {
      reauthToken = `${plan_id}:${randomUUID()}`;
      json(res, 200, { reauth_token: reauthToken, expires_at: new Date(Date.now() + 300_000).toISOString() });
    }
    return true;
  }
  if (path === "/api/dispatch/plans" && plan) {
    json(res, 200, [plan]);
    return true;
  }
  if (plan && path === `/api/dispatch/${plan.plan_id}/decision`) {
    const { approve } = await readBody(req);
    if (!reauthToken || req.headers["x-reauth-token"] !== reauthToken) {
      json(res, 403, { detail: "Cần xác thực lại trước khi duyệt điều động" });
      return true;
    }
    reauthToken = null; // dùng một lần
    plan = { ...plan, status: approve.length ? "DA_DUYET" : "TU_CHOI", approver_id: session.user_id };
    json(res, 200, plan);
    return true;
  }
  if (path === "/api/events") {
    streams.add(res);
    req.on("close", () => streams.delete(res));
  }
  return false;
}
