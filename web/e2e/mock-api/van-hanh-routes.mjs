/**
 * Phần vận hành và diễn tập của máy chủ GIẢ: phát lại (F04), chế độ vận hành và mô phỏng mất mạng (F19), xuất nhật ký
 * (F02), trạng thái gửi tin (F16), hàng "Cần người xem" (F03), báo cáo sau diễn tập (F35). Máy trạng thái nhỏ, đúng dạng
 * trả lời và đúng lời từ chối của máy chủ thật; mọi dữ liệu là tổng hợp.
 *
 * `POST /__mock/van-hanh` đặt các tình huống khó dựng: `slowStop` (tin đang xử lý dở khi dừng), `modelBroken` (mô hình đọc
 * hỏng mọi tin mới), `outbox` (danh sách tin và trạng thái gửi), `probeTicks` (số nhịp dò trước khi tự hạ, mỗi nhịp 0,5 giây).
 */
import { createHash } from "node:crypto";

const MODES = ["ONLINE", "DEGRADED", "OFFLINE"];
const LOWER = ["truc_xa", "chi_huy", "quan_tri"];
const RAISE = ["chi_huy", "quan_tri"];
const HOUR = 3600;

const BASE = "2025-11-19T06:00:00+07:00";
/** 12 tin trong 6 giờ kịch bản. */
const OFFSETS = [0, 600, 1200, HOUR, 1.5 * HOUR, 2 * HOUR, 2.2 * HOUR, 3 * HOUR, 3.1 * HOUR, 4 * HOUR, 5 * HOUR, 6 * HOUR];
const card = (scenario_id, title, extra = {}) => ({
  scenario_id,
  title,
  synthetic: true,
  dataset_role: "phat_trien",
  label_review_status: "chua_ra",
  warning_vi: "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả",
  base_time: BASE,
  last_message_at: "2025-11-19T12:00:00+07:00",
  message_count: OFFSETS.length,
  origin_channels: { zalo: 6, sms: 3, web: 2, hotline: 1 },
  offsets_s: OFFSETS,
  ...extra,
});
const SCENARIOS = [
  card("KB1-lu-mau", "Kịch bản mẫu 1: lũ về trong đêm"),
  card("KB2-lu-mau", "Kịch bản mẫu 2: sạt lở sau mưa", { dataset_role: "hieu_chuan", warning_vi: null }),
];

let s;
export function resetVanHanh() {
  s = {
    run: null,
    slowStop: false,
    modelBroken: false,
    probeTicks: 2,
    outageTimer: null,
    outbox: { messages: [], items: [] },
    reviews: new Map(), // mã mục → { reason, status }
    rerunSeq: 0,
    mode: {
      mode: "OFFLINE",
      changed_at: new Date().toISOString(),
      changed_by: "system:khoi-dong",
      kind: "khoi_dong",
      reason: "",
      upgrade_suggested: false,
      simulated_outage: false,
    },
  };
}
resetVanHanh();

export const mockMode = () => s.mode.mode;

const actorOf = (req) => ({ id: String(req.headers["x-actor-id"] ?? ""), role: String(req.headers["x-actor-role"] ?? "") });

/* -------------------------------------------------------------------- phát lại */
const baseMs = Date.parse(BASE);
const clockOf = (run) => (run.paused || !run.running ? run.clock : run.clock + (Date.now() - run.anchor) * run.speed);

function advance() {
  const run = s.run;
  if (!run?.running || run.paused || run.stopping) return;
  const now = clockOf(run);
  run.sent = Math.max(run.sent, run.offsets.filter((o) => baseMs + o * 1000 <= now).length);
  if (run.sent >= run.offsets.length) Object.assign(run, { running: false, clock: baseMs + run.offsets.at(-1) * 1000 });
}

function replayStatus() {
  advance();
  const run = s.run;
  const available = SCENARIOS.map((c) => c.scenario_id);
  if (!run) {
    return {
      scenario_id: null, running: false, sent: 0, total: 0, speed: 1, scenario_time: null, errors: [], stopping: false,
      paused: false, max_lag_s: 0, late_count: 0, clock_now: null, available,
    };
  }
  const clock = new Date(Math.min(clockOf(run), baseMs + run.offsets.at(-1) * 1000)).toISOString();
  return {
    scenario_id: run.id, running: run.running, sent: run.sent, total: run.offsets.length, speed: run.speed,
    scenario_time: run.sent ? new Date(baseMs + run.offsets[run.sent - 1] * 1000).toISOString() : null, errors: [],
    stopping: run.stopping, paused: run.paused, max_lag_s: 0.4, late_count: 0, clock_now: clock, available,
  };
}

/** @returns {[number, unknown]} */
function replayCommand(command, body, actor, log) {
  const run = s.run;
  if (command === "stop") {
    if (run?.running) {
      log("REPLAY:DUNG", { scenario: run.id });
      Object.assign(run, { clock: clockOf(run), anchor: Date.now(), stopping: s.slowStop, running: s.slowStop, paused: false });
    }
    return [200, replayStatus()];
  }
  if (!RAISE.includes(actor.role)) return [403, { detail: "Chỉ chỉ huy hoặc quản trị được điều khiển phát lại" }];
  advance();
  if (command === "start") {
    const chosen = SCENARIOS.find((c) => c.scenario_id === body.scenario);
    if (!chosen) return [404, { detail: "Không có kịch bản này; danh sách kịch bản có ở GET /api/replay" }];
    if (run?.stopping) return [409, { detail: "Lượt phát cũ chưa dừng xong, đang xử lý nốt một tin; thử lại sau vài giây" }];
    if (run?.running) return [409, { detail: "đang phát lại một kịch bản khác" }];
    if (run) {
      return [409, { detail: `Bàn trực đang có ${run.sent} sự vụ (${run.sent} tin) từ trước. Bấm “Làm mới dữ liệu demo” rồi phát lại, để tin của kịch bản không bị gộp vào sự vụ cũ.` }];
    }
    const offsets = chosen.offsets_s.slice(0, body.limit ?? undefined);
    s.run = { id: chosen.scenario_id, speed: body.speed, offsets, sent: 0, running: true, paused: false, stopping: false, clock: baseMs, anchor: Date.now(), pauses: 0, seeks: 0 };
    log("REPLAY:BAT_DAU", { scenario: chosen.scenario_id, speed: body.speed });
    return [200, replayStatus()];
  }
  if (!run?.running || run.stopping) return [409, { detail: "Không có lượt phát lại nào đang chạy" }];
  if (command === "pause" && !run.paused) {
    Object.assign(run, { clock: clockOf(run), paused: true, pauses: run.pauses + 1 });
    log("REPLAY:TAM_DUNG", { scenario: run.id });
  } else if (command === "resume" && run.paused) {
    Object.assign(run, { anchor: Date.now(), paused: false });
    log("REPLAY:CHAY_TIEP", { scenario: run.id });
  } else if (command === "seek") {
    const to = Date.parse(body.to);
    if (!Number.isFinite(to)) return [422, { detail: [{ loc: ["body", "to"], msg: "Input should be a valid datetime" }] }];
    if (to < clockOf(run)) return [409, { detail: "Không tua lùi được: giờ kịch bản đã qua mốc này" }];
    const before = run.sent;
    Object.assign(run, { clock: to, anchor: Date.now(), seeks: run.seeks + 1 });
    run.sent = run.offsets.filter((o) => baseMs + o * 1000 <= to).length;
    if (run.sent >= run.offsets.length) run.running = false;
    log("REPLAY:TUA", { scenario: run.id, to: body.to, injected: run.sent - before });
  }
  return [200, replayStatus()];
}

/* -------------------------------------------------------------- báo cáo sau diễn tập */
const times = (n, median_s, p90_s, unowned) => ({ n, median_s, p90_s, unowned, not_computable: 0 });
function drillReport() {
  const st = replayStatus();
  if (!st.scenario_id) return [404, { detail: "Chưa có buổi diễn tập nào để lập báo cáo" }];
  if (st.running) return [409, { detail: "Buổi đang phát. Hãy dừng phát hoặc đợi phát hết rồi mở báo cáo" }];
  return [200, {
    header_vi: "Số đo trong diễn tập, không phải hiệu quả ứng cứu thật. Không dùng cho thi đua hay kỷ luật.",
    notices_vi: [
      ...(st.sent < st.total ? ["Buổi chưa hoàn tất: dừng giữa chừng; không dùng để so trước và sau."] : []),
      "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả.",
    ],
    scenario_id: st.scenario_id,
    playback: { speed: st.speed, messages_sent: st.sent, messages_total: st.total, pauses: s.run.pauses, seeks: s.run.seeks },
    tto: {
      scenario_seconds: { by_priority: { P1: times(3, 95, 260.5, 1), P2: times(2, 600, 900, 0), P3: times(0, null, null, 2) }, other_level: times(0, null, null, 0) },
      operator_seconds: null,
    },
    under_triage: { label_p1: 4, system_on_arrival: 1, sent_to_person: 1, system_not_computable: 0, after_person: 0, after_person_no_owner: 0 },
    merge_errors: { wrong: { n: 0, by_system: 0, by_person: 0 }, missed: { n: 2, by_system: 2, by_person: 0, flagged: 1 } },
    corrections: { total: 3, by_kind: { DOI_MUC: 2, GOP: 1 }, kept_level: 1 },
    cases: [
      { no: 1, incident_id: "inc-mock-1", messages: ["KB1-m01"], label_level: "P1", final_level: "P1", owner: { kind_vi: "duyệt phương án", by: "chỉ huy" }, tto_scenario_s: 95, tto_operator_s: null, tto_not_computable_vi: null },
      { no: 2, incident_id: "inc-mock-2", messages: ["KB1-m02", "KB1-m05"], label_level: "P2", final_level: "CHO_NGUOI_DUYET", owner: null, tto_scenario_s: null, tto_operator_s: null, tto_not_computable_vi: null },
    ],
    warnings_vi: ["Mức trong nhãn chưa được người thứ hai rà."],
  }];
}

/* ------------------------------------------------------------------ chế độ vận hành */
const modeView = () => ({
  ...s.mode,
  mode_note: s.mode.simulated_outage ? "đang mô phỏng mất mạng (diễn tập)" : "",
  allowed: { ha: LOWER, nang: RAISE },
});

function setMode(next, actor, kind, reason, { emit, log }) {
  const from_mode = s.mode.mode;
  Object.assign(s.mode, {
    mode: next, changed_at: new Date().toISOString(), kind, reason, upgrade_suggested: false,
    changed_by: kind === "tu_dong" ? "system:mode-monitor" : `human:${actor.id}:${actor.role}`,
  });
  log("MODE:DOI", { from_mode, to_mode: next, kind, reason });
  emit("mode.changed", { mode: next, from_mode, changed_at: s.mode.changed_at });
}

function simulateOutage(on, ctx) {
  if (on === s.mode.simulated_outage) return;
  clearTimeout(s.outageTimer);
  s.mode.simulated_outage = on;
  ctx.log("MODE:MO_PHONG", { on });
  const state = s; // phiên lúc bấm: đã reset thì hẹn giờ cũ không đụng phiên mới
  state.outageTimer = setTimeout(() => {
    if (state !== s) return;
    if (on && s.mode.mode !== "OFFLINE") {
      setMode("OFFLINE", null, "tu_dong", "3 lần dò kết nối lỗi liên tiếp (mô phỏng diễn tập)", ctx);
    } else if (!on && s.mode.kind === "tu_dong") {
      s.mode.upgrade_suggested = true;
      ctx.emit("mode.suggestion", { upgrade_suggested: true, mode: s.mode.mode });
    }
  }, s.probeTicks * 500);
}

/* ------------------------------------------------------------------ cần người xem */
/** Mô hình "hỏng" thì tin mới (sau hai sự vụ dựng sẵn) vào hàng; tin nhắc "Phú Thứ" là tin tự mâu thuẫn. */
function needsReview(incidents) {
  if (s.modelBroken) {
    for (const inc of incidents.values()) {
      if (/^inc-mock-[12]$/.test(inc.incident_id) || s.reviews.has(inc.incident_id)) continue;
      const reason = /Phú Thứ/.test(inc.rationale_vi) ? "sai_nghia" : "sai_cau_truc";
      s.reviews.set(inc.incident_id, { item_id: `nr-${inc.incident_id}`, reason, created_at: new Date().toISOString() });
    }
  }
  return [...s.reviews]
    .map(([id, item]) => {
      const inc = incidents.get(id);
      return {
        ...item, msg_id: `msg-${id}`, incident_id: id, ticket_code: inc.ticket_code, attempts: 2, priority_at_flag: null, status: "mo",
        reason_vi: item.reason === "sai_nghia" ? "Mô hình trả kết quả tự mâu thuẫn 3 lần; đã dùng bộ quy tắc" : "Mô hình trả sai cấu trúc 3 lần; đã dùng bộ quy tắc",
        text_redacted: inc.rationale_vi.replace("Tin tổng hợp: ", "").replace(/0\d{6,9}/g, "[số đã che]"),
      };
    })
    .reverse();
}

/* ------------------------------------------------------------------------ định tuyến */
async function readJson(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
}

/** Đầu chuỗi: băm của mọi bản ghi, đổi khi thêm một dòng, như chuỗi thật (không phải thuật toán của chuỗi thật). */
const headOf = (rows) => createHash("sha256").update(JSON.stringify(rows)).digest("hex");

/** @returns {Promise<boolean>} đã trả lời hay chưa. Gọi trước các đường chung của server.mjs vì có đường ghi đè. */
export async function handleVanHanh(req, res, url, { emit, incidents, ledger }, json) {
  const path = url.pathname;
  const actor = actorOf(req);
  const at = () => new Date().toISOString();
  const log = (action, payload = {}, incident_id = null) =>
    ledger.push({
      seq: ledger.length + 1, at: at(), actor_kind: actor.id ? "human" : "system", actor_id: actor.id || "mode-monitor", action, incident_id, payload,
      ruleset_version: "mock", model_version: null, prev_hash: "0".repeat(64), hash: headOf([ledger.length, action, payload]),
    });
  const send = (status, body, extra) => (json(res, status, body, extra), true);
  const file = (type, name, text) => {
    res.writeHead(200, { "Content-Type": type, "Content-Disposition": `attachment; filename="${name}"`, "Access-Control-Allow-Origin": "*" });
    res.end(text);
    return true;
  };

  if (req.method === "GET") {
    if (path === "/api/replay") return send(200, replayStatus());
    if (path === "/api/replay/scenarios") return send(200, SCENARIOS);
    if (path === "/api/mode") return send(200, modeView());
    if (path === "/api/ledger/verify") return send(200, { valid: true, entries: ledger.length, head: headOf(ledger) });
    if (path === "/api/ledger/export") {
      if (!RAISE.includes(actor.role)) return send(403, { detail: "Chỉ chỉ huy hoặc quản trị được xuất nhật ký" });
      const head = headOf(ledger);
      const summary = { kind: "summary", entries: ledger.length, head, to_seq: ledger.length ? ledger.length - 1 : null, audience: "noi_bo" };
      const text = [summary, ...ledger].map((r) => `${JSON.stringify(r)}\n`).join("");
      s.exported = head;
      log("EXPORT", { entries: summary.entries });
      return file("application/x-ndjson", `nhat-ky-${head.slice(0, 12)}.jsonl`, text);
    }
    if (path === "/api/ledger/anchor") {
      const ok = url.searchParams.get("hash") === s.exported;
      return send(200, { seq: Number(url.searchParams.get("seq")), hash: s.exported ?? "", status: ok ? "ok" : "mismatch", message_vi: ok ? "nhật ký khớp neo" : "nhật ký không khớp neo" });
    }
    if (path === "/api/outbox") return send(200, s.outbox.messages);
    if (path === "/api/outbox/delivery") {
      const counts = {};
      for (const it of s.outbox.items) counts[it.status] = (counts[it.status] ?? 0) + 1;
      return send(200, { counts, items: s.outbox.items });
    }
    if (path === "/api/needs-review") {
      if (!LOWER.includes(actor.role)) return send(403, { detail: "Vai này không xem được hàng cần người xem" });
      return send(200, needsReview(incidents));
    }
    if (path.startsWith("/api/drill/reports/latest")) {
      if (!RAISE.includes(actor.role)) return send(403, { detail: "Chỉ chỉ huy hoặc quản trị được xem báo cáo sau diễn tập" });
      const [status, body] = drillReport();
      if (status !== 200 || !path.endsWith(".md")) return send(status, body);
      return file("text/markdown; charset=utf-8", `bao-cao-dien-tap-${body.scenario_id}.md`, `# DIỄN TẬP: báo cáo sau buổi\n\n**${body.header_vi}**\n`);
    }
    return false;
  }

  const replay = path.match(/^\/api\/replay\/(start|pause|resume|seek|stop)$/);
  if (replay) return send(...replayCommand(replay[1], await readJson(req), actor, log));
  if (path === "/api/mode") {
    const body = await readJson(req);
    const lowering = MODES.indexOf(body.to_mode) > MODES.indexOf(body.from_mode);
    if (!(lowering ? LOWER : RAISE).includes(actor.role)) return send(403, { detail: "Vai này không được đổi chế độ" });
    if (body.from_mode !== s.mode.mode) return send(409, { detail: `Chế độ hiện tại là ${s.mode.mode}` });
    setMode(body.to_mode, actor, "tay", body.reason, { emit, log });
    return send(200, modeView());
  }
  if (path === "/api/mode/simulate-outage") {
    if (!RAISE.includes(actor.role)) return send(403, { detail: "Chỉ chỉ huy hoặc quản trị được mô phỏng mất mạng" });
    simulateOutage((await readJson(req)).on === true, { emit, log });
    return send(200, modeView());
  }
  const rerun = path.match(/^\/api\/needs-review\/nr-(.+)\/rerun$/);
  if (rerun) {
    const id = decodeURIComponent(rerun[1]);
    if (!s.reviews.has(id)) return send(404, { detail: "Không có mục này trong hàng" });
    log("NEEDS_REVIEW:CHAY_LAI", {}, id);
    if (!s.modelBroken) s.reviews.delete(id);
    return send(200, { item_id: `nr-${id}`, status: "da_chay_lai", new_item_id: s.modelBroken ? `nr-${id}` : null, incident_id: id });
  }
  if (path === "/__mock/van-hanh") {
    const body = await readJson(req);
    if (body.slowStop === false && s.run?.stopping) Object.assign(s.run, { running: false, stopping: false });
    for (const key of ["slowStop", "modelBroken", "outbox", "probeTicks"]) if (key in body) s[key] = body[key];
    return send(200, { ok: true });
  }
  return false;
}
