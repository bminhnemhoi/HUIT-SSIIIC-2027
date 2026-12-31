import { expect, test } from "@playwright/test";
import { zeroName } from "../src/lib/sandbox";
import { E2E_MAP_KEY } from "../src/lib/test-hook";
import { openSandbox, readMeta, readStage } from "./fixtures/sandbox";

/** F40 T047 (AC-F40-22, AC-F40-23): dùng được bằng bàn phím và trình đọc màn hình, không tự chuyển động khi người dùng đã tắt. */

test("keyboard moves the level and the reader hears it", async ({ page, request }) => {
  const slider = await openSandbox(page);
  const { baseline } = await readMeta(request);
  await slider.focus();
  for (const [key, value] of [["ArrowRight", 10], ["ArrowLeft", 0], ["PageUp", 50], ["ArrowUp", 60], ["PageDown", 10], ["End", 300], ["PageUp", 300], ["Home", -100]] as const) {
    await slider.press(key);
    await expect(slider, `sau phím ${key}`).toHaveValue(String(value));
  }
  await page.getByRole("button", { name: `Về ${zeroName(baseline)}` }).click();
  await expect(slider).toHaveValue("0");
  await slider.press("PageUp");
  const homes = (await readStage(request, 50)).households!.mid;
  await expect(slider).toHaveAttribute("aria-valuetext", `cộng 50 xăng-ti-mét, khoảng ${homes} hộ bị ảnh hưởng`);
});

test("reduced motion: picking a home never moves the map", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const slider = await openSandbox(page);
  await slider.fill("300");
  await expect(page.getByRole("button", { name: "2D", exact: true })).toBeVisible();
  const view = () =>
    page.evaluate((key) => {
      type Hook = { getCenter(): { toArray(): number[] }; getZoom(): number; isMoving(): boolean };
      const map = (window as unknown as Record<string, Hook>)[key];
      return { at: map.getCenter().toArray(), zoom: map.getZoom(), moving: map.isMoving() };
    }, E2E_MAP_KEY);
  const before = await view();
  await page.getByText(/^Danh sách \d+ hộ ngập ở mực này$/).click();
  const item = page.getByRole("button", { pressed: false }).filter({ hasText: /trên 2 m$/ }).first();
  await item.focus();
  await item.press("Enter");
  await expect(page.getByRole("region", { name: /^Hộ / })).toBeVisible();
  expect(await view()).toEqual({ ...before, moving: false });
  // Bấm nút phóng tới thì nhảy thẳng, không bay
  await page.getByRole("button", { name: "Phóng tới chỗ này" }).click();
  await expect.poll(async () => (await view()).zoom).toBeGreaterThanOrEqual(17);
  expect((await view()).moving).toBe(false);
});
