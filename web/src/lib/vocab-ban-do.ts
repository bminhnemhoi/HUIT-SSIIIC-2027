import type { CommuneRiskLayer, RiskBand } from "@/lib/api/queries-ban-do";
import { fmtDateTime } from "@/lib/format";

/** Chữ của các lớp bản đồ bàn trực (F22, F08 US8, F23). Tách khỏi `vocab.ts` để mỗi cụm màn hình giữ từ vựng của mình. */

/** Bậc nguy cơ. Không có bậc nào được gọi là "an toàn" (AC-F22-04). */
export const RISK_BAND_VI: Record<RiskBand, string> = {
  thap: "thấp",
  trung_binh: "trung bình",
  cao: "cao",
  chua_co_du_lieu: "chưa có dữ liệu",
};
/** Bậc có tô màu, từ nhạt tới đậm. */
export const RISK_BANDS: readonly RiskBand[] = ["thap", "trung_binh", "cao"];

export const RISK_TITLE_VI = "Nguy cơ theo xã";
/** Chú giải của lớp minh họa, nguyên văn AC-F22-04. */
export const RISK_ILLUSTRATIVE_VI = "Lớp nguy cơ minh họa · dữ liệu tổng hợp, không phải dự báo";
export const RISK_COMPUTED_VI = "Tính từ dữ liệu lưu sẵn, chỉ để tham khảo";
/** Xã chưa có sự vụ nào đang mở, nguyên văn AC-F22-20. */
export const RISK_NO_REPORT_VI = "Chưa có tin báo — không có nghĩa là an toàn";
export const RISK_BY_CENTRE_VI = "Vị trí theo tâm xã";
/** Dòng nguồn luôn hiện ở góc bản đồ khi lớp đang vẽ, để không ai đọc màu cam thành dự báo khi chưa mở chú giải. */
export const RISK_ATTRIBUTION_VI: Record<"minh_hoa" | "da_tinh", string> = {
  minh_hoa: "Nguy cơ theo xã: minh họa, không phải dự báo",
  da_tinh: "Nguy cơ theo xã: dữ liệu lưu sẵn",
};

/** Lớp bị từ chối cả tệp (AC-F22-06). */
export function riskRejectedVi(layer: Pick<CommuneRiskLayer, "reason_vi">): string {
  return `Lớp nguy cơ không dùng được: ${layer.reason_vi || "chưa rõ lý do"}`;
}

/** "18:00 19/11/2025": lớp có thể đã cũ hơn một năm nên phải có năm. */
export function dataTimeVi(iso: string | null | undefined): string {
  const d = iso ? new Date(iso) : null;
  if (!d || Number.isNaN(d.getTime())) return "chưa rõ";
  const year = new Intl.DateTimeFormat("vi-VN", { year: "numeric", timeZone: "Asia/Ho_Chi_Minh" }).format(d);
  return `${fmtDateTime(iso)}/${year}`;
}

export function riskExpiredVi(layer: Pick<CommuneRiskLayer, "data_time">): string {
  return `Ngoài thời hạn, dữ liệu lúc ${dataTimeVi(layer.data_time)}`;
}

/** Nhãn nguồn của lớp: luôn là dữ liệu lưu sẵn, kể cả khi hệ thống ONLINE. */
export function cachedVi(sourceLabel: string): string {
  return sourceLabel === "cached" ? "lưu sẵn (cached)" : sourceLabel;
}

/** Kiểu của p. "xap_xi" không được gọi là xác suất (AC-F22-11). */
export function riskPKindVi(kind: string | null | undefined): string {
  if (kind === "tap_du_bao") return "theo tập dự báo";
  return "xấp xỉ";
}

/** Ghi công số nhà của vùng nên tìm trước (F08 US8, CDLA-Permissive-2.0). */
export const HOUSE_COUNT_SOURCE_VI = "Số nhà: Microsoft Building Footprints (CDLA-Permissive-2.0)";

/** Ghi công đa giác xã COD-AB mà lớp nguy cơ theo xã tô màu (F28 T053). */
export const COMMUNE_SHAPE_SOURCE_VI = "Ranh giới: OCHA, Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (CC BY-IGO 3.0)";

/** Phiên bản lớp chặn "<lớp>@<mã>"; chuỗi khác (phương án chưa áp dụng lớp nào) thì `null`. */
export function closureVersion(snapshot: string | null | undefined): string | null {
  const s = (snapshot ?? "").trim();
  return /^\S+@\S+$/.test(s) ? s : null;
}

/** Báo sau khi lớp chặn đổi, cùng lời với màn Điều động (AC-F23-11). */
export function stalePlansVi(plans: number): string {
  return `${plans} phương án đang chờ duyệt lập trước khi lớp chặn đường đổi, nên đề xuất lại.`;
}
