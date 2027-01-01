// Gọi lại xác minh (F10 T011, T018, T041, T045): nhãn khớp máy chủ, tông cảnh báo của ca P1, số lần gọi không được, thân
// lệnh có bốn câu, và danh sách cần gọi lại giữ thứ tự máy chủ. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { callbackLevelText, joinCallbackQueue } from "@/lib/api/queries-callback-queue";
import { EMPTY_ANSWERS, callbackBody, callbackOutcome, failedCalls, missingAnswers, verificationMark } from "@/lib/callback";
import { EVIDENCE_VI, VERIFICATION_VI } from "@/lib/vocab";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");

describe("nhãn xác minh", () => {
  test("đúng từng chữ với nhãn của máy chủ", () => {
    const py = read("../../backend/src/cuunan/fusion/evidence.py");
    const block = py.slice(py.indexOf("VERIFICATION_LABEL_VI"), py.indexOf("_STATUS_OF"));
    const labels = [...block.matchAll(/VerificationStatus\.[A-Z_]+: "([^"]+)"/g)].map((m) => m[1]);
    assert.equal(labels.length, 4);
    assert.deepEqual(Object.values(VERIFICATION_VI), labels);
  });

  test("chưa xác minh: ca P1 tông cảnh báo, mức khác và mức đang bị che thì không", () => {
    const tone = (priority) => verificationMark({ verification: "chua_xac_minh", priority, closed: false }).tone;
    assert.equal(tone("P1"), "warn");
    for (const p of ["P2", "P3", "CHO_NGUOI_DUYET", null]) assert.equal(tone(p), "quiet", String(p));
  });

  test("sự vụ mở nào cũng có nhãn; đã đóng mà chưa gọi thì không còn việc phải gọi", () => {
    for (const v of Object.keys(VERIFICATION_VI)) {
      assert.equal(verificationMark({ verification: v, priority: "P2", closed: false }).text, VERIFICATION_VI[v]);
    }
    assert.equal(verificationMark({ verification: "chua_xac_minh", priority: "P1", closed: true }), null);
    assert.equal(verificationMark({ verification: "da_an_toan", priority: "P1", closed: true }).text, "gọi lại: đã an toàn");
    assert.equal(verificationMark({ priority: "P1", closed: false }), null, "máy chủ cũ không gửi trường này");
  });

  test("gọi lại báo an toàn mà sự vụ còn mở: không dùng tông đã xong, chữ ngắn nói rõ đó là lời qua điện thoại", () => {
    const mark = (closed) => verificationMark({ verification: "da_an_toan", priority: "P1", closed });
    assert.equal(mark(false).tone, "warn");
    assert.equal(mark(false).short, "gọi lại: an toàn");
    assert.deepEqual([mark(true).tone, mark(true).short], ["ok", "đã an toàn"]);
  });

  test("mọi loại bằng chứng của máy chủ đều có tên tiếng Việt", () => {
    const py = read("../../backend/src/cuunan/domain/enums.py");
    const block = py.slice(py.indexOf("class EvidenceType"), py.indexOf("class ", py.indexOf("class EvidenceType") + 10));
    const codes = [...block.matchAll(/^    [A-Z_]+ = (?:\(\s*)?"([a-z_]+)"/gm)].map((m) => m[1]);
    assert.ok(codes.length >= 10, `chỉ đọc được ${codes.length} loại`);
    assert.deepEqual(codes.filter((c) => !EVIDENCE_VI[c]), []);
  });
});

describe("số lần gọi không được", () => {
  const ev = (callback_result, at) => ({ callback_result, at });
  test("chỉ đếm lần chưa liên lạc được, giờ là lần gần nhất dù sổ không theo thứ tự", () => {
    const got = failedCalls([
      ev("chua_lien_lac_duoc", "2026-12-30T10:05:00+07:00"),
      ev("chua_lien_lac_duoc", "2026-12-30T10:01:00+07:00"),
      ev("xac_nhan", "2026-12-30T10:09:00+07:00"),
      ev(null, "2026-12-30T10:20:00+07:00"),
    ]);
    assert.deepEqual(got, { count: 2, lastAt: "2026-12-30T10:05:00+07:00" });
  });
  test("chưa gọi lần nào hỏng thì là 0", () => assert.deepEqual(failedCalls([ev("xac_nhan", "x")]), { count: 0, lastAt: null }));
});

// Hai bảng này là hợp đồng với máy chủ: backend/tests/test_callback_close.py kiểm cùng các trạng thái.
describe("ghi kết quả thì sự vụ ra sao", () => {
  test("đã an toàn: đóng khi chưa có lệnh; đang có lệnh thì nói chưa đóng và ai phải làm gì", () => {
    for (const s of ["NEED_INFO", "UNCONFIRMED", "TRIAGED", "REVIEW", "STALE", "ESCALATED"]) {
      assert.equal(callbackOutcome("da_an_toan", s), "Ghi xong thì sự vụ đóng lại.", s);
    }
    assert.match(callbackOutcome("da_an_toan", "PROPOSED"), /^Sự vụ chưa đóng.*chỉ huy bỏ sự vụ này khỏi phương án/);
    assert.match(callbackOutcome("da_an_toan", "ASSIGNED"), /^Sự vụ chưa đóng.*chỉ huy thu hồi lệnh/);
    assert.match(callbackOutcome("da_an_toan", "EN_ROUTE"), /^Sự vụ chưa đóng.*[Gg]ọi báo đội/);
  });

  test("tin sai: chỉ hứa hàng chờ duyệt khi sự vụ vào đó thật", () => {
    assert.equal(callbackOutcome("sai_thong_tin", "TRIAGED"), "Sự vụ sẽ vào hàng chờ duyệt để bác bỏ.");
    assert.equal(callbackOutcome("sai_thong_tin", "REVIEW"), "Sự vụ đang ở hàng chờ duyệt để bác bỏ.");
    for (const s of ["NEED_INFO", "PROPOSED", "ASSIGNED", "EN_ROUTE", "STALE", "ESCALATED"]) {
      assert.match(callbackOutcome("sai_thong_tin", s), /^Chỉ ghi nhãn báo sai, sự vụ chưa vào hàng chờ duyệt\./, s);
    }
    assert.match(callbackOutcome("sai_thong_tin", "PROPOSED"), /bỏ sự vụ này khỏi phương án/);
  });

  test("sau khi ghi thì câu nói theo trạng thái mới; kết quả khác không nói gì thêm", () => {
    assert.equal(callbackOutcome("da_an_toan", "RESOLVED"), "Sự vụ đã đóng.");
    for (const s of ["TRIAGED", "ASSIGNED"]) {
      assert.equal(callbackOutcome("xac_nhan", s), null);
      assert.equal(callbackOutcome("chua_lien_lac_duoc", s), null);
    }
  });
});

describe("thân lệnh ghi gọi lại", () => {
  const full = { who: " chị Lan ", where: "cạnh chợ Mỹ Xuân", people: "4", danger: "nước ngang ngực" };

  test("đủ bốn câu thì gửi đủ bốn câu, số người là số", () => {
    assert.deepEqual(callbackBody("xac_nhan", full, " gọi lần 2 "), {
      result: "xac_nhan",
      note: "gọi lần 2",
      answers: { who: "chị Lan", where: "cạnh chợ Mỹ Xuân", people: 4, danger: "nước ngang ngực" },
    });
    assert.deepEqual(missingAnswers(full), []);
  });

  test("thiếu câu thì không chặn: phần đã nghe chuyển vào ghi chú, không gửi answers dở dang", () => {
    const part = { ...EMPTY_ANSWERS, who: "bà Tư", danger: "sắp sập nhà" };
    assert.deepEqual(callbackBody("xac_nhan", part, "máy cúp giữa chừng"), {
      result: "xac_nhan",
      note: "Ai: bà Tư; Nguy hiểm: sắp sập nhà; máy cúp giữa chừng",
    });
    assert.deepEqual(missingAnswers(part), ["ở đâu", "số người"]);
  });

  test("số người ngoài 1 tới 500 hay không phải số thì không thành câu trả lời hợp lệ", () => {
    for (const people of ["0", "501", "3-4", "ba"]) {
      const body = callbackBody("xac_nhan", { ...full, people }, "");
      assert.equal(body.answers, undefined, people);
      assert.match(body.note, new RegExp(`Số người: ${people}`));
      assert.deepEqual(missingAnswers({ ...full, people }), ["số người"]);
    }
  });

  test("chưa liên lạc được thì không gửi câu nào, kể cả chữ còn sót trong ô đang ẩn", () => {
    assert.deepEqual(callbackBody("chua_lien_lac_duoc", full, "chuông đổ"), { result: "chua_lien_lac_duoc", note: "chuông đổ" });
  });

  test("chưa trả lời câu nào thì chỉ có kết quả và ghi chú", () => {
    assert.deepEqual(callbackBody("da_an_toan", EMPTY_ANSWERS, ""), { result: "da_an_toan", note: "" });
    assert.deepEqual(missingAnswers(EMPTY_ANSWERS), []);
  });
});

describe("danh sách cần gọi lại", () => {
  test("mức và độ tin cậy; chưa xếp mức khác với đang chờ người xem tự đánh giá", () => {
    assert.equal(callbackLevelText({ priority: "P1", credibility: 0.35 }), "P1, độ tin cậy vừa");
    assert.equal(callbackLevelText({ priority: "CHO_NGUOI_DUYET", credibility: 0.2 }), "Chờ người duyệt, độ tin cậy thấp");
    assert.equal(callbackLevelText({ priority: null, credibility: 0.2 }), "Chưa xếp mức, độ tin cậy thấp");
    assert.equal(callbackLevelText({ priority: null, credibility: null }), "Chờ bạn đánh giá");
  });

  test("giữ nguyên thứ tự máy chủ, bỏ sự vụ vừa đóng, không bỏ sự vụ web chưa kịp có", () => {
    const row = (incident_id) => ({ incident_id });
    const rows = [row("b"), row("moi"), row("dong"), row("a")];
    const joined = joinCallbackQueue(rows, [
      { incident_id: "a", state: "TRIAGED" },
      { incident_id: "b", state: "REVIEW" },
      { incident_id: "dong", state: "RESOLVED" },
    ]);
    assert.deepEqual(joined.map((j) => j.row.incident_id), ["b", "moi", "a"]);
    assert.equal(joined[1].incident, null);
  });
});
