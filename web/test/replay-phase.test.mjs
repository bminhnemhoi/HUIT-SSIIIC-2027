import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { ApiError } from "../src/lib/api/client.ts";
import { describeReplayStartError, replayPhase } from "../src/lib/api/commands.ts";

describe("replayPhase (F04 T015)", () => {
  it("đang chạy và chưa ai bảo dừng thì là đang phát", () => {
    assert.equal(replayPhase(true, false), "dang_phat");
  });

  it("đã bảo dừng nhưng backend còn xử lý nốt một tin thì là chưa dừng xong", () => {
    assert.equal(replayPhase(true, true), "chua_dung_xong");
  });

  it("backend báo không chạy thì là đã dừng, dù trước đó có bảo dừng hay không", () => {
    assert.equal(replayPhase(false, true), "da_dung");
    assert.equal(replayPhase(false, false), "da_dung");
    assert.equal(replayPhase(undefined, false), "da_dung");
  });
});

describe("describeReplayStartError (F04 T015)", () => {
  it("409 nói rõ là bị từ chối, giữ lời của backend và nói bàn trực không đổi", () => {
    const msg = "lần phát lại trước đang dừng, còn xử lý nốt một tin; thử lại sau vài giây";
    const { title, lines } = describeReplayStartError(new ApiError(409, msg));
    assert.match(title, /từ chối/);
    assert.ok(lines.includes(msg));
    assert.ok(lines.some((l) => /không tin nào được thêm/.test(l)));
  });

  it("không khuyên chờ: ca phát xong rồi bấm lại, lời của backend đã bảo làm mới dữ liệu demo", () => {
    const msg = "Bàn trực đang có 3 sự vụ (5 tin) từ trước. Bấm 'Làm mới dữ liệu demo' rồi phát lại";
    const { lines } = describeReplayStartError(new ApiError(409, msg));
    assert.ok(lines.includes(msg));
    assert.ok(!lines.some((l) => /Chờ/.test(l)), "web không thêm lời khuyên chờ");
  });

  it("lỗi khác đi theo cách nói chung", () => {
    const { title } = describeReplayStartError(new ApiError(403, "không có quyền"));
    assert.equal(title, "Không có quyền");
  });
});
