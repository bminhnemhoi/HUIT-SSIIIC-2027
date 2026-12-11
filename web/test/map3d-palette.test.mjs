// Bảng màu 3D: đủ cách biệt với màu mức ưu tiên và chuyển mượt về màu gốc. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import { deltaE, lerpHex, PALETTE_3D } from "@/components/map3d/palette";

describe("PALETTE_3D", () => {
  test("mọi màu 3D cách P1, P2 và chờ người duyệt từ 40 trở lên", () => {
    for (const [name, hex] of Object.entries(PALETTE_3D)) {
      for (const key of ["P1", "P2", "CHO_NGUOI_DUYET"]) {
        const d = deltaE(hex, MAP_COLORS[key]);
        assert.ok(d >= 40, `${name} ${hex} chỉ cách ${key} ${d.toFixed(1)}`);
      }
    }
  });
  test("mọi màu 3D cách P3 (xám xanh, gần nhất) từ 30 trở lên", () => {
    for (const [name, hex] of Object.entries(PALETTE_3D)) {
      const d = deltaE(hex, MAP_COLORS.P3);
      assert.ok(d >= 30, `${name} ${hex} chỉ cách P3 ${d.toFixed(1)}`);
    }
  });
  test("nước mô phỏng khác màu vùng ngập thật", () => {
    assert.ok(deltaE(PALETTE_3D.nuoc_mo_phong, MAP_COLORS.flood) >= 15);
  });
  test("mọi màu là mã #rrggbb", () => {
    for (const hex of Object.values(PALETTE_3D)) assert.match(hex, /^#[0-9a-f]{6}$/);
  });
});

describe("lerpHex", () => {
  test("đầu mút trả đúng màu", () => {
    assert.equal(lerpHex("#000000", "#ffffff", 0), "#000000");
    assert.equal(lerpHex("#000000", "#ffffff", 1), "#ffffff");
  });
  test("kẹp t ngoài [0, 1]", () => {
    assert.equal(lerpHex("#102030", "#405060", 2), "#405060");
    assert.equal(lerpHex("#102030", "#405060", -1), "#102030");
  });
  test("nội suy trong không gian tuyến tính nên giữa đen và trắng sáng hơn xám sRGB 50%", () => {
    const mid = lerpHex("#000000", "#ffffff", 0.5);
    assert.ok(parseInt(mid.slice(1, 3), 16) > 0x80);
  });
});
