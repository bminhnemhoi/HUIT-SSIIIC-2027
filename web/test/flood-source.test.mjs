// Nhãn nguồn vùng ngập theo thuộc tính `source` của từng vùng (F12 T058, AC-F12-16). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { floodSourceVi, floodSourcesVi } from "@/components/map/incident-layers";

describe("floodSourceVi — nguồn từng vùng ngập", () => {
  test("vùng tổng hợp của bản demo ghi đúng chữ 'dữ liệu tổng hợp'", () => {
    assert.equal(floodSourceVi("minh_hoa_tong_hop"), "dữ liệu tổng hợp");
  });

  test("lớp thật Copernicus EMSR848 ghi tên nguồn, không lẫn với dữ liệu tổng hợp", () => {
    assert.equal(floodSourceVi("copernicus_emsr848"), "Copernicus EMSR848");
    assert.equal(floodSourceVi("EMSR848"), "Copernicus EMSR848");
  });

  test("nguồn lạ hoặc thiếu không hiện mã kỹ thuật", () => {
    assert.equal(floodSourceVi(""), "chưa rõ nguồn");
    assert.equal(floodSourceVi(null), "chưa rõ nguồn");
    assert.equal(floodSourceVi("some_layer_v2"), "nguồn khác");
  });
});

describe("floodSourcesVi — dòng nguồn của chú giải và góc bản đồ", () => {
  const zones = (...sources) => ({ features: sources.map((source) => ({ properties: { source } })) });

  test("chỉ có vùng tổng hợp hoặc chỉ có vùng thật thì ghi đúng một nguồn", () => {
    assert.equal(floodSourcesVi(zones("minh_hoa_tong_hop", "minh_hoa_tong_hop")), "dữ liệu tổng hợp");
    assert.equal(floodSourcesVi(zones("copernicus_emsr848")), "Copernicus EMSR848");
  });

  test("hai loại vùng cùng lúc thì ghi cả hai, không gộp vùng thật vào dữ liệu tổng hợp", () => {
    assert.equal(floodSourcesVi(zones("copernicus_emsr848", "minh_hoa_tong_hop")), "Copernicus EMSR848 và dữ liệu tổng hợp");
  });

  test("chưa có vùng nào thì không nêu nguồn", () => {
    assert.equal(floodSourcesVi(zones()), null);
    assert.equal(floodSourcesVi(undefined), null);
  });
});
