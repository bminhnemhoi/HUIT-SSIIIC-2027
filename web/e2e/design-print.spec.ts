import { expect, test, type Page } from "@playwright/test";

/**
 * F41 T042 — bản in nền trắng chữ mực, có neo nhật ký lấy lúc TẠO báo cáo và thời điểm in ở dòng riêng.
 *
 * Kiểm thử "đỏ trước": phần đã có của sản phẩm kiểm TRƯỚC `test.fail`, phần chờ F41 đặt SAU. Chạy với backend thật
 * (`cd backend && uv run cuunan-api`, OFFLINE) như smoke.spec.ts. Chữ hiển thị của khối in chưa có trong spec;
 * ca dùng chữ "Neo nhật ký" và "Thời điểm in" làm hợp đồng, ghi "CHƯA RÕ chữ" trong báo cáo.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

test.beforeAll(async ({ request }) => {
  const res = await request.get(`${API}/health`, { timeout: 5_000 });
  expect(res.ok(), `Cần máy chủ thật ở ${API} (xem phiếu E6c, bước 0)`).toBeTruthy();
});

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy, như `web/e2e/smoke.spec.ts`. */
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

/** Độ sáng tương đối (WCAG) của màu nền đã tính; vẽ một điểm ảnh để đọc đúng RGB với OKLCH. */
function luminanceOf(page: Page, selector: string): Promise<number> {
  return page.evaluate((sel) => {
    const el = sel === "body" ? document.body : document.querySelector(sel);
    if (!el) throw new Error(`Không thấy ${sel}`);
    const value = getComputedStyle(el).backgroundColor;
    const canvas = document.createElement("canvas");
    canvas.width = 1;
    canvas.height = 1;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("Không tạo được canvas 2d");
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = "#010203";
    ctx.fillStyle = value;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    const channel = (raw: number) => {
      const c = raw / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };
    const alpha = a / 255;
    return 0.2126 * channel(r) * alpha + 0.7152 * channel(g) * alpha + 0.0722 * channel(b) * alpha;
  }, selector);
}

/** Chuỗi của khối in: số thứ tự và mã băm của bản ghi neo nhật ký (đọc từ chữ đang hiện). */
async function readAnchor(page: Page): Promise<{ seq: string; hash: string; text: string } | null> {
  return page.evaluate(() => {
    // Phần tử có CHỮ TRỰC TIẾP mang nhãn neo, rồi lấy khối gần nhất (tối đa ba cấp, dưới 400 ký tự).
    const holder = Array.from(document.querySelectorAll<HTMLElement>("main *")).find((el) =>
      Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .some((n) => /neo nhật ký/i.test(n.textContent ?? "")),
    );
    if (!holder) return null;
    let block: HTMLElement = holder;
    for (let i = 0; i < 3; i++) {
      const parent = block.parentElement;
      if (!parent || !parent.closest("main") || (parent.textContent ?? "").length > 400) break;
      block = parent;
    }
    const text = (block.textContent ?? "").replace(/\s+/g, " ").trim();
    const seq = text.match(/(?:#|số|thứ tự)\s*(\d+)/i)?.[1] ?? text.match(/\b(\d+)\b/)?.[1] ?? "";
    const hash = text.match(/\b[0-9a-f]{8,64}\b/i)?.[0] ?? "";
    return { seq, hash, text };
  });
}

/** Dòng "thời điểm in" riêng, có nhãn và một mốc giờ. */
async function readPrintedAt(page: Page): Promise<string | null> {
  return page.evaluate(() => {
    const holder = Array.from(document.querySelectorAll<HTMLElement>("main *")).find((el) =>
      Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .some((n) => /thời điểm in/i.test(n.textContent ?? "")),
    );
    return holder ? (holder.textContent ?? "").replace(/\s+/g, " ").trim() : null;
  });
}

test("print is light with log anchor", async ({ page, request }, testInfo) => {
  const external = await blockExternal(page);

  // Phần đã có: dựng một sự vụ, màn báo cáo mở được và có nội dung báo cáo.
  const posted = await request.post(`${API}/api/messages`, {
    data: {
      text: "Kiểm thử bản in: nước lên tới mái, 3 người kẹt trên nóc nhà ở xã Hòa Thịnh, huyện Tây Hòa, có cháu bé 2 tháng",
    },
  });
  expect(posted.status(), `POST /api/messages: ${await posted.text()}`).toBe(201);

  const res = await page.goto("/bao-cao");
  expect(res, "Không mở được /bao-cao").not.toBeNull();
  expect(res!.status(), `/bao-cao trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.getByRole("heading", { name: /Báo cáo nhanh/ })).toBeVisible();
  await expect(page.getByText(/BÁO CÁO NHANH TÌNH HÌNH/)).toBeVisible();

  await page.emulateMedia({ media: "print" });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);


  expect(await luminanceOf(page, "body"), "bản in phải nền gần trắng (độ sáng > 0,9)").toBeGreaterThan(0.9);

  // Thanh trên và nút bị ẩn khi in.
  for (const nav of await page.locator("nav[aria-label='Màn hình']").all()) {
    await expect(nav, "thanh điều hướng phải ẩn khi in").toBeHidden();
  }
  await expect(page.getByRole("button", { name: "Tải CAP 1.2" }), "nút tải CAP phải ẩn khi in").toBeHidden();

  // Bản xem nhanh tự tải lại khi có tin mới nên neo của nó đi theo (reports.spec.ts). Bản đã lưu mới là bản đứng yên.
  await page.emulateMedia({ media: "screen" }); // tờ in không có nút
  await page.getByRole("button", { name: "Lưu bản nháp" }).click();
  await expect(page.getByText(/^Bản nháp chưa được duyệt/)).toBeVisible();
  await page.emulateMedia({ media: "print" });

  // Khối in: số thứ tự và mã băm của bản ghi neo, lấy từ dữ liệu báo cáo lúc tạo (không tính lại lúc in).
  const anchor = await readAnchor(page);
  expect(anchor, "khối in phải có dòng neo nhật ký").not.toBeNull();
  expect(anchor!.seq, `neo thiếu số thứ tự: "${anchor!.text}"`).not.toBe("");
  expect(anchor!.hash, `neo thiếu mã băm: "${anchor!.text}"`).not.toBe("");

  const printedAt = await readPrintedAt(page);
  expect(printedAt, "bản in phải có dòng thời điểm in riêng").not.toBeNull();
  expect(printedAt!, `dòng thời điểm in thiếu mốc giờ: "${printedAt}"`).toMatch(/\d{1,2}:\d{2}/);

  // Thêm một bản ghi nhật ký giữa lúc tạo báo cáo và lúc in: neo trên bản in KHÔNG đổi.
  const reloaded = page.waitForResponse((r) => r.url().includes("/api/reports/sitrep") && r.ok()); // trang đã nhận tin mới
  const more = await request.post(`${API}/api/messages`, {
    data: {
      text: "Kiểm thử bản in, bản ghi thêm: nước đang lên nhanh, 2 người kẹt trong nhà ở xã Xuân Phước, huyện Đồng Xuân",
    },
  });
  expect(more.status(), `POST /api/messages: ${await more.text()}`).toBe(201);
  await reloaded;
  await page.emulateMedia({ media: "print" });
  const after = await readAnchor(page);
  expect(after, "sau khi thêm bản ghi, khối in vẫn phải có neo nhật ký").not.toBeNull();
  expect(after!.seq, "neo phải là neo lúc TẠO báo cáo, không đổi khi nhật ký có thêm bản ghi").toBe(anchor!.seq);
  expect(after!.hash, "mã băm neo phải giữ nguyên sau khi thêm bản ghi").toBe(anchor!.hash);

  // Bằng chứng: ảnh chụp thang xám của tờ in.
  await page.addStyleTag({ content: "html{filter:grayscale(1)}" });
  await testInfo.attach("bao-cao-in-thang-xam", { body: await page.screenshot({ fullPage: true }), contentType: "image/png" });
});
