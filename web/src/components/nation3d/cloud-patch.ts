import type { PMTiles } from "pmtiles";

type TileUrl = (z: number, x: number, y: number) => string;
const PATCH_Z = 16;
const PATCH_DIR = "/vn3d/anh-va/";

/** Ô vá là Sentinel-2, mỗi điểm 10 m, to bằng cả căn nhà: đủ cho mặt đất nhưng không đọc được màu mái. */
export const isPatch = (url: string) => url.startsWith(PATCH_DIR);

/**
 * Lớp nhìn gần đọc thẳng ô ảnh vệ tinh, nên lớp vá trên bản đồ không che được mây ở đó. Ô nào có mây thì đổi địa
 * chỉ sang ô Sentinel-2 đã vá (data/tools/vn3d/va_may.py); bộ vá bắt đầu từ mức 16, mức rộng hơn giữ ảnh gốc. Chưa tải được danh sách ô thì mọi thứ như cũ.
 */
export function patchedUrl(url: TileUrl, own: () => ReadonlySet<string>): TileUrl {
  return (z, x, y) => {
    if (z < PATCH_Z) return url(z, x, y);
    const k = 2 ** (z - PATCH_Z);
    return own().has(`${Math.floor(x / k)}/${Math.floor(y / k)}`) ? `${PATCH_DIR}${z}/${x}/${y}` : url(z, x, y);
  };
}

export function cloudPatched(url: TileUrl, file: PMTiles): TileUrl {
  let own: ReadonlySet<string> = new Set();
  file.getMetadata().then(
    (m) => void (own = new Set((m as { tiles?: string[] }).tiles)),
    () => undefined,
  );
  return patchedUrl(url, () => own);
}
