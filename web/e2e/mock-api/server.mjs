/**
 * Máy chủ API GIẢ cho kiểm thử trình duyệt trong CI (F12 T055): không cần backend Python, không cần mạng.
 * Chỉ dùng thư viện chuẩn của Node. Trả dữ liệu TỔNG HỢP (số điện thoại không có, tọa độ trong Đắk Lắk) đúng
 * dạng mà `src/lib/api/types.ts` mô tả; luồng SSE `/api/events` gửi `stream.hello` rồi sự kiện `incident.upserted`
 * cho mỗi tin nhận qua `POST /api/messages`.
 *
 * Chạy: `node e2e/mock-api/server.mjs` (cổng 8000, đổi bằng MOCK_API_PORT). `GET /__mock` trả dấu nhận diện
 * để cấu hình Playwright biết đây là máy chủ giả, không phải backend thật.
 */
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { handleGd1, resetGd1 } from "./gd1-routes.mjs";
import { handleGeo, healthGeo } from "./geo-routes.mjs";
import { handleLoad, resetLoad } from "./load-routes.mjs";
import { handleQuanTriData, resetQuanTriData, takeDataRequest } from "./quan-tri-data.mjs";
import { authMode, guardSession, resetQuanTri } from "./quan-tri-routes.mjs";
import { handleVanHanh, mockMode, resetVanHanh } from "./van-hanh-routes.mjs";

const PORT = Number(process.env.MOCK_API_PORT ?? 8000);
const HOST = "127.0.0.1";
// Đổi khi khởi động lại (POST /__mock/restart), như máy chủ thật: web dựa vào `stream.hello` để nối lại từ 0.
let bootId = randomUUID();
const START = Date.now();
/** Số tin đã nhận từ đầu phiên (mọi tin, kể cả tin gộp), như `messages` của /health thật. */
let messages = 0;
// F05 GĐ1: Idempotency-Key → biên nhận của lần nhận đầu (gửi lại sau khi rớt mạng không tạo tin thứ hai)
const receipts = new Map();

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "Content-Type, X-Actor-Id, X-Actor-Role, Idempotency-Key",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
};

const nowIso = () => new Date().toISOString();

function makeIncident(n, text, overrides = {}) {
  const at = new Date(START - (10 - n) * 60_000).toISOString();
  return {
    incident_id: `inc-mock-${n}`,
    ticket_code: `MOCK${String(n).padStart(2, "0")}`,
    state: "TRIAGED",
    priority: "P1",
    urgency: 0.9 - n * 0.05,
    credibility: 0.8,
    actionability: 0.7,
    abstained: false,
    decided_by: "system",
    rule_hits: ["R-TINH-MANG-01"],
    rationale_vi: `Tin tổng hợp: ${text}`,
    location: {
      lat: 13.05 + n * 0.01,
      lon: 109.18 + n * 0.01,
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
    assigned_team_id: null,
    arrived_at: null,
    first_reported_at: at,
    last_update_at: at,
    ...overrides,
  };
}

/** Dữ liệu đầu, dùng lại cho `POST /__mock/reset` ("về dữ liệu đầu"). */
function initialIncidents() {
  return [
    [1, "nước lên tới mái, 3 người kẹt ở thôn 2"],
    [2, "cần thuốc cho người già ở thôn 4"],
  ].map(([n, text]) => makeIncident(n, text, n === 1 ? { priority: "P2", urgency: 0.5 } : {}));
}

/** @type {Map<string, any>} */
const incidents = new Map(initialIncidents().map((inc) => [inc.incident_id, inc]));

const teams = [
  {
    team_id: "team-mock-1",
    name: "Đội xuồng mẫu 1",
    mode: "ca_no",
    capacity: 6,
    skills: ["cuu_nan"],
    lat: 13.06,
    lon: 109.2,
    status: "san_sang",
    synthetic: true,
  },
];

const floodZones = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { zone_id: "mock-zone-1", source: "synthetic", depth_class: "1_2m", note: "Dữ liệu tổng hợp" },
      geometry: {
        type: "Polygon",
        coordinates: [[[109.15, 13.0], [109.25, 13.0], [109.25, 13.1], [109.15, 13.1], [109.15, 13.0]]],
      },
    },
  ],
};

const ledger = [];
/** @type {Map<string, any>} phương án điều động (F14): DE_XUAT → DA_DUYET */
const plans = new Map();
// Câu trả lời đã duyệt sẵn, chép từ backend/src/cuunan/comms/templates.py (F16).
const REPLY_VI = {
  SE_GOI_LAI: "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận.",
  DANG_XU_LY: "Đã ghi nhận. Cán bộ xã đang xử lý yêu cầu của bạn. Khẩn cấp gọi 112.",
};
let seq = 0;
/** @type {{ seq: number, event: string, data: unknown }[]} */
const history = [];
/** @type {Set<import("node:http").ServerResponse>} */
const clients = new Set();

function sse(res, { seq: id, event, data }) {
  res.write(`${id === undefined ? "" : `id: ${id}\n`}event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);
}

function emit(event, data) {
  const entry = { seq: ++seq, event, data };
  history.push(entry);
  for (const res of clients) sse(res, entry);
}

/**
 * Lối điều khiển CHỈ có ở máy chủ giả (không có ở backend thật), cho F12 T016:
 * - reset: về dữ liệu đầu, xóa nhật ký và history, seq = 0, GIỮ boot_id (cùng phiên).
 * - restart: như máy chủ khởi động lại — boot_id mới, seq = 0, history rỗng, thay kho sự vụ, đóng mọi luồng SSE.
 * - emit: phát một sự kiện SSE; `incident.upserted` thì ghi luôn vào kho như máy chủ thật.
 */
function resetState() {
  plans.clear();
  resetGd1();
  resetLoad();
  resetQuanTri();
  resetQuanTriData();
  resetVanHanh();
  incidents.clear();
  for (const inc of initialIncidents()) incidents.set(inc.incident_id, inc);
  ledger.length = 0;
  history.length = 0;
  seq = 0;
  messages = 0;
  receipts.clear();
}

function restartState(list) {
  bootId = randomUUID();
  seq = 0;
  history.length = 0;
  messages = 0;
  incidents.clear();
  for (const inc of list) {
    if (inc && typeof inc.incident_id === "string") incidents.set(inc.incident_id, inc);
  }
  // Giả máy chủ khởi động lại: mọi kết nối SSE đang mở đứt, web phải tự nối lại.
  for (const res of clients) res.end();
  clients.clear();
}

function ledgerFor(id) {
  return ledger.filter((e) => e.incident_id === id);
}

function detail(inc) {
  return {
    ...inc,
    criteria: { tinh_mang: 0.9, thoi_gian: 0.6 },
    evidence: [],
    requests: [],
    override_reason: null,
    ledger: ledgerFor(inc.incident_id),
    pending_review: inc.state === "REVIEW",
  };
}

function ordered() {
  const rank = { P1: 0, CHO_NGUOI_DUYET: 1, P2: 2, P3: 3 };
  return [...incidents.values()].sort(
    (a, b) => (rank[a.priority] ?? 9) - (rank[b.priority] ?? 9) || (b.urgency ?? 0) - (a.urgency ?? 0),
  );
}

function json(res, status, body, extra = {}) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...CORS, ...extra });
  res.end(JSON.stringify(body));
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

const server = createServer(async (req, res) => {
  const url = new URL(req.url ?? "/", `http://${HOST}:${PORT}`);
  const path = url.pathname;
  const method = req.method ?? "GET";

  if (await guardSession(req, res, url, json)) return; // F26: chế độ đăng nhập

  if (method === "OPTIONS") {
    res.writeHead(204, CORS);
    return res.end();
  }

  if (await handleVanHanh(req, res, url, { emit, incidents, ledger }, json)) return;

  if (method === "GET") {
    if (path === "/__mock") return json(res, 200, { mock: true });
    if (path === "/health")
      return json(res, 200, {
        status: "ok",
        version: "mock",
        mode: mockMode(),
        llm_provider: "none",
        llm_cache_entries: 0,
        incidents: incidents.size,
        // Như máy chủ thật: số tin đã nhận từ đầu phiên và số thứ tự sự kiện cuối (xem `Health` ở types.ts).
        messages,
        last_seq: seq,
        teams: teams.length,
        ledger_entries: ledger.length,
        ledger_valid: true,
        flood_layer: "synthetic",
        now: nowIso(),
        boot_id: bootId,
        geo: healthGeo(),
      });
    if (path === "/api/meta")
      return json(res, 200, {
        ruleset_version: "mock",
        policy_version: "mock",
        states: ["RECEIVED", "TRIAGED", "REVIEW", "ASSIGNED", "RESOLVED"],
        priorities: ["P1", "P2", "P3", "CHO_NGUOI_DUYET"],
        hazards: ["nuoc_dang", "mac_ket", "sat_lo", "cap_cuu_y_te", "thieu_nhu_yeu_pham", "khac"],
        vulnerable: ["tre_so_sinh", "tre_em", "nguoi_gia", "thai_phu", "khuyet_tat", "benh_nen", "nam_liet"],
        roles: ["truc_xa", "chi_huy", "doi_truong", "quan_tri"],
        auth_mode: authMode(),
        callback_results: [],
        urgency_weights: {},
        criteria_vi: { tinh_mang: "Nguy cơ tính mạng", thoi_gian: "Thời gian chờ" },
        templates: {},
      });
    if (path === "/api/incidents") return json(res, 200, ordered());
    const m = path.match(/^\/api\/incidents\/([^/]+)$/);
    if (m) {
      const inc = incidents.get(decodeURIComponent(m[1]));
      return inc ? json(res, 200, detail(inc)) : json(res, 404, { detail: "Không tìm thấy sự vụ." });
    }
    if (path === "/api/reviews") return json(res, 200, []);
    if (path === "/api/teams") return json(res, 200, teams);
    if (path === "/api/dispatch/plans") return json(res, 200, []);
    if (path === "/api/outbox") return json(res, 200, []);
    if (path === "/api/ledger") return json(res, 200, ledger);
    if (path === "/api/ledger/verify") return json(res, 200, { valid: true, entries: ledger.length });
    if (path === "/api/replay")
      return json(res, 200, {
        scenario_id: null,
        running: false,
        sent: 0,
        total: 0,
        speed: 1,
        scenario_time: null,
        errors: [],
        available: [],
      });
    if (path === "/api/reference/flood-zones") return json(res, 200, floodZones);
    if (path === "/api/reports/sitrep")
      return json(res, 200, {
        numbers: {
          at: nowIso(),
          incidents_total: incidents.size,
          incidents_open: incidents.size,
          resolved: 0,
          rejected: 0,
          reports_total: incidents.size,
          by_priority: {},
          by_state: {},
          by_commune: {},
          people_waiting_known: 0,
          vulnerable: {},
          p1_unassigned: 0,
          oldest_p1_wait_min: 0,
          need_location: 0,
          escalated: 0,
          teams_total: teams.length,
          teams_busy: 0,
        },
        text_vi: "Báo cáo tổng hợp (máy chủ giả).",
      });
    const t = path.match(/^\/api\/tickets\/([^/]+)$/);
    if (t) {
      const code = decodeURIComponent(t[1]).trim().toUpperCase(); // backend chuẩn hóa mã như vậy (F16)
      const inc = [...incidents.values()].find((i) => i.ticket_code === code);
      return inc
        ? json(res, 200, { ticket_code: code, status_vi: "Đã nhận", updated_at: inc.last_update_at })
        : json(res, 404, { detail: "Không tìm thấy mã này." });
    }
    if (path === "/api/events") {
      // Như máy chủ thật (F12 T022): KHÔNG có `since` thì bắt đầu từ số cuối, không phát lại lịch sử; `since` có mặt
      // (kể cả `since=0`) thì phát lại các sự kiện sau mốc đó.
      res.writeHead(200, {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-store",
        Connection: "keep-alive",
        ...CORS,
      });
      sse(res, { event: "stream.hello", data: { boot_id: bootId, last_seq: seq } });
      const rawSince = url.searchParams.get("since");
      const since = rawSince === null ? seq : Number(rawSince) || 0;
      for (const entry of history) if (entry.seq > since) sse(res, entry);
      clients.add(res);
      const ping = setInterval(() => res.write(": ping\n\n"), 15_000);
      req.on("close", () => {
        clearInterval(ping);
        clients.delete(res);
      });
      return;
    }
  }

  if (method === "POST") {
    // F16: người dân trả lời theo mã phiếu. Sự vụ đang mở: "đã an toàn" không đóng, chờ cán bộ gọi lại.
    const reply = path.match(/^\/api\/tickets\/([^/]+)\/reply$/);
    if (reply) {
      const code = decodeURIComponent(reply[1]).trim().toUpperCase();
      const inc = [...incidents.values()].find((i) => i.ticket_code === code);
      if (!inc) return json(res, 404, { detail: "Không tìm thấy mã này." });
      const body = await readBody(req);
      if (body.kind !== "an_toan" && body.kind !== "con_nguy_hiem") {
        return json(res, 422, { detail: [{ loc: ["body", "kind"], msg: "Input should be 'an_toan' or 'con_nguy_hiem'" }] });
      }
      const message = body.kind === "an_toan" ? REPLY_VI.SE_GOI_LAI : REPLY_VI.DANG_XU_LY;
      return json(res, 200, { ticket_code: code, status_vi: "Đã nhận", message_vi: message, closed: false });
    }
    // Như backend: về dữ liệu đầu, để ca chạy được với cả máy chủ thật lẫn máy chủ giả.
    if (path === "/api/demo/reset") {
      resetState();
      return json(res, 200, { ok: true });
    }
    // F14: đề xuất phân công mọi sự vụ đang chờ cho đội đầu tiên; chỉ huy duyệt từng sự vụ.
    if (path === "/api/dispatch/propose") {
      const plan_id = `plan-mock-${plans.size + 1}`;
      const assignments = [...incidents.values()]
        .filter((i) => i.state === "TRIAGED")
        .map((i) => ({ incident_id: i.incident_id, team_id: teams[0].team_id }));
      const plan = { plan_id, status: "DE_XUAT", created_at: nowIso(), assignments };
      plans.set(plan_id, plan);
      return json(res, 200, plan);
    }
    const decision = path.match(/^\/api\/dispatch\/([^/]+)\/decision$/);
    if (decision) {
      const plan = plans.get(decodeURIComponent(decision[1]));
      if (!plan) return json(res, 404, { detail: "Không tìm thấy phương án." });
      const body = await readBody(req);
      for (const a of plan.assignments) {
        const inc = incidents.get(a.incident_id);
        if (!inc || !(body.approve ?? []).includes(a.incident_id)) continue;
        Object.assign(inc, { state: "ASSIGNED", assigned_team_id: a.team_id, last_update_at: nowIso() });
        emit("incident.upserted", inc);
      }
      plan.status = "DA_DUYET";
      return json(res, 200, plan);
    }
    // F15: đội bấm Nhận (ASSIGNED → EN_ROUTE), Đã tới (ghi giờ tới), Đã an toàn (RESOLVED).
    const team = path.match(/^\/api\/teams\/([^/]+)\/status$/);
    if (team) {
      const body = await readBody(req);
      const inc = incidents.get(body.incident_id);
      if (!inc || inc.assigned_team_id !== decodeURIComponent(team[1])) {
        return json(res, 409, { detail: "Sự vụ không giao cho đội này." });
      }
      if (body.status === "nhan" && inc.state === "ASSIGNED") inc.state = "EN_ROUTE";
      else if (body.status === "da_toi" && inc.state === "EN_ROUTE" && !inc.arrived_at) inc.arrived_at = nowIso();
      else if (body.status === "da_an_toan" && inc.state === "EN_ROUTE") inc.state = "RESOLVED";
      else return json(res, 409, { detail: "Thao tác không đúng bước." });
      inc.last_update_at = nowIso();
      emit("incident.upserted", inc);
      return json(res, 200, detail(inc));
    }
  }

  if (method === "POST" && path === "/__mock/reset") {
    resetState();
    return json(res, 200, { ok: true, boot_id: bootId, last_seq: seq });
  }

  if (method === "POST" && path === "/__mock/restart") {
    const body = await readBody(req);
    restartState(Array.isArray(body.incidents) ? body.incidents : []);
    return json(res, 200, { ok: true, boot_id: bootId, last_seq: seq, incidents: incidents.size });
  }

  if (method === "POST" && path === "/__mock/emit") {
    const body = await readBody(req);
    if (typeof body.event !== "string" || !body.event) return json(res, 422, { detail: "event phải là chuỗi." });
    const data = body.data ?? null;
    if (body.event === "incident.upserted" && data && typeof data === "object" && typeof data.incident_id === "string") {
      incidents.set(data.incident_id, data);
    }
    emit(body.event, data);
    return json(res, 200, { ok: true, last_seq: seq });
  }

  if (method === "POST" && (path === "/api/messages" || path === "/api/intake/calls")) {
    // F05 GĐ1 (contracts/intake-http.md): form người dân chỉ qua kênh web, giờ nhận do hệ thống đặt; trả biên nhận.
    // Cuộc gọi do cán bộ trực nhập tay (F05 T041) cũng trả biên nhận như vậy.
    const body = await readBody(req);
    if (typeof body.text !== "string" || !body.text.trim()) {
      return json(res, 422, { detail: [{ loc: ["body", "text"], msg: "Field required" }] });
    }
    if (path === "/api/messages" && "received_at" in body) {
      return json(res, 422, { detail: [{ loc: ["body"], msg: "Giờ nhận do hệ thống đặt" }] });
    }
    if (path === "/api/messages" && body.channel !== undefined && body.channel !== "web") {
      return json(res, 422, { detail: [{ loc: ["body"], msg: "Form người dân chỉ gửi được qua kênh web" }] });
    }
    const key = req.headers["idempotency-key"];
    if (path === "/api/messages" && typeof key === "string" && receipts.has(key)) {
      return json(res, 201, receipts.get(key));
    }
    const about = path === "/api/messages" ? takeDataRequest(body, nowIso()) : null; // F28 T073
    if (about) {
      if (typeof key === "string") receipts.set(key, about);
      return json(res, 201, about);
    }
    messages += 1;
    const n = incidents.size + 1;
    const inc = makeIncident(n, body.text.slice(0, 80), { urgency: 0.95, first_reported_at: nowIso(), last_update_at: nowIso() });
    incidents.set(inc.incident_id, inc);
    ledger.push({
      seq: ledger.length + 1,
      at: nowIso(),
      actor_kind: "system",
      actor_id: "mock",
      action: "incident.triaged",
      incident_id: inc.incident_id,
      payload: {},
      ruleset_version: "mock",
      model_version: null,
      prev_hash: "0".repeat(64),
      hash: "1".repeat(64),
    });
    emit("incident.upserted", inc);
    const receipt = {
      ticket_code: inc.ticket_code,
      ack_vi: `Đã ghi nhận, chưa phải xác nhận cứu hộ. Mã theo dõi: ${inc.ticket_code}. Giữ máy, cán bộ xã có thể gọi lại.`,
      automated: true,
    };
    if (path === "/api/messages" && typeof key === "string") receipts.set(key, receipt);
    return json(res, 201, receipt);
  }

  if (await handleQuanTriData(req, res, url, { nowIso, emit, incidents }, json)) return;
  if (await handleGd1(req, res, url, { nowIso }, json)) return;
  if (await handleGeo(req, res, url, { nowIso, emit, incidents, ledger, detail }, json)) return;
  if (await handleLoad(req, res, url, { nowIso, emit, incidents, bootId: () => bootId, lastSeq: () => seq }, json)) return;

  return json(res, 404, { detail: `Máy chủ giả không có ${method} ${path}` });
});

server.listen(PORT, HOST, () => console.log(`[mock-api] http://${HOST}:${PORT} (boot ${bootId})`));
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => process.exit(0));
