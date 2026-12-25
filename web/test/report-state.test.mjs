// Phiếu 12: trạng thái báo cáo (nháp nội bộ / đã duyệt), chế độ vận hành lúc tạo, quyền duyệt và xuất, neo nhật ký
// cho bản in (F17 T016, F41 T047). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { fmtDateTime } from "../src/lib/format.ts";
import {
  canApproveReport,
  canDraftReport,
  canExportApproved,
  modeFromText,
  previewPrintAnchor,
  printAnchorOf,
  reportModeText,
  reportStatusView,
} from "../src/lib/report-state.ts";

const FULL_HASH = "a".repeat(64);
const ANCHOR = { seq: 318, headHash: FULL_HASH, anchoredAt: "2026-12-19T08:00:00+07:00" };

describe("trạng thái báo cáo: nháp nội bộ hay đã duyệt", () => {
  it("chưa lưu thành báo cáo thì là nháp nội bộ, nói rõ chưa lưu", () => {
    const v = reportStatusView(null);
    assert.equal(v.text, "Nháp nội bộ");
    assert.equal(v.tone, "warn");
    assert.match(v.detail, /chưa lưu/);
  });

  it("bản nháp đã lưu nêu lúc lưu và người lưu, không trông như đã duyệt", () => {
    const v = reportStatusView({
      status: "nhap",
      created_at: "2026-12-19T08:05:00+07:00",
      created_by: "truc-xa-demo",
    });
    assert.equal(v.text, "Nháp nội bộ");
    assert.equal(v.tone, "warn");
    assert.match(v.detail, /truc-xa-demo/);
    assert.match(v.detail, /chưa được duyệt/);
  });

  it("bản đã duyệt nêu ai duyệt và lúc nào", () => {
    const approvedAt = "2026-12-19T09:30:00+07:00";
    const v = reportStatusView({
      status: "da_duyet",
      approval: { approver_id: "chi-huy-demo", approved_at: approvedAt },
    });
    assert.equal(v.text, "Đã duyệt");
    assert.equal(v.tone, "ok");
    assert.match(v.detail, /chi-huy-demo/);
    // So với chính hàm định dạng đang dùng để câu không phụ thuộc múi giờ máy chạy kiểm thử.
    assert.ok(v.detail.includes(fmtDateTime(approvedAt)), v.detail);
  });
});

describe("chế độ vận hành lúc tạo", () => {
  it("ghi đúng tên chế độ khi backend gửi; thiếu thì nói chưa rõ", () => {
    assert.equal(reportModeText("OFFLINE"), "Chế độ vận hành lúc tạo: Offline");
    assert.equal(reportModeText("ONLINE"), "Chế độ vận hành lúc tạo: Trực tuyến");
    assert.equal(reportModeText(null), "Chế độ vận hành lúc tạo: chưa rõ");
  });

  it("đọc chế độ từ văn bản xem nhanh; không có dòng đó thì trả null", () => {
    assert.equal(modeFromText("BÁO CÁO\nChế độ vận hành: OFFLINE\nThời điểm: …"), "OFFLINE");
    assert.equal(modeFromText("Chế độ vận hành: DEGRADED"), "DEGRADED");
    assert.equal(modeFromText("Báo cáo không có chế độ"), null);
    assert.equal(modeFromText(null), null);
  });
});

describe("quyền duyệt và xuất báo cáo", () => {
  it("chỉ người chỉ huy thấy nút duyệt, và chỉ khi bản đang xem là nháp đã lưu", () => {
    assert.equal(canApproveReport("chi_huy", "nhap"), true);
    assert.equal(canApproveReport("chi_huy", "da_duyet"), false);
    assert.equal(canApproveReport("truc_xa", "nhap"), false);
    assert.equal(canApproveReport("quan_tri", "nhap"), false);
    assert.equal(canApproveReport("chi_huy", null), false);
    assert.equal(canApproveReport("chi_huy", undefined), false);
  });

  it("xuất bản đã duyệt chỉ bật khi đã duyệt và không đang tải", () => {
    assert.equal(canExportApproved("da_duyet"), true);
    assert.equal(canExportApproved("nhap"), false);
    assert.equal(canExportApproved(null), false);
    assert.equal(canExportApproved("da_duyet", true), false);
  });

  it("lập nháp: cán bộ trực xã, người chỉ huy, quản trị; đội trưởng không", () => {
    for (const r of ["truc_xa", "chi_huy", "quan_tri"]) assert.equal(canDraftReport(r), true, r);
    assert.equal(canDraftReport("doi_truong"), false);
    assert.equal(canDraftReport(null), false);
  });
});

describe("neo nhật ký cho bản in (PrintMeta)", () => {
  it("neo lấy từ dữ liệu báo cáo lúc tạo, kèm thời điểm lấy neo", () => {
    assert.deepEqual(
      printAnchorOf({
        ledger_anchor: { seq: 318, hash: FULL_HASH },
        anchor_taken_at: ANCHOR.anchoredAt,
      }),
      ANCHOR,
    );
  });

  it("không có neo thì trả null để bản in ghi chưa có neo, không bịa số", () => {
    assert.equal(printAnchorOf(null), null);
    assert.equal(printAnchorOf({ status: "nhap" }), null);
    assert.equal(printAnchorOf({ ledger_anchor: null }), null);
  });

  it("bản xem nhanh lấy neo kèm thông tin từ máy chủ; thiếu thì null", () => {
    assert.deepEqual(previewPrintAnchor({ seq: 9, hash: FULL_HASH }, "2026-12-19T08:00:00+07:00"), {
      seq: 9,
      headHash: FULL_HASH,
      anchoredAt: "2026-12-19T08:00:00+07:00",
    });
    assert.equal(previewPrintAnchor(null, "2026-12-19T08:00:00+07:00"), null);
    assert.equal(previewPrintAnchor(undefined, undefined), null);
  });
});
