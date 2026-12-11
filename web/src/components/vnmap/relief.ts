import table from './relief.json';

/** Ảnh bóng đổ địa hình của một tỉnh (NASA GIBS, ASTER GDEM; EPSG:3857 trùng phép chiếu bản đồ). */
export type Relief = {
  href: string;
  /** Hộp bao của ảnh: kinh độ tây, vĩ độ nam, kinh độ đông, vĩ độ bắc. */
  bbox: [number, number, number, number];
};

/** Bảng do `scripts/build-relief.py` sinh, dùng chung cho trang chủ và trang tỉnh. */
const RELIEF = table as unknown as Record<string, Relief>;

export const reliefOf = (code: string): Relief | undefined => RELIEF[code];
