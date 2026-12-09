/** Địa chỉ API FastAPI. Mặc định là máy cục bộ để demo chạy không cần Internet. */
export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

/**
 * Cổng người dân có được gợi ý địa chỉ trực tuyến (Goong) không. Mặc định KHÔNG: biểu mẫu công khai chỉ
 * gợi ý từ danh bạ địa danh cục bộ, vì (1) chữ người dân gõ là dữ liệu cá nhân, chỉ backend được tách thẻ
 * địa danh rồi mới gửi đi, và (2) ai cũng mở được cổng này nên có thể tiêu hết hạn mức gọi Goong trong ngày
 * mà bàn trực cần. Bật bằng `NEXT_PUBLIC_CITIZEN_GEO_LIVE=true` lúc build nếu đã cân nhắc hai điểm trên.
 */
export const CITIZEN_GEO_LIVE = process.env.NEXT_PUBLIC_CITIZEN_GEO_LIVE === "true";

/** Nền bản đồ ngoại tuyến (Protomaps PMTiles), phục vụ từ web/public. */
export const TILES_URL = "/tiles/vn-dak-lak.pmtiles";
/** Phông glyph và sprite cho nhãn bản đồ (tùy chọn, xem scripts/fetch-tiles.mjs --assets). */
export const BASEMAP_ASSETS = "/basemaps-assets";

/** Tâm và khung nhìn mặc định: Đông Đắk Lắk (vùng Phú Yên cũ). */
export const DEFAULT_CENTER: [number, number] = [109.18, 13.05];
export const DEFAULT_BOUNDS: [[number, number], [number, number]] = [
  [108.6, 12.6],
  [109.5, 13.8],
];
