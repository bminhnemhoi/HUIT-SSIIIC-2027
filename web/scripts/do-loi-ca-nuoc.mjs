/**
 * Bộ dò lỗi hình cả nước, bước chụp: 34 tỉnh và các nơi trong data/tools/vn3d/diem_do_loi.json, mỗi nơi xa, vừa, gần.
 *   node scripts/do-loi-ca-nuoc.mjs <thư mục ra> [--chi=sa-pa,ha-long] [--muc=xa,vua] [--giay=60] [--goc=http://localhost:3103] [--lai] [--luong=0/3]
 * Mỗi lượt dừng sau --giay giây; chạy lại thì chụp tiếp những ảnh chưa có. Chạy song song: mỗi lệnh một phần --luong. Máy chủ web phải bật NEXT_PUBLIC_E2E=1.
 * Mỗi ảnh kèm một tệp .json (góc nhìn, vùng đất trên màn, lỗi, số ô ảnh) cho bước chấm: data/tools/vn3d/cham_anh.py.
 */
import { chromium } from "@playwright/test";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { centre, heartOf, fold, provincesOf, shortName } from "../src/components/nation3d/communes.ts";

const out = process.argv[2];
if (!out) throw new Error("thiếu thư mục ra");
const opt = Object.fromEntries(process.argv.slice(3).map((a) => a.replace(/^--/, "").split("=")).map(([k, v]) => [k, v ?? "1"]));
const base = opt.goc ?? "http://localhost:3103";
const limit = Number(opt.giay ?? 60) * 1000;
const SETTLE_MS = Number(opt.cho ?? 15000);
mkdirSync(out, { recursive: true });

const { noi, muc } = JSON.parse(readFileSync(new URL("../../data/tools/vn3d/diem_do_loi.json", import.meta.url), "utf8"));
const list = await fetch(`${base}/vn3d/communes.json`).then((r) => r.json());
const places = [
  ...provincesOf(list.communes).map((p) => {
    const town = list.communes.filter((c) => c.province_code === p.code).sort((a, b) => b.houses - a.houses)[0];
    return { id: `tinh-${fold(shortName(p.name)).replace(/\s+/g, "-")}`, ten: p.name, phieu: "C", at: heartOf(town), bearing: 0, wide: centre(p.bbox), wideZoom: 8.6 };
  }),
  ...noi.map(([id, ten, phieu, lon, lat, bearing]) => ({ id, ten, phieu, at: [lon, lat], bearing })),
];
const only = opt.chi?.split(",");
const levels = Object.entries(muc).filter(([k]) => !opt.muc || opt.muc.split(",").includes(k));
const jobs = places
  .filter((p, i) => (!only || only.includes(p.id)) && i % (opt.luong?.split("/")[1] ?? 1) == (opt.luong?.split("/")[0] ?? 0))
  .flatMap((p) => levels.map(([k, v]) => ({ ...p, muc: k, name: `${p.id}--${k}`, center: k === "xa" && p.wide ? p.wide : p.at, zoom: k === "xa" && p.wide ? p.wideZoom : v.zoom, pitch: k === "xa" && p.wide ? 30 : v.pitch })));
const todo = opt.lai ? jobs : jobs.filter((j) => !existsSync(join(out, `${j.name}.json`)));
console.log(`${jobs.length} ảnh, còn ${todo.length}`);

const began = Date.now();
if (todo.length) {
  const browser = await chromium.launch({ args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--force_high_performance_gpu"] });
  try {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, reducedMotion: "reduce" });
    // Chỉ soi hình nền: không lấy thiên tai, sự vụ của API.
    // Không dùng page.route: Playwright tắt bộ nhớ đệm khi có nó, ảnh vệ tinh phải tải lại nhiều lần và vùng gần dựng không kịp.
    await page.addInitScript(() => {
      const real = window.fetch;
      const api = (u) => /^https?:\/\/[^/]+:80\d\d\//.test(String(u?.url ?? u));
      window.fetch = (u, o) => (api(u) ? Promise.reject(new TypeError("không lấy API khi soi hình")) : real(u, o));
    });
    let noise = [];
    let tiles = 0;
    let bytes = 0;
    page.on("console", (m) => m.type() === "error" && !/:80\d\d\/|ERR_FAILED/.test(m.text() + m.location().url) && noise.push(m.text().slice(0, 300)));
    page.on("pageerror", (e) => noise.push(`pageerror: ${String(e).slice(0, 300)}`));
    page.on("response", (r) => {
      if (r.url().includes("arcgis.com")) {
        tiles++;
        bytes += Number(r.headers()["content-length"] ?? 0);
        if (r.status() >= 400) noise.push(`ảnh vệ tinh ${r.status()}`);
      } else if (r.status() >= 400 && !/:80\d\d\//.test(r.url())) noise.push(`${r.status()} ${new URL(r.url()).pathname}`);
    });
    await page.goto(`${base}/toan-canh/ca-nuoc`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.__kairosVN?.map.getLayer("nha-ca-nuoc"), null, { timeout: 90000 });
    await page.addStyleTag({ content: ".canh-chieu > :not(.toan-canh), nav, header, .maplibregl-control-container, .maplibregl-marker, [data-sonner-toaster] { visibility: hidden !important; }" });
    const gpu = await page.evaluate(() => {
      const { map } = window.__kairosVN;
      for (const l of map.getStyle().layers) if (l.type === "symbol" || l.id.endsWith("-vien")) map.setLayoutProperty(l.id, "visibility", "none");
      const gl = map.getCanvas().getContext("webgl2");
      return gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL);
    });
    console.log(gpu);
    for (const j of todo) {
      if (Date.now() - began > limit) break;
      noise = [];
      [tiles, bytes] = [0, 0];
      const t0 = Date.now();
      const state = await page.evaluate(
        async ({ j, wait }) => {
          const { map, layer } = window.__kairosVN;
          // Biểu tượng điểm cứu hộ được thêm sau, và không phải thứ cần soi.
          if (map.getLayer("diem")) map.setLayoutProperty("diem", "visibility", "none");
          map.jumpTo({ center: j.center, zoom: j.zoom, pitch: j.pitch, bearing: j.bearing, padding: { top: 0, left: 0, right: 0, bottom: 0 } });
          const from = performance.now();
          let calm = 0;
          let s = layer.stats();
          // Yên hẳn là: ảnh tải đủ, ô nhà tải xong, vùng gần đã dựng và không nới thêm, liền năm nhịp. Vùng gần chờ ảnh thì mọi số cũng đứng yên, nên phải hỏi riêng.
          let mark = "";
          while (performance.now() - from < wait && calm < 5) {
            await new Promise((ok) => setTimeout(ok, 300));
            s = layer.stats();
            const now = [s.tiles, s.houses, s.trees, s.near?.radius, s.near?.trees, s.near?.houses].join();
            const built = !s.near?.wanted || s.near.ready > 0;
            calm = map.areTilesLoaded() && s.loading === 0 && built && now === mark ? calm + 1 : 0;
            mark = now;
          }
          const box = map.getCanvas().getBoundingClientRect();
          const [cols, rows] = [48, 27];
          const ground = [];
          for (let r = 0; r < rows; r++)
            for (let c = 0; c < cols; c++) {
              const p = [((c + 0.5) / cols) * box.width, ((r + 0.5) / rows) * box.height];
              const q = map.painter?.transform?.isPointOnMapSurface?.({ x: p[0], y: p[1] }) === false ? null : map.unproject(p);
              ground.push(q ? [Number(q.lng.toFixed(5)), Number(q.lat.toFixed(5))] : 0);
            }
          // Mép các ô ảnh trên màn: mỗi mép 16 cặp điểm hai bên, kèm 16 cặp quanh một đường song song để đối chứng.
          const merc = (lng, lat) => [(lng + 180) / 360, (1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2];
          const seen = ground.filter(Boolean).map(([a, b]) => merc(a, b));
          const at = (x, y) => {
            const p = map.project([x * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180) / Math.PI]);
            return [Math.round(p.x), Math.round(p.y)];
          };
          const seams = [];
          for (let z = Math.floor(j.zoom) - 2; z <= Math.floor(j.zoom) + 1; z++) {
            const n = 2 ** z;
            for (const key of new Set(seen.map(([x, y]) => `${Math.floor(x * n)}/${Math.floor(y * n)}`))) {
              const [tx, ty] = key.split("/").map(Number);
              for (const down of [false, true])
                seams.push([z, tx, ty, down ? 1 : 0, ...[0, 0.37].map((off) => Array.from({ length: 16 }, (_, i) => [-0.035, 0.035].flatMap((d) => (down ? at((tx + off + d) / n, (ty + (i + 0.5) / 16) / n) : at((tx + (i + 0.5) / 16) / n, (ty + off + d) / n))))) ]);
            }
          }
          return { done: calm >= 5, seams, ms: Math.round(performance.now() - from), stats: s, box: [box.x, box.y, box.width, box.height], cols, rows, ground };
        },
        { j, wait: SETTLE_MS },
      );
      await page.screenshot({ path: join(out, `${j.name}.jpg`), type: "jpeg", quality: 90, clip: { x: state.box[0], y: state.box[1], width: state.box[2], height: state.box[3] } });
      const { id, ten, phieu, muc: level, center, zoom, pitch, bearing } = j;
      writeFileSync(join(out, `${j.name}.json`), JSON.stringify({ id, ten, phieu, muc: level, center, zoom, pitch, bearing, tiles, bytes, errors: [...new Set(noise)], ...state }));
      console.log(`${j.name} ${Date.now() - t0} ms, ${tiles} ô ảnh${state.done ? "" : ", CHƯA XONG"}${noise.length ? `, ${noise.length} lỗi: ${noise[0]}` : ""}`);
    }
  } finally {
    await browser.close();
  }
}
const left = jobs.filter((j) => !existsSync(join(out, `${j.name}.json`))).length;
console.log(`còn ${left} ảnh, ${Math.round((Date.now() - began) / 1000)} giây`);
