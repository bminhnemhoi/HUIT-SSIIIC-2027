import { expect, type APIRequestContext, type Locator, type Page } from "@playwright/test";
import { type StageResult, bandText, type SandboxMeta } from "../../src/lib/sandbox";

const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const ACTOR = { truc_xa: "truc-xa-demo", chi_huy: "chi-huy-demo" } as const;
export type Desk = keyof typeof ACTOR;

export const headers = (role: Desk) => ({ "X-Actor-Id": ACTOR[role], "X-Actor-Role": role });

/** Đọc thẳng máy chủ (giả hay thật) để có đáp số cho giao diện. */
export async function readSandbox<T>(request: APIRequestContext, path: string): Promise<T> {
  const res = await request.get(`${API}/api/sandbox/${path}`, { headers: headers("truc_xa") });
  expect(res.ok(), `${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
  return (await res.json()) as T;
}

export const readStage = (request: APIRequestContext, deltaCm: number) => readSandbox<StageResult>(request, `stage?delta_cm=${deltaCm}`);
export const readMeta = (request: APIRequestContext) => readSandbox<SandboxMeta>(request, "meta");

/** Bỏ danh sách theo dõi còn lại từ ca trước. */
export async function clearWatch(request: APIRequestContext): Promise<void> {
  const res = await request.delete(`${API}/api/sandbox/watch`, { headers: headers("chi_huy") });
  expect([204, 404], `xóa danh sách: ${res.status()}`).toContain(res.status());
}

export async function openSandbox(page: Page, role: Desk = "truc_xa"): Promise<Locator> {
  await page.addInitScript(
    ([actorId, r]) => window.localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ actorId, role: r })),
    [ACTOR[role], role],
  );
  await page.goto("/sa-ban");
  const slider = page.getByRole("slider", { name: "Mực nước" });
  await expect(slider).toBeVisible();
  return slider;
}

/** Ô số của một dòng trong bảng. */
export const figure = (page: Page, label: string) =>
  page.getByRole("region", { name: "Con số ở mực đang chọn" }).locator("dl > div").filter({ has: page.getByText(label, { exact: true }) }).locator("dd").first();

/** Bảng số phải đúng bằng câu trả lời của máy chủ ở mực này. */
export async function expectNumbers(page: Page, want: StageResult): Promise<void> {
  const text = (band: StageResult["households"]) => (band ? bandText(band) : "Chưa có sổ hộ");
  await expect(figure(page, "Hộ trong sổ bị ảnh hưởng")).toHaveText(text(want.households), { timeout: 1_000 });
  await expect(figure(page, "Hộ có người yếu thế")).toHaveText(text(want.vulnerable_households));
  await expect(figure(page, "Nhà có thể ngập tới mái")).toHaveText(text(want.roof_risk_houses));
  await expect(figure(page, "Hộ còn chưa rõ tình trạng")).toHaveText(String(want.unknown_households ?? "Chưa có sổ hộ"));
  await expect(figure(page, "Nóc nhà")).toHaveText(bandText(want.roofs_est));
  await expect(figure(page, "Diện tích ngập")).toHaveText(`${bandText(want.area_km2)} km²`);
}
