/** Nạp dữ liệu độ cao S1 (public/dem) một lần cho cả trang. Lỗi thì trả null để sa bàn dùng nền phẳng, và lần sau thử lại. */
import { type Dem, parseDem } from "./dem";

const BASE = "/dem/s1-glo30";
let cache: Promise<Dem | null> | null = null;

export function resetDemCache(): void {
  cache = null;
}

export function loadS1Dem(fetchFn: typeof fetch = fetch): Promise<Dem | null> {
  if (cache) return cache;
  const attempt = (async () => {
    const [metaRes, binRes] = await Promise.all([fetchFn(`${BASE}.json`), fetchFn(`${BASE}.bin`)]);
    if (!metaRes.ok || !binRes.ok) throw new Error("không nạp được dữ liệu độ cao");
    return parseDem(await metaRes.json(), await binRes.arrayBuffer());
  })().catch(() => {
    // Không giữ kết quả lỗi: mạng chập chờn lúc đầu không được khóa cả phiên vào nền phẳng.
    if (cache === attempt) cache = null;
    return null;
  });
  cache = attempt;
  return attempt;
}
