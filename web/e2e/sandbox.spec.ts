import { expect, test } from "@playwright/test";
import { baselineText, type SandboxHomes } from "../src/lib/sandbox";
import { clearWatch, expectNumbers, figure, openSandbox, readMeta, readSandbox, readStage } from "./fixtures/sandbox";

/** Sa bàn nước dâng (F40, User Story 1, 2, 3, 6). Chạy được với máy chủ giả và máy chủ thật; mọi đáp số đọc từ máy chủ. */

test("slider updates numbers and matches API", async ({ page, request }) => {
  const slider = await openSandbox(page);
  const meta = await readMeta(request);
  await expect(slider).toHaveAttribute("min", "-100");
  await expect(slider).toHaveAttribute("max", "300");
  await expect(slider).toHaveAttribute("step", "10");
  await expect(page.getByText(baselineText(meta.baseline).text)).toBeVisible();
  await expect(page.getByText("Mô phỏng ước tính")).toBeVisible();
  await expectNumbers(page, await readStage(request, 0));
  for (const [delta, label] of [[50, "+50 cm"], [100, "+100 cm"], [-100, "−100 cm"], [300, "+300 cm"]] as const) {
    const want = await readStage(request, delta);
    await slider.fill(String(delta));
    await expect(page.locator('output[for="muc-nuoc"]')).toContainText(`${label} so với mực`);
    await expectNumbers(page, want);
  }
});

test("house card shows depth class only", async ({ page, request }) => {
  const slider = await openSandbox(page);
  const homes = await readSandbox<SandboxHomes>(request, "households");
  await slider.fill("300");
  const stage = (await readStage(request, 300)).stage_abs_cm;
  const deep = homes.features.map((f) => f.properties).find((h) => h.single_storey && h.hand_cm !== null && stage - h.hand_cm >= 200);
  expect(deep, "bộ hộ mẫu phải có nhà một tầng ngập trên 2 m").toBeTruthy();
  await page.getByText(/^Danh sách \d+ hộ ngập ở mực này$/).click();
  await page.getByRole("button", { name: new RegExp(`${deep!.household_id} trên 2 m$`) }).click();
  const card = page.getByRole("region", { name: `Hộ ${deep!.household_id}` });
  await expect(card).toContainText("Ngập ước tính trên 2 m, có thể ngập tới mái");
  await expect(card).toContainText("Nhà một tầng");
  expect(await card.innerText(), "thẻ không có xăng-ti-mét hay số điện thoại").not.toMatch(/\d\s*cm\b|\d{9,}/);
  await card.getByRole("button", { name: "Bỏ chọn hộ" }).click();
  await expect(card).toHaveCount(0);
});

test("numbers panel is honest", async ({ page, request }) => {
  const slider = await openSandbox(page);
  const { dataset } = await readMeta(request);
  const source = page.getByRole("region", { name: "Nguồn và giới hạn" });
  await expect(source).toContainText("Không mô phỏng dòng chảy, đê, cống, nước biển dâng; chỉ để hình dung xu hướng, không phải căn cứ sơ tán từng hộ.");
  for (const part of [dataset.source_name, dataset.source_release, `lưới ${dataset.resolution_m} m`, "sai số 1,5 m", dataset.version]) {
    await expect(source).toContainText(part);
  }
  await slider.fill("100");
  const want = await readStage(request, 100);
  await page.getByRole("button", { name: "3D", exact: true }).click();
  await page.getByRole("button", { name: "Độ cao nhân 2" }).click();
  await expect(page.getByText("Độ cao phóng đại ×2")).toBeVisible();
  await expectNumbers(page, want);
  await page.getByRole("button", { name: "Độ cao nhân 1" }).click();
  await expect(page.getByText(/^Độ cao phóng đại/)).toHaveCount(0);
});

test("commune without registry still gets area and roofs", async ({ page, request }) => {
  await page.route("**/api/sandbox/households", (route) => route.fulfill({ json: { type: "FeatureCollection", features: [] } }));
  await openSandbox(page);
  const want = await readStage(request, 0);
  await expect(figure(page, "Hộ trong sổ bị ảnh hưởng")).toHaveText("Chưa có sổ hộ");
  await expect(figure(page, "Hộ còn chưa rõ tình trạng")).toHaveText("Chưa có sổ hộ");
  await expect(page.getByText("ước tính theo ô 200 m")).toBeVisible();
  await expectNumbers(page, { ...want, households: null, vulnerable_households: null, roof_risk_houses: null, unknown_households: null });
});

test("missing dataset names the reason instead of an empty map", async ({ page }) => {
  await page.route("**/api/sandbox/meta", (route) =>
    route.fulfill({ status: 503, json: { code: "sandbox_data_missing", message_vi: "Máy này chưa có gói dữ liệu sa bàn." } }),
  );
  await page.goto("/sa-ban");
  await expect(page.getByText("Máy này chưa có gói dữ liệu sa bàn.")).toBeVisible();
  await expect(page.getByRole("slider")).toHaveCount(0);
});

test("commander pins households", async ({ page, request }) => {
  await clearWatch(request);
  const slider = await openSandbox(page, "chi_huy");
  await slider.fill("300");
  await page.getByRole("button", { name: "Đưa các hộ này vào rà soát" }).click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText(/Thêm \d+ hộ chưa rõ tình trạng/);
  await expect(dialog).toContainText(/Bỏ qua \d+ hộ đã rõ tình trạng/);
  await expect(dialog).toContainText("không tạo sự vụ, không gửi tin, không điều đội");
  const count = Number((await dialog.getByRole("heading").innerText()).match(/\d+/)![0]);
  await dialog.getByRole("button", { name: "Thêm vào hàng rà soát" }).click();
  const list = page.getByRole("region", { name: "Danh sách theo dõi" });
  await expect(list).toContainText(`Đang rà soát ${count} hộ theo mô phỏng +300 cm`);

  await page.goto("/");
  await page.getByRole("button", { name: /hộ chưa rõ tình trạng/ }).click();
  const review = page.getByRole("region", { name: "Rà soát hộ" });
  await expect(review.getByText("Theo mô phỏng +300 cm, chưa ngập").first()).toBeVisible();

  await page.goto("/sa-ban");
  await page.getByRole("button", { name: "Xóa danh sách" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Xóa danh sách" }).click();
  await expect(page.getByText(/Đang rà soát/)).toHaveCount(0);
});

test("duty officer cannot pin households", async ({ page, request }) => {
  await clearWatch(request);
  await openSandbox(page, "truc_xa");
  await expect(page.getByRole("region", { name: "Con số ở mực đang chọn" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Đưa các hộ này vào rà soát" })).toHaveCount(0);
});

test("attribution and dataset version shown", async ({ page, request }) => {
  await openSandbox(page);
  const { dataset } = await readMeta(request);
  await expect(page.locator(".maplibregl-ctrl-attrib")).toContainText(dataset.attribution);
  await expect(page.getByRole("region", { name: "Nguồn và giới hạn" })).toContainText(dataset.version);
});
