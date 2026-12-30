import assert from "node:assert/strict";
import { test } from "node:test";

const { activeCardFor, cardChangesVi, cardPositionVi, canRevealContact, contactUntil, channelWarningVi } =
  await import("@/lib/api/queries-field");

const incident = { incident_id: "inc-1", state: "ASSIGNED", assigned_team_id: "doi-1" };
const card = { incident_id: "inc-1", team_id: "doi-1", card_id: "card-a", status: "hieu_luc", has_contact: true };
const session = { user_id: "an", role: "doi_truong", team_id: "doi-1", expires_at: "2027-01-07T02:00:00Z" };
const now = Date.parse("2027-01-07T01:30:00Z");

test("chỉ lấy thẻ hiệu lực của đúng sự vụ và đội chính, kể cả khi vừa giao lại", () => {
  const other = [
    { ...card, card_id: "card-b", team_id: "doi-2" },
    { ...card, card_id: "card-c", incident_id: "inc-2" },
    { ...card, card_id: "card-d", status: "thu_hoi" },
  ];
  assert.equal(activeCardFor(other, incident), undefined);
  assert.equal(activeCardFor([...other, card], incident), card);
  assert.equal(activeCardFor([card], { ...incident, state: "EN_ROUTE" }), card);
  assert.equal(activeCardFor([card], { ...incident, state: "RESOLVED" }), undefined);
  assert.equal(activeCardFor([card], { ...incident, assigned_team_id: "doi-2" }), undefined);
});

test("gộp vĩ độ và kinh độ thành một thay đổi, không đưa tên trường kỹ thuật lên thẻ", () => {
  assert.equal(cardChangesVi({ changed_fields: ["lat", "lon", "plus_code", "people_count", "vulnerable"] }),
    "tọa độ, Plus Code, số người, nhóm dễ tổn thương");
  assert.equal(cardChangesVi({ changed_fields: ["address_new", "address_old", "place_note_vi", "hazards"] }),
    "địa chỉ mới, địa chỉ cũ, lưu ý vị trí, nguy hiểm");
  assert.equal(cardChangesVi({ changed_fields: ["other"] }), "");
  assert.equal(cardChangesVi({}), "");
});

test("hiện rõ tọa độ thiếu và không bỏ số 0", () => {
  assert.equal(cardPositionVi({ lat: null, lon: null }), "chưa có tọa độ");
  assert.equal(cardPositionVi({ lat: 12, lon: null }), "chưa có tọa độ");
  assert.equal(cardPositionVi({ lat: 0, lon: 109.1 }), "0.00000, 109.10000");
});

test("kênh chưa báo kết quả khác với gửi thất bại", () => {
  assert.match(channelWarningVi({ channel_delivered: false }), /Đội chưa nhận qua kênh nhắn tin/);
  for (const channel_delivered of [null, undefined, true]) {
    assert.equal(channelWarningVi({ channel_delivered }), "");
  }
});

test("chỉ đội trưởng đăng nhập đúng đội mới được yêu cầu xem số trên thẻ có liên lạc", () => {
  assert.equal(canRevealContact(card, session, now), true);
  for (const actor of [undefined, { ...session, role: "truc_xa" }, { ...session, team_id: "doi-2" },
    { ...session, expires_at: "2027-01-07T01:30:00Z" }, { ...session, expires_at: "" }]) {
    assert.equal(canRevealContact(card, actor, now), false);
  }
  assert.equal(canRevealContact({ ...card, status: "thu_hoi" }, session, now), false);
  assert.equal(canRevealContact({ ...card, has_contact: false }, session, now), false);
});

test("ẩn số khi thẻ hoặc phiên không còn hợp lệ và lấy hạn ngắn hơn", () => {
  const contact = { card_id: "card-a", valid_until: "2027-01-07T01:35:00Z" };
  assert.equal(contactUntil(card, session, contact, now), Date.parse("2027-01-07T01:35:00Z"));
  assert.equal(contactUntil(card, session, { ...contact, valid_until: "2027-01-07T02:01:00Z" }, now),
    Date.parse("2027-01-07T02:00:00Z"));
  assert.equal(contactUntil(card, session, { ...contact, card_id: "card-b" }, now), null);
  assert.equal(contactUntil(card, session, { ...contact, valid_until: "bad" }, now), null);
  assert.equal(contactUntil(card, session, contact, Date.parse("2027-01-07T01:35:00Z")), null);
});
