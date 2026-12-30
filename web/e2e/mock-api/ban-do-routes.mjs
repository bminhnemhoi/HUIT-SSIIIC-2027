/**
 * Các lớp bản đồ của MÁY CHỦ GIẢ: nguy cơ theo xã (F22), nên tìm ở đâu trước (F08 US8), vùng chặn đường (F23). Đúng dạng
 * `backend/src/cuunan/geo/risk_layer.py`, `api/routes_search_area.py` và `CommandCenter.closures_view`. Dữ liệu TỔNG HỢP,
 * chỉ dùng thư viện chuẩn của Node. `resetBanDo` đưa vùng chặn về rỗng, gọi trong khối reset của `server.mjs`.
 */

const square = (lon, lat, half) => ({
  type: "Polygon",
  coordinates: [
    [
      [lon - half, lat - half],
      [lon + half, lat - half],
      [lon + half, lat + half],
      [lon - half, lat + half],
      [lon - half, lat - half],
    ],
  ],
});

/** Lớp minh họa như tệp `data/reference/commune_risk_static.json`; đồng hồ của máy chủ giả luôn trong hạn. */
const risk = {
  type: "FeatureCollection",
  layer: {
    status: "ok",
    version: "minh-hoa-may-chu-gia",
    kind: "minh_hoa",
    source_label: "cached",
    source: "tổng hợp của đội",
    license: "CC-BY-4.0",
    attribution: "Dữ liệu tổng hợp cho demo, không phải dự báo",
    data_time: "2025-11-19T18:00:00+07:00",
    valid_from: "2025-11-19T18:00:00+07:00",
    valid_to: "2025-11-21T06:00:00+07:00",
    in_validity: true,
    geometry: "da_giac",
  },
  features: [
    ["22276", "Xã Hòa Thịnh", ["Xã Hòa Thịnh, huyện Tây Hòa"], 0.8, "cao", 109.257, 12.8896],
    ["22285", "Xã Hòa Mỹ", ["Xã Hòa Mỹ Đông, huyện Tây Hòa"], 0.7, "cao", 109.18, 12.87],
    ["22015", "Phường Tuy Hòa", ["Xã Hòa An, huyện Phú Hòa"], 0.4, "trung_binh", 109.289, 13.0799],
    ["22081", "Xã Đồng Xuân", ["Thị trấn La Hai, huyện Đồng Xuân"], 0.2, "thap", 109.1, 13.37],
  ].map(([commune_code, commune_name, old_names, level, band, lon, lat]) => ({
    type: "Feature",
    geometry: square(lon, lat, 0.035),
    properties: { commune_code, commune_name, old_names, level, band },
  })),
};

/** @type {{ closure_id: string, ring: number[][], at: string }[]} */
let closures = [];

export function resetBanDo() {
  closures = [];
}

const snapshot = () => (closures.length ? `lop-chan-gia@${closures.map((c) => c.closure_id).join("")}` : "chưa áp dụng vùng ngập: lớp chặn rỗng");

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
 * `true` nghĩa là đã gửi phản hồi.
 *
 * @param {import("node:http").IncomingMessage} req
 * @param {import("node:http").ServerResponse} res
 * @param {URL} url
 * @param {{ nowIso: () => string, emit: (event: string, data: unknown) => void, incidents: Map<string, any> }} ctx
 * @param {(res: import("node:http").ServerResponse, status: number, body: unknown, extra?: object) => void} json
 */
export async function handleBanDo(req, res, url, ctx, json) {
  const path = url.pathname;
  const method = req.method ?? "GET";

  if (method === "GET" && path === "/api/reference/commune-risk") {
    json(res, 200, risk);
    return true;
  }

  const search = path.match(/^\/api\/incidents\/([^/]+)\/search-area$/);
  if (method === "GET" && search) {
    if (!ctx.incidents.has(decodeURIComponent(search[1]))) json(res, 404, { detail: "Không tìm thấy sự vụ." });
    else json(res, 200, { available: false, why_not_vi: "Đã có tọa độ, đi thẳng tới điểm đó.", places: [] });
    return true;
  }

  if (method === "GET" && path === "/api/reference/closures") {
    json(res, 200, {
      type: "FeatureCollection",
      layer_id: "lop-chan-gia",
      content_hash: "0".repeat(64),
      closures_snapshot: snapshot(),
      restored: true,
      features: closures.map((c) => ({
        type: "Feature",
        properties: {
          closure_id: c.closure_id,
          kind: "nguoi_ve",
          source: "nguoi_ve",
          depth_class: null,
          captured_at: c.at,
          label_vi: "Vùng chặn do người vẽ",
        },
        geometry: { type: "Polygon", coordinates: [c.ring] },
      })),
    });
    return true;
  }

  const one = path.match(/^\/api\/closures\/([^/]+)$/);
  if ((method === "POST" && path === "/api/closures") || (method === "DELETE" && one)) {
    if (!["truc_xa", "chi_huy"].includes(String(req.headers["x-actor-role"] ?? ""))) {
      json(res, 403, { detail: "Vai này không vẽ được vùng chặn đường." });
      return true;
    }
    const body = await readBody(req);
    if (!String(body.reason ?? "").trim()) {
      json(res, 422, { detail: "vùng chặn đường phải có lý do" });
      return true;
    }
    let id;
    if (one) {
      id = decodeURIComponent(one[1]);
      if (!closures.some((c) => c.closure_id === id)) {
        json(res, 404, { detail: "không có vùng chặn này" });
        return true;
      }
      closures = closures.filter((c) => c.closure_id !== id);
    } else {
      id = `cl-gia-${closures.length + 1}`;
      closures.push({ closure_id: id, ring: body.polygon, at: ctx.nowIso() });
    }
    const change = { closure_id: id, closures_snapshot: snapshot(), pending_plans_flagged: [] };
    ctx.emit("closures.changed", { closures_snapshot: change.closures_snapshot, pending_plans_flagged: [] });
    json(res, one ? 200 : 201, change);
    return true;
  }

  return false;
}
