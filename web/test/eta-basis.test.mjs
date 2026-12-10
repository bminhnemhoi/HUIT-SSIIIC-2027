// Câu giải thích cách tính thời gian tới nơi (ETA) trên màn điều động. Chạy: pnpm test.
// ETA của backend là khoảng cách đường chim bay × hệ số đường vòng ÷ tốc độ giả định theo phương tiện, tính lúc
// chạy (backend/src/cuunan/dispatch/solver.py). Giao diện không được gọi đó là "ma trận tính sẵn".
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { ETA_SPEED_KMH, etaBasisVi } from "@/lib/vocab";

const SOLVER = readFileSync(new URL("../../backend/src/cuunan/dispatch/solver.py", import.meta.url), "utf8");
const MATRIX_NOTE = /^MATRIX_NOTE = "([^"]+)"$/m.exec(SOLVER)?.[1];
const DETOUR = Number(/^DETOUR = ([\d.]+)$/m.exec(SOLVER)?.[1]);

describe("cách tính ETA", () => {
  test("mã cách tính hiện tại của backend ra câu tiếng Việt đúng sự thật, không nói ma trận tính sẵn", () => {
    assert.ok(MATRIX_NOTE, "không đọc được MATRIX_NOTE trong solver.py");
    const text = etaBasisVi(MATRIX_NOTE);
    assert.ok(text, "phải nhận ra mã cách tính của backend");
    assert.match(text, /^Ước tính theo đường chim bay × 1,4/);
    assert.doesNotMatch(text, /ma trận tính sẵn/i);
    assert.match(text, /ca nô 12 km\/h/);
    assert.match(text, /đường bộ 20 km\/h/);
    assert.match(text, /đi bộ 3,5 km\/h/);
    assert.match(text, /chưa tính đường ngập/);
  });

  test("hệ số đường vòng đọc từ mã của phương án, khớp DETOUR của solver", () => {
    assert.equal(DETOUR, 1.4);
    assert.match(etaBasisVi("uoc-luong-duong-chim-bay-x1.6 (khac)") ?? "", /× 1,6/);
  });

  test("tốc độ giả định khớp SPEED_KMH của solver (đổi một bên thì kiểm thử này báo)", () => {
    const block = /^SPEED_KMH = \{([^}]*)\}/m.exec(SOLVER)?.[1] ?? "";
    const backend = Object.fromEntries(
      [...block.matchAll(/TeamMode\.([A-Z_]+):\s*([\d.]+)/g)].map(([, k, v]) => [k.toLowerCase(), Number(v)]),
    );
    assert.deepEqual(backend, ETA_SPEED_KMH);
  });

  test("mã lạ (backend đổi cách tính) thì không đoán: trả null để giao diện hiện nguyên mã", () => {
    assert.equal(etaBasisVi("osrm-2026-12-01"), null);
    assert.equal(etaBasisVi(""), null);
  });
});
