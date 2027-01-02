import { open } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";

/**
 * Dữ liệu 3D cả nước nằm ngoài repo (khoảng 2 GB, dựng bằng data/tools/vn3d). Trình duyệt chỉ xin từng đoạn nhỏ của tệp
 * ô (HTTP Range). Chỉ phục vụ đúng các tên dưới đây; máy không có dữ liệu thì trả 404 và màn hình nói rõ.
 */
export const dynamic = "force-dynamic";

const FILES = new Set(["houses-2.pmtiles", "roads-2.pmtiles", "water.pmtiles", "terrain.pmtiles", "vach-3.pmtiles", "vien.pmtiles", "communes-2.pmtiles", "communes.json", "be-mat.pmtiles", "diem-2.pmtiles", "bien.pmtiles", "anh-va-3.pmtiles", "anh-va-gan-3.pmtiles"]);
const DIR = process.env.KAIROS_GEO_DIR ?? join(homedir(), "kairos-geo", "out");
const MAX_BYTES = 16 * 1024 * 1024;

export async function GET(req: Request, { params }: { params: Promise<{ file: string }> }) {
  const { file } = await params;
  if (!FILES.has(file)) return new Response(null, { status: 404 });
  const fh = await open(join(/* turbopackIgnore: true */ DIR, file), "r").catch(() => null);
  if (!fh) return new Response(null, { status: 404 });
  try {
    const { size, mtimeMs } = await fh.stat();
    const headers: Record<string, string> = {
      "Accept-Ranges": "bytes",
      "Cache-Control": "public, max-age=3600",
      "Content-Type": file.endsWith(".json") ? "application/json; charset=utf-8" : "application/octet-stream",
      ETag: `"${size.toString(36)}-${Math.round(mtimeMs).toString(36)}"`,
    };
    const m = /^bytes=(\d+)-(\d*)$/.exec(req.headers.get("range") ?? "");
    const start = m ? Number(m[1]) : 0;
    const end = Math.min(m?.[2] ? Number(m[2]) : size - 1, size - 1);
    if (start > end || end - start >= MAX_BYTES) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
    const body = new Uint8Array(end - start + 1);
    await fh.read(body, 0, body.length, start);
    if (m) headers["Content-Range"] = `bytes ${start}-${end}/${size}`;
    return new Response(body, { status: m ? 206 : 200, headers });
  } finally {
    await fh.close();
  }
}
