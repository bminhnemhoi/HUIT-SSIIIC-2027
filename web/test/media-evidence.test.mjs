// Câu chữ của khối Ảnh và khối Thoại trên bàn trực (F21 T033, F20 T024, T033): không để lộ mã của máy chủ.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { atSecond, callbackQuestionsOf, flagsInOrder, imageNoticeVi, imagesOf, REREAD_FIELD_VI, rereadVi, sureVi } from "@/lib/media-evidence";
import { IMAGE_CONCLUSION_VI, IMAGE_FLAG_VI, IMAGE_WATER_VI, REPOST_SIGN_VI, SPEAKER_VI, TRI_STATE_VI } from "@/lib/vocab";

const BACKEND = new URL("../../backend/src/cuunan/", import.meta.url);
const models = readFileSync(new URL("extraction/image_models.py", BACKEND), "utf8").replaceAll("\r\n", "\n");
const domain = readFileSync(new URL("domain/models.py", BACKEND), "utf8");
/** Các giá trị của một lớp StrEnum trong mã máy chủ. */
const values = (name) => [...models.split(`class ${name}(StrEnum):`)[1].split("\n\n\n")[0].matchAll(/= "([a-z_]+)"/g)].map((m) => m[1]).sort();
/** Các giá trị của một kiểu Literal trong mã máy chủ. */
const literal = (name) => [...new RegExp(`${name} = Literal\\[([^\\]]+)\\]`).exec(domain)[1].matchAll(/"([a-z_]+)"/g)].map((m) => m[1]).sort();

test("cờ ảnh chưa ai kết luận thì phiếu nhắc, dấu hiệu tính mạng nói trước", () => {
  const image = (...flags) => ({ image_id: "anh", flags });
  assert.equal(imageNoticeVi([]), null);
  assert.equal(imageNoticeVi([image({ kind: "anh_dang_lai", status: "da_ket_luan" })]), null);
  assert.equal(imageNoticeVi([image({ kind: "anh_dang_lai", status: "mo" })]), "Ảnh kèm tin có điều cần người xem.");
  assert.equal(
    imageNoticeVi([image({ kind: "anh_dang_lai", status: "mo" }), image({ kind: "dau_hieu_tinh_mang_trong_anh", status: "mo" })]),
    "Ảnh có dấu hiệu nguy hiểm tính mạng, chưa có người xem.",
  );
});

describe("mọi mã máy chủ gửi đều có nhãn tiếng Việt", () => {
  for (const [name, labels] of Object.entries({
    WaterLevel: IMAGE_WATER_VI,
    TriState: TRI_STATE_VI,
    RepostSign: REPOST_SIGN_VI,
    ImageFlagKind: IMAGE_FLAG_VI,
    FlagConclusion: IMAGE_CONCLUSION_VI,
  })) {
    test(name, () => assert.deepEqual(Object.keys(labels).sort(), values(name)));
  }
  test("Speaker", () => assert.deepEqual(Object.keys(SPEAKER_VI).sort(), literal("Speaker")));
  test("RereadField", () => assert.deepEqual(Object.keys(REREAD_FIELD_VI).sort(), literal("RereadField")));
  test("RereadReason: lý do nào cũng có câu riêng", () => {
    const said = literal("RereadReason").map((reason) => rereadVi({ field: "people_count", reason, heard: ["5", "6"], chosen: "6" }));
    assert.equal(new Set(said).size, said.length);
    for (const line of said) assert.doesNotMatch(line, /_/);
  });
});

describe("giá trị nghe được", () => {
  const flag = (part) => ({ field: "people_count", reason: "self_correction", heard: ["5", "6"], chosen: "6", status: "open", ...part });
  test("người gọi tự sửa: hai giá trị theo thứ tự nói (AC-F20-03)", () => {
    assert.equal(rereadVi(flag()), "5 → 6 (người gọi tự sửa)");
  });
  test("hai chỗ nói khác nhau, sát chỗ nhiễu, máy không chắc", () => {
    assert.equal(rereadVi(flag({ reason: "conflicting_values", heard: ["3", "5"] })), "3 và 5 (hai chỗ nói khác nhau)");
    assert.equal(rereadVi(flag({ field: "location", reason: "noise_adjacent", heard: ["thôn Hai"] })), "thôn Hai (sát chỗ nghe không rõ)");
    assert.equal(rereadVi(flag({ reason: "low_confidence", heard: ["6"] })), "6 (máy nghe không chắc)");
  });
  test("nguy hiểm và nhóm dễ tổn thương đổi mã thành chữ; mã lạ giữ nguyên", () => {
    assert.equal(rereadVi(flag({ field: "hazard", reason: "low_confidence", heard: ["mac_ket", "nuoc_dang"] })), "mắc kẹt, nước dâng (máy nghe không chắc)");
    assert.equal(rereadVi(flag({ field: "vulnerable", reason: "low_confidence", heard: ["tre_em"] })), "trẻ em (máy nghe không chắc)");
    assert.match(rereadVi(flag({ field: "hazard", reason: "low_confidence", heard: ["la_hoac"] })), /^la_hoac /);
  });
});

test("mốc giờ và độ chắc của đoạn", () => {
  assert.deepEqual([0, 9.99, 65, 3600].map(atSecond), ["0:00", "0:09", "1:05", "60:00"]);
  assert.equal(sureVi(0.55), "chắc 55%");
});

test("cờ chưa ai xem đứng trước, giữ thứ tự của máy chủ", () => {
  const rows = [
    { flag_id: "a", status: "da_ket_luan" },
    { flag_id: "b", status: "mo" },
    { flag_id: "c", status: "mo" },
  ];
  assert.deepEqual(flagsInOrder(rows).map((f) => f.flag_id), ["b", "c", "a"]);
});

test("máy chủ cũ không gửi ảnh hay câu hỏi gọi lại thì coi như không có", () => {
  assert.deepEqual(imagesOf({}), []);
  assert.deepEqual(callbackQuestionsOf({}), []);
  assert.deepEqual(callbackQuestionsOf({ callback_questions: null }), []);
});
