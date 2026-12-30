// F12 T066: bản đồ chỉ nhận danh sách sự vụ tối đa 4 lần mỗi giây (`useThrottledValue(…, 250)` ở desk-view.tsx), nhưng lần
// đổi đầu tới ngay và bản cuối không bao giờ mất. Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, mock, test } from "node:test";
import { createThrottle } from "@/lib/throttle";

describe("tiết lưu nguồn dữ liệu bản đồ", () => {
  beforeEach(() => {
    mock.timers.reset(); // chạy chung tiến trình với live-stream.test.mjs, tệp đó bật đồng hồ giả cho mọi ca
    mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  });
  afterEach(() => mock.timers.reset());

  test("giá trị đầu sau khoảng lặng đẩy ngay, không chờ hết nhịp", () => {
    const out = [];
    createThrottle(250, (v) => out.push(v)).next("p1-moi");
    assert.deepEqual(out, ["p1-moi"]);
  });

  test("dồn 100 giá trị trong một giây: tối đa một lần mỗi nhịp, bản cuối vẫn tới", () => {
    const out = [];
    const t = createThrottle(250, (v) => out.push({ v, at: Date.now() }));
    for (let i = 0; i < 100; i++) {
      t.next(i);
      mock.timers.tick(10);
    }
    mock.timers.tick(250);
    assert.equal(out.at(-1).v, 99, "mất bản cuối");
    assert.ok(out.length <= 6, `đẩy ${out.length} lần trong khoảng 1,25 giây`);
    for (let i = 1; i < out.length; i++) assert.ok(out[i].at - out[i - 1].at >= 250, "hai lần đẩy sát nhau hơn một nhịp");
  });

  test("lần đẩy theo hẹn mang bản mới nhất, không phải bản lúc đặt hẹn", () => {
    const out = [];
    const t = createThrottle(250, (v) => out.push(v));
    t.next("a");
    t.next("b");
    t.next("c");
    mock.timers.tick(250);
    assert.deepEqual(out, ["a", "c"]);
  });

  test("gỡ thành phần thì bỏ hẹn, không đẩy vào chỗ đã gỡ", () => {
    const out = [];
    const t = createThrottle(250, (v) => out.push(v));
    t.next("a");
    t.next("b");
    t.stop();
    mock.timers.tick(1_000);
    assert.deepEqual(out, ["a"]);
  });
});
