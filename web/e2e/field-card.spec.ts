import { expect, test } from "@playwright/test";

import { postMessage } from "./helpers";

const api = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const commander = { "X-Actor-Id": "field-e2e-commander", "X-Actor-Role": "chi_huy" };

test("Đội báo đã tới và bàn trực thấy giờ tới ở chế độ OFFLINE", async ({ page, request }) => {
  const health = await request.get(`${api}/health`);
  expect(health.ok()).toBeTruthy();
  expect((await health.json()).mode).toBe("OFFLINE");
  // Bắt đầu từ máy chủ sạch: sự vụ P1 của các ca chạy trước có thể đã dùng hết đội.
  expect((await request.post(`${api}/api/demo/reset`, { headers: commander })).ok()).toBeTruthy();
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (["127.0.0.1", "localhost", "[::1]"].includes(url.hostname) || ["data:", "blob:"].includes(url.protocol)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });

  const { incident_id: incidentId } = await postMessage(
    request,
    {
      text: "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt.",
      sender_kind: "nan_nhan",
    },
    { api },
  );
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
  await card.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
  await card.getByRole("button", { name: "Đã tới", exact: true }).click();
  await expect(card.getByText("Giờ tới", { exact: true })).toBeVisible();

  await page.goto("/");
  // Hàng đợi chỉ vẽ dòng trong khung nhìn (F12 T065): tìm theo mã phiếu như người trực.
  await page.getByRole("button", { name: /^Tìm/ }).first().click();
  await page.getByRole("searchbox").or(page.getByPlaceholder(/mã/i)).first().fill(incident.ticket_code);
  await page.getByRole("listbox", { name: "Danh sách sự vụ" })
    .getByRole("button", { name: new RegExp(incident.ticket_code) }).click();
  const detail = page.getByRole("complementary", { name: `Phiếu sự vụ ${incident.ticket_code}` });
  await expect(detail.getByText(/Đội tới lúc \d{2}:\d{2}/)).toBeVisible();
  expect(external).toEqual([]);
});
