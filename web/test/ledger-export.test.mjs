// Xuất nhật ký (F02 T037): dòng tóm tắt đọc từ chính tệp, vai được xuất, câu báo lỗi. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { ApiError } from "@/lib/api/client";
import { filenameOf } from "@/lib/api/file";
import { LEDGER_EXPORT_ROLES, describeExportError, readExportSummary } from "@/lib/api/ledger-export";
import { describeLedger } from "@/lib/vocab";

const HEAD = "a".repeat(64);
const summary = JSON.stringify({ kind: "summary", entries: 2, head: HEAD, to_seq: 1, audience: "noi_bo" });

test("chỉ chỉ huy và quản trị thấy nút xuất", () => {
  assert.deepEqual([...LEDGER_EXPORT_ROLES].sort(), ["chi_huy", "quan_tri"]);
});

describe("đọc dòng tóm tắt của tệp", () => {
  test("lấy đủ đầu chuỗi 64 ký tự và số bản ghi", () => {
    assert.deepEqual(readExportSummary(`${summary}\n{"seq":0}\n{"seq":1}\n`), { entries: 2, head: HEAD, to_seq: 1 });
    assert.equal(readExportSummary(summary).head, HEAD); // tệp chỉ có dòng tóm tắt
  });
  test("tệp không có dòng tóm tắt thì báo lỗi, không lưu tệp cụt", () => {
    for (const bad of ["", "<html>", '{"seq":0}\n', '{"kind":"summary"}\n']) {
      assert.throws(() => readExportSummary(bad), /dòng tóm tắt/);
    }
  });
});

test("chuỗi đứt: nói rõ chưa xuất tệp nào", () => {
  const d = describeExportError(new ApiError(409, "Chuỗi đứt ở bản ghi 12"));
  assert.match(d.title, /chưa xuất tệp nào/);
  assert.deepEqual(d.lines, ["Chuỗi đứt ở bản ghi 12"]);
});

test("tên tệp máy chủ đặt không mang đường dẫn", () => {
  assert.equal(filenameOf('attachment; filename="nhat-ky-abc.jsonl"'), "nhat-ky-abc.jsonl");
  assert.equal(filenameOf('attachment; filename="../../x"'), null);
  assert.equal(filenameOf(null), null);
});

test("dòng nhật ký của buổi diễn tập có nhãn tiếng Việt", () => {
  const vi = (action, payload = {}) => describeLedger({ seq: 1, at: "2026-12-30T08:00:00Z", actor_kind: "human", actor_id: "x", action, incident_id: null, payload });
  assert.equal(vi("REPLAY:TAM_DUNG").title, "Tạm dừng phát lại kịch bản");
  assert.equal(vi("REPLAY:CHAY_TIEP").title, "Phát tiếp kịch bản");
  assert.match(vi("REPLAY:TUA", { to: "2025-11-19T08:30:00+07:00", injected: 4 }).detail, /08:30.*4 tin vào ngay/);
  assert.equal(vi("MODE:MO_PHONG", { on: true }).title, "Mô phỏng mất mạng khi diễn tập");
  assert.match(vi("MODE:MO_PHONG", { on: true }).detail, /bắt đầu, mạng thật không bị ngắt/);
  assert.equal(vi("MODE:MO_PHONG", { on: false }).detail, "kết thúc");
});
