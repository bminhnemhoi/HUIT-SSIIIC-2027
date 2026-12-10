// Phương án điều động không có lệnh (hợp đồng C7): backend lưu thẳng ở KHONG_CO_LENH, không cần ai duyệt và không
// duyệt được (409). Web xếp nó vào lịch sử, không bao giờ vào danh sách chờ duyệt, không có nút phê duyệt hay từ chối,
// và vẫn nêu các sự vụ chưa có đội cùng lời cảnh báo P1. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import {
  PLAN_STATUS_VI,
  canDecide,
  noOrderSummaryVi,
  planP1Alerts,
  planStatus,
  planStatusVi,
  splitPlans,
} from "@/lib/plans";

const ORDER = { incident_id: "inc-9", team_id: "doi-01", mode: "ca_no", eta_minutes: 20, route_ref: null };

function plan(id, over = {}) {
  return {
    plan_id: id,
    solver: "vroom",
    solver_version: "1.14",
    objective: "thoi_gian_co_trong_so_uu_tien",
    closures_snapshot: "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)",
    assignments: [ORDER],
    unassigned: [],
    status: "DE_XUAT",
    approver_id: null,
    created_at: "2026-12-10T08:00:00Z",
    ...over,
  };
}

const NO_ORDERS = { status: "KHONG_CO_LENH", assignments: [], solver: "greedy", solver_version: "none" };

describe("nhãn trạng thái phương án", () => {
  test("không có lệnh: lý do theo đúng phương án, không lúc nào cũng đổ cho thiếu đội", () => {
    const reason = (over) => planStatusVi(plan("a", { ...NO_ORDERS, ...over })).text;
    assert.equal(reason({ unassigned: ["x"] }), "Không có lệnh: không còn đội sẵn sàng phù hợp");
    assert.equal(reason({ unassigned: ["x"], held_for_review: ["h"] }), "Không có lệnh: không còn đội sẵn sàng phù hợp");
    assert.equal(reason({ held_for_review: ["h"] }), "Không có lệnh: P1 còn chờ người trực xem lại");
    assert.equal(reason({}), "Không có lệnh: không có sự vụ nào đang chờ đội");
    assert.equal(planStatusVi(plan("a", NO_ORDERS)).tone, "quiet");
    assert.doesNotMatch(PLAN_STATUS_VI.KHONG_CO_LENH.text, /đội/);
  });

  test("phương án còn lệnh giữ nhãn theo trạng thái", () => {
    assert.deepEqual(planStatusVi(plan("a")), PLAN_STATUS_VI.DE_XUAT);
    assert.deepEqual(planStatusVi(plan("a", { status: "DA_DUYET", approver_id: "chi-huy-demo" })), PLAN_STATUS_VI.DA_DUYET);
  });

  test("bốn trạng thái đều có nhãn tiếng Việt, không lộ mã", () => {
    for (const s of ["DE_XUAT", "DA_DUYET", "TU_CHOI", "KHONG_CO_LENH"]) {
      assert.ok(PLAN_STATUS_VI[s]?.text, s);
      assert.doesNotMatch(PLAN_STATUS_VI[s].text, /_/, s);
    }
  });

  test("backend chưa có C7 để phương án 0 lệnh ở DE_XUAT mãi: web coi là không có lệnh", () => {
    assert.equal(planStatus(plan("a", { assignments: [] })), "KHONG_CO_LENH");
    assert.equal(planStatus(plan("a")), "DE_XUAT");
    assert.equal(planStatus(plan("a", NO_ORDERS)), "KHONG_CO_LENH");
    assert.equal(planStatus(plan("a", { status: "DA_DUYET", approver_id: "chi-huy-demo" })), "DA_DUYET");
  });
});

describe("chỉ phương án còn lệnh chờ duyệt mới có nút quyết", () => {
  test("phương án đề xuất có lệnh thì quyết được", () => {
    assert.equal(canDecide(plan("a")), true);
  });

  test("không có lệnh, đã duyệt hay đã từ chối thì không có nút", () => {
    assert.equal(canDecide(plan("a", NO_ORDERS)), false);
    assert.equal(canDecide(plan("a", { assignments: [] })), false);
    assert.equal(canDecide(plan("a", { status: "DA_DUYET", approver_id: "chi-huy-demo" })), false);
    assert.equal(canDecide(plan("a", { status: "TU_CHOI", approver_id: "chi-huy-demo" })), false);
  });
});

describe("danh sách chờ duyệt và lịch sử", () => {
  test("phương án không có lệnh vào lịch sử, không bao giờ vào danh sách chờ duyệt", () => {
    const { pending, history } = splitPlans([plan("rong", NO_ORDERS), plan("co-lenh")]);
    assert.deepEqual(
      pending.map((p) => p.plan_id),
      ["co-lenh"],
    );
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["rong"],
    );
  });

  test("phương án 0 lệnh cũ (DE_XUAT) cũng vào lịch sử, không đẩy phương án mới xuống", () => {
    const { pending, history } = splitPlans([
      plan("cu-rong", { assignments: [], created_at: "2026-12-10T08:00:00Z" }),
      plan("moi", { created_at: "2026-12-10T08:05:00Z" }),
    ]);
    assert.deepEqual(
      pending.map((p) => p.plan_id),
      ["moi"],
    );
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["cu-rong"],
    );
  });

  test("hai danh sách đều xếp mới nhất trước", () => {
    const { pending, history } = splitPlans([
      plan("p1", { created_at: "2026-12-10T08:00:00Z" }),
      plan("h1", { ...NO_ORDERS, created_at: "2026-12-10T08:01:00Z" }),
      plan("p2", { created_at: "2026-12-10T08:02:00Z" }),
      plan("h2", { status: "DA_DUYET", approver_id: "chi-huy-demo", created_at: "2026-12-10T08:03:00Z" }),
    ]);
    assert.deepEqual(
      pending.map((p) => p.plan_id),
      ["p2", "p1"],
    );
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["h2", "h1"],
    );
  });

  // Backend trả phương án theo thứ tự lập (cũ trước). Sau một lượt phát lại, đồng hồ kịch bản dừng ở tin cuối nên mọi
  // phương án lập sau đó trùng `created_at`: phải xếp phương án lập sau lên trước, không giữ thứ tự cũ trước.
  const AT = "2025-11-21T06:00:00+07:00";

  test("trùng giờ lập: phương án không có lệnh lập sau đứng trên phương án đã duyệt và là phương án gần nhất", () => {
    const { pending, history, latest } = splitPlans([
      plan("da-duyet", { status: "DA_DUYET", approver_id: "chi-huy-demo", created_at: AT }),
      plan("khong-lenh", { ...NO_ORDERS, unassigned: ["x"], created_at: AT }),
    ]);
    assert.deepEqual(pending, []);
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["khong-lenh", "da-duyet"],
    );
    assert.equal(latest?.plan_id, "khong-lenh");
    assert.equal(planStatus(latest), "KHONG_CO_LENH");
  });

  test("trùng giờ lập trong cả hai danh sách: lập sau đứng trước, theo thứ tự backend trả", () => {
    const { pending, history } = splitPlans([
      plan("p1", { created_at: AT }),
      plan("h1", { ...NO_ORDERS, created_at: AT }),
      plan("p2", { created_at: AT }),
      plan("h2", { status: "TU_CHOI", approver_id: "chi-huy-demo", created_at: AT }),
      plan("p3", { created_at: AT }),
    ]);
    assert.deepEqual(
      pending.map((p) => p.plan_id),
      ["p3", "p2", "p1"],
    );
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["h2", "h1"],
    );
  });

  test("giờ lập khác nhau vẫn quyết trước thứ tự backend, kể cả khi ghi khác dạng", () => {
    const { history, latest } = splitPlans([
      plan("moi", { ...NO_ORDERS, created_at: "2025-11-21T06:05:00.250000+07:00" }),
      plan("cu", { ...NO_ORDERS, created_at: "2025-11-21T06:00:00+07:00" }),
      plan("giua", { ...NO_ORDERS, created_at: "2025-11-20T23:02:00Z" }),
    ]);
    assert.deepEqual(
      history.map((p) => p.plan_id),
      ["moi", "giua", "cu"],
    );
    assert.equal(latest?.plan_id, "moi");
  });

  test("phương án gần nhất xét cả hai danh sách; trùng giờ thì lấy phương án backend trả sau", () => {
    const pendingLast = splitPlans([plan("rong", { ...NO_ORDERS, created_at: AT }), plan("cho", { created_at: AT })]);
    assert.equal(pendingLast.latest?.plan_id, "cho");
    const emptyLast = splitPlans([plan("cho", { created_at: AT }), plan("rong", { ...NO_ORDERS, created_at: AT })]);
    assert.equal(emptyLast.latest?.plan_id, "rong");
    assert.equal(splitPlans([]).latest, null);
  });

  test("không đổi mảng gốc", () => {
    const plans = [plan("b", { created_at: "2026-12-10T08:00:00Z" }), plan("a", { created_at: "2026-12-10T09:00:00Z" })];
    splitPlans(plans);
    assert.deepEqual(
      plans.map((p) => p.plan_id),
      ["b", "a"],
    );
  });
});

describe("cảnh báo P1 của một phương án", () => {
  // Mức và trạng thái HIỆN TẠI của sự vụ (phương án chỉ lưu mã sự vụ)
  const incidents = {
    a: { priority: "P1", state: "ESCALATED" },
    b: { priority: "P2", state: "TRIAGED" },
    c: { priority: "P1", state: "TRIAGED" },
    h: { priority: "P1", state: "REVIEW" },
  };
  const incidentOf = (id) => incidents[id];

  test("P1 chưa có đội: một khối, nêu đủ mã, nói việc đề nghị cấp trên làm ngoài hệ thống", () => {
    const alerts = planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: ["a", "b", "c"] }), incidentOf);
    assert.equal(alerts.length, 1);
    assert.equal(alerts[0].kind, "P1_KHONG_DU_DOI");
    assert.equal(alerts[0].title, "P1 chưa có đội phù hợp");
    assert.deepEqual(alerts[0].incidentIds, ["a", "c"]);
    assert.match(alerts[0].text, /hàng chờ/);
    assert.match(alerts[0].text, /ngoài hệ thống/);
  });

  test("P1 chờ người trực xem lại (đội được giữ) có khối riêng", () => {
    const alerts = planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: [], held_for_review: ["h"] }), incidentOf);
    assert.deepEqual(
      alerts.map((a) => [a.kind, a.title, a.incidentIds]),
      [["P1_CHO_DUYET", "P1 chờ người trực xem lại", ["h"]]],
    );
    assert.match(alerts[0].text, /đề xuất lại/);
  });

  test("không có P1 nào thì không có cảnh báo; backend cũ thiếu held_for_review vẫn chạy", () => {
    assert.deepEqual(planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: ["b"] }), incidentOf), []);
    assert.deepEqual(planP1Alerts(plan("x", NO_ORDERS), incidentOf), []);
  });

  test("sự vụ không còn trong hàng đợi (không rõ mức) thì không bị gán là P1", () => {
    assert.deepEqual(planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: ["mat"] }), incidentOf), []);
  });

  test("P1 đã có đội hoặc đã đóng sau lần đề xuất thì không còn cảnh báo thiếu đội", () => {
    const later = {
      d: { priority: "P1", state: "PROPOSED" },
      e: { priority: "P1", state: "ASSIGNED" },
      f: { priority: "P1", state: "EN_ROUTE" },
      g: { priority: "P1", state: "RESOLVED" },
      k: { priority: "P1", state: "REJECTED" },
      m: { priority: "P1", state: "BLOCKED" }, // đội không tới được: vẫn chưa có đội
    };
    const alerts = planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: ["d", "e", "f", "g", "k", "m"] }), (id) => later[id]);
    assert.deepEqual(
      alerts.map((a) => [a.kind, a.incidentIds]),
      [["P1_KHONG_DU_DOI", ["m"]]],
    );
  });

  test("P1 đã được xem lại (rời hàng chờ duyệt) thì không còn khối chờ xem lại", () => {
    const later = { h1: { priority: "P1", state: "TRIAGED" }, h2: { priority: "P1", state: "ASSIGNED" } };
    assert.deepEqual(planP1Alerts(plan("x", { ...NO_ORDERS, held_for_review: ["h1", "h2"] }), (id) => later[id]), []);
  });

  test("P1 chờ xem lại chưa rõ trạng thái (danh sách sự vụ chưa tải) thì vẫn nêu theo phương án", () => {
    const alerts = planP1Alerts(plan("x", { ...NO_ORDERS, held_for_review: ["chua-tai"] }), () => undefined);
    assert.deepEqual(
      alerts.map((a) => [a.kind, a.incidentIds]),
      [["P1_CHO_DUYET", ["chua-tai"]]],
    );
  });

  test("lời cảnh báo là tiếng Việt, không lộ mã", () => {
    const alerts = planP1Alerts(plan("x", { ...NO_ORDERS, unassigned: ["a"], held_for_review: ["h"] }), incidentOf);
    assert.equal(alerts.length, 2);
    for (const a of alerts) {
      assert.doesNotMatch(a.title + a.text, /[A-Z]{2,}_[A-Z]/, a.kind);
    }
  });
});

describe("tóm tắt phương án không có lệnh", () => {
  const priorityOf = (id) => ({ a: "P1", b: "P2" })[id];

  test("nêu số sự vụ chưa có đội và số P1 trong đó", () => {
    assert.equal(
      noOrderSummaryVi(plan("x", { ...NO_ORDERS, unassigned: ["a", "b"] }), priorityOf),
      "2 sự vụ chưa có đội phù hợp, trong đó 1 P1",
    );
    assert.equal(noOrderSummaryVi(plan("x", { ...NO_ORDERS, unassigned: ["b"] }), priorityOf), "1 sự vụ chưa có đội phù hợp");
  });

  test("nêu P1 đang chờ người trực xem lại", () => {
    assert.equal(
      noOrderSummaryVi(plan("x", { ...NO_ORDERS, unassigned: ["b"], held_for_review: ["h"] }), priorityOf),
      "1 sự vụ chưa có đội phù hợp · 1 P1 chờ người trực xem lại",
    );
  });

  test("không có sự vụ nào đủ điều kiện thì nói đúng như vậy, không đổ cho thiếu đội", () => {
    assert.equal(
      noOrderSummaryVi(plan("x", NO_ORDERS), priorityOf),
      "Lúc đề xuất không có sự vụ P1, P2 nào có vị trí dùng được đang chờ đội",
    );
  });
});
