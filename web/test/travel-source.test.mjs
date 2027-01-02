import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { describeTravelSource, LEGACY_MATRIX_NOTE } from "../src/lib/travel-source.ts";

// Chuỗi `closures_snapshot` do backend/src/cuunan/geo/matrix.py sinh ra (closures_text, fallback_note).
const GOONG_LIVE =
  "duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính vùng ngập";
const BLOCKED_BY_FLOOD =
  "duong_bo: ước lượng đường chim bay ×1,4 ở 20 km/h (không dùng Goong: lớp chặn có vùng ngập trong vùng hoạt động, Goong chưa tránh vùng ngập) · chưa tính vùng ngập";

describe("nguồn thời gian di chuyển (#16, F23 T032)", () => {
  it("chuỗi mặc định là ước lượng cho mọi phương tiện", () => {
    const src = describeTravelSource(LEGACY_MATRIX_NOTE);
    assert.equal(src.lines.length, 1);
    assert.equal(src.lines[0].mode, null);
    assert.equal(src.lines[0].routed, false);
    assert.equal(src.floodIgnored, true);
  });

  it("Goong cho đường bộ là đường thật, ca nô vẫn ước lượng, và nói chưa tính vùng ngập", () => {
    const src = describeTravelSource(GOONG_LIVE);
    assert.deepEqual(
      src.lines.map((l) => [l.mode, l.routed]),
      [
        ["duong_bo", true],
        ["ca_no", false],
      ],
    );
    assert.match(src.lines[0].text, /^đường thật theo Goong \(ô tô\), lấy trực tiếp lúc lập phương án/);
    assert.equal(src.floodIgnored, true);
  });

  it("có vùng ngập thì đường bộ là ước lượng và hiện đủ lý do không dùng Goong", () => {
    const src = describeTravelSource(BLOCKED_BY_FLOOD);
    assert.equal(src.lines.length, 1);
    const [road] = src.lines;
    assert.equal(road.mode, "duong_bo");
    assert.equal(road.routed, false);
    assert.match(road.text, /không dùng Goong: lớp chặn có vùng ngập trong vùng hoạt động, Goong chưa tránh vùng ngập/);
    assert.equal(src.floodIgnored, true);
  });

  it("rỗng hay thiếu cũng coi như ước lượng", () => {
    for (const v of [undefined, null, "", "   "]) {
      assert.equal(describeTravelSource(v).lines[0].routed, false, String(v));
    }
  });
});
