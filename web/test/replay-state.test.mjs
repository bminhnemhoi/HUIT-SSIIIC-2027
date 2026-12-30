// Màn Diễn tập (F04 T015, T049): bước của buổi phát, khoảng tua và số tin vào ngay, thời gian phát ước tính. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { DEMO_RESET_ROLES, REHEARSAL_ROLES } from "@/lib/api/commands";
import { ApiError } from "@/lib/api/client";
import { describeReplayControlError } from "@/lib/api/replay";
import { STAGE_VI, datasetRoleVi, drillStage, hourCounts, playTime, seekPlan, vietnamIso } from "@/lib/replay-state";

const status = (extra = {}) => ({ running: true, scenario_id: "S1", sent: 2, total: 5, speed: 2000, stopping: false, ...extra });
const H = 3600;
const card = {
  scenario_id: "S1",
  base_time: "2025-11-19T06:00:00+07:00",
  last_message_at: "2025-11-19T10:00:00+07:00",
  message_count: 5,
  offsets_s: [0, 1 * H, 2 * H, 2.5 * H, 4 * H],
};
const at = (h) => Date.parse(card.base_time) + h * H * 1000;

describe("bước của buổi phát", () => {
  test("đủ sáu bước, tạm dừng khác dừng hẳn", () => {
    assert.equal(drillStage(undefined), "chua_phat");
    assert.equal(drillStage(status({ running: false, scenario_id: null, sent: 0, total: 0 })), "chua_phat");
    assert.equal(drillStage(status()), "dang_phat");
    assert.equal(drillStage(status({ paused: true })), "tam_dung");
    assert.equal(drillStage(status({ running: false, sent: 5 })), "da_phat_xong");
    assert.equal(drillStage(status({ running: false })), "da_dung_giua_chung");
  });
  test("đang chờ xử lý nốt một tin thì không phải đang phát cũng không phải tạm dừng", () => {
    assert.equal(drillStage(status({ stopping: true })), "chua_dung_xong");
    assert.equal(drillStage(status({ stopping: true, paused: true })), "chua_dung_xong");
    assert.equal(drillStage(status(), true), "chua_dung_xong");
    assert.equal(STAGE_VI.chua_dung_xong.title, "Chưa dừng xong: đang xử lý nốt một tin");
  });
});

describe("tua tới một giờ kịch bản", () => {
  test("mốc ở giữa: chỉ đếm tin chưa vào, giờ gửi đi mang múi giờ Việt Nam", () => {
    const plan = seekPlan(card, status(), at(1), at(2.5));
    assert.deepEqual([plan.incoming, plan.toEnd], [2, false]); // tin lúc 2 giờ và 2,5 giờ
    assert.equal(plan.iso, "2025-11-19T08:30:00+07:00");
  });
  test("không bao giờ tua lùi: mốc cũ bị kéo tới ít nhất một phút sau giờ hiện tại", () => {
    assert.equal(seekPlan(card, status(), at(2), at(0)).target, at(2) + 60_000);
    assert.ok(seekPlan(card, status(), at(2) + 1, at(2)).target > at(2) + 1);
  });
  test("mốc sau tin cuối bị kẹp về tin cuối; hết tin thì không còn gì để tua", () => {
    const plan = seekPlan(card, status(), at(2), at(99));
    assert.deepEqual([plan.target, plan.toEnd, plan.incoming], [at(4), true, 3]);
    assert.equal(seekPlan(card, status(), at(4), at(5)), null);
  });
  test("lượt chỉ phát 3 tin đầu: tua không vượt tin thứ ba", () => {
    const plan = seekPlan(card, status({ total: 3 }), at(1), at(4));
    assert.deepEqual([plan.target, plan.incoming], [at(2), 1]);
    assert.deepEqual(hourCounts(card.offsets_s, 3), [1, 1, 1]);
    assert.deepEqual(hourCounts(card.offsets_s), [1, 1, 2, 0, 1]);
  });
  test("giờ Việt Nam qua nửa đêm UTC vẫn đúng ngày", () => {
    assert.equal(vietnamIso(Date.parse("2025-11-19T18:30:00Z")), "2025-11-20T01:30:00+07:00");
  });
});

test("thời gian phát ước tính bằng đơn vị dễ đọc", () => {
  assert.equal(playTime(36 * H * 1000, 2000), "khoảng 65 giây");
  assert.equal(playTime(36 * H * 1000, 600), "khoảng 3,6 phút");
  assert.equal(playTime(36 * H * 1000, 1), "khoảng 36 giờ");
  assert.equal(playTime(1000, 0), null);
});

test("vai trò tập nói bằng chữ, vai trò lạ không bị nhận là tập đã biết", () => {
  assert.equal(datasetRoleVi("phat_trien"), "Tập phát triển");
  assert.equal(datasetRoleVi("hieu_chuan"), "Tập hiệu chuẩn");
  assert.equal(datasetRoleVi("giu_rieng"), "Chưa rõ vai trò tập");
});

test("chỉ huy và quản trị mở phiên mới được, giống POL-011 của máy chủ", () => {
  assert.deepEqual([...DEMO_RESET_ROLES].sort(), ["chi_huy", "quan_tri"]);
  assert.deepEqual([...REHEARSAL_ROLES].sort(), ["chi_huy", "quan_tri"]);
});

test("409 của ba nút điều khiển giữ nguyên lời máy chủ", () => {
  const d = describeReplayControlError(new ApiError(409, "Không tua lùi được; mở phiên mới để phát lại từ đầu"));
  assert.match([d.title, ...d.lines].join(" "), /Không tua lùi được/);
});
