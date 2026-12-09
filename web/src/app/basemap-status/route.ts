import { access } from "node:fs/promises";
import { join } from "node:path";

// Cho bản đồ biết tệp nền ngoại tuyến nào đang có trong public/, để không phải dò bằng yêu cầu 404.
export const dynamic = "force-dynamic";

async function exists(...parts: string[]): Promise<boolean> {
  try {
    await access(join(process.cwd(), "public", ...parts));
    return true;
  } catch {
    return false;
  }
}

export async function GET() {
  const [tiles, labels] = await Promise.all([
    exists("tiles", "vn-dak-lak.pmtiles"),
    exists("basemaps-assets", "fonts", "Noto Sans Regular", "0-255.pbf"),
  ]);
  return Response.json({ tiles, labels }, { headers: { "Cache-Control": "no-store" } });
}
