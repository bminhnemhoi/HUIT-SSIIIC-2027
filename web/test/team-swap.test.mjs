// Đổi đội trước khi duyệt lệnh (F14 T022): danh sách đội chọn được, phần swaps gửi kèm quyết định và các lệnh trùng
// đội sau khi đổi. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { swapConflicts, swapOptions, swapsFor } from "../src/lib/plans.ts";

function team(id, status = "san_sang", capacity = 10) {
  return {
    team_id: id,
    name: `Đội ${id} (TỔNG HỢP)`,
    mode: "ca_no",
    capacity,
    skills: ["cuu_nan"],
    lat: 13.05,
    lon: 109.18,
    status,
    synthetic: true,
  };
}

function assignment(incidentId, teamId) {
  return { incident_id: incidentId, team_id: teamId, mode: "ca_no", eta_minutes: 15, route_ref: null };
}

describe("swapOptions: đội chỉ huy chọn được cho một lệnh", () => {
  const teams = [
    team("doi-1"), // đội đề xuất cho inc-a
    team("doi-2", "dang_lam_nhiem_vu"), // đội bận
    team("doi-3"), // đội sẵn sàng, tự do
    team("doi-4"), // đội hỗ trợ trong phương án này
    team("doi-5"), // đội bị phương án khác còn DE_XUAT giữ (lệnh chính)
    team("doi-6"), // đội bị phương án khác còn DE_XUAT giữ (đội hỗ trợ)
    team("doi-7"), // đội của phương án đã quyết: vẫn chọn được
  ];
  const plan = {
    plan_id: "plan-now",
    assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-3")],
    support_assignments: [assignment("inc-x", "doi-4")],
  };
  const otherPlans = [
    {
      plan_id: "plan-other",
      status: "DE_XUAT",
      assignments: [assignment("inc-z", "doi-5")],
      support_assignments: [assignment("inc-y", "doi-6")],
    },
    {
      plan_id: "plan-done",
      status: "DA_DUYET",
      assignments: [assignment("inc-w", "doi-7")],
      support_assignments: [],
    },
  ];

  it("đội đề xuất luôn đứng đầu; thêm đội sẵn sàng, bỏ đội bận, đội hỗ trợ và đội phương án khác giữ", () => {
    const ids = swapOptions(plan, "inc-a", teams, otherPlans).map((t) => t.team_id);
    assert.deepEqual(ids, ["doi-1", "doi-3", "doi-7"]);
  });

  it("đội đề xuất vẫn có mặt dù đang bận hay bị phương án khác giữ", () => {
    const busyPlan = {
      plan_id: "plan-now",
      assignments: [assignment("inc-a", "doi-2"), assignment("inc-b", "doi-5")],
      support_assignments: [],
    };
    assert.deepEqual(
      swapOptions(busyPlan, "inc-a", teams, otherPlans).map((t) => t.team_id),
      ["doi-2", "doi-1", "doi-3", "doi-4", "doi-7"],
    );
    assert.deepEqual(
      swapOptions(busyPlan, "inc-b", teams, otherPlans).map((t) => t.team_id),
      ["doi-5", "doi-1", "doi-3", "doi-4", "doi-7"],
    );
  });

  it("không có phương án khác thì vẫn bỏ đội bận và đội hỗ trợ", () => {
    const ids = swapOptions(plan, "inc-a", teams).map((t) => t.team_id);
    assert.deepEqual(ids, ["doi-1", "doi-3", "doi-5", "doi-6", "doi-7"]);
  });

  it("sự vụ không có trong phương án thì không có lựa chọn nào", () => {
    assert.deepEqual(swapOptions(plan, "inc-khac", teams, otherPlans), []);
  });
});

describe("swapsFor: phần gửi kèm quyết định", () => {
  const plan = {
    assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-2"), assignment("inc-c", "doi-3")],
  };

  it("chỉ gửi đổi cho lệnh được duyệt và khác đội đề xuất", () => {
    const chosen = { "inc-a": "doi-4", "inc-b": "doi-2", "inc-c": "doi-5" };
    assert.deepEqual(swapsFor(plan, new Set(["inc-a", "inc-b"]), chosen), { "inc-a": "doi-4" });
  });

  it("lệnh bỏ tick không gửi swap dù đã chọn đội khác", () => {
    const chosen = { "inc-a": "doi-4" };
    assert.deepEqual(swapsFor(plan, new Set(["inc-b"]), chosen), {});
    assert.deepEqual(swapsFor(plan, [], chosen), {}, "từ chối hết thì swaps rỗng");
  });

  it("chọn lại đúng đội đề xuất thì không gửi", () => {
    assert.deepEqual(swapsFor(plan, ["inc-a", "inc-b"], { "inc-a": "doi-1", "inc-b": "doi-2" }), {});
  });

  it("đội chọn cho sự vụ không có trong phương án bị bỏ qua", () => {
    assert.deepEqual(swapsFor(plan, ["inc-a"], { "inc-khac": "doi-9" }), {});
  });
});

describe("swapConflicts: lệnh được duyệt trùng đội sau khi đổi", () => {
  const plan = {
    assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-2"), assignment("inc-c", "doi-3")],
  };

  it("đổi chéo hai đội là hợp lệ", () => {
    const chosen = { "inc-a": "doi-2", "inc-b": "doi-1" };
    assert.deepEqual(swapConflicts(plan, new Set(["inc-a", "inc-b"]), chosen), []);
  });

  it("hai lệnh được duyệt cùng một đội thì báo cả hai lệnh", () => {
    const chosen = { "inc-a": "doi-2" };
    assert.deepEqual(swapConflicts(plan, new Set(["inc-a", "inc-b"]), chosen), ["inc-a", "inc-b"]);
  });

  it("đổi sang đội của lệnh khác không được duyệt thì không trùng", () => {
    const chosen = { "inc-a": "doi-2" };
    assert.deepEqual(swapConflicts(plan, new Set(["inc-a"]), chosen), []);
  });

  it("lệnh bỏ tick không được xét trùng", () => {
    const chosen = { "inc-a": "doi-3" };
    assert.deepEqual(swapConflicts(plan, new Set(["inc-b"]), chosen), []);
  });

  it("máy xếp một đội đi nhiều điểm, chưa đổi gì thì không trùng", () => {
    const multi = { assignments: [assignment("inc-a", "doi-1"), assignment("inc-b", "doi-1"), assignment("inc-c", "doi-2")] };
    const all = ["inc-a", "inc-b", "inc-c"];
    assert.deepEqual(swapConflicts(multi, all, {}), []);
    assert.deepEqual(swapConflicts(multi, all, { "inc-c": "doi-1" }), all);
    assert.deepEqual(swapConflicts(multi, all, { "inc-b": "doi-3" }), []);
  });

  it("ba lệnh vào cùng một đội thì báo cả ba", () => {
    const chosen = { "inc-a": "doi-3", "inc-b": "doi-3" };
    assert.deepEqual(swapConflicts(plan, ["inc-a", "inc-b", "inc-c"], chosen), ["inc-a", "inc-b", "inc-c"]);
  });
});
