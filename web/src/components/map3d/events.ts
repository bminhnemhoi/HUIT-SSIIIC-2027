/**
 * Thiên tai thứ hai của sa bàn, đứng cạnh mực nước và mưa bão (hazard.ts): lũ quét, sạt lở, cháy rừng, hạn hán, động đất.
 * Mỗi lần chỉ chọn một loại, với ba mức. Cũng là hình minh họa, không phải mô hình hay dự báo; chỉ hiển thị, không tạo sự vụ,
 * không đổi mức ưu tiên, không ra lệnh. Tệp này là logic thuần, không dùng WebGL.
 */
import { DISCLAIMER_VI } from "./hazard";

export const EVENT_KINDS = ["lu_quet", "sat_lo", "chay_rung", "han_han", "dong_dat"] as const;
export type EventKind = (typeof EVENT_KINDS)[number];
export type EventLevel = 1 | 2 | 3;
export type HazardEvent = { kind: EventKind | null; level: EventLevel };

export const NO_EVENT: HazardEvent = { kind: null, level: 2 };

export const EVENT_LABEL_VI: Record<EventKind, string> = {
  lu_quet: "Lũ quét",
  sat_lo: "Sạt lở",
  chay_rung: "Cháy rừng",
  han_han: "Hạn hán",
  dong_dat: "Động đất",
};
export const LEVEL_LABEL_VI: Record<EventLevel, string> = { 1: "Nhẹ", 2: "Vừa", 3: "Mạnh" };

const isKind = (k: unknown): k is EventKind => (EVENT_KINDS as readonly unknown[]).includes(k);

/** Đưa giá trị người dùng (hoặc nơi khác) về miền hợp lệ; loại lạ về "không có", mức hỏng về "vừa". */
export function clampEvent(e: { kind?: unknown; level?: number } | null | undefined): HazardEvent {
  if (!e) return NO_EVENT;
  const raw = e.level;
  const level = raw === undefined || Number.isNaN(raw) ? 2 : Math.min(3, Math.max(1, Math.round(raw)));
  return { kind: isKind(e.kind) ? e.kind : null, level: level as EventLevel };
}

export const isEventActive = (e: HazardEvent) => e.kind !== null;

/** Số liệu thống kê của cảnh hiện tại cho câu mô tả; trường nào không liên quan tới loại đang chọn thì bỏ qua. */
export type EventStats = { houses?: number; affected?: number; flat?: boolean; maxSlopeDeg?: number; trees?: number; treesAffected?: number };

const vn1 = (n: number) => n.toFixed(1).replace(".", ",");

/** Câu mô tả cho bảng và trình đọc màn hình; rỗng khi không có sự kiện. */
export function eventSummaryVi(e: HazardEvent, stats: EventStats): string {
  if (e.kind === null) return "";
  const lv = LEVEL_LABEL_VI[e.level].toLowerCase();
  const houses = stats.houses ?? 0;
  const of = houses > 0 && stats.affected !== undefined ? `${stats.affected} trong ${houses} nhà` : null;
  let body: string;
  switch (e.kind) {
    case "lu_quet":
      body = `Lũ quét (${lv}): nước đổ từ thượng lưu xuống chỗ trũng, nhanh và mạnh hơn nước dâng thường${
        houses > 0 && stats.affected === 0 ? "; không nhà nào bị nước tràn qua" : of ? `; ${of} bị nước tràn qua` : ""
      }.${stats.flat ? " Nền quanh điểm này gần như phẳng nên nước loang đều, ít có dòng chảy rõ." : ""}`;
      break;
    case "sat_lo":
      body = stats.flat
        ? `Sạt lở (${lv}): địa hình quanh điểm này gần như phẳng${stats.maxSlopeDeg !== undefined ? ` (dốc lớn nhất ${vn1(stats.maxSlopeDeg)}°)` : ""} nên không có sườn nguy cơ.`
        : `Sạt lở (${lv}): ${of ? `${of} nằm trên sườn có nguy cơ cao` : "các sườn dốc được tô nâu theo nguy cơ"}${stats.maxSlopeDeg !== undefined ? `, dốc lớn nhất ${vn1(stats.maxSlopeDeg)}°` : ""}.`;
      break;
    case "chay_rung":
      body = `Cháy rừng (${lv}): lửa bén từ một điểm rồi lan dần theo gió; cây đang cháy hóa sẫm, khói bốc lên${
        of ? `; sau khoảng hai phút mô phỏng lửa đã lan tới ${of}${stats.trees ? ` và ${stats.treesAffected ?? 0} trong ${stats.trees} cây` : ""}` : ""
      }.`;
      break;
    case "han_han":
      body = `Hạn hán (${lv}): đất khô nứt, cây úa vàng, nước cạn.`;
      break;
    case "dong_dat":
      body = `Động đất (${lv}): ${of ? `${of} hư hại nặng (sập một phần)` : "nhà rung lắc, có nhà sập một phần"}, đất nứt.`;
      break;
  }
  return `${body} ${DISCLAIMER_VI}.`;
}
