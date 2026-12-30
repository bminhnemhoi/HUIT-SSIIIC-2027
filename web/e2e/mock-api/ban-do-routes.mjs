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

/** Dải ô 200 m từ góc tây nam, như `_ring` của `routes_search_area.py`. */
const strip = (lon, lat, w) => {
  const [e, n] = [+(lon + w).toFixed(6), +(lat + 0.0018).toFixed(6)];
  return [[[lon, lat], [e, lat], [e, n], [lon, n], [lon, lat]]];
};

/** Vùng nên tìm của một sự vụ mới chỉ biết xã. Hai câu dài chép nguyên từ `routes_search_area.py` (NOTE_VI, _ASK_VI). */
function searchArea({ lat, lon }) {
  const at = (dx, dy) => [+(lon + dx).toFixed(6), +(lat + dy).toFixed(6)];
  const strips = (list) => ({ type: "MultiPolygon", coordinates: list.map(([dx, dy, w]) => strip(...at(dx, dy), w)) });
  const place = (name_vi, dx, dy, plus_code, houses, area_km2, share) => ({
    name_vi,
    lat: at(dx, dy)[1],
    lon: at(dx, dy)[0],
    plus_code,
    houses,
    area_km2,
    share,
  });
  return {
    available: true,
    clue: "xa_cu",
    clue_vi: "Tin nêu tên xã cũ: tính từ tâm xã cũ.",
    ask_vi: "Hỏi tên thôn, hoặc nhờ gửi vị trí trên điện thoại.",
    note_vi:
      "Gợi ý theo số nhà nhìn từ vệ tinh, không phải vị trí đã xác minh. Khi đo trên địa chỉ thật, khoảng 3 trong 10 nhà nằm ngoài vùng này: chưa thấy thì tìm tiếp ra cả vòng tròn. Không tính người ở rẫy, trên thuyền hay trên đường.",
    first_km2: 1.4,
    next_km2: 2.6,
    places: [
      place("Cụm nhà gần thôn Mỹ Xuân 1", 0.006, 0.003, "7Q3VV7R7+9X", 214, 0.8, 0.41),
      place("Cụm nhà cách tâm xã cũ 1,5 km về phía bắc", -0.004, 0.0135, "7Q3VW723+4P", 96, 0.6, 0.18),
    ],
    geojson: {
      type: "FeatureCollection",
      features: [
        {
          type: "Feature",
          properties: { part: "tim_truoc" },
          geometry: strips([[0, 0, 0.012], [0, 0.0018, 0.014], [0.002, 0.0036, 0.01], [-0.008, 0.0126, 0.009], [-0.007, 0.0144, 0.007]]),
        },
        {
          type: "Feature",
          properties: { part: "tim_tiep" },
          geometry: strips([[-0.012, 0, 0.012], [-0.01, 0.0018, 0.01], [-0.004, 0.0054, 0.02], [0.002, 0.0126, 0.012], [-0.012, 0.0162, 0.02]]),
        },
      ],
    },
  };
}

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
    const inc = ctx.incidents.get(decodeURIComponent(search[1]));
    if (!inc) json(res, 404, { detail: "Không tìm thấy sự vụ." });
    else if (inc.location.resolution === "xa") json(res, 200, searchArea(inc.location));
    else json(res, 200, { available: false, why_not_vi: "Đã có điểm của thôn: tìm từ đó ra ngoài.", places: [] });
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
