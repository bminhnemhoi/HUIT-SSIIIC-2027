import { createServer, type Server } from "node:http";
import { type APIRequestContext, expect, type Page, test } from "@playwright/test";
import { API, blockExternal, postMessage } from "./helpers";

/**
 * Hàng "Cần người xem" (F03 T026). Trong CI (`E2E_MOCK=1`) máy chủ giả tự dựng tin mô hình đọc hỏng. Với máy chủ thật ở
 * OFFLINE, ca này tự dựng một máy chủ mô hình GIẢ trên chính máy này, nói giao thức của Ollama nhưng trả lời hỏng theo ý
 * kiểm thử, nên cần máy chủ Kairos bật trỏ vào đó:
 *
 *   CUUNAN_MODE=OFFLINE CUUNAN_LLM_PROVIDER=ollama CUUNAN_OLLAMA_URL=http://127.0.0.1:11999 \
 *   CUUNAN_LLM_CACHE_PATH=<tệp tạm> uv run cuunan-api
 *
 * Phải đặt CUUNAN_LLM_CACHE_PATH: thiếu nó, câu trả lời giả sẽ ghi vào bộ đệm của bản demo. Máy chủ không bật mô hình thì
 * bỏ qua. Các ca XÓA dữ liệu demo.
 */
const MODEL_PORT = Number(process.env.E2E_OLLAMA_PORT ?? 11_999);
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };

/**
 * Tin thứ nhất: mô hình trả chữ không phải JSON. Tin thứ hai: đúng cấu trúc nhưng tự mâu thuẫn. Mỗi lần chạy một đuôi
 * riêng: cuối ca, câu trả lời đúng vào bộ đệm theo nguyên văn tin, nên chạy lại cùng chữ thì tin không còn hỏng nữa.
 */
const RUN = Date.now().toString(36);
const BROKEN = `Nước tới ngực, nhà 4 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với, gọi 0900000123 (ca thử ${RUN})`;
const CONTRADICTORY = `Nhà 5 người trên mái, thôn Phú Thứ xã Tây Hòa, nước vẫn lên, cứu với (ca thử ${RUN})`;
const FIELDS = {
  reporter_is_victim: true,
  people_count: 4,
  vulnerable: [],
  hazards: ["mac_ket"],
  water_trend: "dang_len",
  says_already_safe: false,
  contact_lost: false,
  is_reshare: false,
  address_text: "thôn Mỹ Xuân xã Hòa Thịnh",
  confidence: 0.9,
};

let usable = false;
let model: Server | undefined;
let healthy = false; // mô hình đã "khỏi": trả lời đúng cho mọi tin
const MOCK = process.env.E2E_MOCK === "1";

/** Đặt mô hình hỏng hay khỏi, ở máy chủ mô hình giả (máy chủ thật) hoặc ở máy chủ API giả (CI). */
async function setModel(request: APIRequestContext, ok: boolean) {
  healthy = ok;
  if (MOCK) await request.post(`${API}/__mock/van-hanh`, { data: { modelBroken: !ok } });
}

test.beforeAll(async ({ request }) => {
  if (MOCK) {
    usable = true;
    return;
  }
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    const health = (await res.json()) as { mode: string; llm_provider: string };
    usable = res.ok() && health.mode === "OFFLINE" && health.llm_provider === "ollama";
  } catch {
    usable = false;
  }
  if (!usable) return;
  model = createServer((req, res) => {
    let body = "";
    req.on("data", (chunk) => (body += String(chunk)));
    req.on("end", () => {
      res.setHeader("Content-Type", "application/json");
      if (req.url !== "/api/chat") return res.end(JSON.stringify({ details: { family: "gia" } }));
      const content = healthy
        ? JSON.stringify(FIELDS)
        : body.includes("Phú Thứ")
          ? JSON.stringify({ ...FIELDS, says_already_safe: true })
          : "Xin lỗi, tôi không trả lời được.";
      return res.end(JSON.stringify({ message: { role: "assistant", content } }));
    });
  });
  await new Promise<void>((resolve, reject) => {
    model!.once("error", reject);
    model!.listen(MODEL_PORT, "127.0.0.1", resolve);
  });
});

test.afterAll(async () => {
  await new Promise<void>((resolve) => (model ? model.close(() => resolve()) : resolve()));
});

test.beforeEach(async ({ request }) => {
  test.skip(!usable, `Máy chủ ở ${API} không bật mô hình cục bộ giả; xem đầu tệp.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
  await setModel(request, false); // sau khi làm mới: máy chủ giả về trạng thái đầu là mô hình không hỏng
});

const get = async <T>(request: APIRequestContext, path: string): Promise<T> => {
  const res = await request.get(`${API}${path}`, { headers: CHI_HUY });
  expect(res.ok(), `${path}: ${res.status()}`).toBe(true);
  return (await res.json()) as T;
};

async function openDesk(page: Page, role: string) {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId: `e2e-${role.replace("_", "-")}` }),
  );
  await page.goto("/");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" })).toBeVisible();
}

test("danh sach, mo su vu va doc lai", async ({ page, request }) => {
  const external = await blockExternal(page);
  const seeded = (await get<unknown[]>(request, "/api/incidents")).length; // máy chủ giả có sẵn hai sự vụ
  const first = await postMessage(request, { text: BROKEN, channel: "web" });
  const second = await postMessage(request, { text: CONTRADICTORY, channel: "web" });
  await openDesk(page, "truc_xa");

  await page.getByRole("button", { name: "2 tin cần người xem" }).click();
  const list = page.getByRole("list", { name: "Danh sách tin cần người xem" });
  await expect(list.getByRole("listitem")).toHaveCount(2);
  const row = (code: string) => list.getByRole("listitem").filter({ has: page.getByText(code, { exact: true }) });

  await test.step("AC-F03-09: tin goc da che so, ly do va so lan da thu", async () => {
    const broken = row(first.ticket_code);
    await expect(broken.getByText(/^Mô hình trả sai cấu trúc 3 lần; đã dùng bộ quy tắc$/)).toBeVisible();
    await expect(broken.getByText(/Nước tới ngực, nhà 4 người kẹt ở thôn Mỹ Xuân/)).toBeVisible();
    await expect(broken.getByText(/0900000123/)).toHaveCount(0);
    await expect(row(second.ticket_code).getByText(/^Mô hình trả kết quả tự mâu thuẫn 3 lần/)).toBeVisible();
  });

  await test.step("AC-F03-13: loc theo ly do, so dem khop, bo loc thi thay lai tat ca", async () => {
    const reason = page.getByLabel("Lý do máy không đọc được");
    await expect(reason.getByRole("option")).toHaveText([
      "Mọi lý do (2)",
      "Mô hình trả sai cấu trúc (1)",
      "Mô hình tự mâu thuẫn (1)",
    ]);
    await reason.selectOption({ label: "Mô hình tự mâu thuẫn (1)" });
    await expect(list.getByRole("listitem")).toHaveCount(1);
    await expect(row(second.ticket_code)).toBeVisible();
    await reason.selectOption({ label: "Mọi lý do (2)" });
    await expect(list.getByRole("listitem")).toHaveCount(2);
  });

  const rerun = (code: string) => row(code).getByRole("button", { name: "Đọc lại bằng máy" }).click();
  await test.step("AC-F03-14: mo hinh van hong thi tin o lai, khong nhan doi", async () => {
    await rerun(first.ticket_code);
    await expect(page.getByText("Máy vẫn chưa đọc được, tin còn trong hàng này")).toBeVisible();
    await expect(list.getByRole("listitem")).toHaveCount(2);
  });

  await test.step("AC-F03-14: mo hinh da khoi thi tin roi hang, nhat ky ghi nguoi bam", async () => {
    await setModel(request, true);
    await rerun(first.ticket_code);
    await expect(row(first.ticket_code)).toHaveCount(0);
    await expect(row(second.ticket_code)).toHaveCount(1);
    const pressed = (await get<{ action: string; actor_id: string; incident_id: string }[]>(request, "/api/ledger?limit=5000"))
      .filter((e) => e.action === "NEEDS_REVIEW:CHAY_LAI");
    expect(pressed.map((e) => [e.actor_id, e.incident_id])).toEqual([
      ["e2e-truc-xa", first.incident_id],
      ["e2e-truc-xa", first.incident_id],
    ]);
    expect((await get<unknown[]>(request, "/api/incidents")).length, "Đọc lại không được tạo sự vụ thứ ba").toBe(seeded + 2);
  });

  await row(second.ticket_code).getByRole("button", { name: "Mở sự vụ" }).click();
  await expect(list).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Thao tác của người trực" })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("doi truong khong thay hang nay", async ({ page, request }) => {
  await postMessage(request, { text: BROKEN, channel: "web" });
  const open = (await get<unknown[]>(request, "/api/incidents")).length;
  await openDesk(page, "doi_truong");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option")).toHaveCount(open);
  await expect(page.getByRole("button", { name: /tin cần người xem/ })).toHaveCount(0);
});
