import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { decisionProvenance, requestTextVi } from "../src/lib/provenance.ts";

const evidence = [{ evidence_id: "ev-1" }, { evidence_id: "ev-2" }, { evidence_id: "ev-3" }];
const triage = (seq, ruleset, model) => ({ seq, action: "TRIAGE", ruleset_version: ruleset, model_version: model });

describe("decisionProvenance (F12 T027)", () => {
  it("đánh dấu đúng bằng chứng được trích, bỏ mã không khớp như ev-none", () => {
    const p = decisionProvenance({ evidence, ledger: [], evidence_ids: ["ev-1", "ev-none", "ev-3", 7] });
    assert.deepEqual([...p.cited].sort(), ["ev-1", "ev-3"]);
    assert.equal(p.citedKnown, true);
  });

  it("chỉ có ev-none thì không dấu nào, nhưng vẫn biết backend đã gửi", () => {
    const p = decisionProvenance({ evidence, ledger: [], evidence_ids: ["ev-none"] });
    assert.equal(p.cited.size, 0);
    assert.equal(p.citedKnown, true);
  });

  it("backend cũ không gửi evidence_ids: không đoán dấu nào", () => {
    const p = decisionProvenance({ evidence, ledger: [] });
    assert.equal(p.cited.size, 0);
    assert.equal(p.citedKnown, false);
  });

  it("phiên bản lấy từ chi tiết trước, rồi mới tới bản ghi TRIAGE mới nhất", () => {
    const ledger = [triage(3, "rules-old", "m-old"), { seq: 9, action: "CALLBACK", ruleset_version: "x", model_version: "y" }, triage(7, "rules-2026.12", "rules-only")];
    const fromLedger = decisionProvenance({ evidence, ledger });
    assert.equal(fromLedger.rulesetVersion, "rules-2026.12");
    assert.equal(fromLedger.modelVersion, "rules-only");
    const fromDetail = decisionProvenance({ evidence, ledger, ruleset_version: "rs-9", model_version: "gemma" });
    assert.equal(fromDetail.rulesetVersion, "rs-9");
    assert.equal(fromDetail.modelVersion, "gemma");
  });

  it("không có gì thì null, không hiện chuỗi rỗng", () => {
    const p = decisionProvenance({ evidence: [], ledger: [triage(1, " ", null)], model_version: "" });
    assert.equal(p.rulesetVersion, null);
    assert.equal(p.modelVersion, null);
  });
});

describe("requestTextVi", () => {
  it("trả nguyên văn đã che, bỏ khoảng trắng hai đầu", () => {
    assert.equal(requestTextVi({ text: " Cuu voi, SDT [SĐT] " }), "Cuu voi, SDT [SĐT]");
  });
  it("thiếu, rỗng hoặc sai kiểu thì null", () => {
    for (const v of [undefined, null, "", "  ", 1]) assert.equal(requestTextVi({ text: v }), null, String(v));
  });
});
