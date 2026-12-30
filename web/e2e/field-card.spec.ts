import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import type { components } from "../src/lib/api/schema";
import { API as api, blockExternal, postMessage } from "./helpers";

const commander = { "X-Actor-Id": "field-e2e-commander", "X-Actor-Role": "chi_huy" };
const desk = { "X-Actor-Id": "field-e2e-desk", "X-Actor-Role": "truc_xa" };
const lead = { "X-Actor-Id": "field-e2e-lead", "X-Actor-Role": "doi_truong" };
const simulated = "Kênh nhắn tin mô phỏng";

// Máy chủ đăng nhập riêng, có tài khoản tổng hợp. Ca đầu cần một thẻ đã duyệt, ca "Đội khác" tự tạo thẻ đó. Không đặt lại dữ liệu của máy chủ này.
if (process.env.NEXT_PUBLIC_AUTH_MODE === "login") {
  test("Đội trưởng đăng nhập xem rồi ẩn số trên thẻ được giao", async ({ page }) => {
    const external = await blockExternal(page);
    const health = await page.request.get(`${api}/health`);
    expect((await health.json()).mode).toBe("OFFLINE");
    const login = await page.request.post(`${api}/api/auth/login`, {
      data: { user_id: process.env.FIELD_CONTACT_TEST_USER, password: process.env.FIELD_CONTACT_TEST_PASSWORD },
    });
    expect(login.ok()).toBeTruthy();
    const actor = (await login.json()) as components["schemas"]["SessionOut"];
    expect(actor.role).toBe("doi_truong");
    expect(actor.team_id).toBeTruthy();
    await page.goto("/doi?team=doi-khac");
    const reveal = page.getByRole("button", { name: "Xem số", exact: true }).first();
    const phone = page.locator('a[href^="tel:"]');
    await expect(reveal).toBeVisible();
    await expect(phone).toHaveCount(0);
    const response = page.waitForResponse((r) => /\/api\/cards\/[^/]+\/contact$/.test(r.url()) && r.request().method() === "GET");
    await reveal.click();
    expect((await response).headers()["cache-control"]).toBe("no-store");
    await expect(phone).toHaveText(/^\+?\d{9,15}$/);
    await page.getByRole("button", { name: "Ẩn số" }).click();
    await expect(phone).toHaveCount(0);
    expect(external).toEqual([]);
  });

  // Quickstart F15 bước 5 (AC-F15-03, AC-F15-11). Ba tài khoản tổng hợp dùng chung mật khẩu thử: chỉ huy và hai đội trưởng.
  const chief = process.env.FIELD_CONTACT_TEST_COMMANDER;
  const otherLead = process.env.FIELD_CONTACT_TEST_OTHER_USER;
  if (chief && otherLead) {
    test("Đội khác không thấy thẻ, không bấm Nhận, không xem được số; nhật ký ghi đủ", async ({ page, playwright }) => {
      const external = await blockExternal(page);
      const password = process.env.FIELD_CONTACT_TEST_PASSWORD!;
      const signIn = async (on: APIRequestContext, user: string) => {
        const res = await on.post(`${api}/api/auth/login`, { data: { user_id: user, password } });
        expect(res.ok(), await res.text()).toBeTruthy();
        return (await res.json()) as components["schemas"]["SessionOut"];
      };
      const [boss, leadA, leadB] = await Promise.all([0, 1, 2].map(() => playwright.request.newContext()));
      await signIn(boss, chief);
      const { team_id: teamA } = await signIn(leadA, process.env.FIELD_CONTACT_TEST_USER!);
      const { team_id: teamB } = await signIn(leadB, otherLead);
      expect(teamA).toBeTruthy();
      expect(teamB).not.toBe(teamA);

      const phone = "0900000145";
      const { incident_id: id } = await postMessage(boss, {
        text: "Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với",
        sender_kind: "nan_nhan",
        phone,
      });
      // Chạy lại trên cùng máy chủ thì tin gộp vào sự vụ đã giao cho đội A: dùng tiếp lệnh đó, không đặt lại dữ liệu.
      if ((await (await boss.get(`${api}/api/incidents/${id}`)).json()).assigned_team_id !== teamA) {
        const plan = await (await boss.post(`${api}/api/dispatch/propose`)).json();
        const again = await boss.post(`${api}/api/auth/reauth`, { data: { password, plan_id: plan.plan_id } });
        expect(again.ok(), await again.text()).toBeTruthy();
        const order = (plan.assignments as { incident_id: string; team_id: string }[]).find((a) => a.incident_id === id)!;
        const decided = await boss.post(`${api}/api/dispatch/${plan.plan_id}/decision`, {
          headers: { "X-Reauth-Token": (await again.json()).reauth_token },
          data: { approve: [id], swaps: order.team_id === teamA ? {} : { [id]: teamA } },
        });
        expect(decided.ok(), await decided.text()).toBeTruthy();
      }
      const cards = (await (await leadA.get(`${api}/api/teams/${teamA}/cards`)).json()) as components["schemas"]["TaskCard"][];
      const card = cards.find((c) => c.incident_id === id)!;
      const code = (await (await boss.get(`${api}/api/incidents/${id}`)).json()).ticket_code as string;
      type Entry = { action: string; actor_id: string; incident_id: string | null; payload: Record<string, unknown> };
      const trail = async () => {
        const res = await boss.get(`${api}/api/ledger?limit=5000`);
        expect(res.ok(), await res.text()).toBeTruthy();
        return (await res.json()) as Entry[];
      };
      const seenBy = (rows: Entry[]) => rows.filter((e) => e.action === "CONTACT:XEM" && e.incident_id === id);
      const deniedTo = (rows: Entry[]) => rows.filter((e) => e.action === "AUTH:TU_CHOI" && e.actor_id === otherLead);
      const before = await trail();
      expect(JSON.stringify(cards)).not.toContain(phone);

      await signIn(page.request, otherLead);
      await page.goto(`/doi?team=${teamA}`);
      await expect(page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio")).toHaveCount(1);
      await expect(page.getByText("Đội chưa có nhiệm vụ")).toBeVisible();
      await expect(page.getByRole("article", { name: `Nhiệm vụ ${code}` })).toHaveCount(0);

      expect((await leadB.get(`${api}/api/teams/${teamA}/cards`)).status()).toBe(403);
      expect((await leadB.get(`${api}/api/cards/${card.card_id}/contact`)).status()).toBe(403);
      const accept = await leadB.post(`${api}/api/teams/${teamA}/status`, { data: { incident_id: id, status: "nhan" } });
      expect(accept.status()).toBe(403);
      const now = await (await boss.get(`${api}/api/incidents/${id}`)).json();
      expect([now.state, now.assigned_team_id]).toEqual(["ASSIGNED", teamA]);

      await page.context().clearCookies();
      await signIn(page.request, process.env.FIELD_CONTACT_TEST_USER!);
      await page.goto("/doi");
      const task = page.getByRole("article", { name: `Nhiệm vụ ${code}` });
      await expect(task).not.toContainText(phone);
      await task.getByRole("button", { name: "Xem số", exact: true }).click();
      await expect(task.locator('a[href^="tel:"]')).toHaveText(phone);

      const after = await trail();
      const seen = seenBy(after).slice(seenBy(before).length);
      expect(seen.map((e) => e.actor_id)).toEqual([process.env.FIELD_CONTACT_TEST_USER]);
      expect(Object.keys(seen[0].payload).sort()).toEqual(["card_id", "report_id"]);
      expect(deniedTo(after).length - deniedTo(before).length).toBeGreaterThanOrEqual(3);
      expect(JSON.stringify(after)).not.toContain(phone);
      expect(external).toEqual([]);
      await Promise.all([boss, leadA, leadB].map((c) => c.dispose()));
    });
  }
}

// Quickstart F15 bước 2: cần bộ giải, sổ hộ và nhật ký thật nên không khai báo khi chạy với máy chủ giả.
if (process.env.E2E_MOCK !== "1" && process.env.NEXT_PUBLIC_AUTH_MODE !== "login") {
  test("Giao đội trọn vòng trên giao diện: chặn trực xã duyệt, Nhận, Không tiếp cận được, không lộ số", async ({ page, request }) => {
    test.setTimeout(240_000);
    const external = await blockExternal(page);
    const read = async <T>(path: string): Promise<T> => {
      const res = await request.get(`${api}${path}`, { headers: commander });
      expect(res.ok(), `${path}: ${res.status()}`).toBeTruthy();
      return (await res.json()) as T;
    };
    type Row = { incident_id: string; ticket_code: string; state: string; assigned_team_id: string | null; support_team_ids?: string[] };
    type Entry = { action: string; incident_id: string | null };
    const incidentOf = (id: string) => read<Row>(`/api/incidents/${id}`);
    const sent = async (code: string) =>
      (await read<{ ticket_code: string; template_id: string; body_vi: string }[]>("/api/outbox")).filter((m) => m.ticket_code === code);
    const onTheWay = async (code: string) => (await sent(code)).filter((m) => m.template_id.startsWith("DOI_DANG_DEN"));
    const becomes = async (role: string) => {
      const box = page.getByRole("combobox", { name: "Vai trò demo" }).first();
      await box.click();
      await page.getByRole("option", { name: role }).click();
      await expect(box).toContainText(role);
    };
    // Mã sự vụ và mã băm có thể toàn chữ số ("inc-0581182250"), nên chỉ nhận số đứng riêng.
    const noPhone = async (on: Page, where: string) =>
      expect((await on.locator("body").innerText()).match(/(?<![\w.-])(?:\+84|0)[35789](?:[ .]?\d){8}(?!\w)/g), where).toBeNull();

    await request.post(`${api}/api/replay/stop`, { headers: commander });
    await expect
      .poll(async () => (await request.post(`${api}/api/demo/reset`, { headers: commander })).status(), { timeout: 20_000 })
      .toBe(200);

    await test.step("phát S1 từ màn Diễn tập", async () => {
      await page.goto("/dien-tap");
      await becomes("Người chỉ huy");
      // Nút phát trên màn này do final-rehearsal.spec.ts kiểm; ở đây phát nhanh hơn mức cao nhất của giao diện.
      const started = await request.post(`${api}/api/replay/start`, { headers: commander, data: { speed: 20_000 } });
      expect(started.ok(), await started.text()).toBeTruthy();
      await expect
        .poll(async () => (await read<{ sent: number }>("/api/replay")).sent, { timeout: 150_000 })
        .toBe(77);
      await noPhone(page, "Diễn tập");
    });

    await test.step("cán bộ trực xã đề xuất được nhưng không duyệt được (POL-004)", async () => {
      await page.goto("/dieu-dong");
      await becomes("Cán bộ trực");
      await page.getByRole("button", { name: "Đề xuất phương án" }).click();
      const approve = page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ });
      await expect(approve).toBeVisible({ timeout: 60_000 });
      await expect(approve).toBeDisabled();
      const plans = await read<{ plan_id: string; assignments: { incident_id: string }[] }[]>("/api/dispatch/plans");
      const plan = plans[plans.length - 1];
      const refused = await request.post(`${api}/api/dispatch/${plan.plan_id}/decision`, {
        headers: desk, data: { approve: plan.assignments.map((a) => a.incident_id) },
      });
      expect(refused.status(), await refused.text()).toBe(403);
      expect(await refused.text()).toContain("POL-004");
      expect((await read<Row[]>("/api/incidents")).filter((i) => i.state === "ASSIGNED")).toEqual([]);
    });

    let jobs: Row[] = [];
    await test.step("người chỉ huy duyệt: có DA_GIAO_DOI, chưa có DOI_DANG_DEN", async () => {
      await becomes("Người chỉ huy");
      await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
      await page.getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();
      await expect(page.getByText("ĐÃ DUYỆT", { exact: true })).toBeVisible();
      await expect
        .poll(async () => (jobs = (await read<Row[]>("/api/incidents")).filter((i) => i.state === "ASSIGNED")).length)
        .toBeGreaterThanOrEqual(2);
      const outbox = await read<{ template_id: string }[]>("/api/outbox");
      expect(outbox.filter((m) => m.template_id === "DA_GIAO_DOI").length).toBeGreaterThan(0);
      expect(outbox.filter((m) => m.template_id.startsWith("DOI_DANG_DEN"))).toEqual([]);
      await noPhone(page, "Điều động");
    });

    const teams = await read<{ team_id: string; name: string; status: string }[]>("/api/teams");
    // Đội còn việc khác thì vẫn bận sau khi báo không tiếp cận được, nên chọn đội chỉ có đúng một việc.
    const load = (team: string | null) => jobs.filter((j) => j.assigned_team_id === team || j.support_team_ids?.includes(team!)).length;
    const unreachable = jobs.find((j) => load(j.assigned_team_id) === 1 && !j.support_team_ids?.length)!;
    expect(unreachable, "S1 phải có một đội chỉ giữ một việc").toBeTruthy();
    const accepted = jobs.find((j) => j !== unreachable)!;
    const openCard = async (job: Row) => {
      const name = teams.find((t) => t.team_id === job.assigned_team_id)!.name;
      const shown = name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
      await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
      return page.getByRole("article", { name: `Nhiệm vụ ${job.ticket_code}` });
    };

    await test.step("đội trưởng bấm Nhận: đúng một tin đang đến, EN_ROUTE", async () => {
      await page.goto("/doi");
      await becomes("Đội trưởng");
      const card = await openCard(accepted);
      await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
      await expect.poll(async () => (await incidentOf(accepted.incident_id)).state).toBe("EN_ROUTE");
      await expect.poll(async () => (await onTheWay(accepted.ticket_code)).length).toBe(1);
      expect((await onTheWay(accepted.ticket_code))[0].body_vi).toMatch(/\(Tin tự động từ hệ thống .*\)$/);
      await noPhone(page, "Đội");
    });

    await test.step("Không tiếp cận được kèm ghi chú: về hàng chờ, đội sẵn sàng, nhật ký có ghi chú", async () => {
      const note = "Cầu sập, nước xiết (TỔNG HỢP)";
      const card = await openCard(unreachable);
      await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
      await card.getByLabel("Ghi chú cho bàn trực").fill(note);
      // Mạng chậm: sự kiện của bàn trực gỡ thẻ khỏi màn trước khi có câu trả lời. Đội trưởng vẫn phải thấy lời xác nhận.
      await page.route("**/api/teams/*/status", async (route) => {
        const response = await route.fetch();
        await expect(card).toHaveCount(0);
        await route.fulfill({ response });
      });
      await card.getByRole("button", { name: "Không tiếp cận được" }).click();
      await expect(page.getByText("Đã báo không tiếp cận được")).toBeVisible();
      await page.unroute("**/api/teams/*/status");
      await expect.poll(async () => (await incidentOf(unreachable.incident_id)).state).toBe("TRIAGED");
      expect((await incidentOf(unreachable.incident_id)).assigned_team_id).toBeNull();
      const after = await read<{ team_id: string; status: string }[]>("/api/teams");
      expect(after.find((t) => t.team_id === unreachable.assigned_team_id)!.status).toBe("san_sang");
      const trail = (await read<Entry[]>("/api/ledger?limit=5000")).filter((e) => e.incident_id === unreachable.incident_id);
      expect(JSON.stringify(trail)).toContain(note);
    });

    await test.step("không màn nào hiện số, chuỗi nhật ký hợp lệ", async () => {
      await becomes("Người chỉ huy");
      await page.goto("/");
      await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("button").first()).toBeVisible();
      await noPhone(page, "Bàn trực");
      await page.goto("/bao-cao");
      await page.getByRole("tab", { name: "Nhật ký quyết định" }).click();
      await noPhone(page, "Nhật ký");
      await page.getByRole("tab", { name: "Tin tự động" }).click();
      await noPhone(page, "Tin tự động");
      expect(JSON.stringify(await read("/api/incidents"))).not.toMatch(/(?<![\w-])0900\d{6}(?!\w)/);
      expect((await read<{ valid: boolean }>("/api/ledger/verify")).valid).toBe(true);
    });
    expect(external).toEqual([]);
  });
}

test("Đội đọc thẻ, kiểm tra hộ và báo giờ tới cho bàn trực ở chế độ OFFLINE", async ({ page, request }) => {
  test.skip(process.env.NEXT_PUBLIC_AUTH_MODE === "login", "Luồng demo dùng danh tính tổng hợp.");
  const external = await blockExternal(page);
  const health = await request.get(`${api}/health`);
  expect(health.ok()).toBeTruthy();
  expect((await health.json()).mode).toBe("OFFLINE");
  // Bắt đầu từ máy chủ sạch: sự vụ P1 của các ca chạy trước có thể đã dùng hết đội.
  expect((await request.post(`${api}/api/demo/reset`, { headers: commander })).ok()).toBeTruthy();
  const contactCalls: string[] = [];
  page.on("request", (r) => {
    if (/\/api\/cards\/[^/]+\/contact$/.test(r.url())) contactCalls.push(r.url());
  });

  const { incident_id: incidentId } = await postMessage(
    request,
    {
      text: "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt.",
      sender_kind: "nan_nhan",
      phone: "0900000123",
    },
    { api },
  );
  // Máy chủ giả chỉ hỗ trợ Nhận và Đã tới. Dùng backend thật cho sổ hộ, thẻ và ghim vị trí.
  const realCards = process.env.E2E_MOCK !== "1";
  const households: { household_id: string }[] = [];
  if (realCards) {
    const review = await request.get(`${api}/api/households/review`, { headers: desk });
    expect(review.ok()).toBeTruthy();
    households.push(...(await review.json()).rows.slice(0, 2));
    expect(households).toHaveLength(2);
    for (const { household_id } of households) {
      const link = await request.post(`${api}/api/incidents/${incidentId}/household-link`, {
        headers: desk, data: { household_id },
      });
      expect(link.ok(), await link.text()).toBeTruthy();
    }
  }
  const proposal = await request.post(`${api}/api/dispatch/propose`, { headers: commander });
  expect(proposal.ok()).toBeTruthy();
  const plan = await proposal.json();
  const decision = await request.post(`${api}/api/dispatch/${plan.plan_id}/decision`, {
    headers: commander,
    data: { approve: [incidentId] },
  });
  expect(decision.ok()).toBeTruthy();
  const assigned = await request.get(`${api}/api/incidents/${incidentId}`);
  const incident = await assigned.json();
  expect(incident.assigned_team_id).toBeTruthy();

  await page.addInitScript(() => {
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ actorId: "field-e2e-lead", role: "doi_truong" }));
  });
  await page.goto("/doi");
  // Nút chọn đội hiện tên ngắn: bỏ "(TỔNG HỢP)" và "mô phỏng …" như `shortName` trong field-view.tsx.
  const teams = (await (await request.get(`${api}/api/teams`)).json()) as { team_id: string; name: string }[];
  const team = teams.find((t) => t.team_id === incident.assigned_team_id);
  expect(team).toBeTruthy();
  const shown = team!.name.replace(/\s*\(TỔNG HỢP\)/i, "").replace(/\s*mô phỏng.*$/i, "").trim();
  await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
  const card = page.getByRole("article", { name: `Nhiệm vụ ${incident.ticket_code}` });
  if (realCards) {
    const cards = await request.get(`${api}/api/teams/${team!.team_id}/cards`, { headers: lead });
    expect(cards.ok()).toBeTruthy();
    const [task] = (await cards.json()) as components["schemas"]["TaskCard"][];
    expect(task).toMatchObject({ incident_id: incidentId, drill: true, channel_simulated: true, has_contact: true });
    expect(task.plus_code).toBeTruthy();
    await expect(card).toHaveCount(1);
    await expect(card).toContainText("DIỄN TẬP: không phải tình hình thật");
    await expect(card.getByText(simulated, { exact: true })).toBeVisible();
    for (const value of [task.address_new, task.address_old, task.place_note_vi, task.rationale_vi, task.plus_code, task.approver_id]) {
      if (value) await expect(card).toContainText(value);
    }
    for (const label of ["Nguy hiểm", "Phương tiện", "Tuyến", "Thời gian đến ước tính", "Người duyệt"]) {
      await expect(card.getByText(label, { exact: true })).toBeVisible();
    }
    await expect(card.getByText("Gọi qua bàn trực", { exact: true })).toBeVisible();
    await expect(card.getByRole("button", { name: "Xem số" })).toHaveCount(0);
    await expect(card).not.toContainText("0900000123");
    await expect(card.getByRole("button", { name: "Đã tới", exact: true })).toHaveCount(0);
    const premature = await request.post(`${api}/api/teams/${team!.team_id}/status`, {
      headers: lead, data: { incident_id: incidentId, status: "da_toi" },
    });
    expect(premature.status()).toBe(409);
    expect((await premature.json()).message_vi).toBe("Bấm Nhận trước khi báo tiến độ.");

    const pin = await request.post(`${api}/api/incidents/${incidentId}/location`, {
      headers: desk, data: { lat: task.lat! + 0.0001, lon: task.lon! + 0.0001, note: "Ghim lại điểm gặp đội" },
    });
    expect(pin.ok(), await pin.text()).toBeTruthy();
    await expect(card.getByText(/Vừa đổi.*tọa độ/)).toBeVisible({ timeout: 12_000 });
    await expect(card.getByRole("note")).toHaveCount(0);
  }
  await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
  await card.getByRole("button", { name: "Đã tới", exact: true }).click();
  await expect(card.getByText("Giờ tới", { exact: true })).toBeVisible();
  if (realCards) {
    const rows = card.getByRole("region", { name: "Hộ cần kiểm tra" }).getByRole("listitem");
    const checked = rows.filter({ hasText: households[0].household_id });
    const other = rows.filter({ hasText: households[1].household_id });
    await checked.getByRole("button", { name: "Đã kiểm tra" }).click();
    await expect(checked.getByRole("button")).toHaveCount(0);
    await page.goto(`/doi?team=${encodeURIComponent(team!.team_id)}`);
    await expect(checked.getByText("Đã kiểm tra", { exact: true })).toBeVisible();
    await expect(checked.getByRole("button")).toHaveCount(0);
    await expect(other.getByRole("button", { name: "Đã kiểm tra" })).toBeEnabled();
  }
  await page.addInitScript(() => {
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ actorId: "field-e2e-desk", role: "truc_xa" }));
  });
  if (realCards) {
    // Chỉ thay kết quả giao tin trong phản hồi đọc thẻ, giữ nguyên thẻ thật trên máy chủ.
    await page.route("**/api/teams/*/cards", async (route) => {
      const response = await route.fetch();
      const cards = (await response.json()) as components["schemas"]["TaskCard"][];
      await route.fulfill({ response, json: cards.map((row) => ({ ...row, channel_delivered: false })) });
    });
  }
  await page.goto("/");
  // Hàng đợi chỉ vẽ dòng trong khung nhìn (F12 T065): tìm theo mã phiếu như người trực.
  await page.getByRole("button", { name: /^Tìm/ }).first().click();
  await page.getByRole("searchbox").or(page.getByPlaceholder(/mã/i)).first().fill(incident.ticket_code);
  await page.getByRole("listbox", { name: "Danh sách sự vụ" })
    .getByRole("button", { name: new RegExp(incident.ticket_code) }).click();
  const detail = page.getByRole("complementary", { name: `Phiếu sự vụ ${incident.ticket_code}` });
  await expect(detail.getByText(/Đội tới lúc \d{2}:\d{2}/)).toBeVisible();
  if (realCards) {
    await expect(detail.getByText(simulated, { exact: true })).toBeVisible();
    await expect(detail.getByText("Đội chưa nhận qua kênh nhắn tin", { exact: true })).toBeVisible();
    await page.goto(`/doi?team=${encodeURIComponent(team!.team_id)}`);
    await expect(card).toBeVisible();
    await expect(card.getByRole("button", { name: "Mọi người đã an toàn" })).toHaveCount(0);
    await expect(card.getByRole("button", { name: "Đã kiểm tra", exact: true })).toHaveCount(0);
  }
  expect(contactCalls).toEqual([]);
  expect(external).toEqual([]);
});
