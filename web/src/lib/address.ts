/**
 * Tiện ích địa chỉ phía giao diện: bỏ dấu để so tên xã, ghép địa chỉ người dân gõ với gợi ý đã chọn,
 * định dạng độ bất định và khoảng cách. Không gọi mạng.
 */
import type { GeoSource, GeoSuggestion, IncidentLocation } from "@/lib/api/types";

/** Bỏ dấu tiếng Việt, giữ nguyên độ dài chuỗi (mỗi ký tự NFC → đúng một ký tự) để cắt theo chỉ số. */
export function foldChars(text: string): string {
  let out = "";
  for (const ch of text.normalize("NFC")) {
    const lower = ch.toLowerCase();
    const base = lower === "đ" ? "d" : lower.normalize("NFD").replace(/\p{M}/gu, "");
    out += base.length === ch.length ? base : ch;
  }
  return out;
}

const ADMIN_PREFIX = /^(?:xã|xa|phường|phuong|thị trấn|thi tran|đặc khu|dac khu)\s+/u;

/** "Xã Hòa Thịnh" → "hoa thinh" (bỏ loại đơn vị, bỏ dấu, gộp khoảng trắng). */
export function communeKey(name: string | null | undefined): string {
  if (!name) return "";
  return foldChars(name.trim()).replace(/\s+/g, " ").replace(ADMIN_PREFIX, "").trim();
}

/** Văn bản đưa vào ô địa chỉ khi chọn một gợi ý. Xã cũ giữ tên cũ người dân quen (backend tự quy đổi). */
export function suggestionText(s: GeoSuggestion): string {
  if (s.provider === "local" && s.commune_old && s.old_label) return s.old_label;
  return s.secondary ? `${s.label}, ${s.secondary}` : s.label;
}

/**
 * Ghép phần người dân đã gõ TRƯỚC tên xã (thường là thôn/xóm) với gợi ý đã chọn, để chọn xã không làm
 * mất tên thôn: "thôn Mỹ Xuân xã hoa thinh" + Xã Hòa Thịnh → "thôn Mỹ Xuân, Xã Hòa Thịnh, Tỉnh Đắk Lắk".
 */
export function composeAddress(typed: string, s: GeoSuggestion, maxLength = 200): string {
  const choice = suggestionText(s);
  const text = typed.normalize("NFC");
  const folded = foldChars(text);
  // Chỉ tìm tên XÃ (cũ/mới) trong chữ đã gõ; tên thôn của gợi ý Goong đã nằm trong `choice`.
  const keys = [s.commune_old, s.commune_new].map(communeKey).filter(Boolean);
  let cut = -1;
  const take = (i: number) => {
    if (i >= 0 && (cut < 0 || i < cut)) cut = i;
  };
  // 1) tên xã gõ đủ: "thôn 2 xã hoa thinh"
  for (const key of keys) take(folded.indexOf(key));
  // 2) tên xã gõ dở ở cuối: "thôn 2 xã hoa th"
  if (cut < 0) {
    for (const key of keys) {
      for (let i = 0; i < folded.length; i++) {
        if (i > 0 && !/[\s,;.-]/.test(folded[i - 1])) continue;
        const tail = folded.slice(i).trim();
        if (tail.length >= 2 && key.startsWith(tail)) {
          take(i);
          break;
        }
      }
    }
  }
  // 3) phần sau dấu phẩy cuối là phần đang tìm: "thôn 2, ..."
  if (cut < 0) cut = text.lastIndexOf(",");
  if (cut <= 0) return choice.slice(0, maxLength);
  const prefix = text
    .slice(0, cut)
    .replace(/(?:^|[\s,;.-])(?:xã|xa|phường|phuong|thị trấn|thi tran)[\s,;.-]*$/iu, "")
    .replace(/[\s,;.-]+$/u, "")
    .trim();
  return (prefix ? `${prefix}, ${choice}` : choice).slice(0, maxLength);
}

/** So xã của ứng viên với xã đã xác định của sự vụ (tên mới hoặc tên cũ). `null` = không đủ dữ liệu để so. */
export function sameCommune(
  loc: Pick<IncidentLocation, "commune" | "old_admin">,
  cand: { commune_new: string | null; commune_old: string | null },
): boolean | null {
  const mine = [communeKey(loc.commune), communeKey(loc.old_admin?.split(",")[0])].filter(Boolean);
  const theirs = [communeKey(cand.commune_new), communeKey(cand.commune_old)].filter(Boolean);
  if (!mine.length || !theirs.length) return null;
  return theirs.some((t) => mine.includes(t));
}

/** Khoảng cách đường chim bay (km) giữa hai điểm. */
export function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = Math.PI / 180;
  const dLat = (lat2 - lat1) * r;
  const dLon = (lon2 - lon1) * r;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371.0088 * Math.asin(Math.sqrt(a));
}

const km1 = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });

/** "350 m", "1,2 km", "14 km" (khoảng trắng không ngắt dòng giữa số và đơn vị). */
export function fmtDistanceKm(km: number): string {
  if (km < 1) return `${Math.max(10, Math.round((km * 1000) / 10) * 10)} m`;
  return `${km < 10 ? km1.format(km) : Math.round(km)} km`;
}

/** Độ bất định: "±100 m", "±1 km", "±2,6 km". */
export function fmtUncertainty(m: number): string {
  return `±${fmtDistanceKm(m / 1000)}`;
}

export const GEO_SOURCE_VI: Record<GeoSource, string> = {
  live: "trực tiếp",
  cached: "bộ đệm",
  local: "cục bộ",
};

export const GEO_SOURCE_LONG_VI: Record<GeoSource, string> = {
  live: "Vừa hỏi trực tiếp dịch vụ bản đồ trực tuyến",
  cached: "Lấy từ bộ đệm của lần hỏi trước (có hạn dùng)",
  local: "Danh bạ địa danh cục bộ, không cần mạng",
};
