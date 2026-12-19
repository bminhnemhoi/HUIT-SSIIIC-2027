// Theo dõi khung hình liên tục (tự hạ chất lượng cả lúc mưa đang rơi) và hộp đo hiệu năng ?debug=1.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { debugLinesVi, isDebugOn } from "@/components/map3d/debug";
import { createFrameSampler, FRAME_BATCH, nextQuality } from "@/components/map3d/quality";

/** Đẩy `n` khung cách nhau `ms` mili giây; trả về mọi lô đã nhận. */
function feed(sampler, n, ms, from = 1000) {
  const batches = [];
  let t = from;
  for (let i = 0; i < n; i++) {
    const out = sampler.push(t);
    if (out) batches.push(out);
    t += ms;
  }
  return { batches, end: t };
}

describe("createFrameSampler", () => {
  test("khung đầu chỉ ghi mốc thời gian, chưa có khoảng nào", () => {
    const s = createFrameSampler();
    assert.equal(s.push(100), null);
    assert.deepEqual(s.flush(), []);
  });

  test("đủ một lô thì trả lô đó rồi bắt đầu lô mới", () => {
    const s = createFrameSampler();
    const { batches } = feed(s, FRAME_BATCH * 2 + 2, 16);
    assert.equal(batches.length, 2);
    for (const b of batches) {
      assert.equal(b.length, FRAME_BATCH);
      assert.ok(b.every((x) => Math.abs(x - 16) < 1e-9));
    }
  });

  test("khoảng nghỉ dài (bản đồ nghỉ giữa hai lần vẽ, tab ẩn) không bị tính là khung chậm", () => {
    const s = createFrameSampler({ batch: 5, maxGapMs: 1000 });
    s.push(0);
    s.push(16);
    assert.equal(s.push(20_000), null); // nghỉ 20 s: bỏ khoảng này
    const { batches } = feed(s, 8, 16, 20_016);
    assert.ok(batches.flat().every((x) => x < 100), "không có khoảng 20 s lọt vào mẫu");
  });

  test("flush trả phần còn dở và dọn sạch; reset quên cả mốc thời gian", () => {
    const s = createFrameSampler({ batch: 50 });
    feed(s, 11, 16);
    assert.equal(s.flush().length, 10);
    assert.deepEqual(s.flush(), []);
    s.reset();
    assert.equal(s.push(999_999), null); // khung đầu sau reset không tạo khoảng khổng lồ
    assert.deepEqual(s.flush(), []);
  });

  test("mưa làm máy chậm: lô khung chậm liên tục kéo mức chất lượng xuống từng bậc, rồi dừng ở nhẹ", () => {
    const s = createFrameSampler();
    let level = 0;
    const seen = [];
    for (let round = 0; round < 4; round++) {
      const { batches } = feed(s, FRAME_BATCH + 1, 55);
      for (const b of batches) level = nextQuality(level, b);
      seen.push(level);
      s.reset();
    }
    assert.deepEqual(seen, [1, 2, 2, 2]);
  });

  test("máy đủ nhanh thì không hạ, dù chạy lâu", () => {
    const s = createFrameSampler();
    let level = 0;
    const { batches } = feed(s, FRAME_BATCH * 6 + 1, 12);
    for (const b of batches) level = nextQuality(level, b);
    assert.equal(level, 0);
  });
});

describe("hộp đo ?debug=1", () => {
  test("chỉ bật khi có đúng debug=1", () => {
    assert.equal(isDebugOn("?debug=1"), true);
    assert.equal(isDebugOn("?a=2&debug=1"), true);
    assert.equal(isDebugOn(""), false);
    assert.equal(isDebugOn("?debug=0"), false);
    assert.equal(isDebugOn("?debug"), false);
    assert.equal(isDebugOn("?debugx=1"), false);
  });

  test("hiện thời gian khung, số khung/giây, số lần vẽ, số tam giác và mức chất lượng", () => {
    const lines = debugLinesVi({ frameMs: 16.7, calls: 10, triangles: 54321, qualityLabel: "đầy đủ", idle: false });
    assert.deepEqual(lines, ["16,7 ms (60 khung/giây)", "lần vẽ: 10", "tam giác: 54.321", "chất lượng: đầy đủ"]);
  });

  test("khung chậm ghi đúng số khung/giây; bản đồ đang nghỉ thì nói rõ, không đưa số cũ làm số hiện tại", () => {
    assert.equal(debugLinesVi({ frameMs: 50, calls: 8, triangles: 1000, qualityLabel: "vừa", idle: false })[0], "50,0 ms (20 khung/giây)");
    const idle = debugLinesVi({ frameMs: 16.7, calls: 8, triangles: 1000, qualityLabel: "nhẹ", idle: true });
    assert.equal(idle[0], "đang nghỉ (không có hoạt cảnh)");
    assert.equal(idle.length, 4);
  });

  test("chưa có khung nào thì không chia cho 0", () => {
    const lines = debugLinesVi({ frameMs: 0, calls: 0, triangles: 0, qualityLabel: "đầy đủ", idle: false });
    assert.equal(lines[0], "chưa có khung");
  });
});

describe("?tam= của trang xem thử", () => {
  test("đọc kinh độ, vĩ độ hợp lệ", async () => {
    const { parseCenterParam } = await import("@/components/map3d/preview-params");
    assert.deepEqual(parseCenterParam("?tam=109.2,13.1"), [109.2, 13.1]);
    assert.deepEqual(parseCenterParam("?debug=1&tam=108.03,12.66"), [108.03, 12.66]);
  });
  test("thiếu, sai định dạng hoặc ngoài thang thì bỏ qua", async () => {
    const { parseCenterParam } = await import("@/components/map3d/preview-params");
    for (const s of ["", "?tam=", "?tam=1", "?tam=a,b", "?tam=109,", "?tam=1,2,3", "?tam=200,10", "?tam=100,90", "?tam=NaN,1"]) {
      assert.equal(parseCenterParam(s), null, s);
    }
  });
});
