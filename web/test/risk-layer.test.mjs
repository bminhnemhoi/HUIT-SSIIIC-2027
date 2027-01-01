// F22 T008, T023: nội dung cửa sổ chi tiết của một xã và thang bậc của lớp nguy cơ. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { communeTitleVi, readRiskProps, riskAttribution, riskDetail, riskLayers, riskPaint } from "@/components/map/risk-layer";
import { riskRejectedVi } from "@/lib/vocab-ban-do";

const commune = { commune_code: "22276", commune_name: "Xã Hòa Thịnh", old_names: ["Xã Hòa Thịnh, huyện Tây Hòa"] };
const illustrative = {
  status: "ok",
  kind: "minh_hoa",
  source_label: "cached",
  version: "minh-hoa-s1-2026.12.16",
  data_time: "2025-11-19T18:00:00+07:00",
  attribution: "Dữ liệu tổng hợp cho demo, không phải dự báo",
  in_validity: true,
};
const computedLayer = { ...illustrative, kind: "da_tinh", attribution: "Ghi công nguồn mưa" };
const computedProps = { ...commune, band: "cao", p: 0.55, p_kind: "xap_xi", e: 0.8, n: 3, raw: 1.76, score: 1, capped: true, no_data: false };
const text = (d) => [d.title, ...d.rows.flat(), ...d.notes].join("\n");

test("góc bản đồ ghi công đa giác xã của OCHA ở cả hai loại lớp (CC BY-IGO 3.0, F28 T053)", () => {
  for (const kind of ["minh_hoa", "da_tinh"]) {
    assert.match(riskAttribution(kind), /^Nguy cơ theo xã: .* · Ranh giới: OCHA, Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam \(CC BY-IGO 3\.0\)$/);
  }
});

describe("cửa sổ chi tiết", () => {
  test("lớp minh họa: tên mới kèm tên cũ, mức, thời điểm có năm, nhãn cached, không nói an toàn", () => {
    const d = riskDetail({ ...commune, band: "cao", level: 0.7 }, illustrative);
    assert.equal(d.title, "Xã Hòa Thịnh (cũ: xã Hòa Thịnh, huyện Tây Hòa)");
    assert.deepEqual(d.rows, [
      ["Mức minh họa", "cao (0,7)"],
      ["Dữ liệu lúc", "18:00 19/11/2025"],
      ["Phiên bản", "minh-hoa-s1-2026.12.16"],
      ["Nguồn", "lưu sẵn (cached)"],
    ]);
    assert.doesNotMatch(text(d), /an toàn/i);
  });

  test("lớp đã tính: đủ p, e, n, giá trị thô, điểm; p xấp xỉ không gọi là xác suất (AC-F22-11, AC-F22-19)", () => {
    const d = riskDetail(computedProps, computedLayer);
    const rows = Object.fromEntries(d.rows);
    assert.equal(rows["Mưa so với ngưỡng (p)"], "0,55, xấp xỉ");
    assert.equal(rows["Phơi nhiễm (e)"], "0,8");
    assert.equal(rows["Sự vụ đang mở (n)"], "3");
    assert.equal(rows["Giá trị thô"], "1,76, đã chạm trần 1");
    assert.equal(rows["Điểm nguy cơ"], "1 (cao)");
    assert.doesNotMatch(text(d), /xác suất/i);
    assert.ok(d.notes.includes("Ghi công nguồn mưa"));
  });

  test("n bằng 0 thì nhắc đúng câu của AC-F22-20, kể cả xã chưa có dữ liệu", () => {
    const want = "Chưa có tin báo — không có nghĩa là an toàn";
    assert.ok(riskDetail({ ...computedProps, n: 0 }, computedLayer).notes.includes(want));
    const none = riskDetail({ ...commune, band: "chua_co_du_lieu", no_data: true, n: 0, score: null }, computedLayer);
    assert.ok(none.notes.includes(want));
    assert.deepEqual(none.rows[0], ["Điểm nguy cơ", "chưa có dữ liệu"]);
    assert.ok(!riskDetail(computedProps, computedLayer).notes.includes(want));
  });

  test("ngoài hạn thì nói ngay câu đầu (AC-F22-21)", () => {
    assert.equal(riskDetail(computedProps, { ...computedLayer, in_validity: false }).notes[0], "Ngoài thời hạn");
  });

  test("tên cũ đi qua MapLibre thành chuỗi JSON vẫn đọc lại được", () => {
    assert.deepEqual(readRiskProps({ ...commune, old_names: '["Xã A","Xã B"]' }).old_names, ["Xã A", "Xã B"]);
    assert.deepEqual(readRiskProps({ ...commune, old_names: "hỏng" }).old_names, []);
    assert.equal(communeTitleVi({ commune_name: "Phường Bình Kiến", old_names: [] }), "Phường Bình Kiến");
  });

  test("lớp bị từ chối nói lý do", () => {
    assert.equal(riskRejectedVi({ reason_vi: "điểm 1,4" }), "Lớp nguy cơ không dùng được: điểm 1,4");
  });
});

describe("thang bậc", () => {
  const steps = (expr) => ({ thap: expr[3], trung_binh: expr[5], cao: expr[7], khac: expr[8] });

  test("đậm dần theo bậc, xã chưa có dữ liệu không tô, quá hạn còn một nửa", () => {
    const now = steps(riskPaint(true).fill);
    assert.ok(0 < now.thap && now.thap < now.trung_binh && now.trung_binh < now.cao && now.cao < 0.5);
    assert.equal(now.khac, 0);
    const old = steps(riskPaint(false).fill);
    for (const k of ["thap", "trung_binh", "cao"]) assert.equal(old[k], now[k] / 2);
  });

  test("mọi bậc cùng một sắc cam, không xanh lá", () => {
    const colors = new Set();
    for (const l of riskLayers(true)) {
      for (const key of ["fill-color", "circle-color"]) if (l.paint?.[key]) colors.add(l.paint[key]);
    }
    assert.equal(colors.size, 1);
    const [hex] = colors;
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
    assert.ok(r > g && g > b, hex);
  });
});
