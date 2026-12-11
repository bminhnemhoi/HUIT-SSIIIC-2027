// Cháy rừng minh họa: trường thời điểm cháy tới (đường đi ngắn nhất có hướng), trạng thái cây, thống kê và lớp vẽ.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import { buildScene } from "@/components/map3d/build-scene";
import {
  BURN_S,
  createFireField,
  FIRE_GRID,
  FIRE_RATE_M_S,
  fireStats,
  FIRE_3D,
  STATIC_FIRE_S,
  treeState,
} from "@/components/map3d/fire";
import { MAX_FLAMES } from "@/components/map3d/fire-fx";
import { deltaE } from "@/components/map3d/palette";

const house = (x, z) => ({ type: "nha_thap", x, z, w: 8, d: 8, h: 6, rotY: 0, simulated: true });
const tree = (x, z) => ({ type: "cay", x, z, w: 4, d: 4, h: 9, rotY: 0, simulated: true });
const forest = (n) => Array.from({ length: n }, (_, i) => tree(((i % 20) - 10) * 18, (Math.floor(i / 20) - 5) * 18));

describe("createFireField", () => {
  test("tại điểm châm thời điểm bằng 0; mọi nơi hữu hạn và không âm", () => {
    const f = createFireField(0, 2, { x: 0, z: 0 });
    assert.equal(f.arrival(0, 0), 0);
    for (let x = -240; x <= 240; x += 40) for (let z = -240; z <= 240; z += 40) assert.ok(Number.isFinite(f.arrival(x, z)) && f.arrival(x, z) >= 0);
    assert.ok(f.maxArrival > 0 && Number.isFinite(f.maxArrival));
    assert.equal(FIRE_GRID, 65);
  });
  test("nền phẳng: xa hơn thì cháy tới muộn hơn; gió thổi về đông nên phía đông cháy tới sớm hơn phía tây", () => {
    const f = createFireField(0, 2, { x: 0, z: 0 });
    assert.ok(f.arrival(40, 0) < f.arrival(120, 0));
    assert.ok(f.arrival(100, 0) < f.arrival(-100, 0));
    // Theo trục nam bắc (vuông góc với gió) hai phía đối xứng.
    assert.ok(Math.abs(f.arrival(0, 100) - f.arrival(0, -100)) < 3);
  });
  test("lên dốc cháy nhanh hơn xuống dốc cùng khoảng cách", () => {
    const ground = (_x, z) => -0.3 * z; // thấp dần về nam (z tăng): bắc cao hơn
    const f = createFireField(ground, 2, { x: 0, z: 0 });
    assert.ok(f.arrival(0, -100) < f.arrival(0, 100), `${f.arrival(0, -100)} so với ${f.arrival(0, 100)}`);
  });
  test("mức mạnh cháy tới sớm hơn mức nhẹ ở mọi điểm", () => {
    const a = createFireField(0, 1, { x: 0, z: 0 });
    const c = createFireField(0, 3, { x: 0, z: 0 });
    for (const [x, z] of [[30, 0], [-80, 40], [150, -60]]) assert.ok(c.arrival(x, z) < a.arrival(x, z));
    assert.ok(FIRE_RATE_M_S[3] > FIRE_RATE_M_S[2] && FIRE_RATE_M_S[2] > FIRE_RATE_M_S[1]);
  });
  test("không cho điểm châm thì chọn chỗ thấp nhất trên vòng; nền phẳng thì lấy phía tây nam", () => {
    const f = createFireField((x) => 0.2 * x, 2); // thấp nhất ở phía tây
    assert.ok(f.origin.x < 0);
    const flat = createFireField(0, 2);
    assert.ok(flat.origin.x < 0 && flat.origin.z > 0);
    assert.equal(f.arrival(f.origin.x, f.origin.z) < 5, true);
  });
});

describe("treeState", () => {
  test("chưa tới, đang cháy, đã cháy trụi theo mốc T và T + BURN_S", () => {
    assert.equal(treeState(10, 20), 0);
    assert.equal(treeState(20, 20), 1);
    assert.equal(treeState(20 + BURN_S - 0.01, 20), 1);
    assert.equal(treeState(20 + BURN_S, 20), 2);
    assert.equal(treeState(1e6, 20), 2);
  });
});

describe("fireStats", () => {
  test("đếm nhà và cây bị cháy tới sau thời gian tĩnh; mức mạnh không ít hơn mức nhẹ; nhà xa chưa tới ở mức nhẹ", () => {
    const objs = [house(-100, 60), house(200, 0), house(-230, -200), tree(-90, 50), tree(220, 10)];
    const s1 = fireStats(objs, 0, 1, { x: -100, z: 60 });
    const s3 = fireStats(objs, 0, 3, { x: -100, z: 60 });
    assert.equal(s3.houses, 3);
    assert.equal(s3.trees, 2);
    assert.ok(s1.burnedHouses >= 1, "nhà ngay chỗ châm bị cháy");
    assert.ok(s3.burnedHouses >= s1.burnedHouses && s3.burnedTrees >= s1.burnedTrees);
    assert.ok(s1.burnedHouses < 3, "mức nhẹ chưa lan hết");
    assert.ok(STATIC_FIRE_S >= 60 && STATIC_FIRE_S <= 240);
  });
  test("danh sách rỗng", () => {
    assert.deepEqual(fireStats([], 0, 2), { houses: 0, trees: 0, burnedHouses: 0, burnedTrees: 0 });
  });
});

describe("màu cháy rừng", () => {
  test("màu cháy trụi xa màu mức ưu tiên (đỏ, cam, vàng)", () => {
    for (const p of [MAP_COLORS.P1, MAP_COLORS.P2, MAP_COLORS.CHO_NGUOI_DUYET]) assert.ok(deltaE(FIRE_3D.chay, p) >= 30, p);
  });
});

describe("buildScene: cháy rừng", () => {
  const scene = { kind: "rungnui", objects: [...forest(160), house(-100, 50), house(100, -50)], seed: 1, realShare: 0 };
  const flames = (built) => built.group.getObjectByName("lua");
  const smoke = (built) => built.group.getObjectByName("khoi");
  test("lửa và khói ẩn khi chưa có sự kiện; hiện khi cháy rừng; tính vào số lần vẽ sự kiện", () => {
    const built = buildScene(scene, { groundY: 0 });
    assert.equal(flames(built).visible, false);
    assert.equal(smoke(built).visible, false);
    assert.equal(built.eventDrawCalls, 4);
    built.setEvent({ kind: "chay_rung", level: 2 });
    assert.equal(flames(built).visible, true);
    assert.equal(built.animating(), true);
    built.setEvent({ kind: null, level: 2 });
    assert.equal(flames(built).visible, false);
    assert.equal(built.animating(), false);
    built.dispose();
  });
  test("theo thời gian số ngọn lửa tăng, không vượt MAX_FLAMES; cây đổi màu rồi cháy trụi", () => {
    const built = buildScene(scene, { groundY: 0 });
    const crown = built.group.getObjectByName("tan_cay");
    const before = Array.from(crown.instanceColor.array);
    built.setEvent({ kind: "chay_rung", level: 3 });
    assert.equal(flames(built).count, 0);
    let peak = 0;
    for (let t = 0.1; t <= 12; t += 0.1) {
      built.tick(t);
      peak = Math.max(peak, flames(built).count);
      assert.ok(flames(built).count <= MAX_FLAMES);
    }
    assert.ok(peak > 0, "có ngọn lửa");
    assert.notDeepEqual(Array.from(crown.instanceColor.array), before, "tán cây đổi màu");
    built.setEvent({ kind: null, level: 2 });
    assert.deepEqual(Array.from(crown.instanceColor.array), before, "bỏ sự kiện thì trả màu gốc");
    built.dispose();
  });
  test("tắt chuyển động thì hiện sẵn trạng thái giữa chừng ngay, không diễn biến", () => {
    const built = buildScene(scene, { groundY: 0 });
    built.setMotion(false);
    built.setEvent({ kind: "chay_rung", level: 2 });
    assert.ok(flames(built).count > 0);
    assert.equal(built.animating(), false);
    built.dispose();
  });
  test("lớp phủ nền hiện cho cháy rừng (đất cháy sém)", () => {
    const built = buildScene(scene, { groundY: 0 });
    built.setEvent({ kind: "chay_rung", level: 2 });
    assert.equal(built.group.getObjectByName("nen_phu").visible, true);
    built.dispose();
  });
  test("đổi sang sự kiện khác thì dừng cháy và trả màu nhà", () => {
    const built = buildScene(scene, { groundY: 0 });
    const wall = built.group.getObjectByName("nha_than");
    const before = Array.from(wall.instanceColor.array);
    built.setEvent({ kind: "chay_rung", level: 3 });
    for (let t = 0.1; t <= 25; t += 0.1) built.tick(t);
    built.setEvent({ kind: "han_han", level: 2 });
    assert.deepEqual(Array.from(wall.instanceColor.array), before);
    assert.equal(flames(built).visible, false);
    built.dispose();
  });
});

describe("cháy rừng cùng các hiệu ứng khác", () => {
  const scene = { kind: "rungnui", objects: [...forest(80), house(-60, 30), house(120, -40)], seed: 1, realShare: 0 };
  const colors = (built, name) => Array.from(built.group.getObjectByName(name).instanceColor.array);
  test("bỏ cháy rừng thì nhà ngập vẫn giữ màu ngập, không về màu khô", () => {
    const built = buildScene(scene, { groundY: 0 });
    const dry = colors(built, "nha_than");
    built.setHazard({ water: 3, storm: 0 });
    const flooded = colors(built, "nha_than");
    assert.notDeepEqual(flooded, dry);
    built.setEvent({ kind: "chay_rung", level: 3 });
    for (let t = 0.1; t <= 20; t += 0.1) built.tick(t);
    built.setEvent({ kind: null, level: 2 });
    assert.deepEqual(colors(built, "nha_than"), flooded);
    built.dispose();
  });
  test("hạn hán rồi cháy rừng rồi bỏ: tán cây trở lại màu gốc, không dính màu úa", () => {
    const built = buildScene(scene, { groundY: 0 });
    const base = colors(built, "tan_cay");
    built.setEvent({ kind: "han_han", level: 3 });
    built.setEvent({ kind: "chay_rung", level: 2 });
    built.setEvent({ kind: null, level: 2 });
    assert.deepEqual(colors(built, "tan_cay"), base);
    built.dispose();
  });
  test("đổi mực nước giữa lúc cháy thì màu cháy vẫn còn trên nhà đã bị lửa tới", () => {
    const built = buildScene(scene, { groundY: 0 });
    built.setEvent({ kind: "chay_rung", level: 3 });
    for (let t = 0.1; t <= 40; t += 0.1) built.tick(t);
    const burnt = colors(built, "nha_than");
    built.setHazard({ water: 0.5, storm: 0 });
    // Nhà đã cháy trụi vẫn gần màu than (màu ngập chỉ còn góp phần nhỏ dưới lớp than), không quay về màu ngập hay màu khô.
    const after = colors(built, "nha_than");
    assert.equal(after.length, burnt.length);
    after.forEach((v, i) => assert.ok(Math.abs(v - burnt[i]) < 0.08, `kênh ${i}: ${v} so với ${burnt[i]}`));
    built.dispose();
  });
});
