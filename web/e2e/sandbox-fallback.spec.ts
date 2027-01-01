import { expect, test, type Page } from "@playwright/test";
import { expectNumbers, openSandbox, readStage } from "./fixtures/sandbox";

/** F40 T046, T056 (AC-F40-04, 21, 24, 27): máy yếu tới đâu thì bớt phần vẽ tới đó, con số không đổi. */

const flat = (page: Page) => page.getByRole("region", { name: "Sa bàn nước dâng, bản 2D" });

test("reduced motion opens the 2D map with the same numbers", async ({ page, request }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const slider = await openSandbox(page);
  await expect(flat(page)).toBeVisible();
  await slider.fill("100");
  await expectNumbers(page, await readStage(request, 100));
});

test("without WebGL the slider and numbers still work", async ({ page, request }) => {
  await page.addInitScript(() => {
    const real = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
      return kind.startsWith("webgl") ? null : (real as (...a: unknown[]) => unknown).call(this, kind, ...rest);
    } as typeof real;
  });
  const slider = await openSandbox(page);
  await expect(page.getByText("Máy này không vẽ được bản đồ; các con số vẫn đúng.")).toBeVisible();
  await slider.fill("50");
  await expectNumbers(page, await readStage(request, 50));
});

test("390 px: 2D, numbers above the map, 44 px touch target", async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const slider = await openSandbox(page);
  await expect(flat(page)).toBeVisible();
  await expect(page.getByRole("button", { name: "3D", exact: true })).toHaveCount(0);
  const [bar, map] = [await slider.boundingBox(), await flat(page).boundingBox()];
  expect(bar!.height).toBeGreaterThanOrEqual(44);
  expect(bar!.y + bar!.height).toBeLessThanOrEqual(map!.y);
  expect(map!.height, "bản đồ còn đủ chỗ để nhìn").toBeGreaterThan(200);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await expectNumbers(page, await readStage(request, 0));
});

test("slow machine gets 2D suggestion", async ({ page }) => {
  // Giả một card đồ họa thật nhưng chỉ vẽ được khoảng 12 khung mỗi giây
  await page.addInitScript(() => {
    const real = WebGL2RenderingContext.prototype.getParameter;
    WebGL2RenderingContext.prototype.getParameter = function (this: WebGL2RenderingContext, name: number) {
      return name === 0x9246 || name === 0x1f01 ? "Card giả" : (real.call(this, name) as unknown);
    };
    window.requestAnimationFrame = (run) => window.setTimeout(() => run(performance.now()), 80);
    window.cancelAnimationFrame = (id) => window.clearTimeout(id);
  });
  await openSandbox(page);
  const solid = page.getByRole("region", { name: "Sa bàn nước dâng, bản 3D" });
  const hint = page.getByText(/Bản 3D đang chậm trên máy này/);
  await expect(hint).toBeVisible({ timeout: 40_000 });
  await expect(solid, "chỉ đề nghị, không tự chuyển").toBeVisible();
  await page.getByRole("button", { name: "Chuyển sang 2D" }).click();
  await expect(flat(page)).toBeVisible();
  await expect(hint).toHaveCount(0);
  await page.reload();
  await expect(flat(page), "máy nhớ lựa chọn").toBeVisible();
});
