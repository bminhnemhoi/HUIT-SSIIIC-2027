// Dữ liệu độ cao Copernicus GLO-30 cho sa bàn: đọc, nội suy, nền cục bộ quanh điểm nhấn, và tính toàn vẹn của tệp đi kèm.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { COVER_RADIUS_M, dsmAt, localGround, parseDem, reliefOf } from "@/components/map3d/dem";

/** Cửa sổ giả 20x20, ô 0,01°, độ cao tăng 5 m mỗi cột về phía đông (đơn vị decimét trong tệp). */
function rampDem(slopePerCol = 50) {
  const cols = 20, rows = 20;
  const data = new Int16Array(cols * rows);
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) data[j * cols + i] = 1000 + i * slopePerCol;
  const meta = { version: 1, unit: "decimetre", cell_deg: 0.01, notice: "n", disclaimer: "d", windows: [{ id: "W", west: 109, north: 13, cols, rows, offset: 0 }] };
  return parseDem(meta, data.buffer);
}

const mLng = (lat) => 111320 * Math.cos((lat * Math.PI) / 180);

describe("dsmAt", () => {
  const dem = rampDem();
  test("nội suy song tuyến giữa tâm các ô (decimét → mét)", () => {
    // Tâm ô cột 3 nằm ở kinh độ 109 + 3,5 * 0,01.
    assert.ok(Math.abs(dsmAt(dem, 109.035, 12.9) - (100 + 3 * 5)) < 1e-9);
    assert.ok(Math.abs(dsmAt(dem, 109.04, 12.9) - (100 + 3.5 * 5)) < 1e-9);
  });
  test("ngoài cửa sổ hoặc sát mép (ngoài tâm ô ngoài cùng) thì không có giá trị", () => {
    assert.equal(dsmAt(dem, 108.99, 12.9), null);
    assert.equal(dsmAt(dem, 109.2, 12.9), null);
    assert.equal(dsmAt(dem, 109.1, 13.01), null);
    assert.equal(dsmAt(dem, 109.1, 12.79), null);
    assert.equal(dsmAt(dem, Number.NaN, 12.9), null);
  });
});

describe("localGround", () => {
  const dem = rampDem();
  const centre = [109.1, 12.9];
  test("độ cao tương đối so với điểm nhấn: tại tâm bằng 0, dốc tăng về phía đông, giảm về phía tây, không đổi theo bắc nam", () => {
    const g = localGround(dem, centre);
    assert.ok(g, "phải phủ được vùng 250 m quanh điểm");
    assert.equal(g(0, 0), 0);
    const perMetre = 5 / (0.01 * mLng(12.9)); // 5 m mỗi 0,01° kinh độ
    assert.ok(Math.abs(g(100, 0) - 100 * perMetre) < 1e-6);
    assert.ok(Math.abs(g(-100, 0) + 100 * perMetre) < 1e-6);
    assert.ok(Math.abs(g(0, 150) - 0) < 1e-9);
  });
  test("không kéo cảnh lên không trung: nền tại tâm luôn về 0 dù độ cao tuyệt đối là 105 m", () => {
    assert.equal(localGround(dem, centre)(0, 0), 0);
  });
  test("điểm nhấn cách mép cửa sổ ít hơn bán kính che phủ thì không dùng (nền phẳng), kẻo một nửa cảnh thiếu dữ liệu", () => {
    assert.equal(localGround(dem, [109.0009, 12.9]), null);
    assert.equal(localGround(dem, [109.1, 12.8]), null);
    assert.equal(localGround(dem, [110, 12.9]), null);
    assert.ok(COVER_RADIUS_M >= 224, "phải phủ hết mặt nền của sa bàn (bán kính 200 m x 1,12)");
  });
  test("ra khỏi vùng 250 m thì giữ giá trị mép, không văng ra vô cực", () => {
    const g = localGround(dem, centre);
    assert.ok(Number.isFinite(g(5000, -5000)));
  });
});

describe("reliefOf", () => {
  test("chênh cao lớn nhất trong đĩa bán kính cho trước", () => {
    const dem = rampDem(50);
    const g = localGround(dem, [109.1, 12.9]);
    const perMetre = 5 / (0.01 * mLng(12.9));
    const r = reliefOf(g, 200);
    assert.ok(Math.abs(r - 2 * 200 * perMetre) < 0.05, `${r}`);
    assert.equal(reliefOf(() => 0, 200), 0);
  });
});

describe("parseDem", () => {
  test("từ chối tệp sai phiên bản, sai đơn vị hoặc cửa sổ vượt quá dữ liệu", () => {
    const ok = { version: 1, unit: "decimetre", cell_deg: 0.01, notice: "n", disclaimer: "d", windows: [{ id: "W", west: 109, north: 13, cols: 4, rows: 4, offset: 0 }] };
    const buf = new Int16Array(16).buffer;
    assert.ok(parseDem(ok, buf));
    assert.throws(() => parseDem({ ...ok, version: 2 }, buf));
    assert.throws(() => parseDem({ ...ok, unit: "m" }, buf));
    assert.throws(() => parseDem({ ...ok, windows: [{ ...ok.windows[0], cols: 5 }] }, buf));
    assert.throws(() => parseDem({ ...ok, windows: [{ ...ok.windows[0], offset: 3 }] }, buf));
    assert.throws(() => parseDem(null, buf));
  });
});

describe("tệp s1-glo30 đi kèm", () => {
  const dir = new URL("../public/dem/", import.meta.url);
  const meta = JSON.parse(readFileSync(new URL("s1-glo30.json", dir), "utf8"));
  const bin = readFileSync(new URL("s1-glo30.bin", dir));

  test("mã băm và kích thước khớp với mô tả (tệp không bị sửa hay cắt dở)", () => {
    assert.equal(bin.length, meta.bin_bytes);
    assert.equal(createHash("sha256").update(bin).digest("hex"), meta.bin_sha256);
  });
  test("mang đủ câu ghi nguồn bắt buộc của giấy phép Copernicus WorldDEM-30", () => {
    assert.match(meta.notice, /^produced using Copernicus WorldDEM-30 © DLR e\.V\. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved$/);
    assert.match(meta.disclaimer, /do not incur any liability for any use of the Copernicus WorldDEM-30/);
    assert.equal(meta.inputs.length, 2);
    assert.ok(meta.inputs.every((i) => /^[0-9a-f]{64}$/.test(i.sha256) && /^[0-9a-f]{32}$/.test(i.md5)));
  });
  test("đọc được, mỗi vùng ngập có một cửa sổ và tâm vùng nằm trong cửa sổ đó", () => {
    const dem = parseDem(meta, bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
    const zones = JSON.parse(readFileSync(new URL("../../data/reference/flood_zones.geojson", import.meta.url), "utf8")).features;
    assert.equal(dem.meta.windows.length, zones.length);
    for (const f of zones) {
      const ring = f.geometry.coordinates[0].slice(0, -1);
      const c = [ring.reduce((s, p) => s + p[0], 0) / ring.length, ring.reduce((s, p) => s + p[1], 0) / ring.length];
      const h = dsmAt(dem, c[0], c[1]);
      assert.ok(h !== null && h > -10 && h < 1500, `${f.properties.zone_id}: ${h}`);
      assert.ok(localGround(dem, c), `${f.properties.zone_id} phải phủ được vùng 250 m`);
    }
  });
});

describe("terrainTextVi", () => {
  test("không có DEM: nói rõ nền phẳng", async () => {
    const { terrainTextVi } = await import("@/components/map3d/dem");
    assert.match(terrainTextVi(null), /nền phẳng/);
  });
  test("có DEM: nêu nguồn, độ phân giải và chênh cao; gần phẳng thì nói gần phẳng", async () => {
    const { terrainTextVi } = await import("@/components/map3d/dem");
    const t = terrainTextVi(7.34);
    assert.match(t, /Copernicus GLO-30/);
    assert.match(t, /30 m/);
    assert.match(t, /7,3 m/);
    assert.doesNotMatch(t, /gần như phẳng/i);
    assert.match(terrainTextVi(0.8), /gần như phẳng/i);
  });
});

describe("loadS1Dem", () => {
  const metaJson = { version: 1, unit: "decimetre", cell_deg: 0.01, notice: "n", disclaimer: "d", windows: [{ id: "W", west: 109, north: 13, cols: 4, rows: 4, offset: 0 }] };
  const fakeFetch = (calls, fail = false) => async (url) => {
    calls.push(String(url));
    if (fail) throw new Error("mất mạng");
    if (String(url).endsWith(".json")) return { ok: true, json: async () => metaJson };
    return { ok: true, arrayBuffer: async () => new Int16Array(16).buffer };
  };

  test("nạp hai tệp một lần và dùng lại kết quả cho các lần gọi sau", async () => {
    const { loadS1Dem, resetDemCache } = await import("@/components/map3d/dem-loader");
    resetDemCache();
    const calls = [];
    const [a, b] = await Promise.all([loadS1Dem(fakeFetch(calls)), loadS1Dem(fakeFetch(calls))]);
    assert.ok(a && a === b);
    assert.equal(calls.length, 2);
    assert.deepEqual(calls.map((u) => u.split("/").pop()).sort(), ["s1-glo30.bin", "s1-glo30.json"]);
  });

  test("lỗi mạng hoặc tệp hỏng thì trả null (sa bàn dùng nền phẳng) và lần sau được thử lại", async () => {
    const { loadS1Dem, resetDemCache } = await import("@/components/map3d/dem-loader");
    resetDemCache();
    assert.equal(await loadS1Dem(fakeFetch([], true)), null);
    const bad = async () => ({ ok: false, status: 404 });
    assert.equal(await loadS1Dem(bad), null);
    const calls = [];
    assert.ok(await loadS1Dem(fakeFetch(calls)), "lần thử lại sau lỗi phải nạp được");
  });
});
