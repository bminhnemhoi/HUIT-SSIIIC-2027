import type { PMTiles } from "pmtiles";

type Entry = { tile: ReturnType<PMTiles["getZxy"]>; stop: AbortController; users: number; done: boolean };

/**
 * Nhiều lớp cùng đọc một ô (bản đồ nền, cảnh gần, cây xa, nước sông), mà trình duyệt chỉ mở 6 đường tới một máy chủ: xin một lần rồi
 * dùng chung, giữ `keep` ô dùng gần nhất. Chỉ hủy khi mọi nơi xin ô đó đều đã bỏ. Mỗi nơi nhận bản chép riêng vì MapLibre chuyển hẳn
 * vùng nhớ sang luồng khác.
 */
export function shareTiles(p: PMTiles, keep = 160): PMTiles {
  const get = p.getZxy.bind(p);
  const all = new Map<string, Entry>();
  p.getZxy = async (z, x, y, signal) => {
    signal?.throwIfAborted();
    const key = `${z}/${x}/${y}`;
    const have = all.get(key);
    const e: Entry = have ?? { tile: Promise.resolve(undefined), stop: new AbortController(), users: 0, done: false };
    if (!have) {
      e.tile = get(z, x, y, e.stop.signal);
      e.tile.then(
        () => (e.done = true),
        () => all.get(key) === e && all.delete(key),
      );
    }
    all.delete(key);
    all.set(key, e);
    if (all.size > keep) for (const [k, old] of all) if (old.done) { all.delete(k); break; }
    e.users++;
    const leave = () => {
      if (--e.users || e.done) return;
      if (all.get(key) === e) all.delete(key);
      e.stop.abort();
    };
    signal?.addEventListener("abort", leave, { once: true });
    try {
      const r = await e.tile;
      return r && { ...r, data: r.data.slice(0) };
    } finally {
      signal?.removeEventListener("abort", leave);
    }
  };
  return p;
}
