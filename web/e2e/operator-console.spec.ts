import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

import { type PostedMessage, postMessage } from "./helpers";

/**
 * F12 T014, T025: kiểm thử trình duyệt cho bàn trực xã, chạy với MÁY CHỦ THẬT.
 * Cần backend đang chạy (`uv run cuunan-api`); không với tới thì bỏ qua như smoke.spec.ts.
 *
 * Máy chủ dùng cho tệp này phải đặt `CUUNAN_P1_ESCALATION_MINUTES` nhỏ (ví dụ 1) để ca
 * "go nhan qua han" thấy cảnh báo P1 quá hạn trong lúc phát lại nhanh. Mọi tin đều TỔNG HỢP.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
/** Danh tính demo, như `web/src/lib/identity.ts`; backend vẫn là nơi quyết quyền. */
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử bàn trực.`);
});

/**
 * Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2):
 * yêu cầu ra Internet bị hủy ngay, nên trang không thể "chạy được nhờ mạng" mà kiểm thử vẫn qua.
 * Chép nguyên từ smoke.spec.ts.
 */
async function blockExternal(page: Page): Promise<string[]> {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  return external;
}

/** Dừng buổi phát lại còn sót (nếu có) rồi làm mới dữ liệu demo, để mỗi ca tự lo dữ liệu của mình. */
async function resetDemo(request: APIRequestContext): Promise<void> {
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  const res = await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY });
  expect(res.ok(), `Làm mới dữ liệu demo thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
}

/** Gửi tin rồi chờ tới khi tin có sự vụ, mới hay gộp (F05 GĐ1: phản hồi chỉ là biên nhận). */
async function sendMessage(request: APIRequestContext, text: string): Promise<PostedMessage> {
  return postMessage(request, { text }, { api: API });
}

/** 10 tin đến 10 xã khác nhau, đủ xa để bộ gộp trùng không gộp (không số điện thoại, không cùng hộ). */
const TEN_HOUSEHOLDS = [
  "Nước dâng tới mái, 5 người kẹt trên nóc nhà thôn 2 xã Hòa Thịnh, có cụ 84 tuổi nằm liệt",
  "Lũ cuốn trôi cầu, 2 người mắc kẹt bên kia bờ ở thôn Phú Thứ xã Hòa Mỹ Đông",
  "Sạt lở đất vùi lấp nhà, 4 người bị thương ở xã Sơn Thành Đông",
  "Nhà tốc mái do gió, một bà cụ 80 tuổi bị thương ở xã Hòa Thắng",
  "Nước ngập cô lập điểm trường, 30 học sinh kẹt trong xã Hòa An",
  "Cây đổ chắn đường, xe cứu thương không qua được ở phường Phú Lâm",
  "Tàu cá chìm, 6 ngư dân mất liên lạc ở phường Hòa Hiệp Trung",
  "Đê bao vỡ, nước tràn vào nhà dân ở xã An Hiệp, cần ghe",
  "Mưa lớn làm nước lũ dâng nhanh, 2 trẻ em mắc kẹt ở xã Xuân Phước",
  "Chợ ngập sâu, tiểu thương bị mắc kẹt trong ki-ốt ở thị trấn La Hai",
];

test("tre cap nhat", async ({ page, request }) => {
  test.setTimeout(120_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");
  // Chờ luồng SSE mở trước khi đo, để độ trễ đo được là độ trễ của ứng dụng chứ không phải lúc nối luồng.
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");

  const measured: number[] = [];
  const tickets = new Set<string>();
  for (const text of TEN_HOUSEHOLDS) {
    const posted = await request.post(`${API}/api/messages`, { data: { text } });
    const startedAt = Date.now();
    expect(posted.ok(), `Gửi tin thất bại: ${posted.status()} ${await posted.text()}`).toBeTruthy();
    // F05 GĐ1: phản hồi là biên nhận; độ trễ đo từ lúc có biên nhận tới lúc dòng mang mã này hiện ở hàng đợi
    // (sự vụ mới mang mã của tin đầu, nên thấy dòng mang mã này cũng là bằng chứng tin không bị gộp nhầm).
    const body = (await posted.json()) as { ticket_code: string };
    expect(body.ticket_code, `Không có mã phiếu cho: ${text}`).toBeTruthy();
    tickets.add(body.ticket_code);
    // Hàng đợi cuộn được: đưa dòng vào khung nhìn trước khi kết luận không thấy.
    // Mã nằm trong chữ ẩn của dòng (H-05 bỏ mã khỏi mắt nhìn), nên tìm cả dòng theo mã.
    const row = queue.getByRole("option").filter({ hasText: body.ticket_code }).first();
    await row.scrollIntoViewIfNeeded();
    await expect(row).toBeVisible();
    measured.push(Date.now() - startedAt);
  }
  // 10 hộ khác nhau phải thành 10 dòng riêng, không dòng nào bị gộp vào dòng khác.
  expect(tickets.size, `Mã phiếu trùng nhau: ${[...tickets].join(", ")}`).toBe(TEN_HOUSEHOLDS.length);

  console.log(`tre cap nhat — 10 số đo (ms): ${measured.join(", ")}; chậm nhất: ${Math.max(...measured)}`);
  expect(measured.filter((ms) => ms <= 2000).length).toBeGreaterThanOrEqual(9);
  expect(Math.max(...measured)).toBeLessThanOrEqual(5000);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

const MERGE_A = "Nước ngập tới ngực, 3 người kẹt trong nhà ở thôn 2 xã Hòa Thịnh, có cháu bé 2 tháng";
const MERGE_B = "Nước ngập tới ngực, 3 người kẹt trong nhà ở thôn 2 xã Hòa Thịnh, cháu bé 2 tháng vẫn còn khóc";
const OTHER = "Cháy lớn ở chợ xã Sơn Hòa, nhiều người mắc kẹt trong quán";

test("bo dem tin vao: may chu", async ({ request }) => {
  await resetDemo(request);
  const first = await sendMessage(request, MERGE_A);
  const second = await sendMessage(request, MERGE_B);
  const third = await sendMessage(request, OTHER);
  expect(first.merged).toBe(false);
  expect(second.merged).toBe(true);
  expect(second.incident_id).toBe(first.incident_id);
  expect(third.merged).toBe(false);
  expect(third.incident_id).not.toBe(first.incident_id);

  const health = (await (await request.get(`${API}/health`)).json()) as { messages: number; incidents: number };
  expect(health.messages).toBe(3);
  expect(health.incidents).toBe(2);
});

test("bo dem tin vao", async ({ page, request }) => {
  await resetDemo(request);
  const external = await blockExternal(page);
  const first = await sendMessage(request, MERGE_A);
  const second = await sendMessage(request, MERGE_B);
  const third = await sendMessage(request, OTHER);
  // Điều kiện dựng cảnh. Phép kiểm số đếm của máy chủ nằm ở ca "bo dem tin vao: may chu"; ở đây kiểm lại để
  // giao diện chắc chắn có đúng dữ liệu, để lỗi máy chủ không bị đổ cho giao diện.
  expect(first.merged).toBe(false);
  expect(second.merged).toBe(true);
  expect(third.merged).toBe(false);
  const health = (await (await request.get(`${API}/health`)).json()) as { messages: number };
  expect(health.messages, "Máy chủ phải nhận đủ 3 tin trước khi mở giao diện").toBe(3);

  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  // Bố cục đã duyệt (H-05, quyết định Q7): dòng số liệu chỉ ghi số tin nhận, không lặp lại số sự vụ.
  const desk = page.getByRole("region", { name: "Hàng đợi" });
  await expect(desk.getByText(/3\s*tin nhận/)).toBeVisible();
  await expect(queue.getByRole("option")).toHaveCount(2);
});

test("go nhan qua han", async ({ page, request }) => {
  test.setTimeout(150_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue).toHaveAttribute("aria-busy", "false");

  // Phát lại S1 tốc độ cao: 36 giờ kịch bản trong khoảng 7 giây.
  const started = await request.post(`${API}/api/replay/start`, { headers: CHI_HUY, data: { speed: 20_000 } });
  expect(started.ok(), `Bắt đầu phát lại thất bại: ${started.status()} ${await started.text()}`).toBeTruthy();
  await expect
    .poll(
      async () => {
        const res = await request.get(`${API}/api/replay`);
        return ((await res.json()) as { running: boolean }).running;
      },
      { timeout: 60_000, message: "Chờ phát lại S1 xong" },
    )
    .toBe(false);

  // Chờ ít nhất một sự vụ P1 quá hạn hiện nhãn trên hàng đợi.
  const flagged = queue.getByRole("option").filter({ hasText: "Quá hạn" });
  await expect(flagged.first()).toBeVisible({ timeout: 60_000 });

  // Duyệt phương án bằng danh tính chỉ huy qua API; chọn đúng sự vụ đang mang nhãn.
  const planRes = await request.post(`${API}/api/dispatch/propose`, { headers: CHI_HUY });
  expect(planRes.ok(), `Đề xuất phương án thất bại: ${planRes.status()} ${await planRes.text()}`).toBeTruthy();
  const plan = (await planRes.json()) as {
    plan_id: string;
    status: string;
    assignments: { incident_id: string }[];
  };
  expect(plan.status).toBe("DE_XUAT");
  const assigned = new Set(plan.assignments.map((a) => a.incident_id));
  const overdueIds = await flagged.evaluateAll((els) =>
    els.map((el) => el.getAttribute("data-id")).filter((id): id is string => Boolean(id)),
  );
  const chosen = overdueIds.find((id) => assigned.has(id));
  expect(chosen, `Không có sự vụ quá hạn nào trong phương án: ${overdueIds.join(", ")}`).toBeTruthy();

  const row = page.locator(`[data-id="${chosen}"]`);
  // Nhãn phải đang hiện trước khi duyệt, nếu không phép kiểm "biến mất" sau đây là vô nghĩa.
  await expect(row.getByText("Quá hạn", { exact: true })).toBeVisible();

  const decided = await request.post(`${API}/api/dispatch/${encodeURIComponent(plan.plan_id)}/decision`, {
    headers: CHI_HUY,
    data: { approve: [chosen], note: "Kiểm thử T014: duyệt phương án P1 quá hạn" },
  });
  expect(decided.ok(), `Duyệt phương án thất bại: ${decided.status()} ${await decided.text()}`).toBeTruthy();

  // Nhãn quá hạn của ĐÚNG sự vụ đó biến mất khỏi hàng đợi (sự vụ đã có đội, không còn quá hạn).
  await expect(row.getByText("Quá hạn", { exact: true })).toBeHidden({ timeout: 20_000 });
  // Dòng vẫn phải còn: nếu cả dòng biến mất thì phép kiểm "nhãn ẩn" ở trên sẽ xanh một cách vô nghĩa.
  await expect(row).toBeVisible();

  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("bang bang chung", async ({ page, request }) => {
  await resetDemo(request);
  const external = await blockExternal(page);
  // Tin không dấu, có SĐT dải thử 0900000xxx và tên cũ Hòa Thịnh / Tây Hòa / Phú Yên. Hoàn toàn TỔNG HỢP.
  const text =
    "Toi o thon 2 xa Hoa Thinh, huyen Tay Hoa, tinh Phu Yen. SDT 0900000123. Nuoc ngap toi mai, 3 nguoi ket trong nha, co chau be 2 thang";
  const posted = await sendMessage(request, text);
  expect(posted.merged).toBe(false);

  await page.goto(`/?id=${encodeURIComponent(posted.incident_id)}`);
  const panel = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await expect(panel).toBeVisible();

  // Dòng "tên cũ..." ngay đầu phiếu, mang đúng tên đơn vị hành chính người dân đã dùng.
  const oldAdmin = panel.getByText(/tên cũ /i).first();
  await expect(oldAdmin).toBeVisible();
  await expect(oldAdmin).toContainText("Tây Hòa");
  // Nhãn chế độ vận hành luôn hiện (bất biến 7).
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText(/OFFLINE|DEGRADED|ONLINE/);

  await panel.getByRole("tab", { name: /Bằng chứng/ }).click();
  const evidence = panel.getByRole("tabpanel");
  // Nguyên văn tin đã gộp có che SĐT.
  await expect(evidence.getByText(/\[SĐT\]/)).toBeVisible();
  // Dấu bằng chứng được quyết định trích trong lý do.
  await expect(evidence.getByText("được trích trong lý do").first()).toBeVisible();
  // Phiên bản bộ luật của quyết định.
  await expect(evidence.getByText(/bộ luật\s+rules-/)).toBeVisible();
  // Nhãn nguồn kết quả (live / cached / rules).
  await expect(panel.getByLabel(/Nguồn kết quả:/).first()).toBeVisible();

  // Toàn trang không được lộ số điện thoại thật dù đã che ở nguyên văn.
  await expect(page.locator("body")).not.toContainText("0900000123");
  expect(await page.content()).not.toContain("0900000123");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
