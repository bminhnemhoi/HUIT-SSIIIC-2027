import { type APIRequestContext, expect, type Locator, type Page, test } from "@playwright/test";
import { API, blockExternal } from "./helpers";

/**
 * Bấm trọn đường chính của buổi Chung kết (docs/HUIT-SSIIC-2026/11-runbook-chung-ket.md mục 5) trên máy chủ thật, OFFLINE:
 * làm mới dữ liệu, phát S1 ở 2000×, xem một P1, gửi một tin mới, xem sự vụ đã gộp, đề xuất và giao đội, đội nhận, kiểm chuỗi
 * nhật ký. Ca thứ hai bấm các đường ngắn của phần hỏi đáp (mục 6): gộp và gắn cờ, gộp tay, tách, chuyển 113, đổi mức, lá chắn
 * chính sách, báo cáo và CAP. Mọi bước đi bằng nút trên màn hình, không gọi API thay người bấm; API chỉ dùng để đối chiếu.
 *
 * Hai ca này XÓA dữ liệu demo của máy chủ đang chạy. Chạy trước buổi thi, sau khi `pnpm build`:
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
  reports: number;
  location: { commune_centre: boolean; hamlet: string | null };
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

async function resetDemo(page: Page, request: APIRequestContext) {
  await page.goto("/dien-tap");
  await becomes(page, "Người chỉ huy");
  await page.getByRole("button", { name: "Làm mới dữ liệu demo" }).click();
  await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: "Làm mới dữ liệu" }).click();
  await expect.poll(async () => (await incidents(request)).length, { timeout: 20_000 }).toBe(0);
}

/** Người dân gửi một tin trên cổng, trả về mã phiếu họ nhận. */
async function citizenSends(phone: Page, text: string, number?: string): Promise<string> {
  await phone.goto("/gui-yeu-cau");
  await phone.getByLabel(/Bạn ở đâu, chuyện gì đang xảy ra/).fill(text);
  if (number) await phone.getByLabel(/Số để cán bộ gọi lại/).fill(number);
  await phone.getByRole("button", { name: "Gửi yêu cầu", exact: true }).last().click();
  await expect(phone.getByText("Đây chưa phải xác nhận cứu hộ.")).toBeVisible();
  const code = (await phone.locator("p.font-mono").first().innerText()).trim();
  expect(code).toMatch(/^[A-Z0-9]{6}$/);
  return code;
}

/** Mở một thao tác trong menu "⋯" của phiếu. */
async function menuAction(page: Page, panel: Locator, name: string): Promise<Locator> {
  await panel.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name }).click();
  return panel.getByRole("region", { name: "Thao tác của người trực" });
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
    await resetDemo(page, request);
  });

  await test.step("1. phat S1 o 2000x", async () => {
    await page.getByLabel("Kịch bản", { exact: true }).selectOption("S1-dong-dak-lak-2025-11");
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
    judged = await citizenSends(phone, JUDGE_MESSAGE);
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
    const all = await incidents(request);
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
    await expect(page.getByText("ĐÃ DUYỆT", { exact: true })).toBeVisible();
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
    // F08 T050: điểm mới là tâm xã thì đội phải đọc được điều đó và tên thôn tin nêu
    if (assigned!.location.commune_centre) {
      await expect(card.getByRole("note")).toContainText(assigned!.location.hamlet ?? "không phải chỗ người gặp nạn");
    }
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

test("cac duong ngan cua phan hoi dap", async ({ page, request, context }, testInfo) => {
  test.setTimeout(240_000);
  const external = await blockExternal(page);
  const pageErrors: string[] = [];
  page.on("pageerror", (e) => pageErrors.push(e.message));
  const shot = async (name: string) => {
    await testInfo.attach(name, { body: await page.screenshot(), contentType: "image/png" });
  };
  const phone = await context.newPage();
  const outside = await blockExternal(phone);
  const reports = async (code: string) => (await incidents(request)).find((i) => i.ticket_code === code)?.reports;

  await resetDemo(page, request);

  let home = "";
  await test.step("6.1 hai tin cung so, cung nha thanh mot su vu", async () => {
    home = await citizenSends(phone, "Nước ngập tới ngực, nhà 4 người và bà cụ 80 tuổi kẹt ở thôn Phú Hữu xã Hòa Thịnh, cứu với", "0900000121");
    await citizenSends(phone, "Mẹ tôi 80 tuổi cùng 3 người nữa kẹt ở nhà thôn Phú Hữu xã Hòa Thịnh, nước tới ngực, gọi giúp", "0900000121");
    await expect.poll(() => reports(home), { timeout: 15_000 }).toBe(2);
    expect((await incidents(request)).map((i) => i.priority)).toEqual(["P1"]);
  });

  let first = "";
  let second = "";
  await test.step("6.1 chua chac cung nha thi chi gan co", async () => {
    first = await citizenSends(phone, "Nước lên tới mái rồi, thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt, cứu với");
    second = await citizenSends(phone, "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh còn 3 người trên mái nhà, nước vẫn lên");
    await expect.poll(async () => (await incidents(request)).length, { timeout: 15_000 }).toBe(3);
    await page.getByRole("link", { name: /Bàn trực/ }).first().click();
    const panel = await openTicket(page, second);
    await panel.getByRole("tab", { name: "Nhật ký" }).click();
    await expect(panel.getByText("Nghi trùng, chưa gộp").first()).toBeVisible();
    await shot("hd-1-nghi-trung");
  });

  await test.step("6.1 gop tay roi tach ra", async () => {
    let panel = await openTicket(page, first);
    let actions = await menuAction(page, panel, "Gộp sự vụ khác vào đây");
    await actions.getByLabel("Lọc theo mã phiếu hoặc tên xã").fill(second);
    await actions.getByText(second).first().click();
    await actions.getByLabel("Lý do (bắt buộc)").fill("Diễn thử: gọi lại, cùng một nhà");
    await actions.getByRole("button", { name: `Gộp vào ${first}` }).click();
    await expect.poll(() => reports(first), { timeout: 15_000 }).toBe(2);
    await shot("hd-1-gop-tay");
    panel = await openTicket(page, first);
    actions = await menuAction(page, panel, "Tách tin ra");
    await actions.getByText(/còn 3 người trên mái nhà/).click();
    await actions.getByLabel("Lý do (bắt buộc)").fill("Diễn thử: hai nhà khác nhau");
    await actions.getByRole("button", { name: "Tách tin này" }).click();
    await expect.poll(() => reports(first), { timeout: 15_000 }).toBe(1);
    // Sự vụ đã bị gộp nằm lại trong kho ở trạng thái đóng
    const now = (await incidents(request)).filter((i) => i.state !== "REJECTED");
    expect(now).toHaveLength(3);
    expect(now.every((i) => i.priority === "P1")).toBe(true);
  });

  await test.step("6.4 to ban giao cho 113, 114, 115", async () => {
    const code = await citizenSends(phone, "Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh");
    await expect.poll(async () => (await incidents(request)).some((i) => i.ticket_code === code), { timeout: 15_000 }).toBe(true);
    const panel = await openTicket(page, code);
    const actions = await menuAction(page, panel, "Chuyển 113, 114, 115");
    await expect(actions.getByText("Hệ thống không tự gọi. Gọi xong thì bấm Đã chuyển.")).toBeVisible();
    const target = actions.getByLabel("Nơi nhận");
    await target.selectOption({ label: (await target.locator("option", { hasText: "113" }).first().innerText()).trim() });
    await shot("hd-4-to-ban-giao");
    await actions.getByRole("button", { name: "Đã chuyển" }).click();
    await menuAction(page, panel, "Chuyển 113, 114, 115");
    await expect(panel.getByRole("list", { name: "Đã chuyển giao" })).toContainText(/Đã chuyển .* lúc/);
  });

  await test.step("5. doi muc, ha P1 phai xac nhan", async () => {
    const code = await citizenSends(phone, "Nhà tôi không bị ngập, chỉ cần ít gạo, xã Hòa Mỹ");
    const priority = async () => (await incidents(request)).find((i) => i.ticket_code === code)?.priority;
    await expect.poll(priority, { timeout: 15_000 }).toBe("P3");
    const panel = await openTicket(page, code);
    const actions = panel.getByRole("region", { name: "Thao tác của người trực" });
    for (const [to, confirm] of [["P1", null], ["P2", "Hạ mức xuống P2"]] as const) {
      await actions.getByRole("tab", { name: "Đổi mức" }).click();
      await actions.getByRole("group", { name: "Mức mới" }).getByText(to, { exact: true }).click();
      await actions.getByLabel("Lý do (bắt buộc)").fill(`Diễn thử: đổi sang ${to}`);
      await actions.getByRole("button", { name: "Đổi mức" }).click();
      if (confirm) await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: confirm }).click();
      await expect.poll(priority, { timeout: 15_000 }).toBe(to);
      // Lưu xong biểu mẫu mới tự đóng; bấm thẻ trước lúc đó là đóng nó lại
      await expect(actions.getByRole("group", { name: "Mức mới" })).toHaveCount(0);
    }
  });

  await test.step("6.2 can bo truc khong giao doi duoc", async () => {
    await page.getByRole("link", { name: /Điều động/ }).first().click();
    await page.getByRole("button", { name: "Đề xuất phương án" }).click();
    await expect(page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ })).toBeEnabled({ timeout: 60_000 });
    await becomes(page, "Cán bộ trực xã");
    await page.getByRole("button", { name: "Gửi thử để xem lá chắn chính sách" }).click();
    const confirm = page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ });
    if (await confirm.isVisible()) await confirm.click();
    await expect(page.getByText(/POL-004/).first()).toBeVisible();
    await shot("hd-2-la-chan");
    expect((await incidents(request)).some((i) => i.state === "ASSIGNED")).toBe(false);
  });

  await test.step("6.11 bao cao: nhap, duyet, xuat, CAP", async () => {
    await page.goto("/bao-cao");
    await becomes(page, "Người chỉ huy");
    await expect(page.getByRole("button", { name: "Xuất bản đã duyệt" })).toBeDisabled();
    await page.getByRole("button", { name: "Lưu bản nháp" }).click();
    await page.getByRole("button", { name: "Duyệt báo cáo" }).click();
    const file = page.waitForEvent("download");
    await page.getByRole("button", { name: "Xuất bản đã duyệt" }).click();
    expect((await file).suggestedFilename()).toMatch(/\.xml$/);
    const cap = page.waitForEvent("download");
    await page.getByRole("button", { name: "Tải CAP 1.2" }).click();
    await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: "Tải bản tin CAP 1.2" }).click();
    const stream = await (await cap).createReadStream();
    let xml = "";
    for await (const chunk of stream) xml += String(chunk);
    expect(xml).toContain("<status>Exercise</status>");
    await shot("hd-11-bao-cao");
  });

  await phone.close();
  expect([...external, ...outside], "Yêu cầu ra Internet").toEqual([]);
  expect(pageErrors).toEqual([]);
});
