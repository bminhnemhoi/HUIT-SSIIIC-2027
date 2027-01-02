// Chỗ nối sa bàn 3D vào bản đồ sự vụ (#41, Tiến chốt cách (c)): sự vụ nào mở được sa bàn, cú nhấn bản đồ làm gì ở 2D và 3D,
// và trần thu phóng khi mở sa bàn. Hàm thuần, không cần bản đồ. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_MAX_ZOOM, SA_BAN_MAX_ZOOM } from "@/lib/config";
import { mapClickAction, maxZoomFor, sandboxTargetOf } from "@/components/map3d/link";

const loc = (over = {}) => ({ lat: 12.88, lon: 109.26, resolution: "toa_do", ...over });

describe("sandboxTargetOf", () => {
  test("có tọa độ trong vùng bản đồ thì mở được, tâm theo thứ tự [kinh độ, vĩ độ]", () => {
    const t = sandboxTargetOf(loc());
    assert.equal(t.ok, true);
    assert.deepEqual(t.center, [109.26, 12.88]);
  });
  test("chưa có tọa độ thì không mở, có lý do bằng tiếng Việt", () => {
    for (const l of [loc({ lat: null }), loc({ lon: null }), loc({ lat: null, lon: null })]) {
      const t = sandboxTargetOf(l);
      assert.equal(t.ok, false);
      assert.match(t.reason, /tọa độ/i);
    }
  });
  test("vị trí 'không rõ' không mở dù có số, vì tọa độ đó không đáng tin để dựng cảnh", () => {
    assert.equal(sandboxTargetOf(loc({ resolution: "khong_ro" })).ok, false);
  });
  test("tọa độ ngoài vùng bản đồ thì không mở: bản đồ không thể hiện điểm đó", () => {
    const t = sandboxTargetOf(loc({ lat: 21.03, lon: 105.85 }));
    assert.equal(t.ok, false);
    assert.match(t.reason, /ngoài/i);
  });
  test("cờ in_area=false của backend cũng chặn", () => {
    assert.equal(sandboxTargetOf(loc({ in_area: false })).ok, false);
  });
});

describe("mapClickAction", () => {
  const incident = { kind: "incident", id: "S1-I-001" };
  const cluster = { kind: "cluster" };

  test("đang ghim vị trí thì mọi cú nhấn là chọn điểm ghim, kể cả ở 3D", () => {
    for (const hit of [null, incident, cluster]) {
      for (const mode3d of [false, true]) assert.deepEqual(mapClickAction({ pinMode: true, mode3d, hit }), { kind: "pick" });
    }
  });
  test("2D: nhấn sự vụ chỉ chọn sự vụ, như trước khi có sa bàn", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: false, hit: incident }), { kind: "select", id: "S1-I-001", openSandbox: false });
  });
  test("2D: nhấn chỗ trống đóng danh sách điểm, không mở sa bàn", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: false, hit: null }), { kind: "close_spot" });
  });
  test("3D: nhấn sự vụ vừa chọn vừa mở sa bàn tại sự vụ đó", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: true, hit: incident }), { kind: "select", id: "S1-I-001", openSandbox: true });
  });
  test("3D: nhấn chỗ trống mở sa bàn tại điểm nhấn", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: true, hit: null }), { kind: "open_sandbox_here" });
  });
  test("2D: nhấn dấu nhóm mở nhóm (phóng to hoặc danh sách), như trước khi có sa bàn", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: false, hit: cluster }), { kind: "open_cluster" });
  });
  // Dữ liệu S1 dồn tụ: gần như mọi sự vụ nằm trong một dấu nhóm (3 đến 9 sự vụ), kể cả ở mức phóng 16,5 sát trần 17.
  // Nếu nhấn nhóm ở 3D chỉ mở danh sách thì chế độ 3D hầu như không bao giờ mở được sa bàn trên dữ liệu thật.
  test("3D: nhấn dấu nhóm mở sa bàn tại tâm nhóm", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: true, hit: cluster }), { kind: "open_sandbox_at_cluster" });
  });
  test("đang ghim vị trí thì nhấn nhóm cũng chỉ là chọn điểm ghim", () => {
    for (const mode3d of [false, true]) assert.deepEqual(mapClickAction({ pinMode: true, mode3d, hit: cluster }), { kind: "pick" });
  });
  // Sa bàn mở bằng nút ở phiếu sự vụ (chưa bật chế độ 3D): các dấu 2D vẫn nằm DƯỚI cảnh 3D và vẫn bấm được. Nếu xử lý như
  // 2D thì `openCluster` gọi easeTo đổi tâm và mức thu phóng, kéo camera ra khỏi cảnh đang dựng.
  test("sa bàn đang mở mà chưa bật chế độ 3D: mọi cú nhấn lên lớp 2D bị bỏ qua", () => {
    for (const hit of [null, incident, cluster]) {
      assert.deepEqual(mapClickAction({ pinMode: false, mode3d: false, sandboxOpen: true, hit }), { kind: "ignore" });
    }
  });
  test("sa bàn đang mở ở chế độ 3D: nhấn vẫn dời sa bàn tới điểm mới", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: true, sandboxOpen: true, hit: null }), { kind: "open_sandbox_here" });
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: true, sandboxOpen: true, hit: cluster }), { kind: "open_sandbox_at_cluster" });
  });
  test("không truyền sandboxOpen thì coi như sa bàn đóng (giữ hành vi cũ)", () => {
    assert.deepEqual(mapClickAction({ pinMode: false, mode3d: false, hit: cluster }), { kind: "open_cluster" });
  });
});

describe("maxZoomFor", () => {
  test("không mở sa bàn thì giữ trần của bản đồ sự vụ", () => {
    assert.equal(maxZoomFor(false), MAP_MAX_ZOOM);
  });
  test("mở sa bàn thì dùng trần riêng của sa bàn", () => {
    assert.equal(maxZoomFor(true), SA_BAN_MAX_ZOOM);
  });
  test("trần sa bàn không thấp hơn trần bản đồ và không vượt 19 (mức Tiến và Hiếu đề xuất, chờ Minh xác nhận)", () => {
    assert.ok(SA_BAN_MAX_ZOOM >= MAP_MAX_ZOOM);
    assert.ok(SA_BAN_MAX_ZOOM <= 19);
  });
});
