// Lệnh có hậu quả gửi kèm danh tính demo: tải CAP (hợp đồng C3), làm mới dữ liệu demo (hợp đồng C4) và bắt đầu/dừng
// phát lại (backend chặn 401 khi thiếu danh tính, 403 khi bắt đầu mà không phải người chỉ huy hoặc quản trị).
// Thay fetch bằng bản giả để kiểm đường dẫn, header và cách nói lỗi, không cần backend. Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, test } from "node:test";
import { ApiError, describeError } from "@/lib/api/client";
import {
  CAP_PATH,
  LEGACY_CAP_PATH,
  REHEARSAL_ROLES,
  describeResetError,
  fetchCapXml,
  resetDemo,
  startReplay,
  stopReplay,
} from "@/lib/api/commands";
import { API_BASE } from "@/lib/config";

const CHI_HUY = { actorId: "chi-huy-demo", role: "chi_huy" };
const XML = '<?xml version="1.0"?><alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"/>';

let calls;
let replies;
const realFetch = globalThis.fetch;

function json(status, body) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}
function xml(body) {
  return new Response(body, { status: 200, headers: { "content-type": "application/xml" } });
}

beforeEach(() => {
  calls = [];
  replies = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), method: init?.method ?? "GET", headers: { ...init?.headers } });
    const next = replies.shift();
    if (!next) throw new Error(`không có trả lời giả cho ${url}`);
    return next();
  };
});
afterEach(() => {
  globalThis.fetch = realFetch;
});

describe("tải CAP 1.2 (C3)", () => {
  test("gửi danh tính người chỉ huy tới đường của hợp đồng", async () => {
    replies.push(() => xml(XML));
    assert.equal(await fetchCapXml(CHI_HUY), XML);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, `${API_BASE}${CAP_PATH}`);
    assert.equal(calls[0].method, "GET");
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
  });

  test("backend chưa có đường mới (404) thì thử đường cũ, vẫn kèm danh tính", async () => {
    replies.push(() => json(404, { detail: "Not Found" }));
    replies.push(() => xml(XML));
    assert.equal(await fetchCapXml(CHI_HUY), XML);
    assert.deepEqual(
      calls.map((c) => c.url),
      [`${API_BASE}${CAP_PATH}`, `${API_BASE}${LEGACY_CAP_PATH}`],
    );
    assert.equal(calls[1].headers["X-Actor-Role"], "chi_huy");
  });

  test("cán bộ trực bị hỏi người (403 HOI_NGUOI): báo cần người có thẩm quyền, không thử đường khác", async () => {
    const rule = "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt";
    replies.push(() => json(403, { detail: rule, verdict: "HOI_NGUOI", rules: [rule] }));
    await assert.rejects(fetchCapXml({ actorId: "truc-xa-demo", role: "truc_xa" }), (err) => {
      assert.ok(err instanceof ApiError);
      assert.equal(err.status, 403);
      assert.equal(err.isPolicy, true);
      assert.deepEqual(describeError(err), { title: "Lá chắn chính sách: cần người có thẩm quyền", lines: [rule] });
      return true;
    });
    assert.equal(calls.length, 1);
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });
});

describe("làm mới dữ liệu demo (C4)", () => {
  test("POST kèm danh tính, trả phiên backend mới", async () => {
    replies.push(() => json(200, { ok: true, boot_id: "b2" }));
    assert.deepEqual(await resetDemo(CHI_HUY), { ok: true, boot_id: "b2" });
    assert.equal(calls[0].url, `${API_BASE}/api/demo/reset`);
    assert.equal(calls[0].method, "POST");
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
  });

  test("409 khi đang phát lại: nói rõ phải dừng phát lại trước", async () => {
    replies.push(() => json(409, { detail: "trình phát lại đang chạy" }));
    const err = await resetDemo(CHI_HUY).catch((e) => e);
    const d = describeResetError(err);
    assert.match(d.title, /Đang phát lại/);
    assert.ok(d.lines.some((l) => /Dừng/.test(l)));
    assert.ok(d.lines.includes("trình phát lại đang chạy"));
  });

  test("409 vì ổ đĩa hết chỗ: không bảo dừng phát lại khi không có gì đang phát", () => {
    const detail =
      "Không làm mới được dữ liệu demo: ổ đĩa chứa dữ liệu của bàn trực đã hết chỗ. Dữ liệu và nhật ký vẫn như trước. Xóa bớt tệp trên ổ đĩa đó rồi thử lại.";
    assert.deepEqual(describeResetError(new ApiError(409, detail)), { title: "Chưa làm mới được dữ liệu demo", lines: [detail] });
  });

  test("backend cũ chưa có lệnh (404/405): chỉ cách bắt đầu sạch bằng tay", () => {
    for (const status of [404, 405]) {
      const d = describeResetError(new ApiError(status, "Not Found"));
      assert.match(d.title, /chưa có chức năng làm mới/);
      assert.ok(d.lines.some((l) => /khởi động lại backend/.test(l)));
    }
  });

  test("lỗi khác (403 chính sách) nói như mọi thao tác khác", () => {
    const d = describeResetError(new ApiError(403, "x", { verdict: "CHAN", rules: ["Chỉ người chỉ huy được làm mới dữ liệu demo"] }));
    assert.match(d.title, /Lá chắn chính sách/);
    assert.deepEqual(d.lines, ["Chỉ người chỉ huy được làm mới dữ liệu demo"]);
  });
});

describe("điều khiển diễn tập", () => {
  test("bắt đầu phát: POST kèm danh tính và nội dung", async () => {
    replies.push(() => json(200, { running: true, scenario_id: "S1", total: 3, sent: 0, speed: 600 }));
    const r = await startReplay(CHI_HUY, { scenario: "S1", speed: 600, limit: null });
    assert.equal(r.scenario_id, "S1");
    assert.equal(calls[0].url, `${API_BASE}/api/replay/start`);
    assert.equal(calls[0].method, "POST");
    assert.equal(calls[0].headers["X-Actor-Id"], "chi-huy-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "chi_huy");
  });

  test("dừng phát: POST kèm danh tính (vai trò nào cũng dừng được)", async () => {
    replies.push(() => json(200, { running: false }));
    await stopReplay({ actorId: "truc-xa-demo", role: "truc_xa" });
    assert.equal(calls[0].url, `${API_BASE}/api/replay/stop`);
    assert.equal(calls[0].method, "POST");
    assert.equal(calls[0].headers["X-Actor-Id"], "truc-xa-demo");
    assert.equal(calls[0].headers["X-Actor-Role"], "truc_xa");
  });

  test("chỉ người chỉ huy hoặc quản trị được bắt đầu phát, khớp REHEARSAL_ROLES của backend", () => {
    assert.deepEqual([...REHEARSAL_ROLES].sort(), ["chi_huy", "quan_tri"]);
  });
});
