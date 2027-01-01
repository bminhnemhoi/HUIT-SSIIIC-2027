// Tiêu đề của một đợt điểm danh (F32 T044): chỉ nói điều đã biết, và không quên hộ không được nhắn. Chạy: pnpm test.
import assert from "node:assert/strict";
import { test } from "node:test";
import { checkinHeadline, notAskedVi } from "@/lib/checkin";

const none = { da_gui: 0, chua_gui_duoc: 0, cho_gui: 0, da_huy: 0, on: 0, can_giup: 0, da_so_tan: 0, tra_loi_khac: 0, chua_tra_loi: 0 };
const asked = { no_contact: 0, shared_contact: 0, open_incident: 0, other_round: 0 };
const say = (counts, excluded) => checkinHeadline({ ...none, ...counts }, { ...asked, ...excluded }).join(" ");

test("tiêu đề nói việc nặng nhất còn phải lo", () => {
  assert.equal(say({ can_giup: 2, chua_tra_loi: 9, tra_loi_khac: 1 }), "2 hộ cần giúp");
  assert.equal(say({ on: 5, chua_tra_loi: 9, tra_loi_khac: 1 }), "9 hộ chưa trả lời");
  assert.equal(say({ on: 5, tra_loi_khac: 1 }), "1 hộ trả lời khác");
});

test("chỉ yên tâm khi mọi hộ đã nhận tin và trả lời rõ", () => {
  assert.equal(say({ on: 5, da_so_tan: 2 }), "7 hộ báo ổn hoặc đã sơ tán");
  assert.equal(say({ on: 5, chua_gui_duoc: 1 }), "1 hộ chưa nhận được tin");
  assert.equal(say({ on: 5, cho_gui: 2, da_huy: 1 }), "3 hộ chưa nhận được tin");
});

test("hộ trong vùng không được nhắn không bị quên sau tiêu đề yên tâm", () => {
  const left = { no_contact: 6, open_incident: 4 };
  assert.equal(say({ on: 30 }, left), "10 hộ chưa hỏi được");
  assert.equal(say({ on: 29, can_giup: 1 }, left), "1 hộ cần giúp", "việc nặng hơn vẫn đứng trước");
  assert.equal(notAskedVi({ ...asked, ...left }), "Còn 10 hộ trong vùng không được nhắn: 6 chưa có số, 4 đang có sự vụ. Phải có người tới hỏi.");
  assert.equal(notAskedVi(asked), "");
});

test("không bao giờ nói thay cho hộ chưa hỏi: không có câu 'không hộ nào cần giúp'", () => {
  for (const counts of [{}, { on: 1 }, { on: 5, da_so_tan: 2 }, { chua_gui_duoc: 3 }])
    for (const excluded of [{}, { shared_contact: 2 }, { other_round: 1 }]) assert.doesNotMatch(say(counts, excluded), /không hộ nào/i);
});
