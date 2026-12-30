import type { CheckInCounts } from "@/lib/api/queries-checkin";

/**
 * Tiêu đề của một đợt điểm danh (F32 T044): việc còn phải lo, nặng trước. Chỉ nói "không hộ nào cần giúp" khi mọi hộ đã
 * nhận được tin và đã trả lời rõ là ổn hay đã sơ tán; im lặng hay tin không tới nơi không phải là an toàn.
 */
export function checkinHeadline(c: CheckInCounts): [string, string] {
  if (c.can_giup > 0) return [`${c.can_giup} hộ`, "cần giúp"];
  if (c.chua_tra_loi > 0) return [`${c.chua_tra_loi} hộ`, "chưa trả lời"];
  if (c.tra_loi_khac > 0) return [`${c.tra_loi_khac} hộ`, "trả lời khác"];
  const unreached = c.chua_gui_duoc + c.cho_gui + c.da_huy;
  return unreached > 0 ? [`${unreached} hộ`, "chưa nhận được tin"] : ["Không hộ nào", "cần giúp"];
}
