import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { canDecidePriority, REASON_PII_HINT, visibleTab } from "../src/lib/permissions.ts";

describe("canDecidePriority (F13 T013)", () => {
  it("chỉ cán bộ trực xã và người chỉ huy được đổi mức, duyệt", () => {
    assert.equal(canDecidePriority("truc_xa"), true);
    assert.equal(canDecidePriority("chi_huy"), true);
    assert.equal(canDecidePriority("doi_truong"), false);
    assert.equal(canDecidePriority("quan_tri"), false, "AC-F13-08 ghi cả quan_tri");
  });

  it("vai lạ, rỗng hoặc thiếu thì không được", () => {
    for (const r of ["", "TRUC_XA", "truc_xa ", null, undefined]) {
      assert.equal(canDecidePriority(r), false, String(r));
    }
  });

  it("lời nhắc dữ liệu cá nhân đúng câu của spec", () => {
    assert.equal(REASON_PII_HINT, "Không ghi họ tên, số điện thoại");
  });
});

describe("visibleTab", () => {
  const base = { pendingReview: true, noLocation: false };
  const tabs = ["duyet", "goi-lai", "ghim", "doi-muc"];

  it("vai ngoài truc_xa, chi_huy không mở được thẻ nào (máy chủ cũng từ chối họ): chỉ xem", () => {
    for (const role of ["doi_truong", "quan_tri", "", "vai_la"]) {
      for (const t of tabs) assert.equal(visibleTab(t, { ...base, role }), null, `${role}/${t}`);
    }
  });

  it("người trực mở được Duyệt khi sự vụ chờ duyệt, không thì về thẻ mặc định", () => {
    assert.equal(visibleTab("duyet", { ...base, role: "truc_xa" }), "duyet");
    assert.equal(visibleTab("duyet", { ...base, role: "truc_xa", pendingReview: false }), "goi-lai");
    assert.equal(visibleTab("duyet", { ...base, role: "truc_xa", pendingReview: false, noLocation: true }), "ghim");
  });

  it("người trực và chỉ huy mở được Gọi lại, Ghim vị trí, Đổi mức", () => {
    for (const role of ["truc_xa", "chi_huy"]) {
      for (const t of ["goi-lai", "ghim", "doi-muc"]) assert.equal(visibleTab(t, { ...base, role }), t, `${role}/${t}`);
    }
  });

  it("ba thao tác trong menu ⋯ theo cùng luật vai: chỉ truc_xa, chi_huy mở được", () => {
    for (const role of ["truc_xa", "chi_huy"]) {
      for (const t of ["sua", "chuyen", "tra-ve"]) assert.equal(visibleTab(t, { ...base, role }), t, `${role}/${t}`);
    }
    for (const role of ["doi_truong", "quan_tri", "", "vai_la"]) {
      for (const t of ["sua", "chuyen", "tra-ve"]) assert.equal(visibleTab(t, { ...base, role }), null, `${role}/${t}`);
    }
  });

  it("đánh giá độc lập chưa chọn mức (blind_pending): không mở được Duyệt và Đổi mức, vẫn Gọi lại và Ghim vị trí", () => {
    for (const role of ["truc_xa", "chi_huy"]) {
      assert.equal(visibleTab("duyet", { ...base, role, blindPending: true }), null, `${role}/duyet`);
      assert.equal(
        visibleTab("doi-muc", { ...base, role, pendingReview: false, blindPending: true }),
        null,
        `${role}/doi-muc`,
      );
      assert.equal(visibleTab("goi-lai", { ...base, role, blindPending: true }), "goi-lai", `${role}/goi-lai`);
      assert.equal(visibleTab("ghim", { ...base, role, blindPending: true }), "ghim", `${role}/ghim`);
    }
    for (const role of ["doi_truong", "quan_tri"]) {
      assert.equal(visibleTab("duyet", { ...base, role, blindPending: true }), null, `${role}/duyet`);
      assert.equal(visibleTab("doi-muc", { ...base, role, blindPending: true }), null, `${role}/doi-muc`);
    }
  });

  it("tách và gộp tin trong menu ⋯ theo cùng luật vai: chỉ truc_xa, chi_huy mở được", () => {
    for (const role of ["truc_xa", "chi_huy"]) {
      for (const t of ["tach", "gop"]) assert.equal(visibleTab(t, { ...base, role }), t, `${role}/${t}`);
    }
    for (const role of ["doi_truong", "quan_tri", "", "vai_la"]) {
      for (const t of ["tach", "gop"]) assert.equal(visibleTab(t, { ...base, role }), null, `${role}/${t}`);
    }
  });
});
