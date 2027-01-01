import { expect, test, type Page } from "@playwright/test";
import { medianFps } from "../src/components/sandbox/fps-probe";
import { E2E_MAP_KEY } from "../src/lib/test-hook";
import { openSandbox, readStage } from "./fixtures/sandbox";

/**
 * Đo độ mượt của sa bàn (F40 T055; AC-F40-01, 06, 25, 26). Cần gói địa hình đã dựng và card đồ họa thật, nên không chạy ở CI:
 * `pnpm exec playwright test sandbox-perf` trên laptop demo, rồi chép bảng số vào báo cáo cùng cấu hình máy.
 */
test.use({ launchOptions: { args: ["--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=default"] }, channel: "chromium" });

interface Hook {
  loaded(): boolean;
  areTilesLoaded(): boolean;
  getSource(id: string): { serialize(): { data: { features: unknown[] } } } | undefined;
  getBearing(): number;
  getZoom(): number;
  jumpTo(o: object): void;
}

const gpu = (page: Page) =>
  page.evaluate(() => {
    const gl = document.createElement("canvas").getContext("webgl2");
    const info = gl?.getExtension("WEBGL_debug_renderer_info");
    return gl && info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : "không có WebGL";
  });

async function ready(page: Page): Promise<void> {
  await page.waitForFunction((key) => {
    const map = (window as unknown as Record<string, Hook | undefined>)[key];
    return Boolean(map?.areTilesLoaded() && map.getSource("sb-homes")?.serialize().data.features.length);
  }, E2E_MAP_KEY);
}

test.beforeEach(async ({ page, request, baseURL }) => {
  const terrain = await request.head(`${baseURL}/sandbox/terrain.pmtiles`);
  test.skip(!terrain.ok(), "Máy này chưa dựng gói địa hình (data/sandbox/README.md)");
  await page.goto("/bao-cao");
  const name = await gpu(page);
  test.info().annotations.push({ type: "máy", description: name });
  console.log(`[F40] card: ${name}`);
  test.skip(/swiftshader|llvmpipe|basic render|không có/i.test(name), "Trình duyệt này vẽ bằng CPU");
});

test("opens within 3s", async ({ page }) => {
  await openSandbox(page); // lượt đầu làm ấm máy chủ
  await ready(page);
  await page.goto("/bao-cao");
  const from = Date.now();
  await page.getByRole("link", { name: /Sa bàn nước dâng/ }).click();
  await expect(page.getByRole("region", { name: "Con số ở mực đang chọn" })).toBeVisible();
  await ready(page);
  const took = Date.now() - from;
  console.log(`[F40] mở sa bàn tới khi đủ lớp và số: ${took} ms`);
  expect(took).toBeLessThanOrEqual(3_000);
});

test("median fps at least 45 while orbiting and zooming", async ({ page }) => {
  await openSandbox(page);
  await ready(page);
  const stamps = await page.evaluate(
    ([key, ms]) =>
      new Promise<number[]>((done) => {
        const map = (window as unknown as Record<string, Hook>)[key as string];
        const [bearing, zoom, out] = [map.getBearing(), map.getZoom(), [] as number[]];
        const tick = (t: number) => {
          out.push(t);
          const s = (t - out[0]) / 1000;
          map.jumpTo({ bearing: bearing + s * 24, zoom: zoom + 1.5 * (1 - Math.cos(s * 0.8)) });
          if (t - out[0] < (ms as number)) requestAnimationFrame(tick);
          else done(out);
        };
        requestAnimationFrame(tick);
      }),
    [E2E_MAP_KEY, Number(process.env.SANDBOX_ORBIT_MS ?? 30_000)] as const,
  );
  const fps = medianFps(stamps)!;
  console.log(`[F40] xoay và phóng: trung vị ${fps.toFixed(0)} khung/giây, ${stamps.length} khung`);
  expect(fps).toBeGreaterThanOrEqual(45);
});

test("dragging the slider keeps 45 fps and the numbers keep up", async ({ page, request }) => {
  const slider = await openSandbox(page);
  await ready(page);
  const counting = page.evaluate(
    (ms) =>
      new Promise<number[]>((done) => {
        const out: number[] = [];
        const tick = (t: number) => {
          out.push(t);
          if (t - out[0] < ms) requestAnimationFrame(tick);
          else done(out);
        };
        requestAnimationFrame(tick);
      }),
    10_000,
  );
  const box = (await slider.boundingBox())!;
  const y = box.y + box.height / 2;
  await page.mouse.move(box.x + box.width * 0.25, y);
  await page.mouse.down();
  const end = Date.now() + 9_500;
  for (let i = 0; Date.now() < end; i++) {
    await page.mouse.move(box.x + box.width * (0.5 + 0.48 * Math.sin(i / 14)), y);
    await page.waitForTimeout(16);
  }
  await page.mouse.up();
  const fps = medianFps(await counting)!;
  console.log(`[F40] kéo thanh: trung vị ${fps.toFixed(0)} khung/giây`);
  const at = Number(await slider.inputValue());
  const want = (await readStage(request, at)).households!.mid;
  await expect(slider).toHaveAttribute("aria-valuetext", new RegExp(`khoảng ${want} hộ`), { timeout: 1_000 });
  expect(fps).toBeGreaterThanOrEqual(45);
});
