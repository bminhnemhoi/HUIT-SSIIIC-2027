#!/usr/bin/env node
// Tạo nền bản đồ NGOẠI TUYẾN cho demo: cắt tỉnh Đắk Lắk (sau sáp nhập 2025, gồm Phú Yên cũ) từ bản dựng
// hằng ngày của Protomaps bằng CLI `pmtiles extract`, rồi (tùy chọn) tải phông chữ và sprite cho nhãn bản đồ.
//
// Script này KHÔNG chạy tự động. Mặc định chỉ in hướng dẫn; thêm --run để thực thi.
// Tệp kết quả là nhị phân lớn, đã nằm trong web/.gitignore: KHÔNG commit.
//
// Dữ liệu: © OpenStreetMap contributors (ODbL), đóng gói bởi Protomaps (https://docs.protomaps.com).
// Yêu cầu: CLI `pmtiles` (go-pmtiles, BSD-3) trong PATH: https://github.com/protomaps/go-pmtiles/releases
//
// Cách dùng:
//   node scripts/fetch-tiles.mjs                 # in lệnh sẽ chạy
//   node scripts/fetch-tiles.mjs --run           # cắt vùng, ghi public/tiles/vn-dak-lak.pmtiles
//   node scripts/fetch-tiles.mjs --run --date=20261208 --maxzoom=14
//   node scripts/fetch-tiles.mjs --run --assets  # thêm phông glyph + sprite vào public/basemaps-assets/
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const webDir = join(here, "..");
const args = Object.fromEntries(
  process.argv.slice(2).map((a) => {
    const [k, v] = a.replace(/^--/, "").split("=");
    return [k, v ?? true];
  }),
);

// Khung cắt (min_lon,min_lat,max_lon,max_lat) = khung khóa bản đồ MAP_MAX_BOUNDS trong src/lib/config.ts:
// toàn tỉnh Đắk Lắk sau sáp nhập (cả bờ biển Phú Yên cũ) cộng lề ~0,3°, nên kéo bản đồ tới đâu cũng có nền.
// Ở maxzoom 15 tệp khoảng 50 MB. Kiểm thử test/basemap.test.mjs giữ khung này khớp với config.ts.
const BBOX = "107.2,11.9,109.8,14.0";
const MAXZOOM = String(args.maxzoom ?? 15);

function yesterdayUtc() {
  const d = new Date(Date.now() - 24 * 3600 * 1000);
  return d.toISOString().slice(0, 10).replaceAll("-", "");
}
const date = String(args.date ?? yesterdayUtc());
// Bản dựng hằng ngày chỉ được giữ trong thời gian ngắn; nếu 404, chọn ngày khác ở https://maps.protomaps.com/builds/
const source = String(args.source ?? `https://build.protomaps.com/${date}.pmtiles`);
const out = join(webDir, "public", "tiles", "vn-dak-lak.pmtiles");

const extract = ["extract", source, out, `--bbox=${BBOX}`, `--maxzoom=${MAXZOOM}`];
const ASSETS_ZIP = "https://github.com/protomaps/basemaps-assets/archive/refs/heads/main.zip";

console.log("Nền bản đồ ngoại tuyến cho bàn trực");
console.log(`  Nguồn : ${source}`);
console.log(`  Khung : ${BBOX} (lon,lat), maxzoom ${MAXZOOM}`);
console.log(`  Đích  : ${out}`);
console.log(`  Lệnh  : pmtiles ${extract.join(" ")}`);
if (args.assets) console.log(`  Tài nguyên nhãn: ${ASSETS_ZIP} → public/basemaps-assets/{fonts,sprites}`);

if (!args.run) {
  console.log("\nChưa thực thi. Thêm --run để tải (cần mạng; làm một lần trước buổi demo).");
  process.exit(0);
}

const which = spawnSync("pmtiles", ["version"], { encoding: "utf8", shell: process.platform === "win32" });
if (which.status !== 0) {
  console.error("Không tìm thấy CLI `pmtiles`. Tải ở https://github.com/protomaps/go-pmtiles/releases rồi thêm vào PATH.");
  process.exit(1);
}
mkdirSync(dirname(out), { recursive: true });
const r = spawnSync("pmtiles", extract, { stdio: "inherit", shell: process.platform === "win32" });
if (r.status !== 0) process.exit(r.status ?? 1);

if (args.assets) {
  // Phông glyph (Noto Sans, OFL) và sprite (CC0) để vẽ nhãn địa danh tiếng Việt khi offline.
  const tmp = join(webDir, "tmp-tiles");
  mkdirSync(tmp, { recursive: true });
  const zip = join(tmp, "basemaps-assets.zip");
  const res = await fetch(ASSETS_ZIP);
  if (!res.ok) {
    console.error(`Tải tài nguyên thất bại: HTTP ${res.status}`);
    process.exit(1);
  }
  writeFileSync(zip, Buffer.from(await res.arrayBuffer()));
  const unz = spawnSync("tar", ["-xf", zip, "-C", tmp], { stdio: "inherit" });
  if (unz.status !== 0) process.exit(unz.status ?? 1);
  const root = join(tmp, "basemaps-assets-main");
  const dest = join(webDir, "public", "basemaps-assets");
  for (const sub of ["fonts", "sprites"]) {
    if (existsSync(join(root, sub))) cpSync(join(root, sub), join(dest, sub), { recursive: true });
  }
  rmSync(tmp, { recursive: true, force: true });
  console.log(`Đã chép phông và sprite vào ${dest}`);
}
console.log("Xong. Khởi động lại `pnpm dev`; bàn trực sẽ tự dùng nền ngoại tuyến.");
