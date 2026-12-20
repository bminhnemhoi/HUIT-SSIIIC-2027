/**
 * Màu của cảnh 3D (không phải màu giao diện): nắng chiều muộn sau mưa, nhà khô màu kem, nhà ngập theo ba mức.
 * Ba mức dùng lại trong thanh tỉ lệ ở bảng trái để người xem đối chiếu thẳng với cảnh.
 */
export const DEPTH_TONE = { shallow: "#f0cf7a", mid: "#ee9350", deep: "#d4505f" } as const;
export const ROUTE_TONE = { safe: "#a9f0cd", short: "#f0a58a" } as const;
export const SKY = { top: "#51607a", horizon: "#e9b98c", fog: "#b9977c" } as const;
/** Hướng nắng (đông, bắc, lên): mặt trời ở tây nam, cao khoảng 24 độ. */
export const SUN: [number, number, number] = [-0.74, -0.54, 0.41];
