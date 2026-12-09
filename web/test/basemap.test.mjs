// Nền bản đồ ngoại tuyến. Chạy: pnpm test (node --test, không cần máy chủ web).
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import * as protomaps from "@protomaps/basemaps";
import { BASEMAP_ATTRIBUTION, basemapStyle } from "@/components/map/basemap";
import { TILES_URL } from "@/lib/config";

const ORIGIN = "http://127.0.0.1:3000";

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

  test("ghi công OpenStreetMap (ODbL) và Protomaps trên nguồn nền", () => {
    const style = basemapStyle({ tiles: true, labels: false }, ORIGIN, protomaps);
    assert.equal(style.sources.protomaps.attribution, BASEMAP_ATTRIBUTION);
    assert.match(BASEMAP_ATTRIBUTION, /OpenStreetMap/);
    assert.match(BASEMAP_ATTRIBUTION, /Protomaps/);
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
