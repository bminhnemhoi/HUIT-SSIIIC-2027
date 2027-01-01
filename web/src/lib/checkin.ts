import type { CheckInCounts, CheckInExcluded } from "@/lib/api/queries-checkin";

const NOT_ASKED_VI: [keyof CheckInExcluded, string][] = [
  ["no_contact", "chưa có số"],
  ["shared_contact", "dùng chung một số"],
  ["open_incident", "đang có sự vụ"],
  ["other_round", "ở đợt khác"],
];

/**
 * Tiêu đề của một đợt điểm danh (F32 T044): việc còn phải lo, nặng trước. Số đếm chỉ gồm hộ được nhắn, nên hộ trong vùng
 * không được nhắn phải tính riêng; và câu nhẹ nhất cũng chỉ nói điều đã biết: bao nhiêu hộ báo ổn, không phải "không hộ
 * nào cần giúp".
 */
export function checkinHeadline(c: CheckInCounts, excluded: CheckInExcluded): [string, string] {
  if (c.can_giup > 0) return [`${c.can_giup} hộ`, "cần giúp"];
  if (c.chua_tra_loi > 0) return [`${c.chua_tra_loi} hộ`, "chưa trả lời"];
  if (c.tra_loi_khac > 0) return [`${c.tra_loi_khac} hộ`, "trả lời khác"];
  const unreached = c.chua_gui_duoc + c.cho_gui + c.da_huy;
  if (unreached > 0) return [`${unreached} hộ`, "chưa nhận được tin"];
  const notAsked = notAskedTotal(excluded);
  if (notAsked > 0) return [`${notAsked} hộ`, "chưa hỏi được"];
  return [`${c.on + c.da_so_tan} hộ`, "báo ổn hoặc đã sơ tán"];
}

const notAskedTotal = (e: CheckInExcluded) => NOT_ASKED_VI.reduce((n, [key]) => n + e[key], 0);

/** "Còn 10 hộ trong vùng không được nhắn: 6 chưa có số, 4 đang có sự vụ."; rỗng khi mọi hộ trong vùng đều được nhắn. */
export function notAskedVi(e: CheckInExcluded): string {
  const total = notAskedTotal(e);
  if (total === 0) return "";
  const why = NOT_ASKED_VI.filter(([key]) => e[key] > 0).map(([key, label]) => `${e[key]} ${label}`);
  return `Còn ${total} hộ trong vùng không được nhắn: ${why.join(", ")}. Phải có người tới hỏi.`;
}
