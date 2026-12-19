// Hai lớp F38 của bản đồ (T037, T038): hộ phải đứng riêng khi mất liên lạc và có người không tự di chuyển được; hình
// trạng thái và nhãn nguồn số nhà. Hàm thuần trong `components/map/silence-layers.ts`. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { householdStateVi } from "@/lib/household-state";
import {
  HOUSEHOLD_STATES,
  householdAlone,
  householdShape,
  parseHouseholdClusterImage,
  silenceSourceVi,
  splitHouseholds,
} from "@/components/map/silence-layers";

const hh = (id, state, cannot = false) => ({
  type: "Feature",
  properties: { household_id: id, thon: "2", members: 3, state, cannot_self_move: cannot },
  geometry: { type: "Point", coordinates: [109.2, 12.9] },
});

describe("householdAlone — hộ luôn đứng riêng (AC-F38-18)", () => {
  test("mất liên lạc và có người không tự di chuyển được thì đứng riêng", () => {
    assert.equal(householdAlone({ state: "mat_lien_lac", cannot_self_move: true }), true);
  });

  test("mất liên lạc mà mọi người tự đi được thì vẫn gom cụm", () => {
    assert.equal(householdAlone({ state: "mat_lien_lac", cannot_self_move: false }), false);
  });

  test("trạng thái khác thì không đứng riêng dù có người không tự di chuyển", () => {
    assert.equal(householdAlone({ state: "da_so_tan", cannot_self_move: true }), false);
  });
});

describe("splitHouseholds — chia hai nguồn gom cụm và đứng riêng", () => {
  test("giữ nguyên thứ tự trong từng nguồn", () => {
    const { cluster, alone } = splitHouseholds([
      hh("H-1", "chua_ro"),
      hh("H-2", "mat_lien_lac", true),
      hh("H-3", "da_so_tan"),
    ]);
    assert.deepEqual(cluster.map((f) => f.properties.household_id), ["H-1", "H-3"]);
    assert.deepEqual(alone.map((f) => f.properties.household_id), ["H-2"]);
  });
});

describe("hình trạng thái hộ — chú giải không chỉ dựa vào màu", () => {
  test("sáu trạng thái có hình, mỗi trạng thái một hình", () => {
    const shapes = HOUSEHOLD_STATES.map(householdShape);
    assert.equal(shapes.length, 6);
    assert.equal(new Set(shapes).size, 6);
    assert.equal(householdShape("mat_lien_lac"), "ring");
  });

  test("mã lạ không hiện mã kỹ thuật, dùng hình mở", () => {
    assert.equal(householdShape("la_hoac"), "open");
  });
});

describe("nhãn nguồn và mã ảnh dấu nhóm", () => {
  test("nguồn số nhà tổng hợp và thật", () => {
    assert.equal(silenceSourceVi("tong_hop"), "dữ liệu tổng hợp");
    assert.equal(silenceSourceVi("that"), "số nhà thật");
  });

  test("chỉ đọc mã dấu nhóm hộ, không nhận mã sự vụ", () => {
    assert.equal(parseHouseholdClusterImage("hhc:24"), 24);
    assert.equal(parseHouseholdClusterImage("cluster:24:3"), null);
  });

  test("nhãn trạng thái bằng tiếng Việt, mã lạ không hiện ra giao diện", () => {
    assert.equal(householdStateVi("mat_lien_lac"), "Mất liên lạc");
    assert.equal(householdStateVi("can_ho_tro"), "Cần hỗ trợ");
    assert.equal(householdStateVi("ma_la"), "Chưa rõ tình trạng");
  });
});
