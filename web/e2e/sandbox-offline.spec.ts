import { expect, test } from "@playwright/test";
import { E2E_MAP_KEY } from "../src/lib/test-hook";
import { blockExternal } from "./fixtures/console";
import { openSandbox } from "./fixtures/sandbox";

/** F40 T045 (AC-F40-03): mọi thứ của sa bàn nằm trên máy, không yêu cầu nào ra Internet. */
test("sandbox works offline", async ({ page }) => {
  const external = await blockExternal(page);
  const slider = await openSandbox(page);
  await expect(page.getByRole("region", { name: /^Sa bàn nước dâng, bản [23]D$/ })).toBeVisible();
  await page.getByRole("button", { name: "3D", exact: true }).click();
  await slider.fill("100");
  // Lớp mặt nước và hộ đều có trong bản đồ, màu nước theo mực đang chọn: 100 cm trên mực nền
  await expect
    .poll(() =>
      page.evaluate((key) => {
        type Hook = { getPaintProperty(l: string, p: string): unknown[]; queryRenderedFeatures(o: object): unknown[] };
        const map = (window as unknown as Record<string, Hook | undefined>)[key];
        if (!map) return "chưa có bản đồ";
        const dots = map.queryRenderedFeatures({ layers: ["sb-home-dots"] }).length;
        return dots > 0 && Array.isArray(map.getPaintProperty("sb-water", "color-relief-color")) ? "đủ" : `hộ: ${dots}`;
      }, E2E_MAP_KEY),
    )
    .toBe("đủ");
  await expect(page.getByRole("region", { name: "Con số ở mực đang chọn" })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
