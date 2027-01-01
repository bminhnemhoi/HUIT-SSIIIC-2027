import { type APIRequestContext, expect, type Locator, type Page } from "@playwright/test";

import { API, findIncident } from "./helpers";

/** Phần dùng chung của image-evidence.spec.ts và voice-intake.spec.ts: mở tab Bằng chứng của một sự vụ theo vai. */
const IDENTITY_KEY = "ban-truc.demo-identity";

export type DeskRole = "truc_xa" | "chi_huy" | "doi_truong";
export const actorOf = (role: DeskRole | "quan_tri") => ({ "X-Actor-Id": `${role.replace("_", "-")}-demo`, "X-Actor-Role": role });

export const HOW_TO_RUN = "cần máy chủ có bộ nghe và bộ xem ảnh giả: cd backend && uv run python -m tests.media_fakes_server";

/** `down`: không với tới backend; `real`: máy chủ thường; `fakes`: `tests/media_fakes_server.py`. */
export async function serverKind(request: APIRequestContext): Promise<"down" | "real" | "fakes"> {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    if (!res.ok()) return "down";
    const { asr } = (await res.json()) as { asr?: { engine?: string } };
    return asr?.engine === "gia-lap" ? "fakes" : "real";
  } catch {
    return "down";
  }
}

/** Mỗi ca bắt đầu với dữ liệu trống, để tin của ca trước không gộp vào sự vụ của ca này. */
export async function resetDesk(request: APIRequestContext) {
  const res = await request.post(`${API}/api/demo/reset`, { headers: actorOf("chi_huy") });
  expect(res.ok(), await res.text()).toBeTruthy();
}

export async function incidentOf(request: APIRequestContext, ticket: string): Promise<string> {
  let id = "";
  await expect
    .poll(async () => (id = (await findIncident(request, API, ticket))?.incident_id ?? ""), {
      message: `Tin mang mã ${ticket} chưa có sự vụ`,
      timeout: 20_000,
    })
    .not.toBe("");
  return id;
}

export async function detailOf(request: APIRequestContext, id: string) {
  const res = await request.get(`${API}/api/incidents/${id}`, { headers: actorOf("truc_xa") });
  expect(res.ok()).toBeTruthy();
  return res.json();
}

/** Mở bàn trực với một vai, chọn sự vụ, mở tab Bằng chứng; trả khung của tab. */
export async function openEvidence(page: Page, role: DeskRole, incidentId: string): Promise<Locator> {
  await page.addInitScript(
    ([key, value]) => window.localStorage.setItem(key, value),
    [IDENTITY_KEY, JSON.stringify({ role, actorId: actorOf(role)["X-Actor-Id"] })] as const,
  );
  await page.goto("/");
  await page.getByRole("listbox", { name: "Danh sách sự vụ" }).locator(`#q-${incidentId}`).click();
  await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
  const panel = page.getByRole("tabpanel", { name: /^Bằng chứng/ });
  await expect(panel).toBeVisible();
  return panel;
}
