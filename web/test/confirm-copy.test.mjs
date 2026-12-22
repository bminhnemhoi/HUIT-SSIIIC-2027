// Hộp xác nhận cho bốn việc có hậu quả (F41 T053): chữ tiêu đề, câu hậu quả, nút xác nhận, người chịu trách nhiệm,
// chữ đã nhập và khi nào cần mở hộp (hạ P1 có; P2 sang P3 không). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  capConfirmCopy,
  dispatchConfirmCopy,
  dispatchConfirmSnapshot,
  dispatchSnapshotValid,
  needsPriorityConfirm,
  priorityConfirmCopy,
  priorityConfirmSnapshot,
  prioritySnapshotValid,
  rejectConfirmSnapshot,
  rejectIncidentCopy,
  rejectSnapshotValid,
} from "../src/components/console/confirm-copy.ts";

const assignment = (incidentId, teamId) => ({ incident_id: incidentId, team_id: teamId, mode: "ca_no", eta_minutes: 15, route_ref: null });

describe("chữ hộp duyệt điều động", () => {
  const assignments = [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-2"), assignment("inc-c", "doi-3")];

  it("đếm nhiệm vụ được chọn và đội nhận lệnh, tính cả đội đã đổi", () => {
    const copy = dispatchConfirmCopy({
      assignments,
      approve: ["inc-a", "inc-b"],
      chosen: { "inc-b": "doi-4" },
      note: "Ưu tiên thôn 3",
      role: "chi_huy",
    });
    assert.equal(copy.title, "Giao 2 nhiệm vụ cho 2 đội?");
    assert.equal(copy.confirmLabel, "Giao 2 nhiệm vụ");
    assert.equal(copy.destructive, false);
    assert.equal(copy.owner, "Người chỉ huy");
    assert.deepEqual(copy.entered, [{ label: "Ghi chú", value: "Ưu tiên thôn 3" }]);
    assert.match(copy.consequence, /2 sự vụ chuyển sang Đã giao đội/);
    assert.match(copy.consequence, /1 lệnh bỏ chọn quay về hàng chờ/);
  });

  it("đổi đội sang đội đã có lệnh khác thì chỉ đếm đội một lần; đổi sang đội mới thì tính thêm đội đó", () => {
    const same = dispatchConfirmCopy({
      assignments,
      approve: ["inc-a", "inc-b"],
      chosen: { "inc-b": "doi-1" },
      role: "chi_huy",
    });
    assert.equal(same.title, "Giao 2 nhiệm vụ cho 1 đội?");
    const swapped = dispatchConfirmCopy({
      assignments,
      approve: ["inc-a", "inc-b"],
      chosen: { "inc-a": "doi-9", "inc-b": "doi-8" },
      role: "chi_huy",
    });
    assert.equal(swapped.title, "Giao 2 nhiệm vụ cho 2 đội?");
  });

  it("tính cả đội hỗ trợ của sự vụ được tách", () => {
    const copy = dispatchConfirmCopy({
      assignments: [assignment("inc-a", "doi-1")],
      support: [assignment("inc-a", "doi-5"), assignment("inc-a", "doi-6")],
      approve: ["inc-a"],
      chosen: {},
      role: "chi_huy",
    });
    assert.equal(copy.title, "Giao 1 nhiệm vụ cho 3 đội?");
  });

  it("không chọn lệnh nào: nói rõ các sự vụ quay về hàng chờ, nút trả về hàng chờ", () => {
    const copy = dispatchConfirmCopy({ assignments, approve: [], chosen: {}, role: "chi_huy" });
    assert.equal(copy.title, "Trả 3 sự vụ về hàng chờ?");
    assert.equal(copy.confirmLabel, "Trả về hàng chờ");
    assert.match(copy.consequence, /3 sự vụ trong phương án quay về hàng chờ/);
  });

  it("duyệt hết thì không nhắc lệnh bỏ chọn; không ghi chú thì không hiện dòng đã nhập", () => {
    const copy = dispatchConfirmCopy({ assignments, approve: ["inc-a", "inc-b", "inc-c"], chosen: {}, role: "chi_huy" });
    assert.equal(copy.title, "Giao 3 nhiệm vụ cho 3 đội?");
    assert.equal(copy.confirmLabel, "Giao 3 nhiệm vụ");
    assert.deepEqual(copy.entered, []);
    assert.doesNotMatch(copy.consequence, /bỏ chọn/);
    assert.match(copy.consequence, /thẻ nhiệm vụ/);
    assert.match(copy.consequence, /hộp thư đi/);
  });

  it("nút xác nhận là động từ + kết quả, không dùng OK hay Có", () => {
    const copy = dispatchConfirmCopy({ assignments, approve: ["inc-a"], chosen: {}, role: "chi_huy" });
    assert.doesNotMatch(copy.confirmLabel, /^(OK|Có|Xác nhận)$/i);
    assert.doesNotMatch(copy.title, /^(OK|Có)$/i);
  });
});

describe("chốt nội dung hộp duyệt điều động khi dữ liệu tự làm mới", () => {
  const plan = { plan_id: "p1", assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-2")] };
  const snap = dispatchConfirmSnapshot(plan, ["inc-b", "inc-a"], { "inc-b": "doi-4" }, "  ghi chú  ");
  const live = (over = {}) => ({
    planId: "p1",
    status: "DE_XUAT",
    assignments: plan.assignments,
    stateOf: () => "PROPOSED",
    locked: false,
    ...over,
  });

  it("chốt đúng lệnh theo thứ tự phương án, đổi đội và ghi chú đã cắt khoảng trắng", () => {
    assert.deepEqual(snap, {
      planId: "p1",
      approve: ["inc-a", "inc-b"],
      note: "ghi chú",
      swaps: { "inc-b": "doi-4" },
      planKey: JSON.stringify([[["inc-a", "doi-1"], ["inc-b", "doi-2"]], []]),
    });
  });

  it("còn đúng thì gửi được", () => {
    assert.equal(dispatchSnapshotValid(snap, live()), true);
  });

  it("phương án hoặc lệnh đổi, không còn chờ duyệt, sự vụ rời trạng thái chờ điều đội, nút bị khóa: đóng hộp, không gửi", () => {
    assert.equal(dispatchSnapshotValid(snap, live({ planId: "p2" })), false);
    assert.equal(dispatchSnapshotValid(snap, live({ status: "DA_DUYET" })), false);
    assert.equal(dispatchSnapshotValid(snap, live({ assignments: [assignment("inc-a", "doi-1")] })), false);
    assert.equal(dispatchSnapshotValid(snap, live({ assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-9")] })), false);
    assert.equal(dispatchSnapshotValid(snap, live({ stateOf: () => "ASSIGNED" })), false);
    assert.equal(dispatchSnapshotValid(snap, live({ locked: true })), false);
  });

  it("chưa tải được trạng thái sự vụ thì chưa biết, không đóng hộp", () => {
    assert.equal(dispatchSnapshotValid(snap, live({ stateOf: () => undefined })), true);
  });
});

describe("khi nào cần hộp: hạ P1 có, P2 sang P3 không", () => {
  it("chỉ hạ từ P1 xuống P2 hoặc P3 mới cần hộp", () => {
    assert.equal(needsPriorityConfirm("P1", "P2"), true);
    assert.equal(needsPriorityConfirm("P1", "P3"), true);
    assert.equal(needsPriorityConfirm("P1", "P1"), false);
    assert.equal(needsPriorityConfirm("P2", "P3"), false);
    assert.equal(needsPriorityConfirm("P3", "P1"), false);
    assert.equal(needsPriorityConfirm("P2", "P1"), false);
    assert.equal(needsPriorityConfirm(null, "P2"), false);
    assert.equal(needsPriorityConfirm("CHO_NGUOI_DUYET", "P1"), false);
    assert.equal(needsPriorityConfirm("P1", ""), false);
  });
});

describe("chữ hộp hạ mức P1", () => {
  it("tiêu đề và nút là động từ + kết quả, nút đỏ, hiện lý do đã nhập và người chịu trách nhiệm", () => {
    const copy = priorityConfirmCopy({ from: "P1", to: "P2", reason: "  Đã gọi lại xác nhận  ", role: "truc_xa" });
    assert.equal(copy.title, "Hạ mức P1 xuống P2?");
    assert.equal(copy.confirmLabel, "Hạ mức xuống P2");
    assert.equal(copy.destructive, true);
    assert.equal(copy.owner, "Cán bộ trực xã");
    assert.deepEqual(copy.entered, [{ label: "Lý do", value: "Đã gọi lại xác nhận" }]);
    assert.match(copy.consequence, /nhật ký/);
    assert.match(copy.consequence, /P1/);
  });

  it("xuống P3 cũng nêu đúng mức mới; qua thẻ Duyệt thì nói rõ rời hàng chờ duyệt", () => {
    const copy = priorityConfirmCopy({ from: "P1", to: "P3", reason: "Tin trùng", role: "chi_huy", viaReview: true });
    assert.equal(copy.title, "Hạ mức P1 xuống P3?");
    assert.equal(copy.confirmLabel, "Hạ mức xuống P3");
    assert.equal(copy.owner, "Người chỉ huy");
    assert.match(copy.consequence, /rời hàng chờ duyệt/);
  });

  it("không hạ P1 thì không có hộp", () => {
    assert.equal(priorityConfirmCopy({ from: "P2", to: "P3", reason: "Trùng tin", role: "chi_huy" }), null);
    assert.equal(priorityConfirmCopy({ from: "P2", to: "P1", reason: "Có người kẹt", role: "chi_huy" }), null);
  });
});

describe("chốt nội dung hộp hạ P1", () => {
  const detail = { incident_id: "inc-a", priority: "P1", state: "TRIAGED", pending_review: false };
  const snap = priorityConfirmSnapshot({ incidentId: "inc-a", from: "P1", to: "P2", reason: "  lý do  " });
  const reviewSnap = priorityConfirmSnapshot({
    incidentId: "inc-a",
    from: "P1",
    to: "P2",
    reason: "lý do",
    viaReview: true,
  });

  it("chốt mức mới và lý do đã cắt khoảng trắng", () => {
    assert.deepEqual(snap, { incidentId: "inc-a", to: "P2", reason: "lý do", viaReview: false });
    assert.equal(reviewSnap.viaReview, true);
  });

  it("sự vụ đổi mức hoặc đổi mã thì đóng hộp, không gửi", () => {
    assert.equal(prioritySnapshotValid(snap, detail), true);
    assert.equal(prioritySnapshotValid(snap, { ...detail, priority: "P2" }), false);
    assert.equal(prioritySnapshotValid(snap, { ...detail, incident_id: "inc-b" }), false);
  });

  it("qua thẻ Duyệt: phải còn chờ duyệt", () => {
    assert.equal(prioritySnapshotValid(reviewSnap, { ...detail, state: "REVIEW", pending_review: true }), true);
    assert.equal(prioritySnapshotValid(reviewSnap, { ...detail, state: "REVIEW", pending_review: false }), false);
    assert.equal(prioritySnapshotValid(reviewSnap, detail), false);
  });
});

describe("chữ hộp bác bỏ sự vụ", () => {
  it("tiêu đề nêu mã phiếu, nút đỏ, hiện lý do đã nhập và người chịu trách nhiệm", () => {
    const copy = rejectIncidentCopy({ ticketCode: "AB12CD", reason: "  Tin mâu thuẫn  ", role: "chi_huy" });
    assert.equal(copy.title, "Bác bỏ sự vụ AB12CD?");
    assert.equal(copy.confirmLabel, "Bác bỏ sự vụ");
    assert.equal(copy.destructive, true);
    assert.equal(copy.owner, "Người chỉ huy");
    assert.deepEqual(copy.entered, [{ label: "Lý do", value: "Tin mâu thuẫn" }]);
    assert.match(copy.consequence, /Đã bác bỏ/);
    assert.match(copy.consequence, /mở lại/);
  });

  it("không có mã phiếu thì dùng mã sự vụ; không có lý do thì không hiện dòng lý do", () => {
    const copy = rejectIncidentCopy({ ticketCode: null, incidentId: "inc-9", reason: "", role: "truc_xa" });
    assert.equal(copy.title, "Bác bỏ sự vụ inc-9?");
    assert.deepEqual(copy.entered, []);
    assert.equal(copy.owner, "Cán bộ trực xã");
  });
});

describe("chốt nội dung hộp bác bỏ", () => {
  const detail = { incident_id: "inc-a", ticket_code: "AB12CD", state: "REVIEW", pending_review: true };
  const snap = rejectConfirmSnapshot({ incidentId: "inc-a", ticketCode: "AB12CD", reason: "  lý do " });

  it("chốt mã sự vụ, mã phiếu và lý do", () => {
    assert.deepEqual(snap, { incidentId: "inc-a", ticketCode: "AB12CD", reason: "lý do" });
  });

  it("còn đúng thì gửi được; rời hàng chờ duyệt hoặc đổi mã phiếu thì đóng hộp", () => {
    assert.equal(rejectSnapshotValid(snap, detail), true);
    assert.equal(rejectSnapshotValid(snap, { ...detail, state: "TRIAGED" }), false);
    assert.equal(rejectSnapshotValid(snap, { ...detail, pending_review: false }), false);
    assert.equal(rejectSnapshotValid(snap, { ...detail, ticket_code: "ZZ99ZZ" }), false);
    assert.equal(rejectSnapshotValid(snap, { ...detail, incident_id: "inc-b" }), false);
  });
});

describe("chữ hộp tải bản tin CAP 1.2", () => {
  it("tiêu đề và nút đúng tên, không phải việc phá hủy, có người chịu trách nhiệm", () => {
    const copy = capConfirmCopy({ role: "chi_huy" });
    assert.equal(copy.title, "Tải bản tin CAP 1.2?");
    assert.equal(copy.confirmLabel, "Tải bản tin CAP 1.2");
    assert.equal(copy.destructive, false);
    assert.equal(copy.owner, "Người chỉ huy");
    assert.deepEqual(copy.entered, []);
    assert.match(copy.consequence, /báo cáo đã duyệt gần nhất/);
    assert.match(copy.consequence, /nhật ký/);
    assert.match(copy.consequence, /chưa có báo cáo được duyệt thì không có tệp nào/);
  });

  it("cán bộ trực thử tải cũng thấy tên vai đúng", () => {
    assert.equal(capConfirmCopy({ role: "truc_xa" }).owner, "Cán bộ trực xã");
  });
});
