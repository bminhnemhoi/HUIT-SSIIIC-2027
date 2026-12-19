// Tên sản phẩm trên giao diện: mã trong repo giữ chỗ giữ tên (AGENTS.md mục 1); máy demo đặt tên thật lúc build
// bằng NEXT_PUBLIC_TEN_SAN_PHAM. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { PRODUCT_NAME_PLACEHOLDER, resolveProductName } from "@/lib/product-name";

describe("tên sản phẩm hiển thị", () => {
  test("chưa đặt biến hoặc để trống thì dùng chỗ giữ tên", () => {
    assert.equal(PRODUCT_NAME_PLACEHOLDER, "[Tên dự án]");
    for (const raw of [undefined, "", "   ", "\t\n"]) {
      assert.equal(resolveProductName(raw), PRODUCT_NAME_PLACEHOLDER, JSON.stringify(raw));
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
