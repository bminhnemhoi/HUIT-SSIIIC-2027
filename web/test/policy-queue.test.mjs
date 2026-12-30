// Bảng "Chờ người có thẩm quyền" (F18 T045): mục nào hiện cho vai nào, và chữ của hộp xác nhận. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { pendingConfirmCopy } from "@/components/console/confirm-copy";
import { pendingActionVi, requesterName, visiblePending } from "@/lib/policy-queue";

const NOW = "2025-11-19T22:00:00+07:00";
const item = (over = {}) => ({
  action_id: "pa-1",
  action: "XUAT_BAO_CAO",
  incident_id: null,
  requested_by: "human:truc-a",
  requested_at: "2025-11-19T21:30:00+07:00",
  expires_at: null,
  rules: [],
  status: "CHO",
  decided_by: null,
  decided_at: null,
  note: null,
  ...over,
});
const decided = (status, at, over = {}) => item({ action_id: `pa-${status}-${at}`, status, decided_at: at, ...over });
const ids = (list) => list.map((p) => p.action_id);

describe("mục hiện ở bàn trực", () => {
  const waiting = item();
  const fresh = decided("TU_CHOI", "2025-11-19T21:45:00+07:00");
  const old = decided("DA_DUYET", "2025-11-19T21:29:00+07:00");
  const other = decided("DA_DUYET", "2025-11-19T21:50:00+07:00", { requested_by: "human:truc-b" });
  const all = [waiting, fresh, old, other];

  test("người chỉ huy chỉ thấy mục còn chờ", () => {
    assert.deepEqual(ids(visiblePending(all, { canDecide: true, actorId: "chi-huy", now: NOW })), ["pa-1"]);
  });
  test("người yêu cầu thấy thêm quyết định mới của chính mình, quá 30 phút thì ẩn", () => {
    assert.deepEqual(ids(visiblePending(all, { canDecide: false, actorId: "truc-a", now: NOW })), ["pa-1", fresh.action_id]);
  });
  test("người khác không thấy kết quả của yêu cầu không phải của mình", () => {
    assert.deepEqual(ids(visiblePending(all, { canDecide: false, actorId: "truc-c", now: NOW })), ["pa-1"]);
  });
  test("mã hành động lạ hiện nguyên mã; tên người yêu cầu bỏ tiền tố", () => {
    assert.equal(pendingActionVi("VIEC_MOI"), "VIEC_MOI");
    assert.equal(requesterName("human:truc-a"), "truc-a");
  });
});

describe("chữ hộp xác nhận", () => {
  test("duyệt CAP nói rõ ký bằng danh tính người duyệt và số liệu lúc này", () => {
    const c = pendingConfirmCopy({ action: "XUAT_BAO_CAO", approve: true, role: "chi_huy" });
    assert.match(c.consequence, /số liệu lúc này/);
    assert.match(c.consequence, /danh tính của bạn/);
    assert.equal(c.confirmLabel, "Duyệt và thực hiện");
    assert.equal(c.owner, "Người chỉ huy");
  });
  test("từ chối nói rõ không có gì được gửi; hành động lạ không bị đoán hậu quả", () => {
    assert.match(pendingConfirmCopy({ action: "GUI_TIN_DAN", approve: false, role: "chi_huy" }).consequence, /không có gì được gửi/);
    assert.match(pendingConfirmCopy({ action: "VIEC_MOI", approve: true, role: "chi_huy" }).consequence, /chạy ngay khi duyệt/);
  });
});
