/**
 * Hàm thuần cho biểu mẫu ghi tình trạng hộ (F38 T049): lựa chọn ghi tay, nhãn tiếng Việt, và cách đọc ô dán nhiều mã hộ.
 * Không phụ thuộc React để kiểm thử node gọi được. Danh sách trạng thái khớp `MANUAL_SOURCES` của
 * `backend/src/cuunan/service/households.py`; nguồn ghi tay của bàn trực là "cán bộ".
 */

/** Trạng thái ghi tay được từ bàn trực. "Cần hỗ trợ" đi qua "Đi kiểm tra", "đã kiểm tra" do đội ghi trên thẻ. */
export type ManualHouseholdState = "da_so_tan" | "o_lai_an_toan" | "mat_lien_lac" | "chua_ro";

/** Nguồn ghi tay dùng chung cho cả bốn trạng thái trên (máy chủ nhận `can_bo` cho từng trạng thái đó). */
export const MANUAL_SOURCE = "can_bo" as const;

/** Lựa chọn trong biểu mẫu, theo thứ tự hiển thị. */
export const MANUAL_STATE_OPTIONS: readonly { value: ManualHouseholdState; label: string }[] = [
  { value: "da_so_tan", label: "Đã sơ tán" },
  { value: "o_lai_an_toan", label: "Ở lại, an toàn" },
  { value: "mat_lien_lac", label: "Mất liên lạc" },
  { value: "chua_ro", label: "Chưa rõ tình trạng" },
];

/** Nhãn sáu trạng thái của sổ hộ (bản đồ và chú giải), khớp `HouseholdState` của máy chủ. */
export const HOUSEHOLD_STATE_VI: Record<string, string> = {
  chua_ro: "Chưa rõ tình trạng",
  da_so_tan: "Đã sơ tán",
  o_lai_an_toan: "Ở lại, an toàn",
  can_ho_tro: "Cần hỗ trợ",
  mat_lien_lac: "Mất liên lạc",
  da_kiem_tra: "Đã kiểm tra",
};

/** Nhãn tiếng Việt của một trạng thái hộ; mã lạ không hiện ra giao diện. */
export function householdStateVi(state: string): string {
  return HOUSEHOLD_STATE_VI[state] ?? "Chưa rõ tình trạng";
}

/** Nhãn tiếng Việt của một trạng thái ghi tay. */
export function manualStateLabel(state: ManualHouseholdState): string {
  return MANUAL_STATE_OPTIONS.find((o) => o.value === state)?.label ?? state;
}

/** Trần số mã hộ mỗi lượt dán, khớp `BULK_MAX` của máy chủ. */
export const BULK_LIMIT = 1000;

/**
 * Đọc ô dán nhiều mã hộ: tách theo xuống dòng, dấu phẩy, chấm phẩy và khoảng trắng; bỏ ô rỗng; bỏ mã lặp mà giữ thứ
 * tự lần đầu; cắt ở `BULK_LIMIT` để không gửi quá trần của máy chủ.
 */
export function parseHouseholdIds(raw: string): string[] {
  const seen = new Set<string>();
  for (const part of raw.split(/[\s,;]+/)) {
    const id = part.trim();
    if (id) seen.add(id);
  }
  return [...seen].slice(0, BULK_LIMIT);
}

/** "120 m", "1,4 km": khoảng cách từ hộ ứng viên tới điểm sự vụ (F38 T044). Thiếu số thì nói rõ là chưa rõ. */
export function formatHouseholdDistance(m: number | null): string {
  if (m == null) return "chưa rõ khoảng cách";
  return m >= 1000 ? `${(m / 1000).toFixed(1).replace(".", ",")} km` : `${Math.round(m)} m`;
}

/** Tên thôn để hiện cạnh mã hộ: giữ "Thôn 2" nếu đã có chữ, dữ liệu chỉ ghi số thì thêm "Thôn". */
export function householdThonLabel(thon: string): string {
  const t = thon.trim();
  return /^thôn\b/i.test(t) ? t : `Thôn ${t}`;
}

/** Câu báo sau khi máy chủ trả `updated` và `unknown_ids`, để người trực biết mã nào vào sổ, mã nào không. */
export function bulkResultText(updated: string[], unknownIds: string[]): string {
  const ok = `${updated.length} hộ đã ghi "đã sơ tán"`;
  if (unknownIds.length === 0) return ok;
  const shown = unknownIds.slice(0, 5).join(", ");
  const more = unknownIds.length > 5 ? ` và ${unknownIds.length - 5} mã nữa` : "";
  return `${ok}. ${unknownIds.length} mã không có trong sổ: ${shown}${more}.`;
}
