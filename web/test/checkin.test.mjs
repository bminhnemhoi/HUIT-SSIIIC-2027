// Tiêu đề của một đợt điểm danh (F32 T044): không bao giờ nói "không hộ nào cần giúp" khi còn hộ chưa rõ. Chạy: pnpm test.
import assert from "node:assert/strict";
import { test } from "node:test";
import { checkinHeadline } from "@/lib/checkin";

const none = { da_gui: 0, chua_gui_duoc: 0, cho_gui: 0, da_huy: 0, on: 0, can_giup: 0, da_so_tan: 0, tra_loi_khac: 0, chua_tra_loi: 0 };
const say = (counts) => checkinHeadline({ ...none, ...counts }).join(" ");

test("tiêu đề nói việc nặng nhất còn phải lo", () => {
  assert.equal(say({ can_giup: 2, chua_tra_loi: 9, tra_loi_khac: 1 }), "2 hộ cần giúp");
  assert.equal(say({ on: 5, chua_tra_loi: 9, tra_loi_khac: 1 }), "9 hộ chưa trả lời");
  assert.equal(say({ on: 5, tra_loi_khac: 1 }), "1 hộ trả lời khác");
});

test("chỉ yên tâm khi mọi hộ đã nhận tin và trả lời rõ", () => {
  assert.equal(say({ on: 5, da_so_tan: 2 }), "Không hộ nào cần giúp");
  assert.equal(say({ on: 5, chua_gui_duoc: 1 }), "1 hộ chưa nhận được tin");
  assert.equal(say({ on: 5, cho_gui: 2, da_huy: 1 }), "3 hộ chưa nhận được tin");
});
