import { resolveProductName } from "./product-name";

/** Tên sản phẩm hiển thị; đặt bằng NEXT_PUBLIC_TEN_SAN_PHAM lúc build (xem README.md). Mặc định là "Kairos". */
export const PRODUCT_NAME = resolveProductName(process.env.NEXT_PUBLIC_TEN_SAN_PHAM);

/** Địa chỉ API FastAPI. Mặc định là máy cục bộ để demo chạy không cần Internet. */
export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

/**
 * Bật móc cho kiểm thử trình duyệt (F12 T002). Chỉ đúng khi build hoặc chạy dev với `NEXT_PUBLIC_E2E=1`;
 * bản demo và bản chạy thật không đặt biến này nên không có móc nào. Next.js thay biến lúc build,
 * nên phải viết đúng nguyên văn `process.env.NEXT_PUBLIC_E2E`.
 */
export const E2E_HOOKS = process.env.NEXT_PUBLIC_E2E === "1";

/** Chế độ trình chiếu của bản đồ cả nước (Shift+P ẩn bảng, phím 1 đến 5 bay tới điểm sẵn). Bản đưa lên mạng không đặt biến này. */
export const PRESENT_MODE = process.env.NEXT_PUBLIC_TRINH_CHIEU === "1";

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
 * Vùng chi tiết (lon, lat): tỉnh Đắk Lắk sau sáp nhập 2025, gồm cả bờ biển Phú Yên cũ, cộng lề khoảng 0,3°.
 * Nền ngoại tuyến được cắt đúng khung này (`scripts/fetch-tiles.mjs`), và chỉ tọa độ trong khung mới được vẽ thành
 * ghim (`inMapArea`). Khung không chạm Hoàng Sa, Trường Sa, nên nền không bao giờ mang nhãn nước ngoài; tầm cả nước
 * dùng ranh giới của ta (VN_VIEW_BOUNDS). Kiểm thử `test/basemap.test.mjs` giữ các nơi này khớp nhau.
 */
export const MAP_MAX_BOUNDS: [[number, number], [number, number]] = [
  [107.2, 11.9],
  [109.8, 14.0],
];
/**
 * Khung lùi xa nhất của bản đồ bàn trực: cả nước, gồm quần đảo Hoàng Sa và Trường Sa. Ngoài vùng chi tiết bản đồ chỉ
 * vẽ ranh giới tỉnh của OCHA (có hai quần đảo, nhãn tiếng Việt), không dùng nền nước ngoài.
 */
export const VN_VIEW_BOUNDS: [[number, number], [number, number]] = [
  [100.5, 5.5],
  [119.5, 24.2],
];
export const VN_MIN_ZOOM = 4.2;
/** Ranh giới 34 tỉnh và hai quần đảo (COD-AB Việt Nam của OCHA, Cục Thống kê, CC BY-IGO 3.0). */
export const VN_PROVINCES_URL = "/geo/vn-provinces.geojson";
export const MAP_MAX_ZOOM = 17;
/**
 * Trần thu phóng riêng khi sa bàn 3D đang mở (khung 17 làm sa bàn trông nhỏ). Tiến và Hiếu đề xuất 18 đến 19, nhưng đây là
 * cấu hình bản đồ của Minh nên chờ Minh xác nhận (#41): tới lúc đó giữ bằng trần thường để hành vi không đổi. Nâng lên chỉ
 * cần sửa số này.
 */
export const SA_BAN_MAX_ZOOM = MAP_MAX_ZOOM;

/**
 * Khóa ArcGIS Location Platform cho ảnh vệ tinh nét của màn Toàn cảnh 3D (tùy chọn, chỉ quyền xem bản đồ nền). Không có
 * khóa hoặc mất mạng thì màn này dùng ảnh Sentinel-2 lưu sẵn trong `public/geo3d`.
 */
export const ARCGIS_KEY = process.env.NEXT_PUBLIC_ARCGIS_KEY ?? "";
