// Theo dõi lệnh đã giao (F01 T058, F29 AC-F29-15, F23 T028) và thẻ trên màn Đội (F15). Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { CARD_NOT_REACHED, CARD_NOT_REACHED_BY_DESK, blockedReports, drawClosureHref, silenceVi, watchRows } from "@/lib/order-watch";
import { changedVi, contactAccess, reasonForTeam, withdrawnCards } from "@/lib/task-card";

const inc = (id, over = {}) => ({ incident_id: id, state: "ASSIGNED", assigned_team_id: "doi-1", ...over });
const card = (id, over = {}) => ({
  card_id: `card-${id}`,
  incident_id: id,
  team_id: "doi-1",
  status: "hieu_luc",
  revoked_reason: null,
  lat: 12.9,
  lon: 109.2,
  updated_at: "2026-12-30T08:00:00+07:00",
  ...over,
});
const notReached = (id, over = {}) => card(id, { status: "thu_hoi", revoked_reason: CARD_NOT_REACHED, ...over });
const closure = (over = {}, ring = [[109.19, 12.89], [109.21, 12.89], [109.21, 12.91], [109.19, 12.89]]) => ({
  properties: { kind: "nguoi_ve", captured_at: "2026-12-30T08:05:00+07:00", ...over },
  geometry: { coordinates: [ring] },
});

describe("lệnh đã giao", () => {
  test("lệnh cần gọi đội đứng trước, sự vụ không có lệnh và không vướng gì thì không hiện", () => {
    const silence = { team_id: "doi-1", stage: "chua_nhan" };
    const rows = watchRows(
      [inc("yen"), inc("im", { team_silence: silence }), inc("cho", { state: "TRIAGED", assigned_team_id: null })],
      [card("yen"), card("im")],
    );
    assert.deepEqual(rows.map((r) => r.incident.incident_id), ["im", "yen"]);
    assert.deepEqual(rows[0].toCall, ["doi-1"]);
    assert.deepEqual(rows[1].toCall, []);
  });

  test("đội chưa nhận qua kênh nhắn tin cũng đứng trước", () => {
    const rows = watchRows([inc("a"), inc("b")], [card("a", { channel_delivered: true }), card("b", { channel_delivered: false })]);
    assert.deepEqual(rows.map((r) => r.incident.incident_id), ["b", "a"]);
  });

  test("vừa thu hồi: sự vụ về hàng chờ vẫn hiện, đội phải gọi là đội cũ", () => {
    const [row] = watchRows([inc("a", { state: "TRIAGED", assigned_team_id: null, teams_held_off: ["doi-9"] })], []);
    assert.equal(row.running, false);
    assert.deepEqual(row.toCall, ["doi-9"]);
  });

  test("sự vụ đã đóng thì thôi theo dõi", () => {
    assert.deepEqual(watchRows([inc("a", { state: "RESOLVED", late_report_count: 2 })], []), []);
  });

  test("thẻ của đội cũ không được coi là thẻ của lệnh mới", () => {
    const [row] = watchRows([inc("a", { assigned_team_id: "doi-2" })], [card("a", { channel_delivered: false })]);
    assert.equal(row.card, null);
  });

  test("đọc thẻ của đội bị lỗi: lệnh đó đứng trước và được đánh dấu, không im lặng", () => {
    const rows = watchRows([inc("yen"), inc("loi", { assigned_team_id: "doi-2" })], [card("yen")], ["doi-2"]);
    assert.deepEqual(rows.map((r) => [r.incident.incident_id, r.unread]), [["loi", true], ["yen", false]]);
  });

  test("câu im lặng nói số phút theo giờ máy chủ và nói rõ đã nhận hay chưa", () => {
    const since = { silent_since: "2026-12-30T08:00:00+07:00", raised_at: "2026-12-30T08:10:00+07:00" };
    const now = "2026-12-30T08:12:00+07:00";
    assert.equal(silenceVi({ ...since, stage: "chua_nhan" }, now), "Đội im lặng 12 phút, chưa bấm Nhận.");
    assert.equal(silenceVi({ ...since, stage: "dang_lam" }, now), "Đội im lặng 12 phút kể từ tin gần nhất.");
  });
});

describe("gợi ý vẽ vùng chặn khi đội báo không tiếp cận được (F23 T028)", () => {
  const waiting = [inc("a", { state: "TRIAGED", assigned_team_id: null })];

  test("lý do thu hồi thẻ khớp nguyên văn máy chủ", () => {
    const center = readFileSync(new URL("../../backend/src/cuunan/service/center.py", import.meta.url), "utf8");
    assert.ok(center.includes(`CARD_NOT_REACHED_VI = "${CARD_NOT_REACHED}"`));
  });

  test("gợi ý lần báo mới nhất của sự vụ còn mở, kèm lối mở bản đồ đúng chỗ", () => {
    const cards = [notReached("a"), notReached("a", { card_id: "moi", updated_at: "2026-12-30T09:00:00+07:00", lat: 13 })];
    const [hint, ...rest] = blockedReports(cards, waiting, []);
    assert.equal(rest.length, 0);
    assert.equal(hint.card_id, "moi");
    assert.equal(drawClosureHref(hint), "/?ve=chan&lat=13&lng=109.2");
    assert.equal(drawClosureHref({ lat: null, lon: null }), "/?ve=chan");
  });

  test("thu hồi vì lý do khác, sự vụ đã đóng hoặc đội khác đang tới thì không gợi ý", () => {
    assert.deepEqual(blockedReports([notReached("a", { revoked_reason: "chỉ huy thu hồi lệnh" })], waiting, []), []);
    assert.deepEqual(blockedReports([notReached("a")], [inc("a", { state: "RESOLVED" })], []), []);
    assert.deepEqual(blockedReports([notReached("a")], [inc("a", { state: "EN_ROUTE" })], []), []);
  });

  test("chỉ thôi gợi ý khi người đã vẽ vùng chặn quanh đó sau lần báo", () => {
    const shown = (c) => blockedReports([notReached("a")], waiting, [c]).length;
    assert.equal(shown(closure()), 0);
    assert.equal(shown(closure({ kind: "ngap_luu_san" })), 1, "vùng ngập lưu sẵn không phải người vẽ");
    assert.equal(shown(closure({ captured_at: "2026-12-30T07:00:00+07:00" })), 1, "vẽ trước lần báo");
    assert.equal(shown(closure({}, [[108, 12], [108.1, 12], [108.1, 12.1], [108, 12]])), 1, "vẽ ở chỗ khác");
  });
});

describe("thẻ trên màn Đội (F15)", () => {
  test("phần vừa đổi gọi bằng tên, vĩ độ và kinh độ là một", () => {
    assert.deepEqual(changedVi(["lat", "lon", "people_count"]), ["vị trí", "số người"]);
    assert.deepEqual(changedVi(["truong_moi"]), ["thông tin khác"]);
    assert.deepEqual(changedVi(undefined), []);
  });

  test("lý do xếp mức bỏ công thức điểm, giữ trọn câu giải thích", () => {
    const said = "P1 vì mắc kẹt trong khi nước chưa rút; người già khi nước đang lên.";
    assert.equal(reasonForTeam(`${said} U=80/100 (nguy hiểm tính mạng 1.00). C=0.35.`), said);
    assert.equal(reasonForTeam(said), said);
    assert.equal(reasonForTeam(null), "chưa có lý do xếp mức");
  });

  test("báo lệnh bị rút, không báo lại việc đội tự bấm xong", () => {
    const recalled = card("a", { status: "thu_hoi", revoked_reason: "chỉ huy thu hồi lệnh" });
    const done = card("b", { status: "thu_hoi", revoked_reason: "đã xong" });
    assert.deepEqual(withdrawnCards([recalled, done, notReached("c"), card("d")]), [recalled]);
    assert.deepEqual(withdrawnCards([card("a", { card_id: "lenh-moi" }), recalled]), [], "đã được giao lại đúng sự vụ đó");
  });

  test("chỉ huy bấm hộ đội mất liên lạc: đội vẫn được báo phải dừng, bàn trực vẫn được gợi ý vẽ vùng chặn", () => {
    const byDesk = notReached("a", { revoked_reason: CARD_NOT_REACHED_BY_DESK });
    assert.deepEqual(withdrawnCards([byDesk]), [byDesk]);
    assert.equal(blockedReports([byDesk], [inc("a", { state: "TRIAGED", assigned_team_id: null })], []).length, 1);
  });

  test("số người báo: bàn trực bấm xem, đội trưởng chưa đăng nhập gọi qua bàn trực", () => {
    assert.equal(contactAccess("chi_huy", { has_contact: true }, false), "xem");
    assert.equal(contactAccess("truc_xa", { has_contact: true }, false), "xem");
    assert.equal(contactAccess("doi_truong", { has_contact: true }, false), "qua_ban_truc");
    assert.equal(contactAccess("quan_tri", { has_contact: true }, false), "qua_ban_truc");
    assert.equal(contactAccess("chi_huy", { has_contact: false }, false), "khong_co_so");
  });

  test("số người báo: đội trưởng đăng nhập bằng tài khoản của đội thì bấm xem được, quản trị thì không", () => {
    assert.equal(contactAccess("doi_truong", { has_contact: true }, true), "xem");
    assert.equal(contactAccess("quan_tri", { has_contact: true }, true), "qua_ban_truc");
    assert.equal(contactAccess("doi_truong", { has_contact: false }, true), "khong_co_so");
  });
});
