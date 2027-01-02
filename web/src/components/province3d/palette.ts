/**
 * Màu của cảnh 3D (không phải màu giao diện): trời quang sau mưa, nắng xiên nhẹ, nước lũ nâu phù sa.
 * Độ sâu dùng một dải xanh từ nhạt tới đậm; đỏ và cam để dành riêng cho nơi cần cứu.
 */
export const DEPTH_TONE = { shallow: "#b5e4ea", mid: "#52b2e8", deep: "#3a6ff2" } as const;
/** Nước lũ phù sa nhìn gần; nhìn xa vẫn dùng xanh để nhận ra vùng ngập. */
export const SILT_TONE = "#7d6a4c";
export const ROUTE_TONE = { safe: "#a9f0cd", short: "#f0a58a", house: "#a9f0cd", area: "#cfc8ff" } as const;
export const SKY = { top: "#5f8abb", horizon: "#dfe3e2", fog: "#a9bac9" } as const;
/** Tuyến điều động trên bản đồ 3D. Màu nói loại đường, nét nói đã duyệt hay chưa; đỏ và cam để dành cho nơi cần cứu. */
export const LINE_TONE = { duong_bo: ROUTE_TONE.safe, ca_no: DEPTH_TONE.mid, uoc_luong: ROUTE_TONE.area, off: SKY.fog } as const;
/** Hướng nắng (đông, bắc, lên): mặt trời ở tây nam, cao khoảng 36 độ. */
export const SUN: [number, number, number] = [-0.66, -0.47, 0.59];

/** Màu lót dưới ảnh vệ tinh trong lúc ảnh chưa tải tới. */
export const GROUND_TONE = { land: "#56603f", water: "#3b4a45" } as const;
