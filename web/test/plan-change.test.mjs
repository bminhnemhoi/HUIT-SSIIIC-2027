// F14 (`seen_version`): nói đúng phần nào của phương án đã đổi từ lúc người chỉ huy mở xem, và không gửi quyết định cũ.
// Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { dispatchConfirmSnapshot, dispatchSnapshotValid } from "@/components/console/confirm-copy";
import { fillFacts, openingFacts, planChanges, planFacts, rememberSeen, seenBefore } from "@/lib/plan-change";

const incident = (over = {}) => ({
  state: "PROPOSED",
  people_count: 4,
  location: { lat: 12.9, lon: 109.2, ...over.location },
  ...over,
  ...(over.location ? { location: { lat: 12.9, lon: 109.2, ...over.location } } : {}),
});
const plan = (over = {}) => ({
  plan_id: "p1",
  version: "v1",
  status: "DE_XUAT",
  closures_changed: false,
  assignments: [
    { incident_id: "a", team_id: "doi-1" },
    { incident_id: "b", team_id: "doi-2" },
  ],
  ...over,
});
const facts = (p, incidents) => planFacts(p, (id) => incidents[id]);
const texts = (before, after) => planChanges(before, after).map((c) => [c.incidentId, c.text]);

describe("phần nào của phương án vừa đổi", () => {
  const seen = facts(plan(), { a: incident(), b: incident() });

  test("không gì đổi thì không báo gì", () => {
    assert.deepEqual(texts(seen, facts(plan(), { a: incident(), b: incident() })), []);
  });

  test("số người đổi, kể cả từ hoặc về chưa rõ", () => {
    assert.deepEqual(texts(seen, facts(plan(), { a: incident({ people_count: 9 }), b: incident() })), [
      ["a", "số người 4 thành 9"],
    ]);
    assert.deepEqual(texts(seen, facts(plan(), { a: incident(), b: incident({ people_count: 0 }) })), [
      ["b", "số người 4 thành chưa rõ"],
    ]);
  });

  test("vị trí dời, mất, hoặc vừa có", () => {
    const moved = facts(plan(), { a: incident({ location: { lat: 12.903 } }), b: incident() });
    assert.deepEqual(texts(seen, moved), [["a", "vị trí dời khoảng 332 m"]]);
    const lost = facts(plan(), { a: incident({ location: { lat: null, lon: null } }), b: incident() });
    assert.deepEqual(texts(seen, lost), [["a", "không còn vị trí trên bản đồ"]]);
    assert.deepEqual(texts(lost, seen), [["a", "vừa có vị trí trên bản đồ"]]);
  });

  test("sự vụ rời phương án nói bằng tên trạng thái, không in mã", () => {
    const [[id, text]] = texts(seen, facts(plan(), { a: incident(), b: incident({ state: "REVIEW" }) }));
    assert.equal(id, "b");
    assert.equal(text, "sự vụ đã chuyển sang “Chờ người duyệt”");
  });

  test("sự vụ vừa được giao là phương án đã duyệt ở máy khác, không phải phần cần xem lại", () => {
    assert.deepEqual(texts(seen, facts(plan(), { a: incident({ state: "ASSIGNED" }), b: incident() })), []);
  });

  test("lớp chặn đường đổi là thay đổi chung, đứng đầu", () => {
    const after = facts(plan({ closures_changed: true }), { a: incident({ people_count: 5 }), b: incident() });
    assert.deepEqual(planChanges(seen, after).map((c) => c.incidentId), [null, "a"]);
  });

  test("sự vụ tải xong sau lúc mở phương án là bổ sung, không phải thay đổi", () => {
    const early = facts(plan(), { a: incident() });
    const now = facts(plan(), { a: incident(), b: incident() });
    assert.deepEqual(texts(early, now), []);
    const filled = fillFacts(early, now);
    assert.deepEqual(texts(filled, facts(plan(), { a: incident(), b: incident({ people_count: 6 }) })), [
      ["b", "số người 4 thành 6"],
    ]);
    assert.equal(fillFacts(filled, now), filled, "không thiếu gì thì trả đúng đối tượng cũ, không vẽ lại vô ích");
  });

  test("vừa bấm đề xuất, danh sách sự vụ còn trạng thái cũ: tới sau là bổ sung, không phải phương án bị đổi", () => {
    const early = facts(plan(), { a: incident({ state: "TRIAGED", people_count: 3 }), b: incident() });
    const now = facts(plan(), { a: incident(), b: incident() });
    const filled = fillFacts(early, now);
    assert.deepEqual(texts(filled, now), []);
    assert.deepEqual(texts(filled, facts(plan(), { a: incident({ state: "TRIAGED" }), b: incident() })), [
      ["a", "sự vụ đã chuyển sang “Đã xếp mức”"],
    ]);
  });
});

describe("phương án đổi trước khi người chỉ huy mở xem", () => {
  const people = [
    { incident_id: "a", team_id: "doi-1", people_total: 4 },
    { incident_id: "b", team_id: "doi-2", people_total: 4 },
  ];
  const opened = (over, incidents = { a: incident(), b: incident() }) => {
    const p = plan({ assignments: people, proposed_version: "v1", ...over });
    const now = facts(p, incidents);
    return planChanges(openingFacts(p, now), now).map((c) => [c.incidentId, c.text]);
  };

  test("chưa gì đổi, hoặc máy chủ cũ không gửi phiên bản lúc lập: không báo gì", () => {
    assert.deepEqual(opened({}), []);
    assert.deepEqual(opened({ version: "v2", proposed_version: undefined, moved_m: { a: 900 } }), []);
  });

  test("vị trí dời khi người chỉ huy ở trang khác: báo đúng số mét của máy chủ", () => {
    assert.deepEqual(opened({ version: "v2", moved_m: { a: 1240 } }), [["a", "vị trí dời khoảng 1,2 km"]]);
    assert.deepEqual(opened({ version: "v2", moved_m: { a: null } }), [["a", "không còn vị trí trên bản đồ"]]);
  });

  test("số người và trạng thái so với lúc lập phương án", () => {
    assert.deepEqual(opened({ version: "v2" }, { a: incident({ people_count: 9 }), b: incident({ state: "REVIEW" }) }), [
      ["a", "số người 4 thành 9"],
      ["b", "sự vụ đã chuyển sang “Chờ người duyệt”"],
    ]);
  });

  test("lớp chặn đổi hai lần: lần sau vẫn được báo dù lần trước đã xem", () => {
    const [once, twice] = ["lop-2", "lop-3"].map((closures_now) =>
      facts(plan({ closures_changed: true, closures_now }), { a: incident(), b: incident() }),
    );
    assert.deepEqual(planChanges(once, once), []);
    assert.deepEqual(planChanges(once, twice).map((c) => c.incidentId), [null]);
  });

  test("đã bấm xem lại thì nhớ theo từng người, người khác vẫn phải tự xem", () => {
    const now = facts(plan({ version: "v2" }), { a: incident() });
    rememberSeen("p-nho", "chi-huy-1", now);
    assert.equal(seenBefore("p-nho", "chi-huy-1"), now);
    assert.equal(seenBefore("p-nho", "chi-huy-2"), undefined);
    assert.equal(seenBefore("p-khac", "chi-huy-1"), undefined);
  });
});

describe("hộp duyệt gửi đúng phiên bản đã xem", () => {
  const snap = dispatchConfirmSnapshot(plan(), ["a", "b"], {}, "");
  const live = (version) => ({ planId: "p1", status: "DE_XUAT", assignments: plan().assignments, version });

  test("chốt phiên bản lúc mở hộp", () => assert.equal(snap.seenVersion, "v1"));

  test("phương án có phiên bản khác thì hộp hết đúng, không gửi", () => {
    assert.equal(dispatchSnapshotValid(snap, live("v1")), true);
    assert.equal(dispatchSnapshotValid(snap, live("v2")), false);
  });

  test("máy chủ cũ không gửi phiên bản thì vẫn duyệt được như trước", () => {
    const old = dispatchConfirmSnapshot(plan({ version: undefined }), ["a"], {}, "");
    assert.equal("seenVersion" in old, false);
    assert.equal(dispatchSnapshotValid(old, live(undefined)), true);
  });
});
