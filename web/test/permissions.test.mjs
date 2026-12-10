import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { canDecidePriority, REASON_PII_HINT, visibleTab } from "../src/lib/permissions.ts";

describe("canDecidePriority (F13 T013)", () => {
  it("chỉ cán bộ trực xã và người chỉ huy được đổi mức, duyệt", () => {
    assert.equal(canDecidePriority("truc_xa"), true);
    assert.equal(canDecidePriority("chi_huy"), true);
    assert.equal(canDecidePriority("doi_truong"), false);
  });

  it("vai lạ, rỗng hoặc thiếu thì không được", () => {
    for (const r of ["", "quan_tri", "TRUC_XA", "truc_xa ", null, undefined]) {
      assert.equal(canDecidePriority(r), false, String(r));
    }
  });

  it("lời nhắc dữ liệu cá nhân đúng câu của spec", () => {
    assert.equal(REASON_PII_HINT, "Không ghi họ tên, số điện thoại");
  });
});

describe("visibleTab", () => {
  const base = { pendingReview: true, noLocation: false };

  it("đội trưởng không mở được Duyệt hay Đổi mức, vẫn có Gọi lại và Ghim vị trí", () => {
    const o = { ...base, role: "doi_truong" };
    assert.equal(visibleTab("duyet", o), "goi-lai");
    assert.equal(visibleTab("doi-muc", o), "goi-lai");
    assert.equal(visibleTab("goi-lai", o), "goi-lai");
    assert.equal(visibleTab("ghim", o), "ghim");
  });

  it("sự vụ chưa có vị trí thì thẻ thay thế là Ghim vị trí", () => {
    assert.equal(visibleTab("doi-muc", { ...base, role: "doi_truong", noLocation: true }), "ghim");
  });

  it("người trực mở được Duyệt khi sự vụ chờ duyệt, không thì về thẻ mặc định", () => {
    assert.equal(visibleTab("duyet", { ...base, role: "truc_xa" }), "duyet");
    assert.equal(visibleTab("duyet", { ...base, role: "truc_xa", pendingReview: false }), "goi-lai");
    assert.equal(visibleTab("doi-muc", { ...base, role: "chi_huy" }), "doi-muc");
  });
});
