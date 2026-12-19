import assert from "node:assert/strict";
import { test } from "node:test";
import { plainSummaryVi } from "../src/lib/vocab.ts";

test("câu bàn giao không còn mã bằng chứng, giữ nguyên phần người đọc cần", () => {
  const raw = "Số người: 3 người. Mức: P1; nguy hiểm: nước dâng. Bằng chứng: bao_cao_doc_lap ev-25d122758a, vung_ngap ev-79dfe8f69f, mua ev-1a2b. Độ tin cậy: 0.35.";
  assert.equal(
    plainSummaryVi(raw),
    "Số người: 3 người. Mức: P1; nguy hiểm: nước dâng. Bằng chứng: tin báo, vùng ngập, lượng mưa. Độ tin cậy: 0.35.",
  );
});
