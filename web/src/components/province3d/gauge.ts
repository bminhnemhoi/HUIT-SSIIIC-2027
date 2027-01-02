/** Đọc mức ngập của một căn thành điều người trực hiểu ngay: khoảng mét, tới đâu trên người, vào nhà bằng gì. */
import { edgeDepth, nearestNode, type Net } from "./network";

export type DepthRange = { lo: number; hi: number };

/** Khoảng độ sâu (m) của từng mức dữ liệu; mức cuối không có trần nên vẽ tới 6 m. */
const CLASS_RANGE = [[0, 0], [0, 0.5], [0.5, 1], [1, 2], [2, 4], [4, 6]] as const;

/** `spare`: mực dư (m) của nền nhà; `rise`: nước lên thêm giả định. Nhà vốn khô chỉ có một ước tính nên nới ra 0,25 m. */
export function depthRange(cls: number, spare: number, rise: number): DepthRange {
  const [lo, hi] = CLASS_RANGE[cls];
  if (rise <= 0) return { lo, hi };
  if (cls > 0) return { lo: lo + rise, hi: hi + rise };
  const d = spare + rise;
  return d <= 0.04 ? { lo: 0, hi: 0 } : { lo: Math.max(d - 0.25, 0), hi: d + 0.25 };
}

/** Người lớn cao 1,6 m. */
export const PERSON_M = 1.6;
const BODY = [[0.5, "đầu gối"], [1, "thắt lưng"], [1.3, "ngực"], [PERSON_M, "cổ"]] as const;
const partAt = (m: number) => BODY.find(([top]) => m <= top + 1e-6)?.[1] ?? "quá đầu";

export function bodyLine({ lo, hi }: DepthRange): string {
  if (hi <= 0) return "Nước chưa tới nhà";
  const [a, b] = [partAt(lo), partAt(hi)];
  if (a === "quá đầu") return "Quá đầu người lớn";
  return lo < 0.05 || a === b ? `Tới ${b} người lớn` : `Từ ${a} tới ${b} người lớn`;
}

export type Access = "road" | "wade" | "boat";
export const ACCESS_LABEL: Record<Access, string> = { road: "Xe vào được", wade: "Lội được, đi chậm", boat: "Cần xuồng" };

/** Cách vào nhà: lấy mức xấu hơn giữa nước quanh nhà và đoạn đường dễ đi nhất ở ngả gần nhà. */
export function accessTo(net: Net, at: [number, number], range: DepthRange, day: number, rise: number): Access {
  const node = nearestNode(net, at[0], at[1], (i) => net.main[i] === 1);
  const road = node < 0 ? 0 : Math.min(...net.at[node].map((k) => edgeDepth(net.edges[k], day, rise)));
  const worst = Math.max(range.hi, road);
  return worst > 0.5 ? "boat" : worst > 0.15 ? "wade" : "road";
}
