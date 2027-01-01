/**
 * Phần MÁY CHỦ GIẢ cho bốn màn của cụm quản trị, đúng dạng máy chủ thật:
 * - điểm danh an toàn (F32): `backend/src/cuunan/api/checkins.py`;
 * - tổng quan theo xã (F33): `backend/src/cuunan/province/models.py`;
 * - bàn 113 mô phỏng (F36): `backend/src/cuunan/api/routes_interop.py`;
 * - phản ánh về dữ liệu cá nhân (F28 T073): `backend/src/cuunan/api/routes_data_requests.py`.
 * Dữ liệu TỔNG HỢP. Lối `/__mock/...` để ca kiểm giữ nhịp: câu trả lời giả thật mất 1–15 phút mới tới.
 */
const DAY = 86_400_000;
const fold = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();
const XA = [
  { commune_code: "24130", commune_name: "Xã Hòa Thịnh", thon: { "Thôn Mỹ Xuân 1": 8, "Thôn Mỹ Xuân 2": 5 } },
  { commune_code: "24133", commune_name: "Xã Hòa Mỹ", thon: { "Thôn Mỹ Xuân 1": 3, "Thôn Phú Nhiêu": 4 } },
];
/** Thứ tự trả lời của bộ giả lập: mỗi nhóm có ít nhất một hộ, một hộ im lặng. */
const REPLIES = ["on", "can_giup", "tra_loi_khac", "da_so_tan"];
const STATUS_VI = { nhap: "Nháp", da_duyet: "Đã duyệt, chờ gửi", dang_cho: "Đang chờ trả lời", da_dong: "Đã đóng", da_huy: "Đã hủy" };

const HANDOFF_STATE_VI = {
  cho_duyet: "Chờ người chỉ huy duyệt, chưa gửi gì",
  da_gui: "Bàn 113 mô phỏng đã nhận thẻ",
  dang_gui: "Đang gửi lại",
};
const CALL_HINT_VI = {
  cho_duyet: "Gọi 113 ngay nếu chưa gọi: thẻ điện tử chỉ bổ sung cho cuộc gọi",
  da_gui: "Đây là bàn mô phỏng, 113 thật chưa biết việc này: gọi 113 nếu chưa gọi",
  dang_gui: "Chưa gửi được, hãy gọi 113. Hệ thống còn thử lại (đã 1/8 lần)",
};
const KINDS = [
  ["trom_cuop", "Trộm cướp", null],
  ["gay_roi", "Gây rối trật tự", null],
  ["chay", "Cháy", "114"],
  ["cap_cuu_y_te", "Cấp cứu y tế", "115"],
];

let rounds = [];
let requests = [];
let handoffs = [];
let desk;
let simulated = 0;
const HASH = "a1b2c3d4e5f60718".repeat(4);

export function resetQuanTriData() {
  rounds = [];
  handoffs = [];
  requests = [];
  desk = { mode: "binh_thuong", received: [] };
  simulated = 0;
}
resetQuanTriData();

async function readBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    return {};
  }
}

/* ---------------------------------------------------------------- điểm danh */

function detailOf(r) {
  const count = (x) => r.targets.filter((t) => t.result === x).length;
  const sent = r.targets.filter((t) => t.sent).length;
  const deadline = r.round.first_delivered_at && new Date(Date.parse(r.round.first_delivered_at) + r.round.deadline_minutes * 60_000).toISOString();
  return {
    round: r.round,
    status_vi: STATUS_VI[r.round.state],
    simulated_vi: "Mô phỏng",
    deadline_at: deadline ?? null,
    simulator_on: r.simulatorOn,
    simulator_allowed: true,
    excluded: Object.fromEntries(
      ["shared_contact", "no_contact", "open_incident", "other_round"].map((g) => [g, r.round.state === "nhap" ? 0 : r.groups[g].length]),
    ),
    counts: {
      da_gui: sent,
      chua_gui_duoc: r.targets.length - sent,
      cho_gui: 0,
      da_huy: 0,
      on: count("on"),
      can_giup: count("can_giup"),
      da_so_tan: count("da_so_tan"),
      tra_loi_khac: count("tra_loi_khac"),
      chua_tra_loi: r.targets.filter((t) => t.sent && t.result === "chua_tra_loi").length,
    },
  };
}

function draftRound({ area, event_kind, deadline_minutes, commune_code }, actor, now) {
  const xa = XA.find((x) => x.commune_code === commune_code) ?? XA[0];
  const homes = area.kind === "thon" ? area.thon.reduce((n, t) => n + (xa.thon[t] ?? 0), 0) : 9;
  if (!homes) return null;
  const ids = Array.from({ length: homes }, (_, i) => `HO-${xa.commune_code}-${String(i + 1).padStart(3, "0")}`);
  // Đủ năm nhóm khi vùng có từ 5 hộ: ba nhóm không nhắn được và một hộ ở đợt khác.
  const [no_contact, shared_contact, open_incident, other_round] = homes >= 5 ? ids.slice(-4).map((id) => [id]) : [[], [], [], []];
  const out = new Set([...no_contact, ...shared_contact, ...open_incident, ...other_round]);
  const n = rounds.length + 1;
  return {
    round: {
      round_id: `dd-mock-${n}`,
      commune_code: xa.commune_code,
      area: { kind: area.kind, polygon: area.polygon ?? null, thon: area.thon ?? null },
      event_kind,
      template_id: "HOI_AN_TOAN",
      template_version: "1",
      deadline_minutes,
      created_by: actor,
      approved_by: null,
      approved_role: null,
      state: "nhap",
      created_at: now,
      approved_at: null,
      first_delivered_at: null,
      closed_at: null,
      close_reason: null,
      simulated: true,
      approval_hash: null,
      close_hash: null,
    },
    simulatorOn: false,
    groups: { recipients: ids.filter((id) => !out.has(id)), no_contact, shared_contact, open_incident, other_round },
    other_commune: area.kind === "thon" ? 0 : 2,
    targets: [],
  };
}

function checkins(path, method, body, actor, ctx) {
  const now = ctx.nowIso();
  if (path === "/api/checkins/areas") {
    const rows = XA.flatMap(({ thon, ...xa }) => Object.entries(thon).map(([t, households]) => ({ ...xa, thon: t, households })));
    return [200, rows];
  }
  if (path === "/api/checkins" && method === "GET") return [200, rounds.map(detailOf)];
  if (path === "/api/checkins") {
    const r = draftRound(body, actor.id, now);
    if (!r) return [400, { detail: "Không có hộ nào trong vùng này" }];
    rounds.push(r);
    return [201, r.round];
  }
  const m = path.match(/^\/api\/checkins\/([^/:]+)([/:]\w+)?$/);
  const r = m && rounds.find((x) => x.round.round_id === decodeURIComponent(m[1]));
  if (!r) return [404, { detail: "Không tìm thấy đợt điểm danh này" }];
  const step = m[2] ?? "";
  const chiefOnly = [":approve", ":cancel", ":close"].includes(step);
  if (chiefOnly && actor.role !== "chi_huy") return [403, { detail: "Chỉ người chỉ huy làm được việc này" }];
  const changed = (patch) => {
    Object.assign(r.round, patch);
    const { round, ...d } = detailOf(r);
    ctx.emit("checkin", { round_id: round.round_id, state: round.state, status_vi: d.status_vi, simulated: true, counts: d.counts });
  };
  if (step === "") return [200, detailOf(r)];
  if (step === "/preview") {
    const xa = XA.find((x) => x.commune_code === r.round.commune_code).commune_name;
    return [
      200,
      {
        in_area: Object.values(r.groups).flat().length,
        other_commune: r.other_commune,
        ...r.groups,
        // Mẫu DIEM_DANH đã duyệt (backend/src/cuunan/comms/templates.py).
        body_vi: `${xa} đang điểm danh an toàn vì mưa lũ. Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán. Hạn trả lời: trong ${r.round.deadline_minutes} phút.`,
        sms: `${fold(xa)} diem danh an toan vi mua lu. Tra loi 1=On, 2=Can giup, 3=Da so tan. Han ${r.round.deadline_minutes} phut. Khan cap goi 112.`,
        deadline_minutes: r.round.deadline_minutes,
      },
    ];
  }
  if (step === ":approve") {
    if (r.round.state !== "nhap") return [409, { detail: "Đợt này không còn là nháp" }];
    // Hộ cuối danh sách không nhận được tin, để sáu số đều có chỗ dùng.
    r.targets = r.groups.recipients.map((household_id, i, all) => ({ household_id, sent: i < all.length - 1, result: "chua_tra_loi" }));
    changed({ state: "dang_cho", approved_by: actor.id, approved_role: actor.role, approved_at: now, first_delivered_at: now, approval_hash: HASH });
    return [200, { round: r.round, queued: r.targets.length }];
  }
  if (step === ":cancel") {
    if (r.round.state !== "nhap") return [409, { detail: "Đợt đã giao tin thì chỉ đóng được, không hủy được" }];
    changed({ state: "da_huy" });
    return [200, r.round];
  }
  if (step === ":close") {
    if (r.round.state !== "dang_cho") return [409, { detail: "Đợt này không đang chờ trả lời" }];
    changed({ state: "da_dong", closed_at: now, close_reason: "chi_huy_dong", close_hash: HASH });
    return [200, r.round];
  }
  if (step === "/simulator") {
    if (r.simulatorOn) return [409, { detail: "Bộ giả lập đã chạy cho đợt này" }];
    r.simulatorOn = true;
    return [200, { scheduled: r.targets.filter((t) => t.sent).length }];
  }
  if (step === "/summary") {
    if (r.round.state !== "da_dong") return [409, { detail: "Đợt chưa đóng: bản tổng kết có sau khi đợt đóng" }];
    const by = (x) => r.targets.filter((t) => t.sent && t.result === x);
    const ids = (list) => list.map((t) => t.household_id);
    return [
      200,
      {
        round_id: r.round.round_id,
        state: "da_dong",
        close_reason: r.round.close_reason,
        simulated: true,
        counts: detailOf(r).counts,
        can_giup: by("can_giup").map((t) => ({ household_id: t.household_id, incident_id: "inc-mock-1" })),
        no_reply: ids(by("chua_tra_loi")),
        other_reply: ids(by("tra_loi_khac")),
        late: [],
        not_delivered: ids(r.targets.filter((t) => !t.sent)),
        ...r.groups,
        recipients: undefined,
        approval_hash: r.round.approval_hash,
        close_hash: r.round.close_hash,
      },
    ];
  }
  return [404, { detail: "không tìm thấy" }];
}

/** Một câu trả lời giả tới, chỉ khi bộ giả lập đã bật; trả giờ phát sự kiện để ca kiểm đo độ trễ của màn hình. */
function nextReply(ctx) {
  const r = rounds.find((x) => x.simulatorOn && x.round.state === "dang_cho");
  const target = r?.targets.find((t) => t.sent && t.result === "chua_tra_loi");
  if (!target) return [409, { detail: "Chưa có đợt nào bật bộ giả lập, hoặc không còn hộ nào chờ" }];
  target.result = REPLIES[simulated++ % REPLIES.length];
  const { counts, status_vi } = detailOf(r);
  ctx.emit("checkin", { round_id: r.round.round_id, state: r.round.state, status_vi, simulated: true, counts });
  return [200, { result: target.result, counts }];
}

/* ---------------------------------------------------------------- tổng quan theo xã */

function overview(ctx) {
  const RULE = {
    min_p1_unassigned: 3,
    min_ratio: 0.5,
    text_vi: "Quá tải khi có từ 3 ca P1 chưa có đội và số đó chiếm từ 50% số ca P1 đang mở. [Mục tiêu]: ngưỡng tạm, chưa kiểm bằng số liệu thật.",
  };
  const open = [...ctx.incidents.values()].filter((i) => !["RESOLVED", "REJECTED", "MERGED"].includes(i.state));
  const row = (commune_code, commune_name, list, rated = true) => {
    const p = (x) => list.filter((i) => i.priority === x).length;
    const free = list.filter((i) => i.priority === "P1" && !i.assigned_team_id).length;
    const ratio = p("P1") ? free / p("P1") : 0;
    const overloaded = free >= RULE.min_p1_unassigned && ratio >= RULE.min_ratio;
    return {
      commune_code,
      commune_name,
      open: list.length,
      by_priority: { P1: p("P1"), P2: p("P2"), P3: p("P3"), CHO_NGUOI_DUYET: p("CHO_NGUOI_DUYET") },
      not_rated: 0,
      level_hidden: 0,
      p1_unassigned: free,
      p1_escalated: 0,
      overload: rated
        ? { overloaded, p1_unassigned: free, p1_open: p("P1"), ratio, text_vi: overloaded ? `Quá tải: ${free} trong ${p("P1")} ca P1 đang mở chưa có đội` : "Chưa tới ngưỡng quá tải" }
        : null,
    };
  };
  const NAMES = ["Hòa Thịnh", "Hòa Mỹ", "Sơn Thành", "Đông Hòa"];
  const of = (name) => open.filter((i) => i.location?.commune === name);
  return {
    at: ctx.nowIso(),
    area_vi: "Đắk Lắk",
    source_vi: "Số đếm của một bàn trực đang chạy, chia theo xã của sự vụ. Đây không phải số do từng xã gửi về; chưa có đồng bộ giữa các xã.",
    simulated: true,
    simulated_vi: "Dữ liệu tổng hợp hoặc phát lại để diễn tập, không phải sự vụ thật.",
    overload_rule: RULE,
    communes: NAMES.map((name, i) => row(`mock-${i}`, `${name === "Đông Hòa" ? "Phường" : "Xã"} ${name}`, of(name))).sort(
      (a, b) => Number(b.overload.overloaded) - Number(a.overload.overloaded) || b.p1_unassigned - a.p1_unassigned || b.open - a.open,
    ),
    unknown: row(null, "Chưa rõ xã", open.filter((i) => !NAMES.includes(i.location?.commune)), false),
    totals: row(null, "Tổng", open, false),
  };
}

/* ---------------------------------------------------------------- bàn 113 mô phỏng */

function previewOf({ incident_id, kind }, ctx) {
  const inc = ctx.incidents.get(incident_id);
  const [, label_vi, call] = KINDS.find(([code]) => code === kind) ?? [];
  if (!inc || !label_vi) return null;
  const base = { incident_id, partner_id: "ban-113-mo-phong", partner_name_vi: "Bàn 113 (mô phỏng)", simulated: true, hidden_fields: [], body: null };
  if (call) {
    return { ...base, can_send: false, refusal_vi: `${label_vi} không thuộc 113: hãy gọi ${call}`, call, call_hint_vi: `Gọi ${call} ngay nếu chưa gọi`, fields: [] };
  }
  const field = (name, label, value) => ({ name, label_vi: label, value_vi: value ?? "chưa rõ" });
  return {
    ...base,
    can_send: true,
    refusal_vi: null,
    call: "113",
    call_hint_vi: CALL_HINT_VI.cho_duyet,
    fields: [
      field("incident_id", "Mã sự vụ", inc.incident_id),
      field("security_kind", "Loại việc", label_vi),
      field("priority", "Mức", inc.priority),
      field("people_count", "Số người", inc.people_count ? String(inc.people_count) : null),
      field("location", "Vị trí", `${inc.location.lat.toFixed(5)}, ${inc.location.lon.toFixed(5)}`),
      field("commune_name", "Xã", inc.location.commune),
      field("first_report_at", "Báo lần đầu", "08:12 ngày 30/12"),
    ],
  };
}

/** Tên các trường của thẻ nay khác với sự vụ. */
function driftOf(card, ctx) {
  const now = previewOf({ incident_id: card.incident_id, kind: card.kind }, ctx)?.fields ?? card.fields;
  return now.filter((f, i) => f.value_vi !== card.fields[i].value_vi).map((f) => f.name);
}
const shownHandoff = ({ kind, ...card }, ctx) => ({ ...card, data_drift: driftOf({ kind, ...card }, ctx) });

function interop(path, method, body, actor, ctx) {
  const now = ctx.nowIso();
  if (path === "/api/interop/handoff-targets") {
    return [200, { partner_id: "ban-113-mo-phong", partner_name_vi: "Bàn 113 (mô phỏng)", simulated: true, field_names: [], kinds: KINDS.map(([code, label_vi]) => ({ code, label_vi })) }];
  }
  if (path === "/api/interop/handoffs/preview") {
    const p = previewOf(body, ctx);
    return p ? [200, p] : [404, { detail: "Không tìm thấy sự vụ" }];
  }
  if (path === "/api/interop/handoffs" && method === "POST") {
    const p = previewOf(body, ctx);
    if (!p?.can_send) return [409, { detail: p?.refusal_vi ?? "Không tìm thấy sự vụ", call: p?.call ?? "112" }];
    // Như máy chủ thật: đúng nội dung đang chờ thì trả lại thẻ đó, khác thì thẻ mới thay thẻ cũ.
    const waiting = handoffs.find((c) => c.incident_id === body.incident_id && c.state === "cho_duyet");
    if (waiting && waiting.kind === body.kind && driftOf(waiting, ctx).length === 0) return [200, shownHandoff(waiting, ctx)];
    const n = handoffs.length + 1;
    if (waiting) Object.assign(waiting, { state: "het_han", state_vi: "Hết hạn chờ duyệt, không gửi", replaced_by: `hf-mock-${n}` });
    const card = {
      kind: body.kind,
      handoff_id: `hf-mock-${n}`,
      incident_id: body.incident_id,
      partner_id: p.partner_id,
      partner_name_vi: p.partner_name_vi,
      simulated: true,
      card_version: n,
      action_id: `act-mock-${n}`,
      state: "cho_duyet",
      state_vi: HANDOFF_STATE_VI.cho_duyet,
      fields: p.fields,
      body: {},
      hidden_fields: [],
      proposed_by: actor.id,
      proposed_at: now,
      expires_at: null,
      replaced_by: null,
      approved_by: null,
      approved_at: null,
      attempts: 0,
      acceptance_code: null,
      received_at: null,
      statuses: [],
      data_drift: [],
      call: "113",
      call_hint_vi: p.call_hint_vi,
    };
    handoffs.push(card);
    ctx.emit("handoff.state", { handoff_id: card.handoff_id, state: card.state });
    return [202, shownHandoff(card, ctx)];
  }
  if (path === "/api/interop/handoffs") {
    const only = ctx.query.get("incident_id");
    return [200, handoffs.filter((c) => !only || c.incident_id === only).map((c) => shownHandoff(c, ctx))];
  }
  if (path === "/api/interop/desk") {
    if (method === "PUT") {
      if (actor.role !== "chi_huy" && actor.role !== "quan_tri") return [403, { detail: "Chỉ người chỉ huy đổi được" }];
      desk.mode = body.mode;
    }
    return [200, { partner_id: "ban-113-mo-phong", partner_name_vi: "Bàn 113 (mô phỏng)", simulated: true, ...desk }];
  }
  return [404, { detail: "không tìm thấy" }];
}

/** Người chỉ huy duyệt thẻ ở hàng "Chờ người có thẩm quyền" (màn khác), rồi bàn mô phỏng nhận và báo trạng thái. */
function approveHandoff(ctx) {
  const card = handoffs.find((c) => c.state === "cho_duyet");
  if (!card) return [409, { detail: "Không có thẻ nào chờ duyệt" }];
  const now = ctx.nowIso();
  Object.assign(card, { approved_by: "chi-huy-demo", approved_at: now, attempts: 1 });
  if (desk.mode === "binh_thuong") {
    const code = `MP-113-${String(desk.received.length + 1).padStart(4, "0")}`;
    Object.assign(card, {
      state: "da_gui",
      acceptance_code: code,
      received_at: now,
      statuses: [{ status: "da_nhan", status_vi: "Đã nhận", at: now, source_vi: "bàn mô phỏng" }],
    });
    desk.received.push({ acceptance_code: code, received_at: now, body: {}, deliveries: 1, simulated: true });
  } else card.state = "dang_gui";
  card.state_vi = HANDOFF_STATE_VI[card.state];
  card.call_hint_vi = CALL_HINT_VI[card.state];
  ctx.emit("handoff.state", { handoff_id: card.handoff_id, state: card.state });
  return [200, card];
}

/* ---------------------------------------------------------------- phản ánh về dữ liệu cá nhân */

const DAYS = { xem: 10, sua: 10, cung_cap: 10, phan_anh: 10, han_che: 15, phan_doi: 15, xoa: 20 };

/** Tin mở đầu bằng "phản ánh" và không có lời kêu cứu thì vào hàng này, không thành sự vụ. Trả biên nhận hay `null`. */
export function takeDataRequest(body, now, ago = 0) {
  const text = fold(body.text ?? "").trim();
  if (!/^phan anh(?![a-z])/.test(text) || /\b(cuu|ket|ngap|lu|nuoc|giup|khan cap|nguy hiem)\b/.test(text)) return null;
  const n = requests.length + 1;
  const received = new Date(Date.parse(now) - ago * DAY).toISOString();
  const ticket_code = `PA${String(n).padStart(4, "0")}`;
  requests.push({
    request_id: `dsr-mock-${n}`,
    ticket_code,
    related_ticket: body.text.match(/MOCK\d\d/)?.[0] ?? null,
    channel: "web",
    text: body.text,
    received_at: received,
    reply_due_at: new Date(Date.parse(received) + 2 * DAY).toISOString(),
    state: "MOI",
    kind: null,
    responded_at: null,
    done_due_at: null,
    outcome: null,
    outcome_note: null,
    closed_at: null,
    handled_by: null,
    ack_template: "PHAN_ANH_DA_NHAN",
    has_contact: Boolean(body.phone),
  });
  return {
    ticket_code,
    ack_vi: `Đã nhận phản ánh về dữ liệu cá nhân, mã ${ticket_code}. Ban Chỉ huy xã sẽ trả lời trong 2 ngày làm việc. Giữ mã này khi liên hệ lại.`,
    automated: true,
  };
}

function dataRequests(path, body, actor, ctx) {
  const now = ctx.nowIso();
  if (!["chi_huy", "quan_tri"].includes(actor.role)) return [403, { detail: "Vai này không xử lý phản ánh" }];
  const view = (r) => ({ ...r, reply_overdue: !r.responded_at && r.reply_due_at < now, done_overdue: !r.closed_at && Boolean(r.done_due_at) && r.done_due_at < now });
  if (path === "/api/data-requests") return [200, [...requests].reverse().map(view)];
  const [, id, step] = path.match(/^\/api\/data-requests\/([^/]+)\/(\w+)$/) ?? [];
  const r = requests.find((x) => x.request_id === id);
  if (!r) return [404, { detail: "Không tìm thấy phản ánh này" }];
  if (step === "contact") return actor.role === "chi_huy" ? [200, { phone: "0900000001" }] : [403, { detail: "Chỉ người chỉ huy xem được số" }];
  if (r.state === "DA_DONG") return [409, { detail: "Phản ánh này đã đóng" }];
  if (step === "respond") {
    const done_due_at = new Date(Date.parse(r.received_at) + DAYS[body.kind] * DAY).toISOString();
    Object.assign(r, { state: "DA_PHAN_HOI", kind: body.kind, responded_at: now, done_due_at, handled_by: actor.id });
  } else {
    if (body.outcome !== "da_thuc_hien" && (body.note ?? "").trim().length < 10) return [422, { detail: "Ghi đã báo người yêu cầu thế nào, ít nhất 10 ký tự" }];
    Object.assign(r, { state: "DA_DONG", outcome: body.outcome, outcome_note: body.note, closed_at: now, handled_by: actor.id });
  }
  return [200, view(r)];
}

/** Trả `true` khi đã trả lời. */
export async function handleQuanTriData(req, res, url, ctx, json) {
  const path = url.pathname;
  const method = req.method ?? "GET";
  const actor = { id: req.headers["x-actor-id"], role: req.headers["x-actor-role"] };
  const area = ["/api/checkins", "/api/interop/", "/api/data-requests", "/api/province/overview", "/__mock/quan-tri"].find((p) => path.startsWith(p));
  if (!area) return false;
  const body = method === "GET" ? {} : await readBody(req);
  const full = { ...ctx, query: url.searchParams };
  let answer;
  if (area === "/__mock/quan-tri") {
    if (body.step === "tra-loi") answer = nextReply(full);
    else if (body.step === "duyet-the") answer = approveHandoff(full);
    else answer = [201, takeDataRequest(body, ctx.nowIso(), body.days_ago ?? 0)];
  } else if (!actor.id || !actor.role) answer = [401, { detail: "Thiếu danh tính" }];
  else if (area === "/api/checkins") answer = checkins(path, method, body, actor, full);
  else if (area === "/api/interop/") answer = interop(path, method, body, actor, full);
  else if (area === "/api/data-requests") answer = dataRequests(path, body, actor, full);
  else answer = [200, overview(full)];
  json(res, ...answer);
  return true;
}
