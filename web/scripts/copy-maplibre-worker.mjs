// Chép worker của MapLibre GL v6 vào public/vendor để trình duyệt tải từ cùng máy chủ.
// MapLibre v6 tự tìm worker qua import.meta.url lúc chạy, bộ đóng gói không lần theo được,
// nên ứng dụng gọi setWorkerUrl("/vendor/maplibre-gl-worker.mjs"). Chạy tự động trước dev/build.
import { copyFileSync, mkdirSync, statSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const pkgDir = dirname(require.resolve("maplibre-gl/package.json"));
const src = join(pkgDir, "dist", "maplibre-gl-worker.mjs");
const outDir = join(here, "..", "public", "vendor");
const dest = join(outDir, "maplibre-gl-worker.mjs");

mkdirSync(outDir, { recursive: true });
let fresh = false;
try {
  fresh = statSync(dest).size === statSync(src).size && statSync(dest).mtimeMs >= statSync(src).mtimeMs;
} catch {
  fresh = false;
}
if (!fresh) {
  copyFileSync(src, dest);
  console.log(`[maplibre] đã chép worker → public/vendor/maplibre-gl-worker.mjs`);
}
