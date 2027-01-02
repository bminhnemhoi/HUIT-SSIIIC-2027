/** Chữ của trang Toàn quốc. Một ngôn ngữ (tiếng Việt), giữ cấu trúc để bản đồ đọc như cũ. */
export const t = {
  /** Tên cấp độ rủi ro thiên tai theo Quyết định 18/2021/QĐ-TTg. */
  levels: ["chưa có dữ liệu", "rủi ro thấp", "rủi ro trung bình", "rủi ro lớn", "rủi ro rất lớn", "thảm họa"],
  province: (name: string) => `tỉnh ${name}`,
  city: (name: string) => (name === "Hồ Chí Minh" ? `Thành phố ${name}` : `thành phố ${name}`),
  level: (n: number) => `Cấp ${n}`,
  noLevel: "Chưa có dữ liệu cấp rủi ro",
  /** Chữ trong ô cấp. Không có số 0: vắng dữ liệu không phải là một cấp, càng không phải an toàn (F41 T074). */
  mark: (n: number) => (n ? String(n) : "–"),

  map: "Bản đồ Việt Nam: 34 tỉnh, quần đảo Hoàng Sa và Trường Sa, tô màu theo cấp độ rủi ro lũ",
  sea: {
    hoangSa: "Quần đảo Hoàng Sa",
    hoangSaOf: "(TP Đà Nẵng)",
    truongSa: "Quần đảo Trường Sa",
    truongSaOf: "(tỉnh Khánh Hòa)",
    eastSea: "Biển Đông",
    tonkin: "Vịnh Bắc Bộ",
    thailand: "Vịnh Thái Lan",
  },
  pinOpen: (name: string) => `Mở bàn trực ${name}`,
  pinSee: (name: string) => `Xem ${name}`,
  pinCount: (n: number | null) => (n == null ? "" : ` · ${n} nơi cần cứu`),
  pinRing: "MỞ BÀN TRỰC · MỞ BÀN TRỰC · MỞ BÀN TRỰC ·",
  recenter: (name: string) => `Về ${name}`,
  wholeCountry: "Cả nước",
  compass: "Hướng Bắc",
  north: "B",
  east: "Đ",
  legend: "Cấp độ rủi ro lũ",
  scale: "Thang màu",
  relief: "Địa hình: NASA GIBS, ASTER GDEM",
  dirs: ["Bắc", "Đông Bắc", "Đông", "Đông Nam", "Nam", "Tây Nam", "Tây", "Tây Bắc"],
  wxNow: (rain: number, dir: string, wind: number, gust: number, temp: number | null) =>
    `${rain > 0 ? `Có nơi mưa ${rain.toFixed(1).replace(".", ",")} mm/giờ` : "Không mưa"}, gió ${dir} ${Math.round(wind)} km/h, giật ${Math.round(gust)}${temp == null ? "" : `, ${Math.round(temp)}°C`}`,
  wxKey: { wind: "gió", rain: "mưa", heavy: "mưa vừa trở lên", gust: "gió giật ≥ 39 km/h", wave: "sóng" },
  wxUpdated: (hhmm: string, cached: boolean) => (cached ? `số liệu lúc ${hhmm}` : `cập nhật ${hhmm}`),

  needMost: "Nơi cần nhất lúc này",
  collapse: "Thu gọn",
  showAll: (n: number) => `Xem cả ${n} tỉnh`,
  calmList: "Chưa có dữ liệu cấp rủi ro lũ của tỉnh nào.",
  row: (level: number, incidents: number | null) =>
    level ? `cấp ${level}${incidents ? `, ${incidents} nơi cần cứu` : ""}` : "chưa có dữ liệu",
  pickByName: "Chọn tên tỉnh",
  center: (unit: string) => `Tâm ${unit}`,
  list: "Danh sách",
  prev: "Tỉnh trước",
  next: "Tỉnh sau",
  close: "Đóng",
};
