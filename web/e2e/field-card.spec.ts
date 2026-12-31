import { expect, test } from "@playwright/test";

import type { components } from "../src/lib/api/schema";
import { API as api, blockExternal, postMessage } from "./helpers";

const commander = { "X-Actor-Id": "field-e2e-commander", "X-Actor-Role": "chi_huy" };
const desk = { "X-Actor-Id": "field-e2e-desk", "X-Actor-Role": "truc_xa" };
const lead = { "X-Actor-Id": "field-e2e-lead", "X-Actor-Role": "doi_truong" };
const simulated = "Kênh nhắn tin mô phỏng";

// Máy chủ đăng nhập riêng, có tài khoản và thẻ tổng hợp đã duyệt. Không đặt lại dữ liệu của máy chủ này.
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
