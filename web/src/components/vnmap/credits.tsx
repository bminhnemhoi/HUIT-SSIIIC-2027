/**
 * Câu ghi công của trang Toàn quốc (F28 T055), đứng cạnh đúng thứ nó nói tới: Open-Meteo (CC BY 4.0) đòi liên kết cạnh mọi
 * chỗ hiện số liệu, nên bảng thiên tai của hai màn 3D (T074) dùng chung `WeatherCredit`. Câu ghi công ảnh nằm trong ngăn tỉnh ở `vietnam-map.tsx`.
 */

/** Câu tiếng Anh giữ nguyên văn theo yêu cầu của Open-Meteo. */
export function WeatherCredit({ className }: { className?: string }) {
  return (
    <a href="https://open-meteo.com/" target="_blank" rel="noreferrer" lang="en" className={className}>
      Weather data by Open-Meteo.com
    </a>
  );
}

/**
 * Nguồn hình 34 tỉnh của `vn-map-data.json`. Tệp không tự ghi nguồn; đối chiếu 30/12/2026: cả 8.283 đỉnh nằm cách ranh giới
 * trong `public/geo/vn-provinces.geojson` (COD-AB) không quá 115 m, nên đây là cùng bộ đã bớt đỉnh.
 */
export function BoundaryCredit() {
  return (
    <p className="map-credit">
      Ranh tỉnh:{' '}
      <a href="https://data.humdata.org/dataset/cod-ab-vnm" target="_blank" rel="noreferrer">
        OCHA, Cục Thống kê
      </a>{' '}
      (CC BY-IGO 3.0), đã giản lược nét. Sơ đồ minh họa, không phải bản đồ chính thức.
    </p>
  );
}
