// Mã luật xếp mức trên thẻ sự vụ: mỗi mã backend có thể ghi vào quyết định đều phải có mô tả tiếng Việt có dấu, không rơi
// về mã gốc hay chữ không dấu ("tính mạng: mac ket nuoc len"). Chạy: pnpm test.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";
import { RULE_VI, ruleLabel } from "@/lib/vocab";

const SCORING = fileURLToPath(new URL("../../backend/src/cuunan/triage/scoring.py", import.meta.url));
const VIET_MARK = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/;

describe("mô tả mã luật xếp mức", () => {
  test("mã kêu cứu và các mã chỉ dẫn người trực có mô tả riêng", () => {
    for (const code of ["R_KEU_CUU", "R_TIN_LAN_TRUYEN", "R_NGOAI_DIA_BAN", "R_VUNG_NGAP_MINH_HOA", "R_VUNG_NGAP_GAN_DUNG"]) {
      assert.ok(RULE_VI[code], code);
      assert.match(ruleLabel(code), VIET_MARK, code);
    }
    assert.match(ruleLabel("R_KEU_CUU"), /gọi lại/);
  });

  test("luật tính mạng có mô tả tiếng Việt có dấu, không gấp từ mã", () => {
    assert.equal(ruleLabel("R_TINH_MANG_MAC_KET_NUOC_LEN"), "tính mạng: mắc kẹt khi nước chưa rút");
    assert.doesNotMatch(ruleLabel("R_TINH_MANG_SAT_LO"), /sat lo/);
  });

  test("mã chưa biết vẫn hiện mã gốc, không đoán", () => {
    assert.equal(ruleLabel("R_MOI_CHUA_CO"), "R_MOI_CHUA_CO");
  });

  test(
    "mọi mã luật trong triage/scoring.py của backend đều có mô tả",
    { skip: !existsSync(SCORING) && "không có mã backend cạnh web" },
    () => {
      const codes = new Set([...readFileSync(SCORING, "utf8").matchAll(/"(R_[A-Z0-9_]*[A-Z0-9])"/g)].map((m) => m[1]));
      assert.ok(codes.size >= 5, `chỉ thấy ${codes.size} mã: đường dẫn hay cách đọc đã đổi?`);
      const missing = [...codes].filter((c) => !RULE_VI[c]);
      assert.deepEqual(missing, []);
      for (const c of codes) assert.match(RULE_VI[c], VIET_MARK, c);
    },
  );
});
