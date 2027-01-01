/** Chữ và cách tính hạn của hàng phản ánh về dữ liệu cá nhân (F28 T073, `contracts/kenh-phan-anh.md` mục 3 và 4). */

/** Loại yêu cầu và hạn làm xong. `limited`: Luật 91/2025/QH15 cho phép không áp dụng khi đang ứng phó thiên tai. */
export const REQUEST_KINDS = [
  { value: "xem", label: "Xem dữ liệu của mình", days: 10, limited: false },
  { value: "sua", label: "Sửa dữ liệu sai", days: 10, limited: false },
  { value: "cung_cap", label: "Xin bản dữ liệu", days: 10, limited: false },
  { value: "phan_anh", label: "Phản ánh, kiến nghị khác", days: 10, limited: false },
  { value: "han_che", label: "Hạn chế xử lý dữ liệu", days: 15, limited: true },
  { value: "phan_doi", label: "Phản đối xử lý dữ liệu", days: 15, limited: true },
  { value: "xoa", label: "Xóa dữ liệu", days: 20, limited: true },
] as const;

export const OUTCOME_VI: Record<string, string> = {
  da_thuc_hien: "Đã làm theo yêu cầu",
  khong_ap_dung_dieu_19: "Không áp dụng khi đang ứng phó thiên tai",
  khong_thuc_hien: "Không làm được",
};

export const kindOf = (kind: string | null) => REQUEST_KINDS.find((k) => k.value === kind);

/** Còn bao lâu tới hạn, làm tròn xuống để không bao giờ nói nhiều hơn thời gian thật còn lại. */
export function timeLeft(due: string, now: string): { late: boolean; text: string } {
  const minutes = (Date.parse(due) - Date.parse(now)) / 60_000;
  const late = minutes < 0;
  const span = Math.abs(minutes);
  const amount = span >= 1440 ? `${Math.floor(span / 1440)} ngày` : span >= 60 ? `${Math.floor(span / 60)} giờ` : "dưới 1 giờ";
  return { late, text: `${late ? "Quá hạn" : "Còn"} ${amount}` };
}
