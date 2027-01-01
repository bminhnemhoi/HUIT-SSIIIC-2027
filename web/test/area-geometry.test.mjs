// F32 T045: hình học của công cụ vẽ vùng. AreaSpec xuất ra phải qua được validator của máy chủ
// (backend/src/cuunan/checkin/models.py): vòng khép, 4–500 điểm, [kinh độ, vĩ độ], trong Việt Nam.
import assert from "node:assert/strict";
import test from "node:test";
import {
  EMPTY_DRAW,
  MAX_VERTICES,
  areaKm2,
  areaProblem,
  drawReducer,
  formatLatLon,
  fromAreaSpec,
  insertIndex,
  nudge,
  parseLatLon,
  selfIntersects,
  toAreaSpec,
} from "../src/components/map/area-geometry.ts";

const SQUARE = [
  [109.1, 13.0],
  [109.11, 13.0],
  [109.11, 13.01],
  [109.1, 13.01],
];
const draw = (actions, from = EMPTY_DRAW) => actions.reduce(drawReducer, from);
const square = () => draw([...SQUARE.map((at) => ({ type: "add", at })), { type: "close" }]);

/** Bản dịch từng điều kiện của `AreaSpec._shape` ở máy chủ. */
function serverAccepts(area) {
  const ring = area.polygon;
  return (
    area.kind === "polygon" &&
    area.thon == null &&
    Object.keys(area).every((k) => ["kind", "polygon", "thon"].includes(k)) &&
    ring.length >= 4 &&
    ring.length <= 500 &&
    ring.every((p) => p.length === 2 && p[1] >= 8 && p[1] <= 23.5 && p[0] >= 102 && p[0] <= 110.5) &&
    ring[0][0] === ring.at(-1)[0] &&
    ring[0][1] === ring.at(-1)[1]
  );
}

test("ve bon dinh roi dong vong thi ra AreaSpec khep kin", () => {
  const s = square();
  const area = toAreaSpec(s.points, s.closed);
  assert.deepEqual(area, { kind: "polygon", polygon: [...SQUARE, SQUARE[0]] });
  assert.ok(serverAccepts(area));
  assert.deepEqual(fromAreaSpec(area), SQUARE);
});

test("chua dong vong, thieu dinh, tu cat hay ngoai Viet Nam thi khong xuat vung", () => {
  assert.equal(areaProblem(SQUARE.slice(0, 2), false), "it_dinh");
  assert.equal(areaProblem(SQUARE, false), "chua_dong");
  const bowTie = [SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3]];
  assert.equal(selfIntersects(bowTie), true);
  assert.equal(areaProblem(bowTie, true), "tu_cat");
  assert.equal(areaProblem([...SQUARE.slice(0, 3), [112, 13]], true), "ngoai_viet_nam");
  assert.equal(areaProblem([[109.1, 13], [109.11, 13], [109.12, 13]], true), "khong_co_dien_tich");
  assert.equal(areaProblem(SQUARE, true), null);
  for (const [points, closed] of [[SQUARE, false], [bowTie, true], [SQUARE.slice(0, 2), true]]) {
    assert.equal(toAreaSpec(points, closed), null);
  }
});

test("dong vong can it nhat ba dinh, xoa con hai dinh thi vong mo lai", () => {
  const two = draw(SQUARE.slice(0, 2).map((at) => ({ type: "add", at })));
  assert.equal(drawReducer(two, { type: "close" }).closed, false);
  const s = draw([{ type: "remove", index: 3 }, { type: "remove", index: 2 }], square());
  assert.equal(s.points.length, 2);
  assert.equal(s.closed, false);
});

test("them dinh vao vung da dong thi chen vao canh gan nhat, vung khong tu cat", () => {
  const s = drawReducer(square(), { type: "add", at: [109.105, 12.999] });
  assert.deepEqual(s.points[1], [109.105, 12.999]);
  assert.equal(selfIntersects(s.points), false);
  // Cạnh khép (đỉnh cuối về đỉnh đầu) cũng là một cạnh.
  assert.equal(insertIndex(SQUARE, [109.099, 13.005]), 4);
});

test("sua dinh va hoan tac: mot lan keo la mot buoc", () => {
  const s = draw(
    [
      { type: "mark" },
      { type: "move", index: 0, to: [109.09, 13.0], step: false },
      { type: "move", index: 0, to: [109.08, 13.0], step: false },
    ],
    square(),
  );
  assert.deepEqual(s.points[0], [109.08, 13.0]);
  assert.deepEqual(drawReducer(s, { type: "undo" }).points, SQUARE);
  const cleared = drawReducer(square(), { type: "clear" });
  assert.deepEqual([cleared.points, cleared.closed], [[], false]);
  assert.deepEqual(drawReducer(cleared, { type: "undo" }).points, SQUARE);
  assert.equal(drawReducer(EMPTY_DRAW, { type: "undo" }), EMPTY_DRAW);
});

test("khong vuot qua so dinh may chu nhan, khong them hai dinh trung nhau", () => {
  const many = { type: "load", points: Array.from({ length: MAX_VERTICES }, (_, i) => [109 + i / 1000, 13]) };
  const full = draw([many]);
  assert.equal(drawReducer(full, { type: "add", at: [109.5, 13.2] }), full);
  const s = square();
  assert.equal(drawReducer(s, { type: "add", at: SQUARE[1] }), s);
  const circle = Array.from({ length: MAX_VERTICES }, (_, i) => {
    const a = (i / MAX_VERTICES) * 2 * Math.PI;
    return [109.1 + 0.01 * Math.cos(a), 13 + 0.01 * Math.sin(a)];
  });
  const area = toAreaSpec(circle, true);
  assert.equal(area.polygon.length, 500);
  assert.ok(serverAccepts(area));
});

test("doc toa do go tay theo cac cach viet hay gap", () => {
  const want = [109.18234, 13.05123];
  for (const text of [
    "13.05123, 109.18234",
    "13,05123 109,18234",
    "13,05123; 109,18234",
    "109.18234 13.05123",
    " 13.05123° 109.18234° ",
    formatLatLon(want),
  ]) {
    assert.deepEqual(parseLatLon(text), want, text);
  }
  for (const text of ["", "13.05", "xã Hòa Thịnh", "48.85, 2.35", "13.05, 109.18, 5"]) assert.equal(parseLatLon(text), null, text);
});

test("doi mot dinh theo met va tinh dien tich", () => {
  const p = nudge(SQUARE[0], 100, -100);
  assert.ok(Math.abs((p[0] - 109.1) * 111_195 * Math.cos((13 * Math.PI) / 180) - 100) < 1);
  assert.ok(Math.abs((13 - p[1]) * 111_195 - 100) < 1);
  // 0,01° x 0,01° ở vĩ độ 13: khoảng 1,112 km x 1,083 km.
  assert.ok(Math.abs(areaKm2(SQUARE) - 1.2047) < 0.01);
});
