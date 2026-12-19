// Chế độ vận hành (F19; contracts/mode-api.md): khóa lựa chọn theo vai và hướng đổi, câu báo 409. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";

const { ApiError } = await import("@/lib/api/client");
const { canChangeMode, describeModeError } = await import("@/lib/api/mode");

const state = (mode) => ({
  mode,
  mode_note: "",
  changed_at: "2026-12-19T08:00:00+07:00",
  changed_by: "system:khoi-dong",
  kind: "khoi_dong",
  reason: "",
  upgrade_suggested: false,
  allowed: { ha: ["truc_xa", "chi_huy", "quan_tri"], nang: ["chi_huy", "quan_tri"] },
});

describe("đổi chế độ vận hành", () => {
  test("cán bộ trực hạ được, không nâng được", () => {
    assert.equal(canChangeMode(state("ONLINE"), "OFFLINE", "truc_xa"), true);
    assert.equal(canChangeMode(state("DEGRADED"), "OFFLINE", "truc_xa"), true);
    assert.equal(canChangeMode(state("OFFLINE"), "DEGRADED", "truc_xa"), false);
    assert.equal(canChangeMode(state("DEGRADED"), "ONLINE", "truc_xa"), false);
  });
  test("người chỉ huy nâng được; đội trưởng không đổi được gì", () => {
    assert.equal(canChangeMode(state("OFFLINE"), "ONLINE", "chi_huy"), true);
    assert.equal(canChangeMode(state("ONLINE"), "OFFLINE", "doi_truong"), false);
  });
  test("chế độ đang chạy không phải là một lựa chọn để đổi", () => {
    assert.equal(canChangeMode(state("OFFLINE"), "OFFLINE", "chi_huy"), false);
  });
  test("409 nói đúng chế độ đang chạy bằng tiếng Việt; lỗi khác giữ câu chung", () => {
    assert.match(describeModeError(new ApiError(409, "x"), "DEGRADED").title, /người khác đổi sang Suy giảm/);
    assert.equal(describeModeError(new ApiError(403, "Chỉ chỉ huy"), "DEGRADED").title, "Không có quyền");
  });
});
