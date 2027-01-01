// Câu giải thích cách tính thời gian tới nơi (ETA) trên màn điều động. Chạy: pnpm test.
// ETA của backend là khoảng cách đường chim bay × hệ số đường vòng ÷ tốc độ giả định theo phương tiện, tính lúc
// chạy (backend/src/cuunan/dispatch/solver.py). Giao diện không được gọi đó là "ma trận tính sẵn".
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { ETA_SERVICE_MIN, ETA_SPEED_KMH, etaBasisVi, stopOrder } from "@/lib/vocab";

const SOLVER = readFileSync(new URL("../../backend/src/cuunan/dispatch/solver.py", import.meta.url), "utf8");
const ARRIVAL = readFileSync(new URL("../../backend/src/cuunan/dispatch/arrival.py", import.meta.url), "utf8");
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

  test("nói rõ ETA điểm sau của cùng một đội đã cộng chặng trước và thời gian xử lý mỗi điểm", () => {
    const text = etaBasisVi(MATRIX_NOTE) ?? "";
    assert.match(text, /chặng trước/);
    assert.match(text, new RegExp(`${ETA_SERVICE_MIN} phút xử lý`));
    assert.match(text, /tâm xã/);
  });

  test("thời gian xử lý mỗi điểm khớp SERVICE_S của bộ giải", () => {
    const m = /^SERVICE_S = (\d+) \* 60\b/m.exec(ARRIVAL);
    assert.ok(m, "không đọc được SERVICE_S trong arrival.py");
    assert.equal(Number(m[1]), ETA_SERVICE_MIN);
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

  test("thời gian theo đường lưu sẵn: nói là đường thật, tốc độ giả định, và có tránh vùng ngập hay không", () => {
    const table = etaBasisVi("bang-theo-duong:s1-dak-lak-osm-2026-12-22+uoc-luong(ca_no) (chua tranh vung ngap)") ?? "";
    assert.match(table, /OpenStreetMap/);
    assert.match(table, /tốc độ giả định/);
    assert.match(table, /Chưa tính đường ngập/);
    assert.match(table, new RegExp(`Ca nô: ước tính .* ${ETA_SPEED_KMH.ca_no} km/h`));
    const avoids = etaBasisVi("S1@0123456789ab", "tranh-ngap:local:dak-lak-osm-2026-12-22+uoc-luong(2 cap)") ?? "";
    assert.match(avoids, /tránh vùng ngập đang có/);
    assert.doesNotMatch(avoids, /Chưa tính đường ngập/);
    for (const text of [table, avoids]) {
      assert.doesNotMatch(text, /bang-theo-duong|dak-lak-osm|tranh-ngap|ca_no/);
      assert.match(text, new RegExp(`cộng các chặng trước và ${ETA_SERVICE_MIN} phút xử lý`));
      assert.match(text, /ETA tính tới tâm xã/);
    }
  });

  test("mã lạ (backend đổi cách tính) thì không đoán: trả null để giao diện hiện nguyên mã", () => {
    assert.equal(etaBasisVi("osrm-2026-12-01"), null);
    assert.equal(etaBasisVi(""), null);
  });
});

describe("thứ tự điểm của mỗi đội", () => {
  test("đội nhận nhiều điểm: đánh số theo ETA tăng dần; đội một điểm thì không đánh số", () => {
    const order = stopOrder([
      { incident_id: "c", team_id: "doi-1", eta_minutes: 44 },
      { incident_id: "a", team_id: "doi-1", eta_minutes: 4.7 },
      { incident_id: "x", team_id: "doi-2", eta_minutes: 9 },
      { incident_id: "b", team_id: "doi-1", eta_minutes: 24.3 },
    ]);
    assert.deepEqual(order.get("a"), { n: 1, of: 3 });
    assert.deepEqual(order.get("b"), { n: 2, of: 3 });
    assert.deepEqual(order.get("c"), { n: 3, of: 3 });
    assert.equal(order.has("x"), false);
  });
});
