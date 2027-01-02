// Dòng nhật ký → câu tiếng Việt trên dòng thời gian sự vụ và trong báo cáo. Ba cảnh báo P1 backend ghi theo từng sự vụ
// đều phải có nhãn riêng, không hiện mã gốc kèm JSON cho người trực. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { CHANNEL_VI, MERGE_REASON_VI, VULNERABLE_VI, describeLedger } from "@/lib/vocab";

function entry(action, payload) {
  return { seq: 1, at: "2026-12-10T08:00:00Z", actor_kind: "system", actor_id: "dieu-dong", action, incident_id: "inc-1", payload };
}

describe("cảnh báo P1 trong nhật ký có nhãn tiếng Việt", () => {
  test("P1 chưa có đội phù hợp: nêu phương án, không lộ mã hay JSON", () => {
    const d = describeLedger(entry("ALERT:P1_KHONG_DU_DOI", { plan_id: "plan-7", state: "TRIAGED" }));
    assert.equal(d.title, "Cảnh báo P1 chưa có đội phù hợp");
    assert.equal(d.detail, "phương án plan-7");
  });

  test("P1 chờ người trực xem lại: nêu đội đang được giữ và phương án", () => {
    const d = describeLedger(entry("ALERT:P1_CHO_DUYET", { plan_id: "plan-7", reserved_team_id: "doi-ca-no-1" }));
    assert.equal(d.title, "Cảnh báo P1 chờ người trực xem lại");
    assert.equal(d.detail, "giữ đội doi-ca-no-1 · phương án plan-7");
  });

  test("có tên đội thì dòng nhật ký nêu tên, không in mã đội", () => {
    const id = "6dde5688-3102-4ad6-90a9-72d91fe7d1e5";
    const names = { [id]: "Tổ xe lội nước mô phỏng" };
    const held = describeLedger(entry("ALERT:P1_CHO_DUYET", { plan_id: "plan-7", reserved_team_id: id }), {}, names);
    assert.equal(held.detail, "giữ đội Tổ xe lội nước mô phỏng · phương án plan-7");
    const walk = describeLedger(entry("STATE:TRIAGED->PROPOSED", { reason: `solver đề xuất đội ${id}` }), {}, names);
    assert.equal(walk.detail, "solver đề xuất đội Tổ xe lội nước mô phỏng");
  });

  test("ba cảnh báo P1 đều không rơi về nhánh mặc định", () => {
    for (const action of ["ALERT:P1_QUA_HAN", "ALERT:P1_KHONG_DU_DOI", "ALERT:P1_CHO_DUYET"]) {
      const d = describeLedger(entry(action, { plan_id: "plan-7", minutes: 30, reserved_team_id: "doi-ca-no-1" }));
      assert.notEqual(d.title, action, action);
      assert.doesNotMatch(d.detail, /[{}]/, action);
    }
  });
});

// Backend ghi mã vào payload: kênh ở MSG:RECEIVED ("zalo"), nhóm dễ tổn thương ở lý do gộp của MERGE
// (fusion/dedup.py: "cùng nhóm " + các mã nối bằng ", "). Dòng thời gian sự vụ và báo cáo phải hiện nhãn của vocab.ts.
describe("nhận tin và gộp tin trong nhật ký không lộ mã", () => {
  test("nhận tin: tên kênh bằng nhãn, mã kênh lạ giữ nguyên", () => {
    for (const [code, vi] of Object.entries(CHANNEL_VI)) {
      const d = describeLedger(entry("MSG:RECEIVED", { msg_id: "msg-7f3a", channel: code, source_ref: null, pii_masked: 0 }));
      assert.equal(d.title, "Nhận tin");
      assert.equal(d.detail, `kênh ${vi} · msg-7f3a`);
    }
    assert.equal(describeLedger(entry("MSG:RECEIVED", { msg_id: "msg-1", channel: "fax" })).detail, "kênh fax · msg-1");
  });

  test("gộp tin và cờ có thể trùng: loại lý do ra câu tiếng Việt, không lộ mã", () => {
    for (const action of ["MERGE", "DEDUP_FLAG"]) {
      const d = describeLedger(entry(action, { reasons: ["gan_nhau", "cung_thon", "cung_moc", "van_ban_giong"] }));
      assert.equal(d.detail, "hai vị trí gần nhau; cùng thôn; cùng mốc gần nhà; lời báo giống nhau");
    }
  });

  test("chi tiết sự vụ có câu lý do đầy đủ thì dòng gộp tin hiện câu đó, đúng tin đó", () => {
    const full = { "msg-2": ["cách nhau 120 m", "cùng thon my xuan"] };
    const merged = (msg_id) => describeLedger(entry("MERGE", { msg_id, reasons: ["gan_nhau", "cung_thon"] }), full).detail;
    assert.equal(merged("msg-2"), "cách nhau 120 m; cùng thon my xuan");
    assert.equal(merged("msg-3"), "hai vị trí gần nhau; cùng thôn");
  });

  test("mỗi loại lý do của backend đều có nhãn", () => {
    const source = readFileSync(new URL("../../backend/src/cuunan/fusion/reasons.py", import.meta.url), "utf8");
    const codes = [...source.matchAll(/^    [A-Z_]+ = "([a-z_]+)"/gm)].map((m) => m[1]);
    assert.ok(codes.length > 30, `chỉ đọc được ${codes.length} loại`);
    assert.deepEqual([...codes].sort(), Object.keys(MERGE_REASON_VI).sort());
  });

  test("gộp tin trong nhật ký cũ: nhóm dễ tổn thương ghi bằng nhãn, các lý do ngăn bằng dấu chấm phẩy", () => {
    const d = describeLedger(
      entry("MERGE", { msg_id: "msg-2", score: 0.71, reasons: ["cùng Xã Hòa Thịnh", "văn bản giống 0,42", "cùng nhóm benh_nen, nguoi_gia"] }),
    );
    assert.equal(d.title, "Gộp tin vào sự vụ");
    assert.equal(d.detail, "cùng Xã Hòa Thịnh; văn bản giống 0,42; cùng nhóm bệnh nền, người già");
  });

  test("số trong nhật ký viết theo kiểu Việt Nam", () => {
    const d = describeLedger(entry("TRIAGE", { category: "P1", urgency: 79.1, credibility: 0.85, abstained: false }));
    assert.equal(d.detail, "U=79,1 · C=0,85");
    assert.equal(describeLedger(entry("EXTRACT", { source: "rules", confidence: 0.9 })).detail, "nguồn rules, độ tin cậy 0,9");
  });

  test("gộp tin: mọi mã nhóm đều ra nhãn, mã lạ giữ nguyên", () => {
    for (const [code, vi] of Object.entries(VULNERABLE_VI)) {
      const d = describeLedger(entry("MERGE", { reasons: [`cùng nhóm ${code}`] }));
      assert.equal(d.detail, `cùng nhóm ${vi}`);
      assert.doesNotMatch(d.detail, /_/);
    }
    const odd = describeLedger(entry("MERGE", { reasons: ["cùng nhóm nguoi_gia, la_lung", "cùng số liên lạc (đã băm)"] }));
    assert.equal(odd.detail, "cùng nhóm người già, la_lung; cùng số liên lạc (đã băm)");
  });
});

// F02 T028 / AC-F02-10: backend ghi SET_LOCATION bằng {from, to, commune_code, loc_hash}, không còn lat/lon.
describe("ghim vị trí trong nhật ký không hiện tọa độ", () => {
  test("nêu mức phân giải trước và sau cùng mã xã, không lộ băm vị trí", () => {
    const d = describeLedger(
      entry("SET_LOCATION", { from: "xa", to: "toa_do", commune_code: "24538", loc_hash: "9f2c0a1b3d4e5f60" }),
    );
    assert.equal(d.title, "Ghim vị trí");
    assert.equal(d.detail, "cấp xã (ước lượng) → tọa độ · mã xã 24538");
    assert.doesNotMatch(d.detail, /9f2c0a1b3d4e5f60/);
  });

  test("bản ghi cũ còn lat/lon cũng không hiện tọa độ", () => {
    const d = describeLedger(entry("SET_LOCATION", { lat: 12.71234, lon: 108.23456, from: "khong_ro" }));
    assert.equal(d.detail, "chưa rõ vị trí");
    assert.doesNotMatch(d.detail, /\d+\.\d+/);
  });

  test("thiếu mã xã thì chỉ nêu mức phân giải, không có dấu phân cách thừa", () => {
    const d = describeLedger(entry("SET_LOCATION", { from: "thon_to", to: "toa_do", commune_code: null }));
    assert.equal(d.detail, "cấp thôn/tổ (ước lượng) → tọa độ");
  });
});

// F08 T034 (theo D7 và quyết định Vai A 22/12/2026): tọa độ ngoài địa bàn KHÔNG bị bỏ; sự vụ chờ hỏi lại và lý do nằm ở bản
// ghi chuyển trạng thái, không có cờ `out_of_area` ở `EXTRACT`.
describe("vị trí ngoài địa bàn trong nhật ký", () => {
  test("nêu lý do bằng câu của máy chủ, không hiện tọa độ, không nói đã bỏ tọa độ", () => {
    const py = readFileSync(new URL("../../backend/src/cuunan/domain/models.py", import.meta.url), "utf8");
    const reason = /^OUT_OF_AREA_VI = "([^"]+)"/m.exec(py)[1];
    const d = describeLedger(entry("STATE:NORMALISED->NEED_INFO", { reason }));
    assert.equal(d.title, "Đã chuẩn hóa → Thiếu thông tin");
    assert.equal(d.detail, "Vị trí ngoài địa bàn — cần xác minh");
    assert.doesNotMatch(`${d.title} ${d.detail}`, /\d+\.\d+|đã bị bỏ/);
  });
});

// Danh mục hành động của nhật ký nằm ở kiểm thử backend (mọi chỗ ghi nhật ký phải có tên ở đó). Bàn 113 mô phỏng, đội im
// lặng và tình trạng kênh dùng tiền tố giữ chỗ nên đọc thẳng từ mã.
describe("mọi loại bản ghi backend ghi ra đều có tên tiếng Việt", () => {
  const read = (path) => readFileSync(new URL(`../../backend/${path}`, import.meta.url), "utf8");

  test("không loại nào hiện \"Bản ghi hệ thống\" kèm mã", () => {
    const listed = read("tests/test_ledger_catalogue.py");
    const block = listed.slice(listed.indexOf("CATALOGUE = frozenset("), listed.indexOf("STATE_FAMILY"));
    const codes = [...block.matchAll(/^ {8}"([A-Z0-9_:]+)"/gm)].map((m) => m[1]);
    assert.ok(codes.length > 80, `chỉ đọc được ${codes.length} loại`);
    const reserved = ["src/cuunan/interop/service.py", "src/cuunan/service/team_contact.py"].flatMap((path) =>
      [...read(path).matchAll(/"((?:INTEROP|TEAM):[A-Z_]+)"/g)].map((m) => m[1]),
    );
    assert.ok(reserved.length > 5, `chỉ đọc được ${reserved.length} loại dùng tiền tố giữ chỗ`);
    const unnamed = [...codes, ...reserved].filter((a) => describeLedger(entry(a, {})).title === "Bản ghi hệ thống");
    assert.deepEqual(unnamed, []);
  });
});
