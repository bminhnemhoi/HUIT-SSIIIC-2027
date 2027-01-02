import { open } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import { PMTiles, type Source } from "pmtiles";

/** Ô ảnh Sentinel-2 vá chỗ mây, cho lớp nhìn gần: lớp này xin từng ô bằng địa chỉ riêng chứ không đọc PMTiles. */
export const dynamic = "force-dynamic";

const FILE = join(/* turbopackIgnore: true */ process.env.KAIROS_GEO_DIR ?? join(homedir(), "kairos-geo", "out"), "anh-va-gan-3.pmtiles");
const disk: Source = {
  getKey: () => FILE,
  async getBytes(offset, length) {
    const fh = await open(FILE, "r");
    try {
      const data = new Uint8Array(length);
      const { bytesRead } = await fh.read(data, 0, length, offset);
      return { data: data.buffer.slice(0, bytesRead) };
    } finally {
      await fh.close();
    }
  },
};

export async function GET(_req: Request, { params }: { params: Promise<{ z: string; x: string; y: string }> }) {
  const { z, x, y } = await params;
  const at = [z, x, y].map(Number);
  if (!at.every(Number.isInteger)) return new Response(null, { status: 400 });
  const tile = await new PMTiles(disk).getZxy(at[0], at[1], at[2]).catch(() => undefined);
  // Mức 18 không có ô: trả rỗng, lớp nhìn gần tự dùng mức 16.
  if (!tile) return new Response(null, { status: 204 });
  return new Response(tile.data, { headers: { "Content-Type": "image/webp", "Cache-Control": "public, max-age=3600" } });
}
