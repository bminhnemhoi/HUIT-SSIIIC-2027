// Xuất slide: node render.cjs [png|pdf|all]. Cần máy chủ tĩnh ở gốc repo: python -m http.server 8765 --bind 127.0.0.1
// Chạy từ thư mục web/ để có Playwright: node ../slides/vong-loai/render.cjs all
const path = require("path");
const { chromium } = require(require.resolve("@playwright/test", { paths: [process.cwd(), path.join(__dirname, "../../web")] }));
const URL = process.env.SLIDE_URL || "http://127.0.0.1:8765/slides/vong-loai/index.html";
const OUT = process.env.SLIDE_OUT || path.join(__dirname, "out");
const mode = process.argv[2] || "all";
(async () => {
  require("fs").mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e)));
  p.on("requestfailed", (r) => { if (!r.url().endsWith("fill.local.json")) errs.push("FAIL " + r.url()); });
  await p.emulateMedia({ reducedMotion: "reduce" });
  await p.goto(URL, { waitUntil: "networkidle" });
  await p.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 30000 });
  if (mode !== "pdf") {
    const secs = await p.$$("section.s");
    for (let i = 0; i < secs.length; i++) await secs[i].screenshot({ path: path.join(OUT, `slide-${String(i + 1).padStart(2, "0")}.png`) });
  }
  if (mode !== "png") {
    await p.emulateMedia({ media: "print", reducedMotion: "reduce" });
    await p.pdf({ path: path.join(OUT, "Kairos-DT38-VongLoai.pdf"), width: "1920px", height: "1080px", printBackground: true, preferCSSPageSize: true });
  }
  if (errs.length) console.log(errs.join("\n"));
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
