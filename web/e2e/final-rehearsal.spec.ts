import { type APIRequestContext, expect, type Locator, type Page, test } from "@playwright/test";
import { API, blockExternal } from "./helpers";

/**
 * Bấm trọn đường chính của buổi Chung kết (docs/HUIT-SSIIC-2026/11-runbook-chung-ket.md mục 5) trên máy chủ thật, OFFLINE:
 * làm mới dữ liệu, phát S1 ở 2000×, xem một P1, gửi một tin mới, xem sự vụ đã gộp, đề xuất và giao đội, đội nhận, kiểm chuỗi
 * nhật ký. Mọi bước đi bằng nút trên màn hình, không gọi API thay người bấm; API chỉ dùng để đối chiếu.
 *
 * Ca này XÓA dữ liệu demo của máy chủ đang chạy. Chạy trước buổi thi, sau khi `pnpm build`:
 *   CI=1 pnpm exec playwright test e2e/final-rehearsal.spec.ts
 * Mỗi bước để lại một ảnh trong báo cáo, dùng để so với runbook.
 */
const CHIEF = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const JUDGE_MESSAGE = "nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi";

interface IncidentRow {
  incident_id: string;
  ticket_code: string;
  priority: string;
  state: string;
  assigned_team_id: string | null;
}

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua buổi diễn thử.`);
});

async function incidents(request: APIRequestContext): Promise<IncidentRow[]> {
  const res = await request.get(`${API}/api/incidents`, { headers: CHIEF });
  expect(res.ok()).toBe(true);
  return (await res.json()) as IncidentRow[];
}

async function becomes(page: Page, role: string) {
  await page.getByRole("combobox", { name: "Vai trò demo" }).first().click();
  await page.getByRole("option", { name: role }).click();
  await expect(page.getByRole("combobox", { name: "Vai trò demo" }).first()).toContainText(role);
}

/** Mở một sự vụ như người trực: tìm theo mã phiếu rồi bấm vào dòng. */
async function openTicket(page: Page, code: string): Promise<Locator> {
  const box = page.getByRole("searchbox").or(page.getByPlaceholder(/mã/i)).first();
  if (!(await box.isVisible())) await page.getByRole("button", { name: /^Tìm/ }).first().click();
  await box.fill(code);
  await page
    .getByRole("listbox", { name: "Danh sách sự vụ" })
    .getByRole("button", { name: new RegExp(code) })
    .click();
  const panel = page.getByRole("complementary", { name: `Phiếu sự vụ ${code}` });
  await expect(panel).toBeVisible();
  return panel;
}

test("duong chinh cua buoi chung ket", async ({ page, request, context }, testInfo) => {
  test.setTimeout(360_000);
  const external = await blockExternal(page);
  const pageErrors: string[] = [];
  page.on("pageerror", (e) => pageErrors.push(e.message));
  const shot = async (name: string, on: Page = page) => {
    await testInfo.attach(name, { body: await on.screenshot(), contentType: "image/png" });
  };

  await test.step("0. chon vai, lam moi du lieu", async () => {
    await page.goto("/dien-tap");
    await becomes(page, "Người chỉ huy");
    await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
    await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: "Làm mới dữ liệu" }).click();
    await expect.poll(async () => (await incidents(request)).length, { timeout: 20_000 }).toBe(0);
  });

  await test.step("1. phat S1 o 2000x", async () => {
    await page.getByLabel("Kịch bản").selectOption("S1-dong-dak-lak-2025-11");
    await page.getByRole("button", { name: "2000×" }).click();
    await page.getByRole("button", { name: "Bắt đầu phát" }).click();
    await expect(page.getByText(/77\s*tin đã phát/)).toBeVisible();
    await shot("1-dien-tap");
  });

  await test.step("2. mot su vu P1 va ly do", async () => {
    await page.getByRole("link", { name: /Bàn trực/ }).first().click();
    let first: IncidentRow | undefined;
    await expect
      .poll(async () => (first = (await incidents(request)).find((i) => i.priority === "P1")) !== undefined, { timeout: 60_000 })
      .toBe(true);
    const panel = await openTicket(page, first!.ticket_code);
    await panel.getByRole("tab", { name: "Lý do" }).click();
    await expect(panel.getByText("Bộ luật xếp mức, máy không tự quyết.")).toBeVisible();
    await shot("2-ly-do");
  });

  await test.step("cho phat xong", async () => {
    await expect
      .poll(async () => ((await (await request.get(`${API}/api/replay`, { headers: CHIEF })).json()) as { sent: number }).sent, { timeout: 180_000 })
      .toBe(77);
  });

  let judged = "";
  await test.step("3. tin cua giam khao qua cong nguoi dan", async () => {
    const phone = await context.newPage();
    const outside = await blockExternal(phone);
    await phone.setViewportSize({ width: 420, height: 860 });
    await phone.goto("/gui-yeu-cau");
    await phone.getByLabel(/Bạn ở đâu, chuyện gì đang xảy ra/).fill(JUDGE_MESSAGE);
    await phone.getByRole("button", { name: "Gửi yêu cầu", exact: true }).last().click();
    await expect(phone.getByText("Đây chưa phải xác nhận cứu hộ.")).toBeVisible();
    judged = (await phone.locator("p.font-mono").first().innerText()).trim();
    expect(judged).toMatch(/^[A-Z0-9]{6}$/);
    await shot("3-cong-nguoi-dan", phone);
    expect(outside).toEqual([]);
    await phone.close();
    await expect.poll(async () => (await incidents(request)).some((i) => i.ticket_code === judged), { timeout: 15_000 }).toBe(true);
    const panel = await openTicket(page, judged);
    await expect(panel.getByText("P1", { exact: true }).first()).toBeVisible();
    await expect(panel.getByText(/Hòa Mỹ/).first()).toBeVisible();
    await shot("3-ban-truc");
  });

  await test.step("4. su vu da gop va bang chung", async () => {
    const all = (await (await request.get(`${API}/api/incidents`, { headers: CHIEF })).json()) as (IncidentRow & { reports: number })[];
    const most = all.reduce((a, b) => (b.reports > a.reports ? b : a));
    expect(most.reports).toBeGreaterThanOrEqual(3);
    const panel = await openTicket(page, most.ticket_code);
    await panel.getByRole("tab", { name: "Bằng chứng" }).click();
    await expect(panel.getByText(`Tin đã gộp · ${most.reports}`)).toBeVisible();
    await shot("4-tin-da-gop");
  });

  await test.step("5. de xuat, phe duyet, giao doi", async () => {
    await page.getByRole("link", { name: /Điều động/ }).first().click();
    await page.getByRole("button", { name: "Đề xuất phương án" }).click();
    const approve = page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ });
    await expect(approve).toBeEnabled({ timeout: 60_000 });
    await shot("5-phuong-an");
    await approve.click();
    await page.getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();
    await expect(page.getByText("ĐÃ DUYỆT")).toBeVisible();
    await shot("5-da-duyet");
  });

  await test.step("6. doi truong nhan nhiem vu", async () => {
    const assigned = (await incidents(request)).find((i) => i.state === "ASSIGNED");
    expect(assigned, "Không có lệnh nào vừa giao").toBeTruthy();
    const teams = (await (await request.get(`${API}/api/teams`)).json()) as { team_id: string; name: string }[];
    const shown = teams
      .find((t) => t.team_id === assigned!.assigned_team_id)!
      .name.replace(/\s*\(TỔNG HỢP\)/i, "")
      .replace(/\s*mô phỏng.*$/i, "")
      .trim();
    await page.goto("/doi");
    await becomes(page, "Đội trưởng");
    await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
    const card = page.getByRole("article", { name: `Nhiệm vụ ${assigned!.ticket_code}` });
    await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
    await expect(card.getByRole("button", { name: "Đã tới", exact: true })).toBeVisible();
    await shot("6-doi-nhan");
  });

  await test.step("7. kiem tra chuoi nhat ky", async () => {
    await page.goto("/bao-cao");
    await becomes(page, "Người chỉ huy");
    await page.getByRole("tab", { name: "Nhật ký quyết định" }).click();
    await page.getByRole("button", { name: "Kiểm tra chuỗi" }).click();
    await expect(page.getByText(/Chuỗi hợp lệ, \d+ dòng/)).toBeVisible();
    await shot("7-chuoi-hop-le");
  });

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  expect(pageErrors).toEqual([]);
});
