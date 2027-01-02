// Nền bản đồ ngoại tuyến và khung khóa Đắk Lắk. Chạy: pnpm test (node --test, không cần máy chủ web).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";
import * as protomaps from "@protomaps/basemaps";
import { BASEMAP_ATTRIBUTION, basemapStyle } from "@/components/map/basemap";
import { inMapArea } from "@/components/map/geo";
import { BASEMAP_ASSETS, DEFAULT_BOUNDS, DEFAULT_CENTER, MAP_MAX_BOUNDS, TILES_URL, VN_MIN_ZOOM, VN_PROVINCES_URL, VN_VIEW_BOUNDS } from "@/lib/config";

const WEB = fileURLToPath(new URL("..", import.meta.url));
const REFERENCE = new URL("../../data/reference/", import.meta.url);
const SCENARIO = new URL("../../data/scenarios/S1-dong-dak-lak-2025-11/", import.meta.url);
const ORIGIN = "http://127.0.0.1:3000";

/**
 * Tỉnh Đắk Lắk sau sáp nhập 1/7/2025 = Đắk Lắk cũ (12°09′45″–13°25′06″ B, 107°28′57″–108°59′37″ Đ)
 * + Phú Yên cũ (12°42′36″–13°41′28″ B, 108°40′40″–109°27′47″ Đ, Mũi Điện là điểm cực đông).
 * Đối chiếu: tâm 102 xã/phường mới theo vietnamadminunits nằm trong 12,23–13,63 B, 107,65–109,39 Đ.
 */
const PROVINCE = [
  [107.48, 12.16],
  [109.47, 13.7],
];
/** Khung bao gần đúng hai quần đảo; không bao giờ được lọt vào khung nhìn. */
const HOANG_SA = [
  [111.0, 15.6],
  [113.0, 17.2],
];
const TRUONG_SA = [
  [111.3, 6.0],
  [117.9, 11.6],
];

const [[W, S], [E, N]] = MAP_MAX_BOUNDS;
const inside = ([lon, lat]) => inMapArea(lon, lat);
const intersects = ([[w, s], [e, n]]) => w <= E && e >= W && s <= N && n >= S;
const readJson = (url) => JSON.parse(readFileSync(url, "utf8"));
/** Kế hoạch mà scripts/fetch-tiles.mjs in ra khi chạy không có --run (không tải gì). */
function fetchPlan(...args) {
  const r = spawnSync(process.execPath, ["scripts/fetch-tiles.mjs", ...args], { cwd: WEB, encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
  return r.stdout;
}

/** Mức zoom vừa khít một khung lon/lat trong khung nhìn rộng×cao px (Web Mercator, ô 512 px như MapLibre). */
function fitZoom([[w, s], [e, n]], width, height) {
  const y = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
  const zx = Math.log2((width * 360) / (512 * (e - w)));
  const zy = Math.log2((height * 2 * Math.PI) / (512 * (y(n) - y(s))));
  return Math.min(zx, zy);
}

describe("khung khóa bản đồ", () => {
  test("bao trọn tỉnh Đắk Lắk sau sáp nhập, kể cả bờ biển Phú Yên cũ, với lề nhỏ", () => {
    const margins = [
      PROVINCE[0][0] - W,
      PROVINCE[0][1] - S,
      E - PROVINCE[1][0],
      N - PROVINCE[1][1],
    ];
    for (const m of margins) {
      assert.ok(m >= 0.15 && m <= 0.5, `lề ${m.toFixed(2)}° phải trong 0,15–0,5°`);
    }
  });

  test("không bao giờ chạm Hoàng Sa, Trường Sa (cách ít nhất 1° kinh)", () => {
    assert.equal(intersects(HOANG_SA), false);
    assert.equal(intersects(TRUONG_SA), false);
    assert.ok(Math.min(HOANG_SA[0][0], TRUONG_SA[0][0]) - E >= 1);
  });

  test("chứa khung mặc định, đội cứu hộ, vùng ngập và mọi tọa độ của kịch bản S1", () => {
    assert.ok(inside(DEFAULT_CENTER));
    for (const corner of DEFAULT_BOUNDS) assert.ok(inside(corner), `khung mặc định ${corner}`);
    for (const t of readJson(new URL("teams.json", REFERENCE)).teams) {
      assert.ok(inside([t.base_lon, t.base_lat]), `đội ${t.name}`);
    }
    for (const f of readJson(new URL("flood_zones.geojson", REFERENCE)).features) {
      for (const p of f.geometry.coordinates.flat()) assert.ok(inside(p), `vùng ngập ${f.properties.zone_id}`);
    }
    const labels = readFileSync(new URL("labels.jsonl", SCENARIO), "utf8").trim().split("\n").map((l) => JSON.parse(l));
    for (const l of labels.filter((x) => x.lat != null)) assert.ok(inside([l.lon, l.lat]), `tin ${l.msg_id}`);
  });

  test("inMapArea: trong vùng bản đồ thì vẽ được; ngoài vùng (Hà Nội, Hoàng Sa, Trường Sa) thì không", () => {
    assert.equal(inMapArea(109.3, 13.08), true); // Tuy Hòa
    assert.equal(inMapArea(108.04, 12.67), true); // Buôn Ma Thuột
    assert.equal(inMapArea(109.46, 12.87), true); // Mũi Điện
    assert.equal(inMapArea(105.85, 21.03), false);
    assert.equal(inMapArea(112.3, 16.5), false);
    assert.equal(inMapArea(114.3, 11.4), false);
  });

  test("tầm cả nước: lùi hết cỡ thấy trọn Việt Nam kèm Hoàng Sa, Trường Sa từ ranh giới của chính ta", () => {
    const [[vw, vs], [ve, vn]] = VN_VIEW_BOUNDS;
    for (const [[w, s], [e, n]] of [HOANG_SA, TRUONG_SA, MAP_MAX_BOUNDS]) {
      assert.ok(w >= vw && e <= ve && s >= vs && n <= vn, `khung cả nước phải chứa ${w},${s}`);
    }
    // Khung bản đồ bàn trực trên laptop 1366×768 khoảng 600×520 px: zoom tối thiểu đủ nhỏ để thấy trọn cả nước.
    assert.ok(fitZoom(VN_VIEW_BOUNDS, 600, 520) >= VN_MIN_ZOOM - 0.5);
    // Ngoài Đắk Lắk chỉ vẽ ranh tỉnh của ta, có đủ hai quần đảo, nên không có nhãn thiếu hay nhãn nước ngoài.
    const provinces = readJson(new URL(`../public${VN_PROVINCES_URL}`, import.meta.url));
    const names = provinces.features.map((f) => f.properties.name);
    assert.ok(names.includes("Quần đảo Hoàng Sa") && names.includes("Quần đảo Trường Sa"));
    assert.equal(provinces.features.filter((f) => !f.properties.isArchipelago).length, 34);
  });

  test("scripts/fetch-tiles.mjs cắt nền đúng khung khóa (không có ô trống trong khung nhìn)", () => {
    const plan = fetchPlan();
    const bbox = /--bbox=([-\d.,]+)/.exec(plan)?.[1];
    assert.ok(bbox, plan);
    assert.deepEqual(bbox.split(",").map(Number), MAP_MAX_BOUNDS.flat());
  });
});

describe("kiểu nền bản đồ", () => {
  const layersOf = (files) => basemapStyle(files, ORIGIN, protomaps).layers;
  const textFields = (layers) =>
    layers.filter((l) => l.type === "symbol" && l.layout?.["text-field"]).map((l) => JSON.stringify(l.layout["text-field"]));

  test("có tệp nền và phông: nhãn địa danh tiếng Việt, mọi tài nguyên lấy từ máy cục bộ", () => {
    const style = basemapStyle({ tiles: true, labels: true }, ORIGIN, protomaps);
    assert.equal(style.sources.protomaps.url, `pmtiles://${ORIGIN}${TILES_URL}`);
    assert.ok(style.glyphs.startsWith(`${ORIGIN}/`));
    assert.ok(style.sprite.startsWith(`${ORIGIN}/`));
    const fields = textFields(style.layers);
    assert.ok(fields.length > 0, "phải có lớp nhãn");
    assert.ok(fields.some((f) => f.includes("name:vi")), "nhãn phải ưu tiên name:vi");
  });

  test("scripts/fetch-tiles.mjs --assets tải đủ mọi phông và sprite mà kiểu có nhãn dùng tới", () => {
    const planned = [...fetchPlan("--assets").matchAll(/→ public\/basemaps-assets\/(.+)$/gm)].map((m) => m[1].trim());
    const style = basemapStyle({ tiles: true, labels: true }, ORIGIN, protomaps);
    const fonts = new Set(
      style.layers.flatMap((l) => [...JSON.stringify(l.layout?.["text-font"] ?? []).matchAll(/"(Noto [^"]+)"/g)].map((m) => m[1])),
    );
    assert.ok(fonts.size > 0);
    for (const font of fonts) assert.ok(planned.includes(`fonts/${font}`), `thiếu phông ${font}`);
    const sprite = style.sprite.slice(`${ORIGIN}${BASEMAP_ASSETS}/`.length);
    assert.ok(
      planned.some((p) => sprite.startsWith(`${p}/`)),
      `thiếu sprite ${sprite}`,
    );
  });

  test("tài nguyên tải về mang theo giấy phép: OFL cho phông, văn bản MIT của tangrams/icons cho sprite", () => {
    const planned = [...fetchPlan("--assets").matchAll(/→ public\/basemaps-assets\/(.+)$/gm)].map((m) => m[1].trim());
    assert.ok(planned.includes("fonts/OFL.txt"), "thiếu OFL.txt của phông");
    assert.ok(planned.includes("sprites/LICENSE.md"), "thiếu giấy phép MIT của sprite");
    // MIT đòi kèm dòng bản quyền và lời cho phép theo mọi bản sao (sprite được phục vụ cho trình duyệt và chép ra USB).
    const mit = readFileSync(new URL("../scripts/licenses/tangrams-icons-LICENSE.md", import.meta.url), "utf8");
    assert.match(mit, /^The MIT License \(MIT\)/);
    assert.match(mit, /Copyright \(c\) 2017 Mapzen/);
    assert.match(mit, /The above copyright notice and this permission notice shall be included in all\s+copies/);
  });

  test("ghi công OpenStreetMap (ODbL) và Protomaps trên nguồn nền", () => {
    const style = basemapStyle({ tiles: true, labels: false }, ORIGIN, protomaps);
    assert.equal(style.sources.protomaps.attribution, BASEMAP_ATTRIBUTION);
    assert.match(BASEMAP_ATTRIBUTION, /OpenStreetMap/);
    assert.match(BASEMAP_ATTRIBUTION, /Protomaps/);
  });

  test("nền không vẽ ranh giới, tên biển, tên đảo hay tên nước của dữ liệu nước ngoài (F12 T032)", () => {
    for (const light of [false, true]) {
      const kept = basemapStyle({ tiles: true, labels: true }, ORIGIN, protomaps, light).layers.map((l) => l.id);
      const all = protomaps.layers("protomaps", protomaps.namedFlavor("dark"), { lang: "vi" }).map((l) => l.id);
      const dropped = all.filter((id) => !kept.includes(id)).sort();
      assert.deepEqual(dropped, ["boundaries", "boundaries_country", "earth_label_islands", "places_country", "water_label_ocean"]);
    }
  });

  test("có tệp nền nhưng chưa có phông: vẽ nền không nhãn, không đòi glyph", () => {
    const style = basemapStyle({ tiles: true, labels: false }, ORIGIN, protomaps);
    assert.equal(style.glyphs, undefined);
    assert.deepEqual(textFields(style.layers), []);
  });

  test("chưa có tệp nền: chỉ nền giấy (lưới 0,1° vẽ thêm khi bản đồ tải xong)", () => {
    const style = basemapStyle({ tiles: false, labels: false }, ORIGIN, protomaps);
    assert.deepEqual(Object.keys(style.sources), []);
    assert.deepEqual(
      layersOf({ tiles: false, labels: false }).map((l) => l.type),
      ["background"],
    );
  });
});
