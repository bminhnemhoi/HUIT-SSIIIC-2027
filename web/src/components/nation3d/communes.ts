/** Danh mục xã cả nước: tìm theo tên, khung nhìn của tỉnh, điểm đặt tên trên bản đồ. Hàm thuần. */
export type BBox4 = [number, number, number, number];
export type Commune = { code: string; name: string; province: string; province_code: string; bbox: BBox4; houses: number; /** Khu đông nhà nhất, nơi hạ xuống khi xem nhà. */ heart?: [number, number] };
export type Province = { code: string; name: string; bbox: BBox4; at: [number, number]; houses: number };

export const fold = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().trim();
export const shortName = (s: string) => s.replace(/^(Xã|Phường|Thị trấn|Đặc khu|Tỉnh|Thành phố) /, "");
export const centre = ([w, s, e, n]: BBox4): [number, number] => [(w + e) / 2, (s + n) / 2];

/** Hai quần đảo xa bờ: luôn hiện tên trên bản đồ, và không tính vào khung nhìn của tỉnh trên đất liền. */
export const ARCHIPELAGOS = ["Đặc khu Hoàng Sa", "Đặc khu Trường Sa"];

export function provincesOf(list: Commune[]): Province[] {
  const by = new Map<string, Commune[]>();
  for (const c of list) {
    const g = by.get(c.province_code);
    if (g) g.push(c);
    else by.set(c.province_code, [c]);
  }
  return [...by].map(([code, all]) => {
    const land = all.filter((c) => !ARCHIPELAGOS.includes(c.name));
    const mids = land.map((c) => centre(c.bbox));
    const mean = (k: 0 | 1) => mids.reduce((a, p) => a + p[k], 0) / mids.length;
    return {
      code,
      name: all[0].province,
      bbox: [Math.min(...land.map((c) => c.bbox[0])), Math.min(...land.map((c) => c.bbox[1])), Math.max(...land.map((c) => c.bbox[2])), Math.max(...land.map((c) => c.bbox[3]))],
      at: [mean(0), mean(1)],
      houses: all.reduce((a, c) => a + c.houses, 0),
    };
  });
}

export const heartOf = (c: Commune): [number, number] => c.heart ?? centre(c.bbox);

/** Ba mức nhìn của thanh nút. */
export type Level = "nation" | "commune" | "house";
export const levelOf = (zoom: number): Level => (zoom < 9 ? "nation" : zoom < 15.6 ? "commune" : "house");

/** Xã đang ở dưới tâm nhìn: khung chứa điểm, gần tâm khung nhất. Ở ngoài khơi thì không có. */
export function communeAt(list: Commune[], [x, y]: [number, number]): Commune | null {
  let best: Commune | null = null;
  let near = Infinity;
  for (const c of list) {
    const [w, s, e, n] = c.bbox;
    if (x < w || x > e || y < s || y > n || ARCHIPELAGOS.includes(c.name)) continue;
    const [cx, cy] = centre(c.bbox);
    const d = Math.hypot(x - cx, y - cy);
    if (d < near) [near, best] = [d, c];
  }
  return best;
}

export type Hit = { kind: "province"; item: Province } | { kind: "commune"; item: Commune };

/** Tên bắt đầu bằng chữ đang gõ đứng trước; bỏ dấu, bỏ hoa thường; gõ kèm tên tỉnh cũng được. */
export function search(communes: Commune[], provinces: Province[], text: string, max = 7): Hit[] {
  const q = fold(text);
  if (q.length < 2) return [];
  const words = q.split(/\s+/);
  const out: { hit: Hit; rank: number }[] = [];
  const score = (name: string, extra: string) => {
    const [n, full] = [fold(shortName(name)), fold(`${name} ${extra}`)];
    if (!words.every((w) => full.includes(w))) return -1;
    return n === q ? 0 : n.startsWith(q) ? 1 : n.includes(q) ? 2 : 3;
  };
  for (const item of provinces) {
    const r = score(item.name, "");
    if (r >= 0) out.push({ hit: { kind: "province", item }, rank: r - 0.5 });
  }
  for (const item of communes) {
    const r = score(item.name, item.province);
    if (r >= 0) out.push({ hit: { kind: "commune", item }, rank: r });
  }
  return out.sort((a, b) => a.rank - b.rank).slice(0, max).map((x) => x.hit);
}
