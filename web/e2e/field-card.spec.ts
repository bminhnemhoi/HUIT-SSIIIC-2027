import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { assignIncident, blockExternal, openTeam, postMessage } from "./helpers";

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
    .getByRole("option", { name: new RegExp(incident.ticket_code) }).click();
  const detail = page.getByRole("complementary", { name: `Phiếu sự vụ ${incident.ticket_code}` });
  await expect(detail.getByText(/Đội tới lúc \d{2}:\d{2}/)).toBeVisible();
  expect(external).toEqual([]);
});

/**
 * Các ý còn lại của F15 T034: đủ trường của thẻ, "chưa có tọa độ", phần vừa đổi (T008); xem số (T020); kênh nhắn tin và nhãn "mô phỏng"
 * (T026); hai hộ trên một thẻ (T029). Chạy với máy chủ thật ở OFFLINE lẫn máy chủ giả, chặn mọi yêu cầu ra ngoài.
 */
const desk = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };
const CRY = {
  text: "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt, 3 người.",
  sender_kind: "nan_nhan",
  phone: "0900000111",
};

const reset = async (request: APIRequestContext) =>
  expect
    .poll(async () => (await request.post(`${api}/api/demo/reset`, { headers: commander })).status(), { timeout: 20_000 })
    .toBe(200);
const taskOf = (page: Page, ticket: string) => page.getByRole("article", { name: `Nhiệm vụ ${ticket}` });
const contactViews = async (request: APIRequestContext) => {
  const rows = (await (await request.get(`${api}/api/ledger?limit=5000`, { headers: commander })).json()) as { action: string }[];
  return rows.filter((e) => e.action === "CONTACT:XEM").length;
};

/** Sửa thẻ trên đường về, cho các tình huống máy chủ chạy thử không tự sinh ra (kênh hỏng, thẻ thiếu tọa độ). */
async function patchCards(page: Page, change: Record<string, unknown>) {
  await page.route("**/api/teams/*/cards?**", async (route) => {
    const response = await route.fetch();
    const cards = (await response.json()) as Record<string, unknown>[];
    await route.fulfill({ response, json: cards.map((c) => ({ ...c, ...change })) });
  });
}

test("the hien du truong va danh dau phan vua doi", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await openTeam(page, request, inc.assigned_team_id);
  const task = taskOf(page, inc.ticket_code);
  const field = (label: string) =>
    task.locator("dl > div").filter({ has: page.locator("dt", { hasText: new RegExp(`^\\s*${label}\\s*(vừa đổi)?\\s*$`) }) }).locator("dd");
  await expect(field("Vị trí")).toContainText(`${inc.location.lat.toFixed(5)}, ${inc.location.lon.toFixed(5)}`);
  await expect(field("Plus Code")).toHaveText(/^[2-9CFGHJMPQRVWX]{4,8}\+[2-9CFGHJMPQRVWX]{2,3}$/);
  await expect(field("Địa chỉ mới")).not.toBeEmpty();
  await expect(field("Địa chỉ cũ")).not.toBeEmpty();
  await expect(field("Nguy hiểm")).not.toBeEmpty();
  await expect(field("Phương tiện")).not.toBeEmpty();
  await expect(field("Thời gian đi")).toContainText(/khoảng \d+ phút/);
  await expect(field("Thời gian đi")).toContainText("ước tính");
  await expect(field("Người duyệt")).toHaveText("e2e-chi-huy");
  await expect(field("Vì sao xếp mức này")).not.toBeEmpty();
  await expect(task).toContainText("người cần đưa ra");
  await expect(task).toContainText(/Chỉ huy duyệt lúc \d{2}:\d{2}/);
  await expect(task.getByText("vừa đổi")).toHaveCount(0);

  const moved = await request.post(`${api}/api/incidents/${inc.incident_id}/location`, {
    headers: desk,
    data: { lat: inc.location.lat + 0.003, lon: inc.location.lon },
  });
  expect(moved.ok(), await moved.text()).toBeTruthy();
  await expect(task.getByRole("status")).toContainText(/^Bàn trực vừa đổi: .*vị trí/);
  await expect(field("Vị trí")).toContainText((inc.location.lat + 0.003).toFixed(5));
  await expect(task.locator("dt").filter({ hasText: "Vị trí" })).toContainText("vừa đổi");
  await expect(task.locator("dt").filter({ hasText: "Phương tiện" })).not.toContainText("vừa đổi");
  expect(external).toEqual([]);
});

test("dien thoai 390 px: nut Nhan luon trong tam tay, khong tran ngang", async ({ page, request }) => {
  await reset(request);
  await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await page.setViewportSize({ width: 390, height: 844 });
  await openTeam(page, request, inc.assigned_team_id);
  const accept = taskOf(page, inc.ticket_code).getByRole("button", { name: "Nhận nhiệm vụ, lên đường" });
  await expect(accept).toBeInViewport({ ratio: 1 });
  expect((await accept.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await accept.click();
  await expect(page.getByText("Đã nhận nhiệm vụ")).toBeVisible();
});

test("the thieu toa do thi noi ro, khong de trong", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await patchCards(page, { lat: null, lon: null, plus_code: null, address_new: null, raw_place_text: "sau chợ, gần cây đa" });
  await openTeam(page, request, inc.assigned_team_id);
  const task = taskOf(page, inc.ticket_code);
  await expect(task.getByText("chưa có tọa độ")).toBeVisible();
  await expect(task.getByText("chưa có Plus Code")).toBeVisible();
  await expect(task.getByText("chưa có địa chỉ mới")).toBeVisible();
  await expect(task.getByText("Lời người báo: sau chợ, gần cây đa")).toBeVisible();
  await expect(task).not.toContainText(inc.location.lat.toFixed(5));
  await page.unrouteAll({ behavior: "ignoreErrors" });
  expect(external).toEqual([]);
});

test("xem so: ban truc bam moi thay va co nhat ky, doi truong goi qua ban truc", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await openTeam(page, request, inc.assigned_team_id);
  const contact = taskOf(page, inc.ticket_code).getByRole("region", { name: "Liên lạc" });
  await expect(contact.getByText("Gọi qua bàn trực")).toBeVisible();
  await expect(contact.getByRole("button", { name: "Xem số" })).toHaveCount(0);
  // Màn hình ẩn nút chỉ để đỡ nhầm; chốt thật nằm ở máy chủ.
  const cards = (await (await request.get(`${api}/api/teams/${inc.assigned_team_id}/cards`, { headers: commander })).json()) as { card_id: string }[];
  const asLeader = await request.get(`${api}/api/cards/${cards[0].card_id}/contact`, {
    headers: { "X-Actor-Id": "e2e-doi-truong", "X-Actor-Role": "doi_truong" },
  });
  expect(asLeader.status()).toBe(403);

  await openTeam(page, request, inc.assigned_team_id, "chi_huy");
  await expect(contact.getByRole("button", { name: "Xem số" })).toBeVisible();
  await expect(page.getByText("0900000111")).toHaveCount(0);
  expect(await contactViews(request), "Mở thẻ chưa phải là xem số").toBe(0);
  await contact.getByRole("button", { name: "Xem số" }).click();
  await expect(contact.getByRole("link", { name: "Gọi 0900000111" })).toHaveAttribute("href", "tel:0900000111");
  await expect(contact).toContainText("số tự ẩn sau 5 phút");
  expect(await contactViews(request)).toBe(1);
  await contact.getByRole("button", { name: "Ẩn số" }).click();
  await expect(page.getByText("0900000111")).toHaveCount(0);
  // Giờ máy chủ có thể đứng yên (hết kịch bản, mất mạng): máy này vẫn tự ẩn số khi hết hạn.
  await page.clock.install();
  await contact.getByRole("button", { name: "Xem số" }).click();
  await expect(contact.getByRole("link", { name: "Gọi 0900000111" })).toBeVisible();
  await page.clock.fastForward("05:01");
  await expect(page.getByText("0900000111")).toHaveCount(0);
  expect(external).toEqual([]);
});

test("kenh nhan tin cua doi: ghi ro mo phong, ban truc thay doi chua nhan", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await openTeam(page, request, inc.assigned_team_id);
  const task = taskOf(page, inc.ticket_code);
  const line = task.getByText("Đội đã nhận thẻ qua kênh nhắn tin");
  await expect(line).toBeVisible();
  await expect(line).toContainText(/mô phỏng/i);

  await patchCards(page, { channel_delivered: false });
  await openTeam(page, request, inc.assigned_team_id);
  await expect(task.getByText("Đội chưa nhận qua kênh nhắn tin")).toContainText(/mô phỏng/i);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "truc_xa", actorId: "e2e-truc-xa" })),
  );
  await page.goto("/dieu-dong");
  const row = page.getByRole("listitem", { name: `Lệnh ${inc.ticket_code}` });
  await expect(row).toContainText("Đội chưa nhận qua kênh nhắn tin");
  await expect(row).toContainText(/mô phỏng/i);
  await page.unrouteAll({ behavior: "ignoreErrors" });
  expect(external).toEqual([]);
});

test("hai ho tren mot the: danh dau dong thu hai, dong thu nhat giu nguyen", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY, {
    // Máy chủ giả có sẵn hai hộ trên mỗi thẻ; máy chủ thật thì bàn trực gắn hai hộ của sổ hộ vào sự vụ.
    beforeDispatch: async (id) => {
      const map = await request.get(`${api}/api/households/map`, { headers: desk });
      if (!map.ok()) return;
      const { features } = (await map.json()) as { features: { properties: { household_id: string } }[] };
      for (const { properties } of features.slice(0, 2)) {
        const linked = await request.post(`${api}/api/incidents/${id}/household-link`, {
          headers: desk,
          data: { household_id: properties.household_id },
        });
        expect(linked.ok(), await linked.text()).toBeTruthy();
      }
    },
  });
  await openTeam(page, request, inc.assigned_team_id);
  const list = taskOf(page, inc.ticket_code).getByRole("region", { name: "Hộ cần kiểm tra" });
  const rows = list.getByRole("listitem");
  await expect(rows).toHaveCount(2);
  await expect(list).toContainText("xong 0/2");
  const second = (await rows.nth(1).locator("span.font-mono").first().innerText()).trim();
  await rows.nth(1).getByRole("button", { name: `Đã kiểm tra hộ ${second}` }).click();
  await expect(page.getByText(`Đã ghi hộ ${second} đã kiểm tra`)).toBeVisible();
  await expect(list).toContainText("xong 1/2");
  const row = (id: string) => rows.filter({ hasText: id });
  await expect(row(second).getByRole("button")).toHaveCount(0);
  await expect(row(second).getByText("Đã kiểm tra", { exact: true })).toBeVisible();
  await expect(rows.filter({ hasNotText: second }).getByRole("button", { name: /^Đã kiểm tra hộ/ })).toBeEnabled();
  expect(external).toEqual([]);
});

test("khong tiep can duoc phai ghi ly do roi moi gui", async ({ page, request }) => {
  await reset(request);
  const external = await blockExternal(page);
  const inc = await assignIncident(request, CRY);
  await openTeam(page, request, inc.assigned_team_id);
  const task = taskOf(page, inc.ticket_code);
  await task.getByRole("button", { name: "Nhận nhiệm vụ, lên đường" }).click();
  const sent: unknown[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith("/status")) sent.push(r.postDataJSON());
  });
  await task.getByRole("button", { name: "Không tiếp cận được" }).click();
  const send = task.getByRole("button", { name: "Báo bàn trực không tiếp cận được" });
  await expect(send).toBeDisabled();
  await expect(task).toContainText("Người ở đó vẫn đang chờ");
  expect(sent).toEqual([]);
  await task.getByRole("button", { name: "Nước chảy xiết, không qua được" }).click();
  await send.click();
  await expect(page.getByText("Đã báo không tiếp cận được")).toBeVisible();
  await expect(task).toHaveCount(0);
  expect(sent).toHaveLength(1);
  expect(sent[0]).toMatchObject({ status: "khong_tiep_can", note: "Nước chảy xiết, không qua được" });
  expect(external).toEqual([]);
});
