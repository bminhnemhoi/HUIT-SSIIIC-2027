// Tên sản phẩm trên giao diện: mặc định là Kairos (DESIGN.md H-07); đổi được lúc build
// bằng NEXT_PUBLIC_TEN_SAN_PHAM. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { DEFAULT_PRODUCT_NAME, resolveProductName } from "@/lib/product-name";

describe("tên sản phẩm hiển thị", () => {
  test("chưa đặt biến hoặc để trống thì dùng tên mặc định", () => {
    assert.equal(DEFAULT_PRODUCT_NAME, "Kairos");
    for (const raw of [undefined, "", "   ", "\t\n"]) {
      assert.equal(resolveProductName(raw), DEFAULT_PRODUCT_NAME, JSON.stringify(raw));
    }
  });

  test("đặt tên thì dùng tên đó, gọn khoảng trắng", () => {
    assert.equal(resolveProductName("Kairos"), "Kairos");
    assert.equal(resolveProductName("  Tên   Mẫu \n"), "Tên Mẫu");
  });

  test("tên quá dài bị cắt để không vỡ thanh tiêu đề", () => {
    assert.equal(resolveProductName("x".repeat(100)).length, 40);
  });
});
