// Phục hồi luồng sự kiện SSE (hợp đồng C1): backend gửi `stream.hello` ở đầu mỗi kết nối và `stream.reset` khi
// khởi động lại hoặc làm mới dữ liệu demo. Kiểm con trỏ luồng mà không cần trình duyệt. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { StreamCursor, parseStreamHello } from "@/lib/stream";

const hello = (bootId, lastSeq) => ({ bootId, lastSeq });

describe("đọc dữ liệu stream.hello / stream.reset", () => {
  test("đúng dạng hợp đồng thì đọc được, kể cả last_seq = 0", () => {
    assert.deepEqual(parseStreamHello('{"boot_id":"b1","last_seq":42}'), hello("b1", 42));
    assert.deepEqual(parseStreamHello('{"boot_id":"b1","last_seq":0}'), hello("b1", 0));
  });

  test("sai dạng thì trả null, không ném lỗi", () => {
    for (const raw of [
      "",
      "không phải JSON",
      "null",
      "[]",
      '{"last_seq":3}',
      '{"boot_id":"","last_seq":3}',
      '{"boot_id":7,"last_seq":3}',
      '{"boot_id":"b1"}',
      '{"boot_id":"b1","last_seq":-1}',
      '{"boot_id":"b1","last_seq":1.5}',
      '{"boot_id":"b1","last_seq":"3"}',
    ]) {
      assert.equal(parseStreamHello(raw), null, raw);
    }
  });
});

describe("con trỏ luồng", () => {
  test("cursor starts unpositioned and hello positions it at last_seq", () => {
    const c = new StreamCursor();
    assert.equal(c.positioned, false);
    assert.equal(c.hello(hello("b1", 12)), "continue");
    assert.equal(c.positioned, true);
    assert.equal(c.lastSeq, 12);
  });

  test("resync after a new boot id makes the cursor unpositioned again", () => {
    const c = new StreamCursor();
    c.hello(hello("b1", 10));
    c.track("300");
    assert.equal(c.hello(hello("b2", 5)), "resync");
    assert.equal(c.positioned, false);
    // Lần nối lại mở không có since; `stream.hello` của phiên mới định vị lại con trỏ.
    assert.equal(c.hello(hello("b2", 5)), "continue");
    assert.equal(c.positioned, true);
    assert.equal(c.lastSeq, 5);
  });

  test("a tracked event id positions the cursor", () => {
    const c = new StreamCursor();
    assert.equal(c.track("4"), 4);
    assert.equal(c.positioned, true);
    assert.equal(c.lastSeq, 4);
    assert.equal(c.track("abc"), null);
    assert.equal(c.lastSeq, 4);
  });

  test("chỉ tiến lên theo id sự kiện; bỏ qua id rỗng hoặc không phải số", () => {
    const c = new StreamCursor();
    assert.equal(c.track("5"), 5);
    assert.equal(c.track("3"), 3);
    assert.equal(c.lastSeq, 5);
    assert.equal(c.track(""), null);
    assert.equal(c.track("abc"), null);
    assert.equal(c.lastSeq, 5);
  });

  test("chưa nhận stream.hello (backend cũ) thì không biết sự kiện nào là lịch sử", () => {
    const c = new StreamCursor();
    c.track("4");
    assert.equal(c.isHistory(4), null);
  });

  test("lần nối đầu: sự kiện tới last_seq của stream.hello là lịch sử, không báo động lại", () => {
    const c = new StreamCursor();
    assert.equal(c.hello(hello("b1", 10)), "continue");
    assert.equal(c.bootId, "b1");
    assert.equal(c.isHistory(1), true);
    assert.equal(c.isHistory(10), true);
    assert.equal(c.isHistory(11), false);
    assert.equal(c.isHistory(null), false);
  });

  test("nối lại cùng phiên backend: giữ since, sự kiện lỡ trong lúc mất luồng vẫn được báo", () => {
    const c = new StreamCursor();
    c.hello(hello("b1", 10));
    c.track("15");
    assert.equal(c.hello(hello("b1", 20)), "continue");
    assert.equal(c.lastSeq, 15);
    assert.equal(c.isHistory(18), false);
  });

  test("backend đã khởi động lại (boot_id khác): đòi nối lại từ 0, rồi coi phần đã có là lịch sử", () => {
    const c = new StreamCursor();
    c.hello(hello("b1", 10));
    c.track("300");
    // Backend mới mới phát 5 sự kiện: since=300 sẽ không bao giờ nhận được gì nếu không nối lại từ đầu.
    assert.equal(c.hello(hello("b2", 5)), "resync");
    assert.equal(c.positioned, false);
    assert.equal(c.bootId, "b2");
    assert.equal(c.hello(hello("b2", 7)), "continue");
    assert.equal(c.isHistory(7), true);
    assert.equal(c.isHistory(8), false);
  });

  test("stream.reset trên luồng đang mở: về 0, nhận phiên mới, không đòi nối lại", () => {
    const c = new StreamCursor();
    c.hello(hello("b1", 10));
    c.track("120");
    c.reset(hello("b1-r1", 2));
    assert.equal(c.lastSeq, 0);
    assert.equal(c.bootId, "b1-r1");
    assert.equal(c.isHistory(2), true);
    assert.equal(c.isHistory(3), false);
    c.track("3");
    assert.equal(c.lastSeq, 3);
    // Lần nối lại sau đó cùng phiên mới thì tiếp tục bình thường.
    assert.equal(c.hello(hello("b1-r1", 9)), "continue");
    assert.equal(c.lastSeq, 3);
  });
});
