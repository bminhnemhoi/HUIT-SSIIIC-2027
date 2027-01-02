import table from './photos.json';

/**
 * Ảnh phong cảnh của một tỉnh (task T106, DESIGN.md mục 10). Bảng do `scripts/build-photos.py` sinh từ
 * `data/photos/sources.json`; README và trang Độ tin cậy đọc cùng bảng này để ghi nguồn.
 */
export type Photo = {
  /** Ảnh 1440 px, cho lúc phóng vào tỉnh. */
  href: string;
  /** Ảnh 420 px, cho lúc rê chuột khi nhìn cả nước. */
  sm: string;
  /** Hộp đặt ảnh theo tọa độ thế giới của bản đồ: hộp bao tỉnh nới 7% mỗi bên. */
  box: [number, number, number, number];
  scene: string;
  sceneEn: string;
  file: string;
  page: string;
  author: string;
  license: string;
  licenseUrl: string;
  edit: string;
  editEn: string;
  ai: boolean;
  /** Mặt nạ hiệu ứng B (đỏ: nước, lục: mây sương); không có thì tỉnh chỉ có hiệu ứng A. */
  fx?: string;
  fxKinds?: string[];
  /** Ảnh của các tỉnh cũ đã gộp vào tỉnh này (01/7/2025): cùng hộp đặt ảnh, luân phiên mờ dần khi phóng vào tỉnh. */
  more?: PhotoShot[];
};

/** Một ảnh trong vòng luân phiên của tỉnh: ảnh chính hoặc một ảnh trong `more`. */
export type PhotoShot = Omit<Photo, 'box' | 'sm' | 'more'>;

/** Tắt toàn bộ hiệu ứng nước và mây (B) bằng hằng số này; tắt riêng một tỉnh thì bỏ `fx` của tỉnh đó trong sources.json. */
export const PHOTO_FX = true;

const PHOTOS = table as unknown as Record<string, Photo>;

export const photoOf = (code: string): Photo | undefined => PHOTOS[code];
/** Mọi ảnh của tỉnh theo thứ tự luân phiên, ảnh chính đứng đầu. */
export const shotsOf = (code: string): PhotoShot[] => {
  const p = PHOTOS[code];
  return p ? [p, ...(p.more ?? [])] : [];
};
/** Theo mã tỉnh tăng dần (JS tự đưa khóa dạng số như "11" lên trước "01"). */
export const allPhotos = (): [string, Photo][] => Object.entries(PHOTOS).sort(([a], [b]) => a.localeCompare(b));
/** Mỗi ảnh một dòng (cả ảnh của tỉnh cũ đã gộp), cho bảng ghi nguồn. */
export const allShots = (): [string, PhotoShot][] => allPhotos().flatMap(([code]) => shotsOf(code).map((s): [string, PhotoShot] => [code, s]));
