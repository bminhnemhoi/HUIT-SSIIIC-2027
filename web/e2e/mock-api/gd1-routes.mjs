/**
 * Điểm đọc GĐ1 của MÁY CHỦ GIẢ cho các ca trình duyệt chờ giao diện (F12 T031, T039, T044, T061).
 *
 * Đúng dạng phản hồi của backend #109 (`src/cuunan/api/routes_communes.py`, `routes_households.py`,
 * `src/cuunan/geo/communes.py`) và kiểu viết tay ở `web/src/lib/api/gd1-types.ts`. Mọi dữ liệu là TỔNG HỢP:
 * không họ tên, không số điện thoại, không khóa liên lạc. Chỉ dùng thư viện chuẩn của Node.
 *
 * `handleGd1` trả `true` khi đã trả lời để `server.mjs` không rơi xuống nhánh 404. `resetGd1` đưa sổ hộ về dữ liệu
 * đầu và được `server.mjs` gọi trong khối reset.
 */

/** Danh mục xã MỚI kèm tên CŨ đã gộp; xã "Xã Hòa Thịnh" có tên cũ "Hòa Thịnh" theo AC-F12-17. */
const COMMUNES = [
  {
    commune_code: "24130",
    name: "Xã Hòa Thịnh",
    province: "Tỉnh Đắk Lắk",
    old_names: ["Hòa Thịnh", "Hòa Đồng"],
  },
  {
    commune_code: "24133",
    name: "Xã Hòa Mỹ",
    province: "Tỉnh Đắk Lắk",
    old_names: ["Hòa Mỹ", "Hòa Hiệp"],
  },
  {
    commune_code: "24136",
    name: "Xã Sơn Thành",
    province: "Tỉnh Đắk Lắk",
    old_names: ["Sơn Thành", "Sơn Thành Đông"],
  },
];

/** Bỏ dấu, không phân biệt hoa thường; giống `fold` của backend và của `src/components/console/queue.tsx`. */
function fold(s) {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
}

/** Hai hộ trong vùng ngập chưa rõ tình trạng: một hộ chưa từng liên lạc được, một hộ im lặng 45 phút. */
function initialHouseholds() {
  return [
    {
      household_id: "ho-tong-hop-0001",
      commune_code: "24130",
      thon: "Thôn 2",
      members: 4,
      flags: ["Người không tự di chuyển được"],
      state: "chua_ro",
      silent_minutes: null,
      reason_vi: "Người không tự di chuyển được · chưa từng liên lạc được",
      suggestion: "di_kiem_tra",
      open_check_request_id: null,
    },
    {
      household_id: "ho-tong-hop-0002",
      commune_code: "24130",
      thon: "Thôn 4",
      members: 2,
      flags: ["Người già sống một mình"],
      state: "mat_lien_lac",
      silent_minutes: 45,
      reason_vi: "Người già sống một mình · im lặng 45 phút",
      suggestion: "goi_xac_minh",
      open_check_request_id: null,
    },
  ];
}

/** @type {ReturnType<typeof initialHouseholds>} */
let households = initialHouseholds();

/** Về dữ liệu đầu; `server.mjs` gọi trong khối `POST /__mock/reset`. */
export function resetGd1() {
  households = initialHouseholds();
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

/**
 * Trả lời các điểm đọc GĐ1 và lối điều khiển sổ hộ; `true` nghĩa là đã gửi phản hồi.
 *
 * @param {import("node:http").IncomingMessage} req
 * @param {import("node:http").ServerResponse} res
 * @param {URL} url
 * @param {{ nowIso: () => string }} state
 * @param {(res: import("node:http").ServerResponse, status: number, body: unknown, extra?: object) => void} json
 */
export async function handleGd1(req, res, url, state, json) {
  const path = url.pathname;
  const method = req.method ?? "GET";

  if (method === "GET" && path === "/api/reference/communes") {
    const q = fold(url.searchParams.get("q") ?? "").trim();
    const list = q
      ? COMMUNES.filter((e) => [e.name, ...e.old_names].some((t) => fold(t).includes(q)))
      : COMMUNES;
    json(res, 200, list);
    return true;
  }

  if (method === "GET" && path === "/api/households/review") {
    const page = Math.max(1, Number(url.searchParams.get("page") ?? 1) || 1);
    const size = Math.min(500, Math.max(1, Number(url.searchParams.get("size") ?? 200) || 200));
    const start = (page - 1) * size;
    json(res, 200, { rows: households.slice(start, start + size), total: households.length, computed_at: state.nowIso() });
    return true;
  }

  if (method === "GET" && path === "/api/households/coverage") {
    const inFlood = households.length;
    json(res, 200, {
      known: 0,
      in_flood: inFlood,
      ratio: inFlood ? 0 : null,
      has_registry: true,
      flood_layer_version: "mock",
      computed_at: state.nowIso(),
    });
    return true;
  }

  if (method === "POST" && path === "/__mock/households") {
    const body = await readBody(req);
    if (Array.isArray(body.rows)) households = body.rows;
    json(res, 200, { ok: true, rows: households.length });
    return true;
  }

  return false;
}
