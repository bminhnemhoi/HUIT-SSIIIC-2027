import { type APIRequestContext, expect, type Page, test } from "@playwright/test";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Màn điều động (F14 T019) với máy chủ thật ở OFFLINE, mọi yêu cầu ra ngoài bị chặn. Các ca này XÓA dữ liệu demo.
 *
 * - AC-F14-04, AC-F14-12, AC-F14-19, AC-F14-20: phát S1 rồi đề xuất, vì chỉ khi đó mới thiếu đội.
 * - AC-F14-03: đổi đội của một lệnh rồi duyệt.
 * - AC-F14-10: 60 người, không cắt bớt.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };

interface Plan {
  plan_id: string;
  assignments: {
    incident_id: string;
    team_id: string;
    mode: string;
    route_source: string;
    people_total: number | null;
    capacity_warning: string | null;
  }[];
  support_assignments: { incident_id: string; team_id: string }[];
  unassigned: string[];
  unassigned_reasons: Record<string, string>;
}
interface Incident {
  incident_id: string;
  ticket_code: string;
  priority: string;
  state: string;
  assigned_team_id: string | null;
}
interface Entry {
  action: string;
  actor_id: string;
  incident_id: string | null;
  payload: Record<string, unknown>;
}

/** Lời của từng mã lý do, chép nguyên từ `UNASSIGNED_REASON_VI` của máy chủ (`dispatch/solver.py`). */
const REASON_VI: Record<string, string> = {
  THIEU_DOI: "thiếu đội",
  NGOAI_DIA_BAN: "ngoài địa bàn, cần kiểm lại vị trí",
  NGOAI_TAM_VOI: "ngoài tầm với của đội xã",
  THIEU_KY_NANG: "thiếu đội đủ kỹ năng",
};

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request, context }) => {
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua màn điều động.`);
  await context.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

const get = async <T>(request: APIRequestContext, path: string): Promise<T> => {
  const res = await request.get(`${API}${path}`, { headers: CHI_HUY });
  expect(res.ok(), `${path}: ${res.status()}`).toBe(true);
  return (await res.json()) as T;
};
const incident = (request: APIRequestContext, id: string) => get<Incident>(request, `/api/incidents/${id}`);

/** Bấm "Đề xuất phương án" trên màn hình; trả về phương án đang chờ duyệt đọc từ máy chủ. */
async function propose(page: Page, request: APIRequestContext): Promise<Plan> {
  await page.goto("/dieu-dong");
  await page.getByRole("button", { name: "Đề xuất phương án" }).click();
  await expect(page.getByRole("list", { name: "Các lệnh phân công đề xuất" })).toBeVisible({ timeout: 60_000 });
  const plans = await get<Plan[]>(request, "/api/dispatch/plans");
  return plans[plans.length - 1];
}

test("nhan thoi gian, thieu doi, leo thang va chuyen giao", async ({ page, request }) => {
  test.setTimeout(180_000);
  const external = await blockExternal(page);
  const started = await request.post(`${API}/api/replay/start`, { headers: CHI_HUY, data: { speed: 20_000 } });
  expect(started.ok(), await started.text()).toBe(true);
  await expect
    .poll(async () => (await get<{ running: boolean }>(request, "/api/replay")).running, { timeout: 90_000 })
    .toBe(false);
  const plan = await propose(page, request);

  await test.step("F01 T011: thong bao noi P1 chua co doi, kem ma phieu", async () => {
    const toasts = page.locator("[data-sonner-toast]").filter({ hasText: "P1 chưa có đội phù hợp" });
    await expect(toasts.first()).toBeAttached();
    const now = new Map((await get<Incident[]>(request, "/api/incidents")).map((i) => [i.incident_id, i.ticket_code]));
    const codes = plan.unassigned.map((id) => now.get(id)!);
    const text = await toasts.first().innerText();
    expect(codes.some((c) => text.includes(c)), `Thông báo "${text}" không nêu mã phiếu nào chưa có đội`).toBe(true);
  });

  await test.step("tom tat: bon con so moi so mot hang, ke ca 17/19", async () => {
    const stats = page.getByRole("region", { name: "Tóm tắt điều động" }).locator("dd");
    await expect(stats).toHaveCount(4);
    const boxes = await stats.evaluateAll((els) =>
      els.map((el) => ({
        text: el.textContent,
        lines: el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight),
        spill: el.scrollWidth - el.clientWidth,
      })),
    );
    for (const b of boxes) {
      expect(b.lines, `"${b.text}" bị gãy dòng`).toBeLessThan(1.5);
      expect(b.spill, `"${b.text}" tràn khỏi ô`).toBeLessThanOrEqual(0);
    }
  });

  await test.step("AC-F14-12: moi thoi gian la uoc tinh, noi ro cach tinh", async () => {
    const orders = page.getByRole("list", { name: "Các lệnh phân công đề xuất" });
    await expect(orders.getByText("ước tính", { exact: true })).toHaveCount(plan.assignments.length);
    await page.getByText("Cách tính thời gian", { exact: true }).click();
    // S1 có bảng thời gian theo đường (F14 T028): đội đường bộ theo đường thật, ca nô vẫn ước lượng, và chưa tránh vùng ngập
    await expect(page.getByText(/Đội đường bộ: theo đường thật .*Chưa tính đường ngập/)).toBeVisible();
    const byRoad = plan.assignments.filter((a) => a.mode === "duong_bo");
    expect(byRoad.length).toBeGreaterThan(0);
    expect(new Set(byRoad.map((a) => a.route_source))).toEqual(new Set(["bang_luu_san"]));
    await expect(orders.getByText("Thời gian theo bảng đường lưu sẵn, chưa tránh vùng ngập")).toHaveCount(byRoad.length);
    await expect(page.getByText(/ma trận tính sẵn/)).toHaveCount(0);
  });

  const rows = new Map((await get<Incident[]>(request, "/api/incidents")).map((i) => [i.incident_id, i]));
  const left = plan.unassigned.map((id) => rows.get(id)!).filter((i) => i.priority === "P1" && i.state === "TRIAGED");
  expect(left.length, "S1 phải có ít nhất hai P1 chưa có đội").toBeGreaterThanOrEqual(2);
  const actions = page.getByRole("list", { name: "Leo thang và chuyển giao sự vụ chưa có đội" });
  const rowOf = (code: string) => actions.getByRole("listitem").filter({ has: page.getByText(code, { exact: true }) });

  await test.step("AC-F14-04: danh sach chua co doi va canh bao P1", async () => {
    await expect(page.getByRole("heading", { name: `Chưa có đội phù hợp: ${plan.unassigned.length} sự vụ` })).toBeVisible();
    const warning = page.getByRole("heading", { name: /^Cảnh báo/ }).first();
    for (const i of left) await expect(warning).toContainText(i.ticket_code);
    expect(Object.keys(plan.unassigned_reasons).sort()).toEqual([...plan.unassigned].sort());
    for (const [id, code] of Object.entries(plan.unassigned_reasons)) {
      const chip = page.getByRole("link").filter({ has: page.getByText(rows.get(id)!.ticket_code, { exact: true }) }).first();
      await expect(chip, `Mã lý do ${code} phải hiện bằng lời`).toContainText(`· ${REASON_VI[code]}`);
    }
  });

  await test.step("AC-F14-19: nguoi chi huy chuyen len cap tren", async () => {
    const [first] = left;
    await rowOf(first.ticket_code).getByRole("button", { name: "Chuyển lên cấp trên" }).click();
    await page.getByLabel("Lý do chuyển lên cấp trên (bắt buộc)").fill("Hết đội ca nô (TỔNG HỢP)");
    await rowOf(first.ticket_code).getByRole("button", { name: "Chuyển lên cấp trên" }).click();
    await expect.poll(async () => (await incident(request, first.incident_id)).state).toBe("ESCALATED");
    await expect(page.getByText("Đã chuyển lên cấp trên"), "Sự vụ rời danh sách vẫn phải thấy câu xác nhận").toBeVisible();
    const trail = await get<Entry[]>(request, "/api/ledger?limit=5000");
    const up = trail.filter((e) => e.incident_id === first.incident_id && e.action === "STATE:TRIAGED->ESCALATED");
    expect(up.map((e) => e.actor_id)).toEqual(["e2e-chi-huy"]);
  });

  await test.step("AC-F14-20: the chuyen giao, khong tu goi", async () => {
    const second = left[1];
    const row = rowOf(second.ticket_code);
    await row.getByRole("button", { name: "Chuyển giao 113/114/115" }).click();
    await expect(row.getByText("Hệ thống không tự gọi. Gọi xong thì bấm Đã chuyển.")).toBeVisible();
    await row.getByLabel("Nơi nhận").selectOption("114");
    await expect(row.getByRole("link", { name: "Gọi Cứu nạn, cứu hộ 114, số 114" })).toHaveAttribute("href", "tel:114");
    await row.getByRole("button", { name: "Đã chuyển" }).click();
    const handed = async () =>
      (await get<Entry[]>(request, "/api/ledger?limit=5000")).filter(
        (e) => e.action === "HANDOVER" && e.incident_id === second.incident_id,
      );
    await expect.poll(async () => (await handed()).map((e) => e.payload.target)).toEqual(["114"]);
    expect((await incident(request, second.incident_id)).state).toBe("TRIAGED"); // vẫn theo dõi tới khi đóng
  });

  await test.step("man bao cao: nhat ky neu ten doi, khong in ma doi", async () => {
    const teams = await get<{ team_id: string; name: string }[]>(request, "/api/teams");
    await page.goto("/bao-cao");
    const line = page.getByRole("listitem").filter({ hasText: "solver đề xuất đội" });
    await expect(line.first()).toBeVisible();
    await expect(line.filter({ hasText: new RegExp(teams.map((t) => t.team_id).join("|")) })).toHaveCount(0);
    await expect(page.getByText(/Thời điểm: \d\d:\d\d ngày \d\d\/\d\d\/\d{4} \(giờ Việt Nam\)/)).toBeVisible();
  });

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("doi doi roi duyet", async ({ page, request }) => {
  const external = await blockExternal(page);
  const a = await postMessage(request, {
    text: "Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với",
    channel: "web",
  });
  const b = await postMessage(request, {
    text: "Nước tới ngực, nhà 2 người có cụ 80 tuổi kẹt ở thôn Phú Thứ xã Tây Hòa, cứu với",
    channel: "web",
  });
  const plan = await propose(page, request);
  expect(plan.assignments.map((x) => x.incident_id).sort()).toEqual([a.incident_id, b.incident_id].sort());
  const proposed = plan.assignments.find((x) => x.incident_id === a.incident_id)!.team_id;
  const used = new Set(plan.assignments.map((x) => x.team_id));

  const order = page
    .getByRole("list", { name: "Các lệnh phân công đề xuất" })
    .getByRole("listitem")
    .filter({ has: page.getByRole("checkbox", { name: `Duyệt lệnh cho ${a.ticket_code}` }) });
  const picker = order.getByLabel("Đội nhận lệnh");
  await expect(picker).toHaveValue(proposed);
  const values = await picker.locator("option").evaluateAll((els) => els.map((e) => (e as HTMLOptionElement).value));
  const other = values.find((v) => !used.has(v))!;
  expect(other, "Phải còn đội sẵn sàng để đổi").toBeTruthy();
  await picker.selectOption(other);
  await expect(order.getByText("Thời gian tới sẽ tính lại khi duyệt")).toBeVisible();

  // Bỏ lệnh thứ hai: chỉ lệnh đã duyệt được thực thi.
  await page.getByRole("checkbox", { name: `Duyệt lệnh cho ${b.ticket_code}` }).click();
  await page.getByRole("button", { name: "Phê duyệt 1 lệnh" }).click();
  await page.getByRole("alertdialog").or(page.getByRole("dialog")).getByRole("button", { name: /^Giao 1 nhiệm vụ$/ }).click();

  await expect.poll(async () => (await incident(request, a.incident_id)).state, { timeout: 15_000 }).toBe("ASSIGNED");
  expect((await incident(request, a.incident_id)).assigned_team_id).toBe(other);
  expect((await incident(request, b.incident_id)).assigned_team_id).toBeNull();
  const trail = await get<Entry[]>(request, "/api/ledger?limit=5000");
  const draft = trail.filter((e) => e.action === "PLAN:DE_XUAT");
  const decided = trail.filter((e) => e.action === "PLAN:DA_DUYET");
  expect([draft.length, decided.length]).toEqual([1, 1]);
  expect(decided[0].payload.swaps).toEqual({ [a.incident_id]: { from: proposed, to: other } });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("vuot suc cho", async ({ page, request }) => {
  const external = await blockExternal(page);
  const school = await postMessage(request, {
    text: "Cứu với, 60 người đang kẹt trên mái trường ở thôn Mỹ Xuân xã Hòa Thịnh, nước ngập tới mái",
    channel: "web",
  });
  const plan = await propose(page, request);
  const [order] = plan.assignments;
  expect([order.incident_id, order.people_total]).toEqual([school.incident_id, 60]);
  expect(order.capacity_warning, "60 người vượt sức chở của mọi đội ca nô").toContain("60 người");
  await expect(page.getByText(`Vượt sức chứa: ${order.capacity_warning}`)).toBeVisible();
  const helpers = page.getByRole("list", { name: `Đội hỗ trợ cho ${school.ticket_code}` });
  await expect(helpers.getByRole("listitem")).toHaveCount(plan.support_assignments.length);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

/**
 * AC-F14-06: máy chủ từ chối ghim ngoài địa bàn ngay từ đầu (409), nên không gửi tin nào để có lý do này được. Ca này lấy
 * phương án THẬT của máy chủ rồi chỉ đổi mã lý do trên đường về, để kiểm riêng phần hiện chữ.
 */
test("ly do ngoai dia ban hien bang loi", async ({ page, request }) => {
  await blockExternal(page);
  const near = await postMessage(request, {
    text: "Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với",
    channel: "web",
  });
  await page.route("**/api/dispatch/plans", async (route) => {
    const res = await route.fetch();
    const plans = (await res.json()) as Plan[];
    for (const p of plans) {
      p.unassigned = [near.incident_id];
      p.unassigned_reasons = { [near.incident_id]: "NGOAI_DIA_BAN" };
    }
    await route.fulfill({ response: res, json: plans });
  });
  await propose(page, request);
  await expect(page.getByRole("heading", { name: "Chưa có đội phù hợp: 1 sự vụ" })).toBeVisible();
  await expect(page.getByText("· ngoài địa bàn, cần kiểm lại vị trí")).toBeVisible();
  await page.unrouteAll({ behavior: "ignoreErrors" }); // lượt hỏi cuối có thể còn dở khi ca đã xong
});

/** AC-F14-17, T034: lời diễn giải đứng cạnh bảng lệnh, có nhãn nguồn, và không chạm được vào lệnh nào. */
test("loi dien giai canh bang lenh", async ({ page, request }) => {
  const external = await blockExternal(page);
  await postMessage(request, {
    text: "Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với",
    channel: "web",
  });
  const plan = (await propose(page, request)) as Plan & { explanation: { text_vi: string; source: string } };
  const why = page.getByRole("region", { name: "Vì sao ghép như vậy" });
  expect(plan.explanation.text_vi).not.toBe("");
  await expect(why.locator("p")).toHaveText(plan.explanation.text_vi, { useInnerText: true });
  expect(plan.explanation.source).toBe("rules");
  await expect(why.getByLabel("Nguồn kết quả: Kết quả của bộ quy tắc, không dùng mô hình")).toBeVisible();

  // Lời văn sai hoặc thiếu cũng không đổi được lệnh: bảng lệnh vẫn lấy từ phương án.
  const orders = page.getByRole("list", { name: "Các lệnh phân công đề xuất" });
  const before = await orders.innerText();
  for (const [explanation, shown] of [
    [{ text_vi: "Giao đội khác, 99 người, 1 phút.", source: "llm", model_version: "x" }, "Giao đội khác, 99 người, 1 phút."],
    [null, "Chưa viết được lời diễn giải"],
  ] as const) {
    await page.route("**/api/dispatch/plans", async (route) => {
      const res = await route.fetch();
      await route.fulfill({ response: res, json: ((await res.json()) as Plan[]).map((p) => ({ ...p, explanation })) });
    });
    await page.reload();
    await expect(why).toContainText(shown);
    // Phương án có thể về trước danh sách sự vụ: chờ dòng lệnh có tên xã rồi mới so.
    await expect.poll(() => orders.innerText()).toBe(before);
    await page.unrouteAll({ behavior: "ignoreErrors" });
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
