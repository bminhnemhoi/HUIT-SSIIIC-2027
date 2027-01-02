/**
 * Điều động của MÁY CHỦ GIẢ: phương án (F14), thẻ của đội (F15), thu hồi lệnh và liên lạc đội (F01 T058, F29), hàng chờ
 * người có thẩm quyền (F18). Đúng dạng phản hồi và mã lỗi của backend (`api/main.py`, `routes_cards.py`,
 * `routes_human_override.py`); luật nghiệp vụ chỉ mô phỏng phần màn hình cần. Mọi dữ liệu là TỔNG HỢP.
 *
 * `handleDispatch` trả `true` khi đã trả lời. `resetDispatch` đưa phần này về dữ liệu đầu.
 */
import { createHash, randomUUID } from "node:crypto";
import { authMode } from "./quan-tri-routes.mjs";

const NOT_REACHED = "đội báo không tiếp cận được";
const NOT_REACHED_BY_DESK = "chỉ huy báo đội không tới được";
const PLAN_CHANGED =
  "phương án đã thay đổi từ lúc anh/chị mở xem (vị trí, số người hoặc đường ngập); tải lại phương án, xem lại rồi duyệt";
const RECALL_LATE =
  "Đội đã bấm Nhận nên không thu hồi được lệnh. Gọi đội; nếu đội không tới được thì bấm “Không tiếp cận được” trên thẻ của đội, kèm lý do.";

/** @type {Map<string, any>} phương án: DE_XUAT → DA_DUYET */
const plans = new Map();
/** @type {any[]} thẻ nhiệm vụ, mới nhất trước */
const cards = [];
/** @type {any[]} hàng chờ người có thẩm quyền, cũ nhất trước */
const pending = [];
/** @type {Map<string, string>} tệp CAP của việc đã duyệt, theo `action_id` */
const documents = new Map();
/** Hộ đã được đội đánh dấu "Đã kiểm tra", dạng `card_id/household_id`. */
const checked = new Set();

export function resetDispatch() {
  plans.clear();
  cards.length = 0;
  pending.length = 0;
  documents.clear();
  checked.clear();
}

/** Hai hộ trên mỗi thẻ: đánh dấu hộ này không được đánh dấu lây hộ kia. */
const HOUSEHOLDS = [
  { household_id: "ho-tong-hop-0001", thon: "Thôn 2", members: 4, cannot_self_move: true, plus_code: "7Q5334V2+22", state: "can_ho_tro" },
  { household_id: "ho-tong-hop-0002", thon: "Thôn 2", members: 2, cannot_self_move: false, plus_code: null, state: "chua_ro" },
];

const POL_006 = {
  rule_id: "POL-006",
  verdict: "HOI_NGUOI",
  reason_vi: "Gửi báo cáo ra ngoài cần chỉ huy ký duyệt",
  reason_code: "REPORT_RELEASE_NEEDS_COMMANDER",
};

const BUTTON_VI = { nhan: "Nhận nhiệm vụ", da_toi: "Đã tới", da_an_toan: "Đã an toàn", khong_tiep_can: "Không tiếp cận được" };

const digest = (value) => createHash("sha256").update(JSON.stringify(value)).digest("hex");
const roleOf = (req) => String(req.headers["x-actor-role"] ?? "");
const actorOf = (req) => String(req.headers["x-actor-id"] ?? "khong-ro");

export async function handleDispatch(req, res, url, ctx, json) {
  const { nowIso, emit, incidents, teams, ledger, detail, readBody } = ctx;
  const path = decodeURIComponent(url.pathname);
  const method = req.method ?? "GET";
  const reply = (status, body, extra) => (json(res, status, body, extra), true);
  const deny = () => reply(403, { detail: "Vai trò này không được làm việc đó." });

  /** Như `plan_version` của backend: đổi khi trạng thái, vị trí hoặc số người của một sự vụ trong phương án đổi. */
  const view = (plan) => ({
    ...plan,
    version: digest([
      plan.status,
      plan.assignments.map((a) => {
        const i = incidents.get(a.incident_id);
        return [a.incident_id, a.team_id, i?.state, i?.location.lat, i?.location.lon, i?.people_count || null];
      }),
    ]),
  });
  const log = (req_, action, incident_id, payload) =>
    ledger.push({
      seq: ledger.length + 1,
      at: nowIso(),
      actor_kind: "human",
      actor_id: actorOf(req_),
      action,
      incident_id,
      payload,
      ruleset_version: "mock",
      model_version: null,
      prev_hash: "0".repeat(64),
      hash: "1".repeat(64),
    });
  const touch = (inc, change) => {
    Object.assign(inc, change, { last_update_at: nowIso() });
    emit("incident.upserted", inc);
  };
  const revoke = (incidentId, reason) => {
    const card = cards.find((c) => c.incident_id === incidentId && c.status === "hieu_luc");
    if (!card) return;
    Object.assign(card, { status: "thu_hoi", revoked_reason: reason, updated_at: nowIso() });
    emit("card.revoked", card);
  };

  // Như máy chủ thật: sự vụ đổi vị trí hay số người thì thẻ đang hiệu lực đổi theo và nhớ phần vừa đổi.
  for (const card of cards.filter((c) => c.status === "hieu_luc")) {
    const inc = incidents.get(card.incident_id);
    const now = { lat: inc?.location.lat, lon: inc?.location.lon, people_count: inc?.people_count };
    const changed = Object.keys(now).filter((k) => inc && now[k] !== card[k]);
    if (changed.length === 0) continue;
    Object.assign(card, now, { version: card.version + 1, changed_fields: changed, channel_delivered: null, updated_at: nowIso() });
    emit("card.upserted", card);
  }

  if (method === "GET") {
    if (path === "/api/dispatch/plans") return reply(200, [...plans.values()].map(view));
    if (path === "/api/policy/pending") return reply(200, pending);
    const incidentId = url.searchParams.get("incident_id");
    if (path === "/api/ledger" && incidentId) return reply(200, ledger.filter((e) => e.incident_id === incidentId));

    const ofTeam = path.match(/^\/api\/teams\/([^/]+)\/cards$/);
    if (ofTeam) {
      const revokedToo = url.searchParams.get("include_revoked") === "true";
      const own = cards.filter((c) => c.team_id === ofTeam[1] && (c.status === "hieu_luc" || revokedToo));
      return reply(200, own);
    }
    const contact = path.match(/^\/api\/cards\/([^/]+)\/contact$/);
    if (contact) {
      if (roleOf(req) === "doi_truong" && authMode() === "demo") return reply(403, { detail: "Đăng nhập bằng tài khoản của đội để xem số, hoặc gọi qua bàn trực." });
      log(req, "CONTACT:XEM", null, { card_id: contact[1] });
      const valid_until = new Date(Date.now() + 5 * 60_000).toISOString();
      return reply(200, { card_id: contact[1], phone: "0900000111", sender_kind: "nan_nhan", valid_until });
    }
    const households = path.match(/^\/api\/cards\/([^/]+)\/households$/);
    if (households) {
      return reply(200, HOUSEHOLDS.map((h) => ({ ...h, checked: checked.has(`${households[1]}/${h.household_id}`) })));
    }
    if (path === "/api/reports/cap" && roleOf(req) === "truc_xa") {
      let item = pending.find((p) => p.action === "XUAT_BAO_CAO" && p.status === "CHO" && p.requested_by === `human:${actorOf(req)}`);
      if (!item) {
        item = {
          action_id: `pa-${randomUUID()}`,
          action: "XUAT_BAO_CAO",
          incident_id: null,
          requested_by: `human:${actorOf(req)}`,
          requested_at: nowIso(),
          expires_at: new Date(Date.now() + 2 * 3600_000).toISOString(),
          rules: [POL_006],
          preview: null,
          status: "CHO",
          decided_by: null,
          decided_at: null,
          note: null,
        };
        pending.push(item);
        emit("policy.pending", { action_id: item.action_id });
      }
      const why = `${POL_006.rule_id}: ${POL_006.reason_vi}`;
      return reply(403, { detail: why, verdict: "HOI_NGUOI", rules: [why], reason_codes: [POL_006.reason_code], action_id: item.action_id });
    }
    const result = path.match(/^\/api\/policy\/pending\/([^/]+)\/result$/);
    if (result) {
      const xml = documents.get(result[1]);
      if (!xml) return reply(404, { detail: "Việc này chưa có tệp nào." });
      res.writeHead(200, { "Content-Type": "application/xml; charset=utf-8", "Access-Control-Allow-Origin": "*" });
      res.end(xml);
      return true;
    }
    return false;
  }
  if (method !== "POST") return false;

  if (path === "/api/dispatch/propose") {
    // Mỗi đội một lệnh, sự vụ gấp nhất trước; phần còn lại chưa có đội.
    const ready = [...incidents.values()].filter((i) => i.state === "TRIAGED").sort((a, b) => b.urgency - a.urgency);
    const free = teams.filter((t) => ![...incidents.values()].some((i) => i.assigned_team_id === t.team_id && i.state !== "RESOLVED"));
    const assignments = ready.slice(0, free.length).map((i, n) => ({
      incident_id: i.incident_id,
      team_id: free[n].team_id,
      mode: free[n].mode,
      eta_minutes: 14,
      route_ref: null,
      rationale_vi: "Đội gần nhất còn sẵn sàng",
      people_total: i.people_count,
      people_carried: i.people_count,
      capacity_warning: null,
    }));
    const left = ready.slice(free.length).map((i) => i.incident_id);
    const plan = {
      plan_id: `plan-mock-${plans.size + 1}`,
      status: "DE_XUAT",
      created_at: nowIso(),
      solver: "greedy",
      solver_version: "mock",
      objective: "P1 truoc, roi thoi gian toi",
      closures_snapshot: "uoc-luong-duong-chim-bay-x1.4",
      assignments,
      support_assignments: [],
      unassigned: left,
      unassigned_reasons: Object.fromEntries(left.map((id) => [id, "THIEU_DOI"])),
      approver_id: null,
      approved_at: null,
      note: "",
      explanation: {
        text_vi: "Đội ca nô gần nhất đi trước tới nơi gấp nhất. Các sự vụ còn lại chưa có đội rảnh.",
        source: "rules",
        model_version: null,
      },
    };
    for (const a of assignments) touch(incidents.get(a.incident_id), { state: "PROPOSED" });
    plans.set(plan.plan_id, plan);
    emit("plan.proposed", { plan_id: plan.plan_id });
    return reply(200, view(plan));
  }

  const decision = path.match(/^\/api\/dispatch\/([^/]+)\/decision$/);
  if (decision) {
    const plan = plans.get(decision[1]);
    if (!plan) return reply(404, { detail: "Không tìm thấy phương án." });
    if (roleOf(req) !== "chi_huy") return deny();
    const body = await readBody(req);
    if (body.seen_version && body.seen_version !== view(plan).version) return reply(409, { detail: PLAN_CHANGED });
    for (const a of plan.assignments) {
      const inc = incidents.get(a.incident_id);
      if (!(body.approve ?? []).includes(a.incident_id)) {
        touch(inc, { state: "TRIAGED" });
        continue;
      }
      const team_id = body.swaps?.[a.incident_id] ?? a.team_id;
      touch(inc, { state: "ASSIGNED", assigned_team_id: team_id });
      const card = newCard(inc, { ...a, team_id }, plan.plan_id, actorOf(req), nowIso());
      cards.unshift(card);
      emit("card.upserted", card);
    }
    Object.assign(plan, { status: "DA_DUYET", approver_id: actorOf(req), approved_at: nowIso(), note: body.note ?? "" });
    emit("plan.decided", { plan_id: plan.plan_id, status: plan.status });
    return reply(200, view(plan));
  }

  // F15: Nhận (ASSIGNED → EN_ROUTE), Đã tới (ghi giờ tới), Đã an toàn (RESOLVED), Không tiếp cận được (về hàng chờ).
  const status = path.match(/^\/api\/teams\/([^/]+)\/status$/);
  if (status) {
    const body = await readBody(req);
    const inc = incidents.get(body.incident_id);
    const withdrawn = cards.find((c) => c.incident_id === inc?.incident_id && c.team_id === status[1] && c.status === "thu_hoi");
    if (withdrawn && inc.assigned_team_id !== status[1]) {
      const late = { report_id: `late-${randomUUID()}`, card_id: withdrawn.card_id, team_id: status[1], status: body.status, at: nowIso(), note: body.note ?? "" };
      const late_reports = [...(inc.late_reports ?? []), late];
      touch(inc, { late_reports, late_report_count: late_reports.length });
      return reply(409, { detail: `Lệnh này đã được thu hồi nên nút “${BUTTON_VI[body.status]}” không đổi được sự vụ. Bàn trực đã nhận được tin của đội.` });
    }
    if (inc?.assigned_team_id !== status[1]) return reply(409, { detail: "Sự vụ không giao cho đội này." });
    if (body.status === "nhan" && inc.state === "ASSIGNED") touch(inc, { state: "EN_ROUTE", team_silence: null });
    else if (body.status === "da_toi" && inc.state === "EN_ROUTE" && !inc.arrived_at) touch(inc, { arrived_at: nowIso() });
    else if (body.status === "da_an_toan" && inc.state === "EN_ROUTE") {
      revoke(inc.incident_id, roleOf(req) === "doi_truong" ? "đã xong" : "chỉ huy đã đóng sự vụ");
      touch(inc, { state: "RESOLVED" });
    } else if (body.status === "khong_tiep_can" && inc.state === "EN_ROUTE") {
      if (!String(body.note ?? "").trim()) {
        return reply(422, { detail: "Ghi ngắn lý do không tiếp cận được để bàn trực phân công lại.", code: "TEAM:THIEU_GHI_CHU" });
      }
      revoke(inc.incident_id, roleOf(req) === "doi_truong" ? NOT_REACHED : NOT_REACHED_BY_DESK);
      log(req, "STATE:EN_ROUTE->BLOCKED", inc.incident_id, { reason: body.note });
      touch(inc, { state: "TRIAGED", assigned_team_id: null, arrived_at: null });
    } else return reply(409, { detail: "Thao tác không đúng bước." });
    return reply(200, detail(inc));
  }

  const recall = path.match(/^\/api\/incidents\/([^/]+)\/recall$/);
  if (recall) {
    if (roleOf(req) !== "chi_huy") return deny();
    const body = await readBody(req);
    const inc = incidents.get(recall[1]);
    if (!inc) return reply(404, { detail: "Không tìm thấy sự vụ." });
    if (!String(body.reason ?? "").trim()) return reply(422, { detail: "Cần ghi lý do để thu hồi lệnh giao đội." });
    if (inc.state !== "ASSIGNED") {
      return reply(409, { detail: inc.state === "EN_ROUTE" ? RECALL_LATE : "Sự vụ này không có lệnh giao đội nào đang chờ đội nhận." });
    }
    if (body.team_id && body.team_id !== inc.assigned_team_id) {
      return reply(409, { detail: "Sự vụ đã chuyển sang đội khác sau khi màn hình này mở. Xem lại rồi thu hồi." });
    }
    revoke(inc.incident_id, "chỉ huy thu hồi lệnh");
    log(req, "STATE:ASSIGNED->TRIAGED", inc.incident_id, { reason: body.reason });
    touch(inc, { state: "TRIAGED", teams_held_off: [inc.assigned_team_id], assigned_team_id: null, team_silence: null });
    return reply(200, detail(inc));
  }

  const called = path.match(/^\/api\/teams\/([^/]+)\/contact$/);
  if (called) {
    if (!["truc_xa", "chi_huy"].includes(roleOf(req))) return deny();
    const { result } = await readBody(req);
    const at = nowIso();
    const reached = result === "lien_lac_duoc";
    let alerts_closed = 0;
    for (const inc of incidents.values()) {
      if (inc.team_silence?.team_id === called[1]) {
        alerts_closed += Number(reached);
        touch(inc, { team_silence: reached ? null : { ...inc.team_silence, checked_at: at, check_result: result } });
      }
      if (reached && inc.teams_held_off?.includes(called[1])) {
        touch(inc, { teams_held_off: inc.teams_held_off.filter((id) => id !== called[1]) });
      }
    }
    return reply(200, { team_id: called[1], result, checked_at: at, alerts_closed, incidents_held_off: [] });
  }

  const mark = path.match(/^\/api\/cards\/([^/]+)\/households\/([^/]+)\/checked$/);
  if (mark) {
    if (roleOf(req) !== "doi_truong") return deny();
    checked.add(`${mark[1]}/${mark[2]}`);
    return reply(200, { ok: true });
  }

  const quyet = path.match(/^\/api\/policy\/pending\/([^/]+)\/decision$/);
  if (quyet) {
    if (roleOf(req) !== "chi_huy") return deny();
    const item = pending.find((p) => p.action_id === quyet[1]);
    if (!item) return reply(404, { detail: "Không tìm thấy việc này." });
    if (item.status !== "CHO") return reply(409, { detail: `Việc này không còn chờ quyết định (${item.status}).` });
    const body = await readBody(req);
    Object.assign(item, {
      status: body.approve ? "DA_DUYET" : "TU_CHOI",
      decided_by: actorOf(req),
      decided_at: nowIso(),
      note: body.note || null,
    });
    if (body.approve) {
      documents.set(item.action_id, '<?xml version="1.0"?><alert><status>Exercise</status><language>vi-VN</language></alert>');
    }
    emit("policy.decided", { action_id: item.action_id, status: item.status });
    return reply(200, item);
  }
  return false;
}

function newCard(inc, order, planId, approver, at) {
  return {
    card_id: `card-${digest([planId, inc.incident_id, order.team_id])}`,
    idempotency_key: digest([planId, inc.incident_id, order.team_id]),
    plan_id: planId,
    incident_id: inc.incident_id,
    team_id: order.team_id,
    version: 1,
    status: "hieu_luc",
    revoked_reason: null,
    ticket_code: inc.ticket_code,
    priority: inc.priority,
    rationale_vi: inc.rationale_vi,
    lat: inc.location.lat,
    lon: inc.location.lon,
    plus_code: inc.location.lat === null ? null : "7Q5334V2+22",
    address_new: inc.location.commune,
    address_old: inc.location.old_admin,
    raw_place_text: null,
    place_note_vi: null,
    people_count: inc.people_count,
    vulnerable: inc.vulnerable,
    hazards: inc.hazards,
    mode: order.mode,
    route_ref: order.route_ref,
    eta_minutes: order.eta_minutes,
    has_contact: true,
    approver_id: approver,
    approved_at: at,
    households: HOUSEHOLDS.map((h) => h.household_id),
    people_carried: order.people_carried,
    support_teams: [],
    changed_fields: [],
    drill: false,
    // Bản mô phỏng kênh nhắn tin của máy chủ thật luôn nhận được thẻ.
    channel_delivered: true,
    channel_simulated: true,
    channel_version: 1,
    created_at: at,
    updated_at: at,
  };
}
