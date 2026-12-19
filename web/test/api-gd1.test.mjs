// Lớp gọi API GĐ1 của F12/F13: đường dẫn, method, thân, header danh tính và cách nói lỗi.
// Thay fetch bằng bản giả để kiểm mà không cần backend. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { ApiError } from "@/lib/api/client";
import {
  AUTOMATION_RESUME_ROLES,
  AUTOMATION_STOP_ROLES,
  BLIND_MODE_ROLES,
  BLIND_ROLES,
  DISAGREEMENT_ROLES,
  ESCALATION_ROLES,
  FIELD_EDIT_ROLES,
  HANDOVER_ROLES,
  HOUSEHOLD_ROLES,
  assessBlind,
  editIncidentFields,
  escalateIncident,
  fetchAutomation,
  fetchBlindMode,
  fetchCommunes,
  fetchDisagreement,
  fetchHandoverCard,
  fetchHouseholdCoverage,
  fetchHouseholdReview,
  finalizeBlind,
  recordHandover,
  requestHouseholdCheck,
  resolveEscalated,
  resumeAutomation,
  returnIncidentToQueue,
  setBlindMode,
  stopAutomation,
} from "@/lib/api/gd1";
import { API_BASE } from "@/lib/config";

const TRUC_XA = { actorId: "truc-xa-demo", role: "truc_xa" };
const CHI_HUY = { actorId: "chi-huy-demo", role: "chi_huy" };
const DETAIL = { incident_id: "inc-1", state: "TRIAGED" };

let calls = [];

function json(status, body) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

function installFetch(queue) {
  globalThis.fetch = async (url, init) => {
    calls.push({
      url: String(url),
      method: init?.method ?? "GET",
      headers: { ...init?.headers },
      body: init?.body,
    });
    const next = queue.shift();
    if (!next) throw new Error(`không có trả lời giả cho ${url}`);
    return next();
  };
}

// `pnpm test` chạy mọi tệp trong MỘT tiến trình (`--test-isolation=none`), nên không dùng beforeEach/afterEach:
// chúng đua với tệp khác đang thay `globalThis.fetch`. Mỗi lần `push` cài lại bản giả ngay trước lời gọi (cùng một
// nhịp đồng bộ), và xóa `calls` khi hàng đợi bắt đầu một ca mới.
const replies = {
  push(...items) {
    if (this.queue.length === 0) calls = [];
    this.queue.push(...items);
    installFetch(this.queue);
  },
  queue: [],
};

describe("đọc danh mục xã", () => {
  test("q rỗng thì gọi không có ?q=", async () => {
    replies.push(() => json(200, []));
    assert.deepEqual(await fetchCommunes(""), []);
    assert.equal(calls[0].url, `${API_BASE}/api/reference/communes`);
    assert.equal(calls[0].method, "GET");
  });

  test("q có dấu được mã hóa đúng", async () => {
    replies.push(() => json(200, [{ commune_code: "22276", name: "Xã Hòa Thịnh", province: "Tỉnh Đắk Lắk", old_names: ["Hòa Thịnh"] }]));
    const rows = await fetchCommunes("hòa thịnh");
    assert.equal(rows[0].commune_code, "22276");
    assert.equal(calls[0].url, `${API_BASE}/api/reference/communes?q=h%C3%B2a%20th%E1%BB%8Bnh`);
  });

  test("q chỉ có khoảng trắng cũng bỏ tham số", async () => {
    replies.push(() => json(200, []));
    await fetchCommunes("   ");
    assert.equal(calls[0].url, `${API_BASE}/api/reference/communes`);
  });
});

describe("hàng rà soát hộ (cần danh tính)", () => {
  test("GET review kèm trang, cỡ trang và danh tính", async () => {
    replies.push(() => json(200, { rows: [], total: 0, computed_at: "2026-12-14T00:00:00Z" }));
    await fetchHouseholdReview(TRUC_XA, 2, 50);
    assert.equal(calls[0].url, `${API_BASE}/api/households/review?page=2&size=50`);
    assert.equal(calls[0].method, "GET");
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });

  test("GET coverage kèm danh tính", async () => {
    replies.push(() => json(200, { known: 1, in_flood: 4, ratio: 0.25 }));
    await fetchHouseholdCoverage(TRUC_XA);
    assert.equal(calls[0].url, `${API_BASE}/api/households/coverage`);
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });

  test("POST check-request gửi ghi chú và danh tính", async () => {
    replies.push(() => json(200, { request_id: "kt-1", household_id: "S1-HH-0001", created: true }));
    const r = await requestHouseholdCheck(TRUC_XA, "S1-HH-0001", "kiểm tra hộ");
    assert.equal(r.created, true);
    assert.equal(calls[0].url, `${API_BASE}/api/households/S1-HH-0001/check-request`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { note: "kiểm tra hộ" });
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
  });
});

describe("tự động hóa", () => {
  test("GET /api/automation không gửi danh tính", async () => {
    replies.push(() => json(200, { state: "DANG_CHAY", since: null, changed_by_role: null }));
    const s = await fetchAutomation();
    assert.equal(s.state, "DANG_CHAY");
    assert.equal(calls[0].url, `${API_BASE}/api/automation`);
    assert.equal(calls[0].headers["X-Actor-Id"], undefined);
  });

  test("POST stop kèm lý do và danh tính trực xã", async () => {
    replies.push(() => json(200, { state: "DA_DUNG" }));
    await stopAutomation(TRUC_XA, "rà soát thủ công");
    assert.equal(calls[0].url, `${API_BASE}/api/automation/stop`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { reason: "rà soát thủ công" });
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });

  test("POST resume kèm lý do và danh tính chỉ huy", async () => {
    replies.push(() => json(200, { state: "DANG_CHAY" }));
    await resumeAutomation(CHI_HUY, "đã rà soát xong");
    assert.equal(calls[0].url, `${API_BASE}/api/automation/resume`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { reason: "đã rà soát xong" });
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
  });
});

describe("chế độ đánh giá độc lập", () => {
  test("GET /api/blind-assessment/mode không gửi danh tính", async () => {
    replies.push(() => json(200, { on: true, since: null, changed_by_role: null, source: "cau_hinh" }));
    const s = await fetchBlindMode();
    assert.equal(s.on, true);
    assert.equal(s.source, "cau_hinh");
    assert.equal(calls[0].url, `${API_BASE}/api/blind-assessment/mode`);
    assert.equal(calls[0].method, "GET");
    assert.equal(calls[0].headers["X-Actor-Id"], undefined);
  });

  test("POST mode gửi {on, reason} và danh tính chỉ huy", async () => {
    replies.push(() =>
      json(200, { on: true, since: "2026-12-15T01:00:00Z", changed_by_role: "chi_huy", source: "cong_tac" }),
    );
    const s = await setBlindMode(CHI_HUY, true, "thử chế độ");
    assert.equal(s.source, "cong_tac");
    assert.equal(calls[0].url, `${API_BASE}/api/blind-assessment/mode`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { on: true, reason: "thử chế độ" });
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
  });
});

describe("sửa trường và đánh giá độc lập", () => {
  test("PATCH fields đúng method, thân và danh tính", async () => {
    replies.push(() => json(200, DETAIL));
    const body = { people_count: 5, vulnerable: ["nguoi_gia"], hazards: ["nuoc_dang"], reason: "bổ sung" };
    await editIncidentFields(TRUC_XA, "inc-1", body);
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc-1/fields`);
    assert.equal(calls[0].method, "PATCH");
    assert.deepEqual(JSON.parse(calls[0].body), body);
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });

  test("POST blind-assessment gửi mức", async () => {
    replies.push(() => json(200, DETAIL));
    await assessBlind(TRUC_XA, "inc-1", "P1");
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc-1/blind-assessment`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { priority: "P1" });
  });

  test("POST blind-assessment/final gửi keep và lý do", async () => {
    replies.push(() => json(200, DETAIL));
    await finalizeBlind(TRUC_XA, "inc-1", { keep: "own", reason: "" });
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc-1/blind-assessment/final`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { keep: "own", reason: "" });
  });

  test("GET stats/disagreement kèm danh tính chỉ huy", async () => {
    replies.push(() => json(200, { n: 0, agree: 0, rate: null }));
    await fetchDisagreement(CHI_HUY);
    assert.equal(calls[0].url, `${API_BASE}/api/stats/disagreement`);
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
  });
});

describe("chuyển giao", () => {
  test("GET thẻ chuyển giao kèm danh tính", async () => {
    replies.push(() => json(200, { incident_id: "inc-1", target: null }));
    const card = await fetchHandoverCard(TRUC_XA, "inc-1");
    assert.equal(card.target, null);
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc-1/handover`);
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
  });

  test("POST handover gửi nơi nhận và ghi chú", async () => {
    replies.push(() => json(200, { incident_id: "inc-1", target: "114" }));
    await recordHandover(TRUC_XA, "inc-1", { target: "114", note: "đã gọi" });
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc-1/handover`);
    assert.equal(calls[0].method, "POST");
    assert.deepEqual(JSON.parse(calls[0].body), { target: "114", note: "đã gọi" });
  });
});

describe("leo thang", () => {
  test("POST escalate, return-to-queue, resolve đúng đường dẫn và lý do", async () => {
    for (const [fn, suffix] of [
      [escalateIncident, "escalate"],
      [returnIncidentToQueue, "return-to-queue"],
      [resolveEscalated, "resolve"],
    ]) {
      replies.push(() => json(200, DETAIL));
      await fn(CHI_HUY, "inc-1", "lý do");
      const call = calls.at(-1);
      assert.equal(call.url, `${API_BASE}/api/incidents/inc-1/${suffix}`);
      assert.equal(call.method, "POST");
      assert.deepEqual(JSON.parse(call.body), { reason: "lý do" });
      assert.equal(call.headers["X-Actor-Id"], "chi-huy-demo");
    }
  });
});

describe("mã hóa khóa đường dẫn", () => {
  test("id có ký tự đặc biệt được encodeURIComponent", async () => {
    replies.push(() => json(200, DETAIL));
    await escalateIncident(CHI_HUY, "inc/1 x?y#z", "lý do");
    assert.equal(calls[0].url, `${API_BASE}/api/incidents/inc%2F1%20x%3Fy%23z/escalate`);
  });

  test("mã hộ có ký tự đặc biệt được mã hóa", async () => {
    replies.push(() => json(200, { created: true }));
    await requestHouseholdCheck(TRUC_XA, "HH 1/2", "");
    assert.equal(calls[0].url, `${API_BASE}/api/households/HH%201%2F2/check-request`);
  });
});

describe("cách nói lỗi", () => {
  test("403 lá chắn chính sách có rules ra ApiError.isPolicy", async () => {
    replies.push(() =>
      json(403, {
        detail: "POL-024: Chỉ người chỉ huy được bật lại tự động hóa",
        verdict: "CHAN",
        rules: ["POL-024: Chỉ người chỉ huy được bật lại tự động hóa"],
      }),
    );
    const err = await resumeAutomation(TRUC_XA, "x").catch((e) => e);
    assert.ok(err instanceof ApiError);
    assert.equal(err.status, 403);
    assert.equal(err.isPolicy, true);
    assert.deepEqual(err.rules, ["POL-024: Chỉ người chỉ huy được bật lại tự động hóa"]);
  });

  test("403 thiếu vai giữ detail, isPolicy là false", async () => {
    replies.push(() => json(403, { detail: "Cần vai Cán bộ trực xã hoặc Người chỉ huy để xem hàng rà soát hộ", op: "household.view" }));
    const err = await fetchHouseholdCoverage({ actorId: "doi-truong-demo", role: "doi_truong" }).catch((e) => e);
    assert.ok(err instanceof ApiError);
    assert.equal(err.isPolicy, false);
    assert.match(err.detail, /Cần vai/);
  });

  test("409 giữ nguyên detail của backend", async () => {
    replies.push(() => json(409, { detail: "không có trường nào thay đổi" }));
    const err = await editIncidentFields(TRUC_XA, "inc-1", { reason: "thử" }).catch((e) => e);
    assert.ok(err instanceof ApiError);
    assert.equal(err.status, 409);
    assert.equal(err.detail, "không có trường nào thay đổi");
  });
});

describe("bảng vai khớp auth/permissions.py", () => {
  test("dừng tự động hóa cho trực xã và chỉ huy", () => {
    assert.deepEqual([...AUTOMATION_STOP_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });
  test("bật lại tự động hóa chỉ chỉ huy (POL-024)", () => {
    assert.deepEqual([...AUTOMATION_RESUME_ROLES], ["chi_huy"]);
  });
  test("hàng rà soát hộ cho trực xã và chỉ huy", () => {
    assert.deepEqual([...HOUSEHOLD_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });
  test("chuyển giao cho trực xã và chỉ huy", () => {
    assert.deepEqual([...HANDOVER_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });
  test("sửa trường cho trực xã và chỉ huy", () => {
    assert.deepEqual([...FIELD_EDIT_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });
  test("đánh giá độc lập cho trực xã và chỉ huy", () => {
    assert.deepEqual([...BLIND_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });
  test("bật/tắt chế độ đánh giá độc lập chỉ chỉ huy", () => {
    assert.deepEqual([...BLIND_MODE_ROLES], ["chi_huy"]);
  });
  test("thống kê bất đồng cho chỉ huy và quản trị", () => {
    assert.deepEqual([...DISAGREEMENT_ROLES].sort(), ["chi_huy", "quan_tri"]);
  });
  test("leo thang và trả hàng chờ chỉ chỉ huy", () => {
    assert.deepEqual([...ESCALATION_ROLES], ["chi_huy"]);
  });
});
