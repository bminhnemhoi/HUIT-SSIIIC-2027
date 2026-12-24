/**
 * Chụp ảnh nền nhìn thẳng từ trên xuống, đúng lưới điểm ảnh z14 (hoặc --muc=12 khi quét tìm mây), để data/tools/vn3d/va_may.py tìm mây và khớp màu.
 *   node scripts/chup-anh-nen.mjs <khung.json> <thư mục ra> [--muc=14] [--giay=60] [--luong=0/3] [--goc=http://localhost:3103]
 * Ảnh chỉ để tính toán tại chỗ: xong bước đóng ô thì xóa, không đưa vào sản phẩm. Máy chủ web phải bật NEXT_PUBLIC_E2E=1.
 */
import { chromium } from "@playwright/test";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const [list, out, ...rest] = process.argv.slice(2);
if (!out) throw new Error("thiếu khung.json hoặc thư mục ra");
const opt = Object.fromEntries(rest.map((a) => a.replace(/^--/, "").split("=")));
const [part, parts] = (opt.luong ?? "0/1").split("/").map(Number);
const limit = Number(opt.giay ?? 60) * 1000;
const [W, H] = [1856, 1072];
const Z = Number(opt.muc ?? 14);
const WORLD = 256 * 2 ** Z;
mkdirSync(out, { recursive: true });
const todo = JSON.parse(readFileSync(list, "utf8")).filter((f, i) => i % parts === part && !existsSync(join(out, `${f.id}.png`)));

const began = Date.now();
const browser = todo.length ? await chromium.launch({ args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--force_high_performance_gpu"] }) : null;
let done = 0;
try {
  if (browser) {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, reducedMotion: "reduce" });
    await page.route(/:80\d\d\//, (r) => r.abort());
    await page.goto(`${opt.goc ?? "http://localhost:3103"}/toan-canh/ca-nuoc`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.__kairosVN?.map.getLayer("nha-ca-nuoc"), null, { timeout: 90000 });
    await page.addStyleTag({ content: `.canh-chieu > :not(.toan-canh), nav, header, .maplibregl-control-container, .maplibregl-marker, [data-sonner-toaster] { visibility: hidden !important; } .toan-canh { position: fixed !important; inset: 0 auto auto 0 !important; width: ${W}px !important; height: ${H}px !important; z-index: 99999; }` });
    const box = await page.evaluate(
      async ({ W, H }) => {
        const { map } = window.__kairosVN;
        // Bỏ địa hình (núi cao làm ảnh xô lệch) và mọi lớp trừ ảnh nét, trả ảnh về màu gốc.
        map.setTerrain(null);
        for (const l of map.getStyle().layers) {
          if (l.id !== "anh") map.setLayoutProperty(l.id, "visibility", "none");
          else for (const [k, v] of Object.entries({ "raster-saturation": 0, "raster-contrast": 0, "raster-brightness-min": 0, "raster-opacity": 1, "raster-fade-duration": 0 })) map.setPaintProperty(l.id, k, v);
        }
        map.removeLayer("nha-ca-nuoc");
        await new Promise((r) => setTimeout(r, 1500));
        map.resize();
        const b = map.getCanvas().getBoundingClientRect();
        return [b.x, b.y, b.width, b.height];
      },
      { W, H },
    );
    if (box[2] !== W || box[3] !== H) throw new Error(`khung bản đồ ${box}, cần ${W}x${H}`);
    for (const f of todo) {
      if (Date.now() - began > limit) break;
      const lng = ((f.x + W / 2) / WORLD) * 360 - 180;
      const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * (f.y + H / 2)) / WORLD))) * 180) / Math.PI;
      const ok = await page.evaluate(
        async ({ lng, lat, zoom }) => {
          const { map } = window.__kairosVN;
          // Lớp điểm cứu hộ thêm vào sau khi mở trang, nên mỗi khung đều ẩn lại.
          for (const l of map.getStyle().layers) if (l.id !== "anh") map.setLayoutProperty(l.id, "visibility", "none");
          map.jumpTo({ center: [lng, lat], zoom, pitch: 0, bearing: 0, padding: { top: 0, left: 0, right: 0, bottom: 0 } });
          let calm = 0;
          for (let i = 0; i < 60 && calm < 3; i++) {
            await new Promise((r) => setTimeout(r, 200));
            calm = map.areTilesLoaded() ? calm + 1 : 0;
          }
          return calm >= 3;
        },
        { lng, lat, zoom: Z - 1 },
      );
      if (!ok) {
        console.log(`${f.id} chưa tải đủ, bỏ qua lượt này`);
        continue;
      }
      await page.screenshot({ path: join(out, `${f.id}.png`), clip: { x: box[0], y: box[1], width: W, height: H } });
      done++;
    }
  }
} finally {
  await browser?.close();
}
console.log(`chụp ${done}, còn ${todo.length - done}, ${Math.round((Date.now() - began) / 1000)} giây`);
