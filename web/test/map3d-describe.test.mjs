// Mô tả bằng chữ của sa bàn cho trình đọc màn hình và cho dòng ghi chú dưới bảng. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { classifyArea } from "@/components/map3d/classify";
import { confidenceVi, describeSaBan, realShareVi } from "@/components/map3d/describe";
import { generateScene } from "@/components/map3d/generate";

const base = { coverage: 0, count: 0, tallShare: 0, heightKnown: 0, farmShare: 0, forestShare: 0, slopeDeg: 0, reliefM: 0 };

describe("describeSaBan", () => {
  test("nêu tọa độ kiểu Việt Nam, kiểu khu vực, số nhà và cây, và chữ mô phỏng", () => {
    const scene = generateScene({ kind: "dancu_thua", seed: 3 });
    const auto = classifyArea({ ...base, coverage: 0.12, count: 30 });
    const text = describeSaBan({ center: [108.0302, 12.6801], scene, auto, override: false });
    assert.match(text, /12,6801° B, 108,0302° Đ/);
    assert.match(text, /Dân cư thưa/);
    assert.match(text, /\d+ nhà/);
    assert.match(text, /\d+ cây/);
    assert.match(text, /mô phỏng/);
  });
  test("chưa chắc thì nói rõ và gợi ý đổi kiểu", () => {
    const scene = generateScene({ kind: "dancu_thua", seed: 3 });
    const text = describeSaBan({ center: [108, 12], scene, auto: classifyArea(base), override: false });
    assert.match(text, /chưa đủ dữ liệu|chưa chắc/i);
  });
  test("chọn tay thì ghi là người dùng chọn, không nói độ tin cậy", () => {
    const scene = generateScene({ kind: "rungnui", seed: 3 });
    const text = describeSaBan({ center: [108, 12], scene, auto: classifyArea(base), override: true });
    assert.match(text, /chọn tay/);
    assert.doesNotMatch(text, /độ tin cậy/);
  });
});

describe("chữ trên bảng", () => {
  test("độ tin cậy ghi theo phần trăm làm tròn", () => {
    assert.equal(confidenceVi(classifyArea({ ...base, coverage: 0.5, count: 150, tallShare: 0.3 })), "Tự nhận diện · độ tin cậy 100 %");
  });
  test("cảnh không có nhà thì không ghi tỷ lệ nhà thật", () => {
    assert.equal(realShareVi(generateScene({ kind: "rungnui", seed: 1 })), "Toàn cảnh là mô phỏng theo kiểu khu vực");
  });
  test("có nhà thật thì ghi phần trăm nhà lấy từ dữ liệu", () => {
    const real = [{ x: 0, z: 0, w: 10, d: 10, h: 6 }];
    const s = generateScene({ kind: "dancu_thua", seed: 2, real });
    assert.match(realShareVi(s), /^Nhà từ dữ liệu thật: \d+ %; cây, ruộng và phần còn lại mô phỏng$/);
  });
});
