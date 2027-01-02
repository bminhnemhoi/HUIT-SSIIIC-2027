/**
 * Lối điều khiển TẢI CAO của MÁY CHỦ GIẢ cho ca chịu tải bàn trực (F12 T064, AC-F12-23).
 *
 * Chỉ dùng thư viện chuẩn của Node, như `server.mjs` và `gd1-routes.mjs`. Hai lối:
 * - `POST /__mock/load` {count, seed}: thay kho sự vụ bằng `count` sự vụ TỔNG HỢP sinh tất định theo seed rồi phát
 *   `stream.reset` để web xóa bộ đệm cục bộ và đọc lại (cùng đường với "làm mới dữ liệu demo",
 *   `web/src/lib/live-stream.ts`). Số thứ tự sự kiện KHÔNG đếm lại: chỉ thêm sự kiện mới, như máy chủ đang chạy.
 * - `POST /__mock/burst` {events, ratePerSec, p1At}: phát `incident.upserted` cho các sự vụ có sẵn với nhịp đều,
 *   trả 202 ngay rồi phát ở nền bằng `setInterval`; sự kiện thứ `p1At` là một sự vụ P1 MỚI (mã phiếu "LOADP1").
 *   `GET /__mock/load-status` cho biết đã phát bao nhiêu và lúc máy chủ phát sự vụ P1 đó. `POST /__mock/reset`
 *   dừng lần phát nền.
 *
 * Nhịp: S1 có 77 tin trải 129 600 s (trung bình 1 654 s/tin, đọc từ `data/scenarios/S1-.../messages.jsonl` và
 * `scenario.json` của repo). Ở 60× trung bình 27,6 s/tin; ở 600× (mức mặc định của giao diện Diễn tập) là 2,8 s/tin.
 * Vì vậy 20 sự kiện/giây KHÔNG phải phát lại S1 trung thực mà là ca dồn dập: nhanh hơn S1 ở 600× khoảng 7 lần,
 * chọn để đo tải (200/20 = 30 giây phát liên tục cho 600 sự kiện).
 */

/** Khung Đông Đắk Lắk, chép từ `DEFAULT_BOUNDS` của `web/src/lib/config.ts` (chỉ đọc). */
const AREA = { lonMin: 108.6, lonMax: 109.5, latMin: 12.6, latMax: 13.8 };
/** Tên xã tổng hợp, cùng bộ với `gd1-routes.mjs`. */
const COMMUNES = ["Hòa Thịnh", "Hòa Mỹ", "Sơn Thành"];
/** Mã phiếu của sự vụ P1 mới phát giữa lúc dồn dập; ca kiểm thử tìm đúng dòng này. */
const P1_TICKET = "LOADP1";

/** Sinh số giả ngẫu nhiên tất định (mulberry32): cùng seed cho cùng dãy số, để ca kiểm thử lặp lại được. */
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Mức theo tỉ lệ của phiếu: P1 5%, chờ duyệt 10%, P2 35%, P3 50% (tính theo chỉ số, đủ đúng tỉ lệ). */
function priorityFor(index, count) {
  const p1End = Math.round(count * 0.05);
  const reviewEnd = p1End + Math.round(count * 0.1);
  const p2End = reviewEnd + Math.round(count * 0.35);
  if (index < p1End) return "P1";
  if (index < reviewEnd) return "CHO_NGUOI_DUYET";
  if (index < p2End) return "P2";
  return "P3";
}

/** Một `IncidentView` đủ trường (`web/src/lib/api/types.ts`), dữ liệu TỔNG HỢP, cùng dạng `makeIncident` của server.mjs. */
function makeLoadIncident(index, count, rng, nowMs) {
  const n = index + 1;
  const priority = priorityFor(index, count);
  // Tọa độ rải đều trong khung Đông Đắk Lắk; giờ báo rải trong 24 giờ trước lúc nạp.
  const lat = AREA.latMin + rng() * (AREA.latMax - AREA.latMin);
  const lon = AREA.lonMin + rng() * (AREA.lonMax - AREA.lonMin);
  const reportedAt = new Date(nowMs - Math.floor(rng() * 24 * 60) * 60_000).toISOString();
  return {
    incident_id: `inc-load-${String(n).padStart(4, "0")}`,
    ticket_code: `LOAD${String(n).padStart(4, "0")}`,
    state: priority === "CHO_NGUOI_DUYET" ? "REVIEW" : "TRIAGED",
    priority,
    urgency: Math.round(rng() * 1000) / 1000,
    credibility: 0.8,
    actionability: 0.7,
    abstained: false,
    decided_by: "system",
    rule_hits: priority === "P1" ? ["R-TINH-MANG-01"] : [],
    rationale_vi: `Sự vụ tổng hợp cho ca chịu tải số ${n}.`,
    location: {
      lat: Math.round(lat * 1e6) / 1e6,
      lon: Math.round(lon * 1e6) / 1e6,
      resolution: "thon_to",
      confidence: 0.8,
      commune: COMMUNES[index % COMMUNES.length],
      commune_code: null,
      province: "Đắk Lắk",
      old_admin: null,
      uncertainty_m: 50,
      in_area: true,
    },
    people_count: 1 + Math.floor(rng() * 6),
    vulnerable: [],
    hazards: ["nuoc_dang"],
    water_trend: "dang_len",
    reports: 1,
    independent_sources: 1,
    result_sources: ["rules"],
    verification: "chua_xac_minh",
    assigned_team_id: null,
    first_reported_at: reportedAt,
    last_update_at: reportedAt,
  };
}

/** Sự vụ P1 MỚI phát giữa lúc dồn dập; urgency 1 nên đứng đầu hàng đợi, dễ thấy ngay khi hiện. */
function makeBurstP1(at, nowMs) {
  return {
    incident_id: "inc-load-p1",
    ticket_code: P1_TICKET,
    state: "TRIAGED",
    priority: "P1",
    urgency: 1,
    credibility: 0.9,
    actionability: 0.8,
    abstained: false,
    decided_by: "system",
    rule_hits: ["R-TINH-MANG-01"],
    rationale_vi: "Sự vụ P1 tổng hợp phát giữa lúc dồn dập (ca chịu tải).",
    location: {
      lat: 12.9,
      lon: 109.25,
      resolution: "thon_to",
      confidence: 0.9,
      commune: "Hòa Thịnh",
      commune_code: null,
      province: "Đắk Lắk",
      old_admin: null,
      uncertainty_m: 50,
      in_area: true,
    },
    people_count: 4,
    vulnerable: [],
    hazards: ["nuoc_dang"],
    water_trend: "dang_len",
    reports: 1,
    independent_sources: 1,
    result_sources: ["rules"],
    verification: "chua_xac_minh",
    assigned_team_id: null,
    first_reported_at: at,
    last_update_at: new Date(nowMs).toISOString(),
  };
}

/** Số sự vụ đã nạp bằng `/__mock/load` (0 là chưa nạp). */
let loaded = 0;

/** Trạng thái lần phát nền. `timer` khác null nghĩa là còn đang phát. */
let burst = { timer: null, emitted: 0, total: 0, p1At: 0, p1EmittedAt: null, cursor: 0 };

function stopBurst() {
  if (burst.timer) clearInterval(burst.timer);
  burst.timer = null;
}

/** Dừng lần phát nền; `server.mjs` gọi trong khối `POST /__mock/reset`. */
export function resetLoad() {
  stopBurst();
  loaded = 0;
  burst = { timer: null, emitted: 0, total: 0, p1At: 0, p1EmittedAt: null, cursor: 0 };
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

function clampInt(value, fallback, min, max) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.min(max, Math.max(min, Math.trunc(n)));
}

/** Một bước phát nền: sự vụ cập nhật có sẵn, hoặc sự vụ P1 mới ở đúng sự kiện thứ `p1At`. */
function tick(deps) {
  if (burst.emitted >= burst.total) {
    stopBurst();
    return;
  }
  burst.emitted += 1;
  const nowMs = Date.now();
  const at = new Date(nowMs).toISOString();

  if (burst.emitted === burst.p1At) {
    const inc = makeBurstP1(at, nowMs);
    deps.incidents.set(inc.incident_id, inc);
    // Ghi mốc TRƯỚC khi phát: ca kiểm thử đo từ mốc này tới lúc dòng hiện trên màn hình.
    burst.p1EmittedAt = at;
    deps.emit("incident.upserted", inc);
    return;
  }

  if (!loaded) return;
  burst.cursor = (burst.cursor + 1) % loaded;
  const id = `inc-load-${String(burst.cursor + 1).padStart(4, "0")}`;
  const prev = deps.incidents.get(id);
  if (!prev) return;
  const next = {
    ...prev,
    last_update_at: at,
    urgency: Math.min(1, Math.round(((prev.urgency ?? 0) + 0.001) * 1000) / 1000),
  };
  deps.incidents.set(id, next);
  deps.emit("incident.upserted", next);
}

/**
 * Trả lời các lối điều khiển tải cao; `true` nghĩa là đã gửi phản hồi.
 *
 * @param {import("node:http").IncomingMessage} req
 * @param {import("node:http").ServerResponse} res
 * @param {URL} url
 * @param {{
 *   nowIso: () => string,
 *   emit: (event: string, data: unknown) => void,
 *   incidents: Map<string, any>,
 *   bootId: () => string,
 *   lastSeq: () => number,
 * }} deps
 * @param {(res: import("node:http").ServerResponse, status: number, body: unknown, extra?: object) => void} json
 */
export async function handleLoad(req, res, url, deps, json) {
  const path = url.pathname;
  const method = req.method ?? "GET";

  if (method === "POST" && path === "/__mock/load") {
    const body = await readBody(req);
    const count = clampInt(body.count, 2000, 0, 20_000);
    const seed = clampInt(body.seed, 1, 1, 2 ** 31 - 1);
    stopBurst();

    const rng = mulberry32(seed);
    const nowMs = Date.now();
    deps.incidents.clear();
    for (let i = 0; i < count; i += 1) {
      const inc = makeLoadIncident(i, count, rng, nowMs);
      deps.incidents.set(inc.incident_id, inc);
    }
    loaded = deps.incidents.size;

    // Cùng đường với "làm mới dữ liệu demo": web xóa bộ đệm cục bộ rồi đọc lại mọi truy vấn
    // (`stream.reset` trong web/src/lib/live-stream.ts). Số thứ tự sự kiện không đếm lại.
    deps.emit("stream.reset", { boot_id: deps.bootId(), last_seq: deps.lastSeq() });
    burst = { timer: null, emitted: 0, total: 0, p1At: 0, p1EmittedAt: null, cursor: 0 };

    json(res, 200, { ok: true, count: loaded, last_seq: deps.lastSeq() });
    return true;
  }

  if (method === "POST" && path === "/__mock/burst") {
    const body = await readBody(req);
    const total = clampInt(body.events, 600, 1, 20_000);
    const ratePerSec = clampInt(body.ratePerSec, 20, 1, 1000);
    const p1At = clampInt(body.p1At, Math.max(1, Math.floor(total / 2)), 1, total);
    stopBurst();

    burst = { timer: null, emitted: 0, total, p1At, p1EmittedAt: null, cursor: 0 };
    const intervalMs = Math.round(1000 / ratePerSec);
    burst.timer = setInterval(() => tick(deps), intervalMs);

    json(res, 202, { ok: true, events: total, ratePerSec, intervalMs, p1At });
    return true;
  }

  if (method === "GET" && path === "/__mock/load-status") {
    json(res, 200, {
      incidents: deps.incidents.size,
      loaded,
      running: burst.timer !== null,
      emitted: burst.emitted,
      total: burst.total,
      p1At: burst.p1At,
      p1EmittedAt: burst.p1EmittedAt,
    });
    return true;
  }

  return false;
}
