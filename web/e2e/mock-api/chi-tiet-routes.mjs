/**
 * Đường của hàng đợi và phiếu chi tiết trên máy chủ API GIẢ (F09, F10): `GET /api/callback-queue`,
 * `POST /api/incidents/{id}/callback`, `POST /api/incidents/{id}/merge`, và lối điều khiển `POST /__mock/detail` để một ca
 * đặt trước phần chỉ có ở chi tiết (bằng chứng, tin gộp, nguồn lời lý do…). Dữ liệu TỔNG HỢP; hình dạng và luật chép từ
 * `backend/src/cuunan/service/center.py` (`callback_queue`, `record_callback`, `merge_incidents`).
 */

/** @type {Map<string, Record<string, unknown>>} mã sự vụ → phần thêm vào chi tiết */
const extras = new Map();
let evidenceSeq = 0;

export function resetChiTiet() {
  extras.clear();
  evidenceSeq = 0;
}

/** Phần chi tiết ca kiểm thử đã đặt cho sự vụ; trải SAU phần mặc định của `detail()`. */
export const detailExtras = (id) => extras.get(id) ?? {};

const RANK = { P1: 0, CHO_NGUOI_DUYET: 1, P2: 2, P3: 3 };
const CLOSED = ["RESOLVED", "REJECTED"];
const IN_PROGRESS = ["PROPOSED", "ASSIGNED", "EN_ROUTE", "BLOCKED"];
const VERIFIED_BY = { xac_nhan: "da_xac_minh", da_an_toan: "da_an_toan", sai_thong_tin: "goi_lai_bao_sai" };
const OPERATORS = ["truc_xa", "chi_huy"];

async function readBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    return {};
  }
}

function log(state, req, id, action, payload) {
  state.ledger.push({
    seq: state.ledger.length + 1,
    at: state.nowIso(),
    actor_kind: "human",
    actor_id: req.headers["x-actor-id"] ?? "mock-operator",
    action,
    incident_id: id,
    payload,
    ruleset_version: "mock",
    model_version: null,
    prev_hash: "0".repeat(64),
    hash: "1".repeat(64),
  });
}

function touch(state, inc) {
  inc.last_update_at = state.nowIso();
  state.incidents.set(inc.incident_id, inc);
  state.emit("incident.upserted", inc);
}

/** Người dân trả lời theo mã phiếu của một sự vụ đang mở (`service/citizen_danger.py`): báo bàn trực, không đổi mức hay trạng thái. */
export function citizenReplied(state, inc, kind) {
  if (CLOSED.includes(inc.state)) return;
  inc.citizen_danger_at = kind === "con_nguy_hiem" ? state.nowIso() : null;
  if (kind === "con_nguy_hiem") {
    if (inc.verification === "da_an_toan") inc.verification = "chua_xac_minh"; // lời "an toàn" cũ hơn lời kêu cứu
    state.emit("alert", {
      kind: "DAN_CON_NGUY_HIEM",
      incident_id: inc.incident_id,
      message_vi: "người dân báo vẫn còn nguy hiểm. Gọi lại để kiểm tra.",
    });
  }
  touch(state, inc);
}

/** Bốn câu cố định: thiếu hẳn thì được, có thì phải đủ và đúng dạng (`api/schemas.py:CallbackAnswers`). */
function answersError(a) {
  if (a == null) return null;
  for (const k of ["who", "where", "danger"]) if (typeof a[k] !== "string" || !a[k].trim() || a[k].length > 200) return k;
  return Number.isInteger(a.people) && a.people >= 1 && a.people <= 500 ? null : "people";
}

/**
 * @param {import("node:http").IncomingMessage} req
 * @param {import("node:http").ServerResponse} res
 * @param {URL} url
 * @param {{ nowIso: () => string, emit: (event: string, data: unknown) => void, incidents: Map<string, any>, ledger: any[],
 *   detail: (inc: any) => unknown }} state
 * @param {(res: import("node:http").ServerResponse, status: number, body: unknown) => void} json
 */
export async function handleChiTiet(req, res, url, state, json) {
  const path = url.pathname;
  const role = req.headers["x-actor-role"];

  if (req.method === "POST" && path === "/__mock/detail") {
    const { incident_id, ...fields } = await readBody(req);
    if (typeof incident_id !== "string") return (json(res, 422, { detail: "thiếu incident_id" }), true);
    extras.set(incident_id, { ...detailExtras(incident_id), ...fields });
    return (json(res, 200, { ok: true }), true);
  }

  if (req.method === "GET" && path === "/api/callback-queue") {
    if (!role) return (json(res, 401, { detail: "Thiếu danh tính" }), true);
    if (!OPERATORS.includes(role)) return (json(res, 403, { detail: "Vai này không xem được danh sách cần gọi lại" }), true);
    const rows = [...state.incidents.values()]
      .filter((i) => !CLOSED.includes(i.state) && (i.verification === "chua_xac_minh" || i.citizen_danger_at))
      .map((i) => ({
        incident_id: i.incident_id,
        priority: i.priority,
        credibility: i.credibility,
        waiting_minutes: Math.max(0, Math.floor((Date.now() - Date.parse(i.first_reported_at)) / 60_000)),
        verification: i.verification,
        flags: (i.source_flags ?? []).map((f) => f.kind),
        citizen_reported_safe_at: null,
        citizen_reported_danger_at: i.citizen_danger_at ?? null,
      }))
      .sort(
        (a, b) =>
          (RANK[a.priority] ?? 4) - (RANK[b.priority] ?? 4) ||
          a.credibility - b.credibility ||
          b.waiting_minutes - a.waiting_minutes,
      );
    return (json(res, 200, rows), true);
  }

  const command = req.method === "POST" && path.match(/^\/api\/incidents\/([^/]+)\/(callback|merge)$/);
  if (!command) return false;
  const inc = state.incidents.get(decodeURIComponent(command[1]));
  if (!inc) return (json(res, 404, { detail: "Không tìm thấy sự vụ." }), true);
  if (!OPERATORS.includes(role)) return (json(res, 403, { detail: "Vai này không ghi được" }), true);
  const body = await readBody(req);

  if (command[2] === "callback") {
    if (![...Object.keys(VERIFIED_BY), "chua_lien_lac_duoc"].includes(body.result)) {
      return (json(res, 422, { detail: [{ loc: ["body", "result"], msg: "Input should be a CallbackResult" }] }), true);
    }
    const bad = answersError(body.answers);
    if (bad) return (json(res, 422, { detail: [{ loc: ["body", "answers", bad], msg: "Field required" }] }), true);
    const a = body.answers;
    // Che tên như `redact_free_text` của máy chủ thật, đủ cho câu của bài thử
    const who = a?.who.replace(/(anh|chị|ông|bà) \p{Lu}\p{L}*/gu, "$1 [TÊN]");
    const said = a ? `Ai: ${who}; Ở đâu: ${a.where}; ${a.people} người; Nguy hiểm: ${a.danger}` : "";
    const extra = detailExtras(inc.incident_id);
    extras.set(inc.incident_id, {
      ...extra,
      evidence: [
        ...(extra.evidence ?? []),
        {
          evidence_id: `ev-goi-${++evidenceSeq}`,
          type: "goi_lai",
          detail: [said, body.note].filter(Boolean).join("; ") || body.result,
          source: `gọi lại bởi ${req.headers["x-actor-id"]}`,
          at: state.nowIso(),
          callback_result: body.result,
          weight: 0.3,
        },
      ],
    });
    // Như máy thật: "chưa liên lạc được" không đổi nhãn xác minh, không gỡ lời báo còn nguy hiểm; "đã an toàn" đóng sự vụ,
    // trừ khi lệnh điều động đang chạy.
    if (VERIFIED_BY[body.result]) {
      inc.verification = VERIFIED_BY[body.result];
      inc.citizen_danger_at = null;
    }
    if (body.result === "da_an_toan" && !IN_PROGRESS.includes(inc.state)) inc.state = "RESOLVED";
    if (body.result === "sai_thong_tin" && inc.state === "TRIAGED") inc.state = "REVIEW";
    log(state, req, inc.incident_id, "CALLBACK", { result: body.result, note: body.note ?? "", ...(a ? { answers: a } : {}) });
    touch(state, inc);
    return (json(res, 200, state.detail(inc)), true);
  }

  const gone = state.incidents.get(body.absorb_incident_id);
  if (typeof body.reason !== "string" || body.reason.trim().length < 3) {
    return (json(res, 422, { detail: [{ loc: ["body", "reason"], msg: "String should have at least 3 characters" }] }), true);
  }
  if (!gone) return (json(res, 404, { detail: "Không tìm thấy sự vụ." }), true);
  if (gone === inc || !["TRIAGED", "REVIEW"].includes(gone.state)) {
    return (json(res, 409, { detail: "chỉ gộp được sự vụ đang chờ điều động" }), true);
  }
  inc.reports += gone.reports;
  if ((RANK[gone.priority] ?? 4) < (RANK[inc.priority] ?? 4)) inc.priority = gone.priority;
  gone.state = "REJECTED";
  gone.merged_into = inc.incident_id;
  for (const [x, y] of [[inc, gone], [gone, inc]]) {
    x.possible_duplicates = (x.possible_duplicates ?? []).filter((c) => c.incident_id !== y.incident_id);
  }
  log(state, req, inc.incident_id, "MANUAL_MERGE", { absorbed: gone.incident_id, reason: body.reason });
  touch(state, gone);
  touch(state, inc);
  const brief = (i) => ({ incident_id: i.incident_id, ticket_code: i.ticket_code });
  return (
    json(res, 200, {
      kept: { ...brief(inc), report_count: inc.reports, priority: inc.priority },
      absorbed: { ...brief(gone), state: gone.state },
    }),
    true
  );
}
