/** Bộ sinh số ngẫu nhiên 32 bit có hạt giống (mulberry32): cùng hạt giống ra cùng dãy, để nhấn lại một chỗ ra cùng cảnh. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
