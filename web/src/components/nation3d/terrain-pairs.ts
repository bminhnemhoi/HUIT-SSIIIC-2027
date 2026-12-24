/**
 * MapLibre 6 ở mỗi khung hình nhân bản tọa độ cho mọi cặp (ô ảnh, ô địa hình) rồi mới bỏ những cặp không chồng nhau. Vùng núi có
 * rất nhiều cặp, việc này đứng đầu bảng tốn thời gian. Ở đây lọc trước bằng vài phép so số nguyên; kết quả không đổi.
 */
type Canon = { x: number; y: number; z: number };
type Manager = {
  _renderableTilesKeys: string[];
  _tiles: Record<string, { tileID: { canonical: Canon } }>;
  _getTerrainCoordsForRegularTile: (id: { canonical: Canon }) => Record<string, unknown>;
};

/** Mặt đất đang vẽ. `sign` đổi khi có ô mới, ô cũ rời đi hoặc số đo vừa tải thêm; rỗng khi MapLibre không còn các trường này. `tiles`: z, x, y của từng ô. */
export type Drawn = { sign: string; tiles: [number, number, number][] };
export function drawnSign(terrain: unknown): Drawn {
  const tm = (terrain as { tileManager?: { _renderableTilesKeys?: string[]; _tiles?: Manager["_tiles"]; _store?: { getState?: () => { terrain?: { demRevision?: number } } } } } | null | undefined)?.tileManager;
  const revision = tm?._store?.getState?.().terrain?.demRevision;
  const keys = tm?._renderableTilesKeys;
  if (revision === undefined || !Array.isArray(keys)) return { sign: "", tiles: [] };
  return {
    sign: `${revision}:${keys.join()}`,
    tiles: keys.flatMap((k): Drawn["tiles"] => {
      const c = tm?._tiles?.[k]?.tileID.canonical;
      return c ? [[c.z, c.x, c.y]] : [];
    }),
  };
}

/** Hai ô trùng nhau, hoặc ô này nằm trong ô kia. */
export const overlaps = (a: Canon, b: Canon) => {
  const [big, small] = a.z <= b.z ? [a, b] : [b, a];
  const d = small.z - big.z;
  return small.x >> d === big.x && small.y >> d === big.y;
};

/** Đụng vào hàm nội bộ, nên MapLibre đổi tên hàm thì thôi, bản đồ vẫn chạy như cũ. */
export function skipIdlePairs(terrain: unknown): boolean {
  const tm = (terrain as { tileManager?: Manager } | null | undefined)?.tileManager;
  const full = tm?._getTerrainCoordsForRegularTile;
  if (!tm || typeof full !== "function" || !Array.isArray(tm._renderableTilesKeys)) return false;
  tm._getTerrainCoordsForRegularTile = function (this: Manager, id) {
    const all = this._renderableTilesKeys;
    this._renderableTilesKeys = all.filter((k) => overlaps(this._tiles[k].tileID.canonical, id.canonical));
    try {
      return full.call(this, id);
    } finally {
      this._renderableTilesKeys = all;
    }
  };
  return true;
}
