// Hộp thư đi (F16 T042, AC-F16-19): nhãn trạng thái gửi, ghép lời tin với hàng đợi, lọc "chưa gửi được". Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { deliveryLabel, failedRows, joinDelivery } from "@/lib/outbox-delivery";
import { TEMPLATE_VI } from "@/lib/vocab";

const msg = (ticket, template, channel = "zalo", body = "x") => ({
  incident_id: `inc-${ticket}`,
  ticket_code: ticket,
  template_id: template,
  channel,
  body_vi: body,
  created_at: "2026-12-30T08:00:00+07:00",
});
const item = (id, ticket, template, status, extra = {}) => ({
  item_id: id,
  incident_id: `inc-${ticket}`,
  ticket_code: ticket,
  template_id: template,
  channel: "zalo",
  status,
  attempts: 1,
  fallback_used: false,
  next_attempt_at: "2026-12-30T08:00:00+07:00",
  simulated: true,
  ...extra,
});

describe("nhãn trạng thái gửi", () => {
  test("năm trạng thái đều có chữ tiếng Việt", () => {
    const vi = (s) => deliveryLabel("zalo", item("1", "A", "T", s)).text;
    assert.deepEqual(
      ["cho_gui", "dang_gui", "da_gui", "chua_gui_duoc", "da_thay"].map(vi),
      ["Chờ gửi", "Đang gửi", "Đã gửi", "Chưa gửi được", "Đã có tin mới hơn thay"],
    );
  });
  test("tin phát lại không bao giờ được ghi là đã gửi", () => {
    assert.equal(deliveryLabel("replay", item("1", "A", "T", "da_gui")).text, "Diễn tập, không gửi ra ngoài");
  });
  test("tin không có kênh đẩy nói rõ người dân xem ở đâu", () => {
    assert.equal(deliveryLabel("web", null).text, "Hiện ở trang tra mã");
  });
  test("chưa gửi được thì nói việc phải làm", () => {
    assert.match(deliveryLabel("sms", item("1", "A", "T", "chua_gui_duoc")).note, /Gọi điện/);
  });
  test("trạng thái lạ không bị coi là đã gửi", () => {
    assert.equal(deliveryLabel("sms", item("1", "A", "T", "gi_do")).text, "Chưa rõ trạng thái gửi");
  });
});

describe("ghép lời tin với hàng đợi", () => {
  test("cùng phiếu, cùng mẫu gửi hai lần: tin mới đi với lượt mới", () => {
    const rows = joinDelivery(
      [msg("A", "T", "zalo", "cũ"), msg("B", "T", "web", "khác"), msg("A", "T", "zalo", "mới")],
      [item("1", "A", "T", "da_gui"), item("2", "A", "T", "chua_gui_duoc")],
    );
    assert.deepEqual(
      rows.map((r) => [r.message.body_vi, r.delivery?.status ?? null]),
      [["mới", "chua_gui_duoc"], ["khác", null], ["cũ", "da_gui"]],
    );
  });
  test("danh sách lời bị cắt ở đầu cũ: vẫn ghép đúng tin mới", () => {
    const rows = joinDelivery([msg("A", "T", "zalo", "mới")], [item("1", "A", "T", "da_gui"), item("2", "A", "T", "cho_gui")]);
    assert.equal(rows[0].delivery.item_id, "2");
  });
  test("tin đã chuyển sang SMS vẫn ghép được và hiện kênh SMS", () => {
    const [row] = joinDelivery([msg("A", "T")], [item("1", "A", "T", "da_gui", { channel: "sms", fallback_used: true })]);
    assert.equal(row.channel, "sms");
  });
});

test('lọc "chưa gửi được" giữ cả tin kẹt lâu đã rơi khỏi danh sách lời gần nhất, mới nhất trước', () => {
  const items = [item("1", "CU", "T", "chua_gui_duoc"), item("2", "A", "T", "da_gui"), item("3", "B", "T", "chua_gui_duoc")];
  const rows = joinDelivery([msg("A", "T"), msg("B", "T", "zalo", "lời")], items);
  const failed = failedRows(rows, items);
  assert.deepEqual(
    failed.map((r) => [r.ticket_code, r.message?.body_vi ?? null]),
    [["B", "lời"], ["CU", null]],
  );
});

test("mọi mẫu tin của máy chủ đều có tên tiếng Việt, không hiện mã mẫu", () => {
  const source = readFileSync(new URL("../../data/reference/mau-tin-nguoi-dan.toml", import.meta.url), "utf8");
  const ids = [...source.matchAll(/^id = "([A-Z0-9_]+)"/gm)].map((m) => m[1]);
  assert.ok(ids.length >= 15, `chỉ đọc được ${ids.length} mẫu`);
  assert.deepEqual(ids.filter((id) => !TEMPLATE_VI[id]), []);
});
