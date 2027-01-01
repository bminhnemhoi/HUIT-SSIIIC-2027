// F18 T025, T045: lời báo khi lá chắn chính sách giữ một việc lại để hỏi người. Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { api, describeError } from "@/lib/api/client";

afterEach(() => mock.restoreAll());

async function refusal(body) {
  mock.method(globalThis, "fetch", async () => Response.json(body, { status: 403 }));
  return describeError(await api("/api/reports/cap").catch((err) => err));
}

test("hỏi người: nói đúng cụm lá chắn chính sách, lý do, và yêu cầu đang chờ ở đâu", async () => {
  const { title, lines } = await refusal({ detail: "x", verdict: "HOI_NGUOI", rules: ["Bản tin cần chỉ huy duyệt"], action_id: "pa-1" });
  assert.equal(title, "Lá chắn chính sách: cần người có thẩm quyền");
  assert.deepEqual(lines, ["Bản tin cần chỉ huy duyệt", "Yêu cầu đã vào hàng “Chờ người có thẩm quyền” ở màn Điều động."]);
});

test("bị chặn hẳn hoặc không vào hàng chờ thì không hứa có người duyệt", async () => {
  assert.deepEqual((await refusal({ detail: "x", verdict: "CHAN", rules: ["Không được làm"] })).lines, ["Không được làm"]);
  assert.deepEqual((await refusal({ detail: "x", verdict: "HOI_NGUOI", rules: ["Cần hỏi"] })).lines, ["Cần hỏi"]);
});
