// Nhãn nguồn vùng ngập theo thuộc tính `source` của từng vùng (F12 T058, AC-F12-16). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { floodSourceVi } from "@/components/map/incident-layers";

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
