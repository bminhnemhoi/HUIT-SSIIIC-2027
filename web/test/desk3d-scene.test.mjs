import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync, existsSync } from "node:fs";
import { withEvent } from "../src/components/nation3d/scope.ts";
import { notesThatFit } from "../src/components/desk3d/pins.ts";
import { WARD_BOX, areaZoom, pickScene } from "../src/components/desk3d/scene-pick.ts";

const IN = [109.34, 12.97];
const HUE = [107.58, 16.46];
const route = (from, to) => ({ id: "a", team: "t", from, to, on: true, focus: false, crosses: false });

test("việc ngoài Đông Hòa mở cảnh cả nước, việc trong Đông Hòa giữ cảnh đang mở", () => {
  assert.equal(pickScene("ward", HUE), "nation");
  assert.equal(pickScene("ward", IN), "ward");
  assert.equal(pickScene("nation", IN), "nation");
});

test("chưa chọn việc nào thì theo tuyến của phương án", () => {
  assert.equal(pickScene("ward", null), "ward");
  assert.equal(pickScene("ward", null, [route(IN, IN)]), "ward");
  assert.equal(pickScene("ward", null, [route(IN, IN), route(HUE, IN)]), "nation");
});

test("khung Đông Hòa khớp dữ liệu cảnh", { skip: !existsSync("public/geo3d/dong-hoa/meta.json") }, () => {
  assert.deepEqual(WARD_BOX, JSON.parse(readFileSync("public/geo3d/dong-hoa/meta.json", "utf8")).baseBounds);
});

test("vòng càng rộng thì nhìn càng xa, không vượt hai đầu", () => {
  assert.ok(areaZoom(500, 13, 8) > areaZoom(5000, 13, 8));
  assert.equal(areaZoom(1e7, 13, 8), 8);
  assert.equal(areaZoom(1, 13, 8), 16.5);
});

const sq = (x, y, d = 0.01) => [[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]];
const sat = (...at) => ({ layers: [{ kind: "flood", status: "cached", data: { type: "FeatureCollection", features: [{ type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: at.map((p) => sq(...p)) } }] } }, { kind: "rain" }] });
const event = { features: [{ geometry: { type: "Polygon", coordinates: sq(109.2, 13) } }], coverage: { type: "Polygon", coordinates: [[[109, 12.8], [109.5, 12.8], [109.5, 13.3], [109, 13.3], [109, 12.8]]] } };
const corners = (h) => h.layers.find((l) => l.kind === "flood").data.features.flatMap((f) => f.geometry.coordinates.map((p) => p[0][0]));

test("vùng ngập của trận lũ thay ảnh vệ tinh trong phần đã chụp, ngoài đó giữ nguyên", () => {
  const out = withEvent(sat([109.3, 13.1], [105.8, 21]), event);
  assert.deepEqual(corners(out).sort(), [[105.8, 21], [109.2, 13]]);
  assert.ok(out.layers.some((l) => l.kind === "rain"));
});

test("mất ảnh vệ tinh vẫn thấy trận lũ; không có trận lũ thì không đổi gì", () => {
  assert.deepEqual(corners(withEvent(undefined, event)), [[109.2, 13]]);
  const h = sat([105.8, 21]);
  assert.equal(withEvent(h, undefined), h);
  assert.equal(withEvent(h, { features: [] }), h);
});

test("tên xã đè nhau thì chỉ giữ một, tên của ghim đang chọn luôn còn", () => {
  const g = (x, y, selected = false, text = "Phường Tuy Hòa, chưa rõ nhà") => ({ x, y, text, selected });
  assert.deepEqual([...notesThatFit([g(100, 100), g(260, 100)])], [0]);
  assert.deepEqual([...notesThatFit([g(100, 100), g(260, 100, true)])], [1]);
  assert.deepEqual([...notesThatFit([g(100, 100), g(600, 100), g(900, 100, false, null)])].sort(), [0, 1]);
});
