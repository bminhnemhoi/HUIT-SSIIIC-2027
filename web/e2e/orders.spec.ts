import { type APIRequestContext, expect, type Page, test } from "@playwright/test";

import { API, assignIncident, blockExternal, openTeam, postMessage } from "./helpers";

/**
 * Duyệt phương án đã đổi (F14, `seen_version`), thu hồi lệnh và liên lạc đội (F01 T058, F29 AC-F29-15), gợi ý vẽ vùng chặn
 * (F23 T028). Chạy được với cả máy chủ thật (OFFLINE) lẫn máy chủ giả. Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };
const DOI = { "X-Actor-Id": "e2e-doi-truong", "X-Actor-Role": "doi_truong" };
const CRY = "Nước ngập tới mái, 3 người kẹt trên nóc nhà ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với";

interface Incident {
  incident_id: string;
  state: string;
  ticket_code: string;
  assigned_team_id: string | null;
  location: { lat: number; lon: number };
}

let backendUp = false;
let real = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
    real = backendUp && ((await res.json()) as { version: string }).version !== "mock";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua lệnh đã giao.`);
  // Ca chạy trước có thể còn đang phát lại; khi đó lệnh làm mới trả 409.
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

async function become(page: Page, role: "chi_huy" | "truc_xa") {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: role === "chi_huy" ? "e2e-chi-huy" : "e2e-truc-xa" }),
  );
}

const incidentOf = async (request: APIRequestContext, id: string) =>
  (await (await request.get(`${API}/api/incidents/${id}`, { headers: CHI_HUY })).json()) as Incident;

async function post(request: APIRequestContext, path: string, headers: Record<string, string>, data?: unknown) {
  const res = await request.post(`${API}${path}`, { headers, data });
  expect(res.ok(), `${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
  return res;
}

const press = (request: APIRequestContext, inc: { incident_id: string }, team: string, status: string, note = "") =>
  request.post(`${API}/api/teams/${team}/status`, {
    headers: DOI,
    data: { incident_id: inc.incident_id, status, note, client_action_id: `${inc.incident_id}-${status}` },
  });

/** Người khác ghim lại vị trí khoảng 330 m về phía bắc. */
async function movePin(request: APIRequestContext, id: string) {
  const { location } = await incidentOf(request, id);
  await post(request, `/api/incidents/${id}/location`, TRUC_XA, { lat: location.lat + 0.003, lon: location.lon });
}

const orders = (page: Page) => page.getByRole("list", { name: "Các lệnh phân công đề xuất" });
const notice = (page: Page) => page.getByRole("alert", { name: "Phương án vừa đổi" });

async function propose(page: Page) {
  await page.goto("/dieu-dong");
  await page.getByRole("button", { name: "Đề xuất phương án" }).click();
  await expect(orders(page)).toBeVisible({ timeout: 60_000 });
}

test("may chu tra 409 vi phuong an da doi: noi ro cai gi doi, bat xem lai, khong tu duyet lai", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "chi_huy");
  const { incident_id: id } = await postMessage(request, { text: CRY, channel: "web" });
  await page.route("**/api/events**", (route) => route.abort()); // màn hình chưa hay tin gì
  await propose(page);

  // Giữ mọi lần đọc lại trong lúc hộp xác nhận mở, để lần duyệt chắc chắn mang phiên bản cũ.
  let frozen = false;
  let release = () => {};
  const released = new Promise<void>((resolve) => (release = resolve));
  for (const path of ["**/api/dispatch/plans", "**/api/incidents"]) {
    await page.route(path, async (route) => {
      if (frozen) await released;
      await route.continue();
    });
  }
  const sent: { seen_version?: string }[] = [];
  const answers: number[] = [];
  page.on("response", (res) => {
    if (!res.url().endsWith("/decision")) return;
    sent.push(res.request().postDataJSON() as { seen_version?: string });
    answers.push(res.status());
    release();
  });

  await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
  frozen = true;
  await movePin(request, id);
  await page.getByRole("alertdialog").getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();

  await expect(notice(page)).toBeVisible();
  await expect(notice(page).getByRole("list", { name: "Phần đã đổi" })).toContainText("vị trí dời khoảng 332 m");
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  expect(answers).toEqual([409]);
  expect((await incidentOf(request, id)).state).toBe("PROPOSED");

  await test.step("chua xem lai thi khong duyet duoc, may khong tu gui lai", async () => {
    await expect(page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ })).toBeDisabled();
    await expect(orders(page).getByText("vừa đổi")).toHaveCount(1);
    await page.waitForTimeout(1500);
    expect(answers).toEqual([409]);
  });

  await test.step("xem lai roi duyet thi gui phien ban moi", async () => {
    await notice(page).getByRole("button", { name: "Tôi đã xem lại phương án" }).click();
    await expect(notice(page)).toHaveCount(0);
    await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
    await page.getByRole("alertdialog").getByRole("button", { name: /^Giao \d+ nhiệm vụ$/ }).click();
    await expect.poll(() => answers).toEqual([409, 200]);
    expect((await incidentOf(request, id)).state).toBe("ASSIGNED");
    expect(sent[0].seen_version).toBeTruthy();
    expect(sent[1].seen_version).toBeTruthy();
    expect(sent[1].seen_version).not.toBe(sent[0].seen_version);
  });
  expect(external).toEqual([]);
});

test("phuong an doi trong luc hop xac nhan dang mo: hop dong lai, khong gui gi", async ({ page, request }) => {
  await blockExternal(page);
  await become(page, "chi_huy");
  const { incident_id: id } = await postMessage(request, { text: CRY, channel: "web" });
  let decisions = 0;
  page.on("request", (r) => (decisions += Number(r.url().endsWith("/decision"))));
  await propose(page);
  await page.getByRole("button", { name: /^Phê duyệt \d+ lệnh$/ }).click();
  await expect(page.getByRole("alertdialog")).toBeVisible();
  await movePin(request, id);
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  await expect(notice(page)).toContainText("vị trí dời khoảng 332 m");
  await expect(notice(page)).toContainText("Chưa lệnh nào được giao");
  expect(decisions).toBe(0);
});

test("thu hoi lenh: ly do bat buoc, noi ro hau qua, doi cu biet phai dung", async ({ page, request }) => {
  const external = await blockExternal(page);
  const inc = await assignIncident(request, { text: CRY, channel: "web" });
  const team = inc.assigned_team_id;
  await become(page, "chi_huy");
  await page.goto("/dieu-dong");
  const row = page.getByRole("listitem", { name: `Lệnh ${inc.ticket_code}` });
  await expect(row).toContainText("chờ đội bấm Nhận");
  await row.getByRole("button", { name: "Thu hồi lệnh" }).click();
  await expect(row.getByRole("button", { name: "Thu hồi lệnh" })).toBeDisabled();
  await row.getByLabel("Lý do thu hồi lệnh (bắt buộc)").fill("Ca nô hỏng máy trước khi đi");
  await row.getByRole("button", { name: "Thu hồi lệnh" }).click();

  const dialog = page.getByRole("alertdialog");
  await expect(dialog).toContainText("Thẻ nhiệm vụ của đội hết hiệu lực");
  await expect(dialog).toContainText("Người báo nhận tin đang phân công lại");
  await expect(dialog).toContainText("Ca nô hỏng máy trước khi đi");
  expect((await incidentOf(request, inc.incident_id)).state, "Chưa xác nhận thì chưa thu hồi").toBe("ASSIGNED");
  await dialog.getByRole("button", { name: "Thu hồi lệnh" }).click();
  await expect(page.getByText(`Đã thu hồi lệnh ${inc.ticket_code}`)).toBeVisible();
  const after = await incidentOf(request, inc.incident_id);
  expect([after.state, after.assigned_team_id]).toEqual(["TRIAGED", null]);

  await test.step("doi cu bam nut sau khi lenh da rut: ban truc thay lenh cu, doi bao muon", async () => {
    const late = await press(request, inc, team, "nhan");
    expect(late.status()).toBe(409);
    await row.getByText("Lệnh cũ, đội báo muộn 1 lần").click();
    await expect(row).toContainText("bấm “Nhận nhiệm vụ”");
    expect((await incidentOf(request, inc.incident_id)).state).toBe("TRIAGED");
  });

  await test.step("man Doi noi lenh khong con hieu luc", async () => {
    await openTeam(page, request, team);
    const stop = page.getByRole("alert", { name: "Lệnh đã thu hồi" });
    await expect(stop).toContainText("Dừng lại, lệnh này không còn hiệu lực");
    await expect(stop).toContainText(`${inc.ticket_code}: chỉ huy thu hồi lệnh`);
  });
  expect(external).toEqual([]);
});

/**
 * Mốc im lặng là 10 và 30 phút nên không chờ thật được: ca này thêm lần báo im lặng vào câu trả lời của máy chủ, rồi đi
 * theo hai lần bấm thật. Luật tính im lặng do `backend/tests` khóa.
 */
test("doi im lang: can bo truc ghi ket qua goi, goi duoc thi het canh bao", async ({ page, request }) => {
  await blockExternal(page);
  const inc = await assignIncident(request, { text: CRY, channel: "web" });
  const { now } = (await (await request.get(`${API}/health`)).json()) as { now: string };
  const since = new Date(Date.parse(now) - 12 * 60_000 - 5_000).toISOString();
  const results: string[] = [];
  await page.route("**/api/teams/*/contact", async (route) => {
    const response = await route.fetch();
    results.push((route.request().postDataJSON() as { result: string }).result);
    await route.fulfill({ response });
  });
  await page.route("**/api/incidents", async (route) => {
    const response = await route.fetch();
    const rows = (await response.json()) as (Incident & { team_silence?: unknown })[];
    const last = results.at(-1);
    for (const r of rows) {
      if (r.incident_id !== inc.incident_id || last === "lien_lac_duoc") continue;
      r.team_silence = {
        alert_id: "im-1",
        team_id: inc.assigned_team_id,
        stage: "chua_nhan",
        silent_since: since,
        raised_at: now,
        checked_at: last ? now : null,
        check_result: last ?? null,
      };
    }
    await route.fulfill({ response, json: rows });
  });
  await become(page, "truc_xa");
  await page.goto("/dieu-dong");
  const row = page.getByRole("listitem", { name: `Lệnh ${inc.ticket_code}` });
  await expect(row).toContainText(/Đội im lặng 1[23] phút, chưa bấm Nhận\./);
  await expect(row.getByRole("button", { name: "Thu hồi lệnh" }), "Chỉ người chỉ huy thu hồi được").toHaveCount(0);

  await row.getByRole("button", { name: "Chưa gọi được" }).click();
  await expect(row).toContainText("không gọi được.");
  await expect(page.getByText(/Đã ghi: chưa gọi được/)).toBeVisible();
  await row.getByRole("button", { name: "Đã liên lạc được đội" }).click();
  await expect(page.getByText(/Đã ghi: liên lạc được/), "Hàng rời danh sách vẫn phải thấy câu xác nhận").toBeVisible();
  await expect(row.getByText(/Đội im lặng/)).toHaveCount(0);
  await expect(row.getByRole("button", { name: "Đã liên lạc được đội" })).toHaveCount(0);
  expect(results).toEqual(["khong_lien_lac_duoc", "lien_lac_duoc"]);
  await page.unrouteAll({ behavior: "ignoreErrors" });
});

test("doi bao khong tiep can duoc: goi y ve vung chan, khong tu them", async ({ page, request }) => {
  await blockExternal(page);
  /** Số vùng chặn do người vẽ trong kho của máy chủ; máy chủ giả không có lớp này. */
  const drawnLayer = async () => {
    if (!real) return 0;
    const layer = (await (await request.get(`${API}/api/reference/closures`)).json()) as { features: { properties: { kind: string } }[] };
    return layer.features.filter((f) => f.properties.kind === "nguoi_ve").length;
  };
  const before = await drawnLayer();
  const inc = await assignIncident(request, { text: CRY, channel: "web" });
  const team = inc.assigned_team_id;
  expect((await press(request, inc, team, "nhan")).ok()).toBeTruthy();
  expect((await press(request, inc, team, "khong_tiep_can", "Cầu tràn ngập sâu, xe không qua được")).ok()).toBeTruthy();
  const drawn: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/closures") && r.method() !== "GET") drawn.push(r.method());
  });
  await become(page, "truc_xa");
  await page.goto("/dieu-dong");
  const hint = page.getByRole("listitem", { name: `Đường tới ${inc.ticket_code} có thể bị chặn` });
  await expect(hint).toContainText("Cầu tràn ngập sâu, xe không qua được");
  await expect(hint).toContainText("Hệ thống không tự thêm vùng chặn");
  const { lat, lon } = inc.location;
  await expect(hint.getByRole("link", { name: "Mở bản đồ để vẽ vùng chặn" })).toHaveAttribute("href", `/?ve=chan&lat=${lat}&lng=${lon}`);
  expect(drawn, "Lớp chặn không đổi cho tới khi người lưu").toEqual([]);
  expect(await drawnLayer()).toBe(before);

  if (real) {
    const d = 0.002;
    const polygon = [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]];
    const added = await (await post(request, "/api/closures", TRUC_XA, { polygon, reason: "Cầu tràn ngập sâu" })).json();
    try {
      await page.reload();
      await expect(page.getByRole("heading", { name: /sự vụ/ }).first()).toBeVisible();
      await expect(hint, "Người đã vẽ vùng chặn quanh đó thì thôi gợi ý").toHaveCount(0);
    } finally {
      // Vùng chặn người vẽ sống qua lần khởi động lại máy chủ, nên ca kiểm tự gỡ thứ mình thêm.
      await request.delete(`${API}/api/closures/${added.closure_id}`, { headers: TRUC_XA, data: { reason: "Dọn sau kiểm thử" } });
    }
  } else {
    await hint.getByRole("button", { name: "Bỏ qua" }).click();
    await expect(hint).toHaveCount(0);
  }
});
