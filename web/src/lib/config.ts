import { resolveProductName } from "./product-name";

/** Tên sản phẩm hiển thị; đặt bằng NEXT_PUBLIC_TEN_SAN_PHAM lúc build (xem README.md). Mặc định là chỗ giữ tên. */
export const PRODUCT_NAME = resolveProductName(process.env.NEXT_PUBLIC_TEN_SAN_PHAM);

/** Địa chỉ API FastAPI. Mặc định là máy cục bộ để demo chạy không cần Internet. */
export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

/**
 * Bật móc cho kiểm thử trình duyệt (F12 T002). Chỉ đúng khi build hoặc chạy dev với `NEXT_PUBLIC_E2E=1`;
 * bản demo và bản chạy thật không đặt biến này nên không có móc nào. Next.js thay biến lúc build,
 * nên phải viết đúng nguyên văn `process.env.NEXT_PUBLIC_E2E`.
 */
export const E2E_HOOKS = process.env.NEXT_PUBLIC_E2E === "1";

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

/**
 * Khung khóa bản đồ (lon, lat): tỉnh Đắk Lắk sau sáp nhập 2025, gồm cả bờ biển Phú Yên cũ, cộng lề khoảng 0,3°.
 * MapLibre `maxBounds` giữ cả khung nhìn bên trong khung này ở mọi mức zoom, nên vùng biển xa như Hoàng Sa,
 * Trường Sa không bao giờ hiện ra với nhãn thiếu hoặc nhãn nước ngoài. Nền ngoại tuyến được cắt đúng khung này
 * (`scripts/fetch-tiles.mjs`); kiểm thử `test/basemap.test.mjs` giữ hai nơi khớp nhau.
 */
export const MAP_MAX_BOUNDS: [[number, number], [number, number]] = [
  [107.2, 11.9],
  [109.8, 14.0],
];
/** Không lùi ra tầm nhìn khu vực; trên khung bản đồ lớn, `maxBounds` tự chặn sớm hơn. */
export const MAP_MIN_ZOOM = 7;
export const MAP_MAX_ZOOM = 17;
