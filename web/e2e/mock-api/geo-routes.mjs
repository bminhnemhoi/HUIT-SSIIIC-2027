/**
 * Đường địa chỉ (#16, gộp 18/12/2026) của máy chủ API GIẢ: `/api/geo/status`, `/api/geo/suggest`, `/api/geo/place`,
 * `POST /api/incidents/{id}/location-candidates` và `POST /api/incidents/{id}/location`.
 *
 * Máy giả luôn ở chế độ "chỉ danh bạ cục bộ" (provider `none`), đúng như backend thật khi chưa đặt khóa Goong: không
 * gọi mạng, không có khóa. Câu trả lời chép HÌNH DẠNG từ backend thật (`GeoStatusOut`, `GeoSuggestOut`,
 * `LocationCandidatesOut`) với dữ liệu tổng hợp của xã Hòa Thịnh (mã 22276). Nhật ký ghi `GEO:CANDIDATES` và
 * `SET_LOCATION` với cùng các khóa như máy thật; `SET_LOCATION` không mang tọa độ, nhãn hay mã địa điểm (AC-F02-10).
 *
 * `handleGeo` trả `true` khi đã trả lời để `server.mjs` không rơi xuống nhánh 404.
 */

const REASON_VI = "Chưa bật dịch vụ bản đồ trực tuyến: chỉ dùng danh bạ địa danh cục bộ";

/** Như `/api/geo/status` của backend thật khi chưa bật Goong. */
export function geoStatus() {
  return {
    provider: "none",
    active: false,
    reason_vi: REASON_VI,
    mode: "OFFLINE",
    quota_remaining: null,
    calls_today: 0,
    daily_limit: 800,
    cache_entries: 0,
    breaker_open_until: null,
    last_error: null,
    key_status: "chưa đặt",
    coords_online: false,
    routing_provider: "haversine",
    metrics: {},
  };
}

/** Khối `geo` của `/health` thật. */
export function healthGeo() {
  return { provider: "none", active: false, reason: REASON_VI, quota_remaining: null, calls_today: 0, cache_entries: 0 };
}

const SUGGESTIONS = [
  {
    label: "Xã Hòa Thịnh",
    secondary: "Tỉnh Đắk Lắk",
    place_ref: "local:22276",
    lat: 12.8896,
    lon: 109.257,
    commune_new: "Hòa Thịnh",
    province: "Đắk Lắk",
    commune_old: null,
    source: "local",
    provider: "local",
    old_label: null,
  },
  {
    label: "Xã Hòa Thịnh (cũ)",
    secondary: "Huyện Tây Hòa, Tỉnh Phú Yên → nay là Xã Hòa Thịnh, Tỉnh Đắk Lắk",
    place_ref: "local:22276:hoa-thinh",
    lat: 12.877373,
    lon: 109.259364,
    commune_new: "Hòa Thịnh",
    province: "Đắk Lắk",
    commune_old: "Hòa Thịnh",
    source: "local",
    provider: "local",
    old_label: "Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên",
  },
];

const CANDIDATES = [
  {
    lat: 12.877373,
    lon: 109.259364,
    label: "Tâm Xã Hòa Thịnh (cũ), Huyện Tây Hòa",
    commune_new: "Hòa Thịnh",
    province: "Đắk Lắk",
    commune_old: "Hòa Thịnh",
    district_old: "Tây Hòa",
    resolution: "xa",
    uncertainty_m: 7119,
    source: "local",
    provider: "local",
    place_ref: "local:22276:hoa-thinh",
    in_commune: true,
    distance_km: 0,
    old_label: "Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên",
  },
  {
    lat: 12.8896,
    lon: 109.257,
    label: "Tâm Xã Hòa Thịnh",
    commune_new: "Hòa Thịnh",
    province: "Đắk Lắk",
    commune_old: null,
    district_old: null,
    resolution: "xa",
    uncertainty_m: 7119,
    source: "local",
    provider: "local",
    place_ref: "local:22276",
    in_commune: true,
    distance_km: 1.38,
    old_label: null,
  },
];

/** Độ bất định theo mức phân giải, như backend thật (ghim tay 50 m; xã lấy bán kính xã của danh bạ). */
const UNCERTAINTY_M = { nha: 50, toa_do: 50, so_nha: 100, thon_to: 1000, xa: 7119 };

const fold = (s) =>
  s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();

async function readBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    return {};
  }
}

/**
 * @param {import("node:http").IncomingMessage} req
 * @param {import("node:http").ServerResponse} res
 * @param {URL} url
 * @param {{ nowIso: () => string, emit: (event: string, data: unknown) => void, incidents: Map<string, any>,
 *   ledger: any[], detail: (inc: any) => unknown }} state
 * @param {(res: import("node:http").ServerResponse, status: number, body: unknown, extra?: object) => void} json
 */
export async function handleGeo(req, res, url, state, json) {
  const path = url.pathname;
  const method = req.method ?? "GET";

  if (method === "GET" && path === "/api/geo/status") return (json(res, 200, geoStatus()), true);

  if (method === "GET" && path === "/api/geo/suggest") {
    const q = url.searchParams.get("q") ?? "";
    const limit = Number(url.searchParams.get("limit") ?? 8) || 8;
    const folded = fold(q).replace(/\s+/g, " ").trim();
    // Danh bạ cục bộ tìm theo tên xã cũ/mới, có dấu hay không dấu; dưới 3 ký tự thì không gợi ý.
    const hit = folded.length >= 3 && /hoa th(i(n(h)?)?)?\b|hoa thinh/.test(folded);
    return (
      json(res, 200, {
        q,
        items: hit ? SUGGESTIONS.slice(0, limit) : [],
        live_used: false,
        note_vi: "Chỉ gợi ý từ danh bạ cục bộ",
      }),
      true
    );
  }

  if (method === "GET" && path === "/api/geo/place") {
    const ref = url.searchParams.get("ref") ?? "";
    const found = CANDIDATES.find((c) => c.place_ref === ref);
    return (found ? json(res, 200, found) : json(res, 404, { detail: "Không tìm thấy địa điểm." }), true);
  }

  const cand = path.match(/^\/api\/incidents\/([^/]+)\/location-candidates$/);
  if (method === "POST" && cand) {
    const id = decodeURIComponent(cand[1]);
    if (!state.incidents.has(id)) return (json(res, 404, { detail: "Không tìm thấy sự vụ." }), true);
    state.ledger.push(entry(state, id, req, "GEO:CANDIDATES", {
      kind: "candidates",
      service: "geo",
      provider: "none",
      sources: ["local"],
      result_count: CANDIDATES.length,
      live_calls: 0,
      cache_hits: 0,
    }));
    return (
      json(res, 200, {
        incident_id: id,
        items: CANDIDATES,
        live_calls: 0,
        cache_hits: 0,
        sources: ["local"],
        note_vi: null,
        geo_active: false,
        geo_reason_vi: REASON_VI,
      }),
      true
    );
  }

  const loc = path.match(/^\/api\/incidents\/([^/]+)\/location$/);
  if (method === "POST" && loc) {
    const id = decodeURIComponent(loc[1]);
    const inc = state.incidents.get(id);
    if (!inc) return (json(res, 404, { detail: "Không tìm thấy sự vụ." }), true);
    const body = await readBody(req);
    if (typeof body.lat !== "number" || typeof body.lon !== "number") {
      return (json(res, 422, { detail: [{ loc: ["body", "lat"], msg: "Field required" }] }), true);
    }
    const from = inc.location?.resolution ?? "khong_ro";
    const to = typeof body.resolution === "string" ? body.resolution : "toa_do";
    const source = body.source === "goi_y_dia_chi" ? "goi_y_dia_chi" : "ghim";
    inc.location = {
      ...inc.location,
      lat: body.lat,
      lon: body.lon,
      resolution: to,
      confidence: to === "xa" ? 0.4 : 0.9,
      commune: "Xã Hòa Thịnh",
      commune_code: "22276",
      province: "Tỉnh Đắk Lắk",
      uncertainty_m: UNCERTAINTY_M[to] ?? 1000,
      in_area: true,
    };
    inc.last_update_at = state.nowIso();
    // AC-F02-10: như máy thật, chỉ mức phân giải, mã xã, băm vị trí và nguồn; không tọa độ, nhãn hay mã địa điểm.
    state.ledger.push(entry(state, id, req, "SET_LOCATION", {
      from,
      to,
      commune_code: "22276",
      loc_hash: "mock0000mock0000",
      source,
      ...(source === "goi_y_dia_chi" ? { provider: typeof body.provider === "string" ? body.provider : "local" } : {}),
    }));
    state.emit("incident.upserted", inc);
    return (json(res, 200, state.detail(inc)), true);
  }

  return false;
}

function entry(state, incidentId, req, action, payload) {
  const actor = req.headers["x-actor-id"];
  return {
    seq: state.ledger.length + 1,
    at: state.nowIso(),
    actor_kind: "human",
    actor_id: typeof actor === "string" && actor ? actor : "mock-operator",
    action,
    incident_id: incidentId,
    payload,
    ruleset_version: "mock",
    model_version: null,
    prev_hash: "0".repeat(64),
    hash: "1".repeat(64),
  };
}
