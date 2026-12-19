// Hàng "Cần người xem" (F03 T023; contracts/needs-review-api.md): đường dẫn, method, danh tính của hai lời gọi
// API, bảng vai, và hàm sắp xếp "Chờ bạn đánh giá" (F13 T030, AC-F13-18) trong hàng đợi. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";

// `register-ts.mjs` chỉ đọc `.ts`; `queue.tsx` là JSX nên mượn `typescript` (đã có trong devDependencies) để dịch,
// cùng cách với `test/commune-filter.test.mjs`.
const require = createRequire(import.meta.url);
const ts = require("typescript");
const SRC = new URL("../src/", import.meta.url).href;
const hasFile = (url) => {
  try {
    readFileSync(fileURLToPath(url));
    return true;
  } catch {
    return false;
  }
};
registerHooks({
  resolve(specifier, context, nextResolve) {
    let base = null;
    if (specifier.startsWith("@/")) base = new URL(specifier.slice(2), SRC).href;
    else if (
      (specifier.startsWith("./") || specifier.startsWith("../")) &&
      context.parentURL?.startsWith("file:") &&
      context.parentURL.includes("/src/")
    ) {
      base = new URL(specifier, context.parentURL).href;
    }
    if (base) {
      for (const cand of [base, `${base}.ts`, `${base}.tsx`, `${base}/index.ts`, `${base}/index.tsx`]) {
        if (hasFile(cand)) {
          return { url: cand, format: cand.endsWith(".tsx") ? "module" : "module-typescript", shortCircuit: true };
        }
      }
    }
    return nextResolve(specifier, context);
  },
  load(url, context, nextLoad) {
    if (url.endsWith(".tsx")) {
      const file = fileURLToPath(url);
      const out = ts.transpileModule(readFileSync(file, "utf8"), {
        fileName: file,
        compilerOptions: {
          jsx: ts.JsxEmit.ReactJSX,
          module: ts.ModuleKind.ESNext,
          target: ts.ScriptTarget.ES2022,
          verbatimModuleSyntax: true,
        },
      });
      return { format: "module", source: out.outputText, shortCircuit: true };
    }
    return nextLoad(url, context);
  },
});

const { ApiError } = await import("@/lib/api/client");
const { qk } = await import("@/lib/api/keys");
const {
  NEEDS_REVIEW_READ_ROLES,
  NEEDS_REVIEW_RERUN_ROLES,
  fetchNeedsReview,
  rerunNeedsReview,
} = await import("@/lib/api/needs-review-queries");
const { sortBlindPendingFirst, manualOrder, hasLifeSign, isUnleveled } = await import("@/components/console/queue");
const { API_BASE } = await import("@/lib/config");

const TRUC_XA = { actorId: "truc-xa-demo", role: "truc_xa" };
const CHI_HUY = { actorId: "chi-huy-demo", role: "chi_huy" };

let calls = [];

function json(status, body) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

// `pnpm test` chạy mọi tệp trong MỘT tiến trình (`--test-isolation=none`): không dùng beforeEach/afterEach vì
// chúng đua với tệp khác đang thay `globalThis.fetch`. Cài bản giả ngay trước mỗi lời gọi, như `api-gd1.test.mjs`.
const replies = {
  push(...items) {
    if (this.queue.length === 0) calls = [];
    this.queue.push(...items);
    globalThis.fetch = async (url, init) => {
      calls.push({ url: String(url), method: init?.method ?? "GET", headers: { ...init?.headers }, body: init?.body });
      const next = this.queue.shift();
      if (!next) throw new Error(`không có trả lời giả cho ${url}`);
      return next();
    };
  },
  queue: [],
};

const ITEM = {
  item_id: "nr-1",
  msg_id: "msg-1",
  incident_id: "inc-1",
  ticket_code: "ABC123",
  reason: "sai_cau_truc",
  reason_vi: "Mô hình trả sai cấu trúc 3 lần; đã dùng bộ quy tắc",
  attempts: 2,
  priority_at_flag: "P2",
  status: "mo",
  created_at: "2026-12-19T08:00:00+07:00",
  text_redacted: "Cứu với, nhà ở thôn 2 [SĐT]",
};

describe("hàng Cần người xem — bảng vai (contracts/needs-review-api.md)", () => {
  test("xem được: cán bộ trực xã, người chỉ huy, quản trị", () => {
    assert.deepEqual([...NEEDS_REVIEW_READ_ROLES].sort(), ["chi_huy", "quan_tri", "truc_xa"]);
  });

  test("chạy lại: chỉ cán bộ trực xã và người chỉ huy (quản trị không có nút)", () => {
    assert.deepEqual([...NEEDS_REVIEW_RERUN_ROLES].sort(), ["chi_huy", "truc_xa"]);
  });

  test("khóa truy vấn riêng, không trùng khóa của hàng hộ", () => {
    assert.deepEqual(qk.needsReview, ["needs-review"]);
    assert.notDeepEqual(qk.needsReview, qk.householdReview);
  });
});

describe("gọi API hàng Cần người xem", () => {
  test("GET /api/needs-review kèm danh tính", async () => {
    replies.push(() => json(200, [ITEM]));
    const rows = await fetchNeedsReview(TRUC_XA);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, `${API_BASE}/api/needs-review`);
    assert.equal(calls[0].method, "GET");
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
    assert.equal(rows[0].item_id, "nr-1");
    assert.equal(rows[0].reason_vi, ITEM.reason_vi);
  });

  test("POST /api/needs-review/{item_id}/rerun kèm danh tính và mã hóa mã mục", async () => {
    replies.push(() => json(200, { item_id: "nr/1", status: "da_chay_lai", new_item_id: null, incident_id: "inc-1" }));
    const res = await rerunNeedsReview(CHI_HUY, "nr/1");
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, `${API_BASE}/api/needs-review/nr%2F1/rerun`);
    assert.equal(calls[0].method, "POST");
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
    assert.equal(res.status, "da_chay_lai");
    assert.equal(res.new_item_id, null);
  });

  test("chạy lại vẫn hỏng thì trả new_item_id để giao diện báo tin còn trong hàng", async () => {
    replies.push(() => json(200, { item_id: "nr-1", status: "da_chay_lai", new_item_id: "nr-2", incident_id: "inc-1" }));
    const res = await rerunNeedsReview(TRUC_XA, "nr-1");
    assert.equal(res.new_item_id, "nr-2");
  });

  test("409 khi đang dừng tự động hóa: lỗi chính sách giữ nguyên câu tiếng Việt của máy chủ", async () => {
    replies.push(() =>
      json(409, { detail: "Đang dừng tự động hóa: không gọi mô hình, chưa chạy lại được." }),
    );
    await assert.rejects(
      () => rerunNeedsReview(TRUC_XA, "nr-1"),
      (err) =>
        err instanceof ApiError &&
        err.status === 409 &&
        err.detail === "Đang dừng tự động hóa: không gọi mô hình, chưa chạy lại được.",
    );
  });
});

describe("sortBlindPendingFirst — nhóm Chờ bạn đánh giá (F13 AC-F13-18)", () => {
  const row = (id, over = {}) => ({ incident_id: id, priority: "P2", state: "TRIAGED", ...over });

  test("không có sự vụ nào blind_pending thì thứ tự giống hệt hiện nay", () => {
    const rows = [row("a", { priority: "P1" }), row("b", { priority: "P3" }), row("c", { priority: null })];
    const out = sortBlindPendingFirst(rows);
    assert.deepEqual(out.map((r) => r.incident_id), ["a", "b", "c"]);
    assert.equal(out, rows, "không có gì để đổi thì trả lại đúng mảng cũ");
  });

  test("blind_pending đứng đầu, giữ nguyên thứ tự tương đối của cả hai nhóm", () => {
    const rows = [
      row("p1", { priority: "P1" }),
      row("wait-1", { priority: null, blind_pending: true }),
      row("p2", { priority: "P2" }),
      row("wait-2", { priority: null, blind_pending: true }),
      row("p3", { priority: "P3", blind_pending: false }),
      row("wait-3", { priority: null, blind_pending: true }),
    ];
    const out = sortBlindPendingFirst(rows);
    assert.deepEqual(out.map((r) => r.incident_id), ["wait-1", "wait-2", "wait-3", "p1", "p2", "p3"]);
    // Không sửa mảng gốc tại chỗ.
    assert.deepEqual(rows.map((r) => r.incident_id), ["p1", "wait-1", "p2", "wait-2", "p3", "wait-3"]);
  });

  test("mọi sự vụ đều chờ đánh giá thì giữ nguyên thứ tự", () => {
    const rows = [row("w1", { blind_pending: true }), row("w2", { blind_pending: true })];
    assert.deepEqual(sortBlindPendingFirst(rows).map((r) => r.incident_id), ["w1", "w2"]);
  });

  test("hàng rỗng hoặc một dòng thì không đổi", () => {
    assert.deepEqual(sortBlindPendingFirst([]), []);
    assert.deepEqual(sortBlindPendingFirst([row("only")]).map((r) => r.incident_id), ["only"]);
  });

  test("không sắp theo mức hay điểm: chỉ tách nhóm, không đọc priority của nhóm chờ", () => {
    const rows = [
      row("x", { priority: "P1", blind_pending: true }),
      row("y", { priority: "P2", blind_pending: true }),
      row("z", { priority: "P1" }),
    ];
    assert.deepEqual(sortBlindPendingFirst(rows).map((r) => r.incident_id), ["x", "y", "z"]);
  });
});

describe("manualOrder — hàng đợi thủ công khi tự động hóa đã dừng (F13 AC-F13-22)", () => {
  const row = (id, over = {}) => ({
    incident_id: id,
    priority: "P2",
    state: "TRIAGED",
    first_reported_at: "2026-12-19T08:00:00+07:00",
    rule_hits: [],
    ...over,
  });

  test("đang chạy bình thường thì thứ tự giống hệt hiện nay và trả lại đúng mảng cũ", () => {
    const rows = [row("a", { priority: "P3" }), row("b", { priority: null }), row("c", { priority: "P1" })];
    assert.equal(manualOrder(rows, false), rows);
  });

  test("đã dừng: nhóm chờ đánh giá độc lập đứng đầu, rồi P1, rồi chưa có mức theo giờ đến cũ nhất trước, rồi còn lại", () => {
    const rows = [
      row("p2-old", { priority: "P2", first_reported_at: "2026-12-19T06:00:00+07:00" }),
      row("wait-new", { priority: "CHO_NGUOI_DUYET", first_reported_at: "2026-12-19T09:00:00+07:00" }),
      row("p3", { priority: "P3", first_reported_at: "2026-12-19T05:00:00+07:00" }),
      row("wait-null", { priority: null, first_reported_at: "2026-12-19T07:00:00+07:00" }),
      row("p1", { priority: "P1", first_reported_at: "2026-12-19T10:00:00+07:00" }),
      row("blind", { priority: null, blind_pending: true, first_reported_at: "2026-12-19T11:00:00+07:00" }),
      row("p2-new", { priority: "P2", first_reported_at: "2026-12-19T04:00:00+07:00" }),
    ];
    const out = manualOrder(rows, true);
    assert.deepEqual(
      out.map((r) => r.incident_id),
      ["blind", "p1", "wait-null", "wait-new", "p2-old", "p3", "p2-new"],
    );
    // Không sửa mảng gốc tại chỗ.
    assert.deepEqual(rows.map((r) => r.incident_id), ["p2-old", "wait-new", "p3", "wait-null", "p1", "blind", "p2-new"]);
  });

  test("chưa có mức là priority null hoặc CHO_NGUOI_DUYET; cùng giờ đến thì giữ thứ tự hiện có", () => {
    const rows = [
      row("u1", { priority: "CHO_NGUOI_DUYET", first_reported_at: "2026-12-19T08:00:00+07:00" }),
      row("u2", { priority: null, first_reported_at: "2026-12-19T08:00:00+07:00" }),
      row("u3", { priority: "CHO_NGUOI_DUYET", first_reported_at: "2026-12-19T07:00:00+07:00" }),
    ];
    assert.deepEqual(manualOrder(rows, true).map((r) => r.incident_id), ["u3", "u1", "u2"]);
    assert.equal(isUnleveled(rows[0]), true);
    assert.equal(isUnleveled(row("x", { priority: "P2" })), false);
    assert.equal(isUnleveled(row("x", { priority: "P1" })), false);
  });

  test("sự vụ có dấu hiệu tính mạng theo quy tắc được nhận ra từ rule_hits", () => {
    assert.equal(hasLifeSign(row("a", { rule_hits: ["R_TINH_MANG_CAP_CUU_Y_TE"] })), true);
    assert.equal(hasLifeSign(row("b", { rule_hits: ["R-TINH-MANG-01"] })), true);
    assert.equal(hasLifeSign(row("c", { rule_hits: ["R_TU_DONG_DUNG", "R_KEU_CUU"] })), false);
    assert.equal(hasLifeSign(row("d", { rule_hits: undefined })), false);
  });
});
