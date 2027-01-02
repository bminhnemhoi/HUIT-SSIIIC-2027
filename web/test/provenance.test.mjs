import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import { decisionProvenance, fieldOrigins, modelOnlyValues, readAsVi, requestTextVi } from "../src/lib/provenance.ts";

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

describe("readAsVi (F06 AC-F06-17)", () => {
  it("lấy cụm đã khôi phục dấu theo thứ tự trong tin, mỗi cụm một lần", () => {
    const key_phrases = ["nước lên tới mái", "bà ngoại 80 tuổi", "nước lên tới mái"].map((restored) => ({ restored }));
    assert.deepEqual(readAsVi({ normalised: { key_phrases } }), ["nước lên tới mái", "bà ngoại 80 tuổi"]);
  });
  it("bộ chuẩn hóa hỏng hoặc backend cũ không gửi thì không có gì", () => {
    for (const normalised of [undefined, null, { key_phrases: [] }]) assert.deepEqual(readAsVi({ normalised }), []);
  });
});

describe("nguồn gốc trường (F07 T045, AC-F07-21)", () => {
  it("gom theo nguồn, phần chỉ do mô hình đứng đầu, kể cả khi cả hai cùng đọc trường đó", () => {
    const rows = [
      { field: "people_count", origin: "quy_tac", model_only: false },
      { field: "vulnerable", origin: "ca_hai", model_only: true },
      { field: "hazards", origin: "ca_hai", model_only: false },
      { field: "water_trend", origin: "mo_hinh", model_only: true },
      { field: "location", origin: "so_ho", model_only: false },
    ];
    assert.deepEqual(fieldOrigins(rows), [
      { label: "Chỉ do mô hình", fields: "nhóm dễ tổn thương, mực nước" },
      { label: "Quy tắc và mô hình", fields: "nguy hiểm" },
      { label: "Quy tắc", fields: "số người" },
      { label: "Sổ hộ", fields: "vị trí" },
    ]);
  });

  it("mọi trường backend ghi nguồn đều có tên; trường lạ thì bỏ, không lộ mã", () => {
    const py = readFileSync(new URL("../../backend/src/cuunan/extraction/service.py", import.meta.url), "utf8");
    const block = py.slice(py.indexOf("_TRACED = ("), py.indexOf(")", py.indexOf("_TRACED = (")));
    const fields = [...block.matchAll(/"([a-z_]+)"/g)].map((m) => m[1]);
    assert.ok(fields.length >= 8);
    for (const field of fields) assert.equal(fieldOrigins([{ field, origin: "quy_tac", model_only: false }]).length, 1, field);
    assert.deepEqual(fieldOrigins([{ field: "truong_la", origin: "quy_tac", model_only: false }]), []);
    assert.deepEqual(fieldOrigins(undefined), []);
  });

  it("dấu chỉ do mô hình tách theo trường", () => {
    const d = { model_only: ["hazards:sat_lo", "vulnerable:tre_so_sinh", "contact_lost:true"] };
    assert.deepEqual([...modelOnlyValues(d, "vulnerable")], ["tre_so_sinh"]);
    assert.deepEqual([...modelOnlyValues(d, "hazards")], ["sat_lo"]);
    assert.equal(modelOnlyValues({}, "hazards").size, 0);
  });
});
