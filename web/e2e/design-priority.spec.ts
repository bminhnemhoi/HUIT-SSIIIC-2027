import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { postMessage as sendAndWait } from "./helpers";
import { E2E_MAP_KEY } from "../src/lib/test-hook";

/**
 * F41 T024: mức ưu tiên đọc được ở thang xám. Bốn sự vụ (P1, chờ duyệt, P2, P3) phải có bốn ghim khác nhau trên bản
 * đồ và bốn ký hiệu kèm chữ mức trong hàng đợi; chú giải phải ghi số cấp độ rủi ro 1–5 cạnh màu.
 *
 * Kiểm thử "đỏ trước": phần đã có của sản phẩm kiểm TRƯỚC `test.fail`, phần chờ F41 đặt SAU. Chạy với backend thật
 * (`cd backend && uv run cuunan-api`, OFFLINE) như smoke.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

/** Tin TỔNG HỢP; mỗi tin ở một xã khác nhau để không bị gộp trùng. */
const CASES: { priority: string; text: string }[] = [
  {
    priority: "P1",
    text: "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt.",
  },
  {
    priority: "CHO_NGUOI_DUYET",
    text: "Mọi người xem video này nè, ông cụ ngồi trên nóc nhà kêu cứu ở xã Xuân Phước, nước cuồn cuộn xung quanh. Share mạnh để đội cứu hộ thấy.",
  },
  {
    priority: "P2",
    text: "Nhà tôi ở xã Hòa Thắng, Phú Hòa cũ nước vào nhà ngang đầu gối, đang lên. Có mẹ 82 tuổi cần đưa đi chỗ khô.",
  },
  {
    priority: "P3",
    text: "Nhà tôi ở xã Hòa Mỹ Đông cần 2 thùng nước uống và mì tôm cho 4 người.",
  },
];

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE), như smoke.spec.ts. */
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

async function postMessage(request: APIRequestContext, text: string) {
  const posted = await sendAndWait(request, { text }, { api: API });
  const detail = (await (await request.get(`${API}/api/incidents/${posted.incident_id}`)).json()) as { priority: string | null };
  return { ...posted, priority: detail.priority };
}

/** Chữ mức trong hàng đợi; "Chờ người duyệt" chấp nhận cả cách viết ngắn "Chờ duyệt". */
function levelLabel(priority: string): RegExp {
  if (priority === "CHO_NGUOI_DUYET") return /^Chờ (người )?duyệt$/i;
  return new RegExp(`^${priority}$`);
}

test("priority readable in grayscale", async ({ page, request }, testInfo) => {
  const external = await blockExternal(page);
  const health = await request.get(`${API}/health`);
  expect(health.ok(), `Không với tới backend ở ${API}; chạy "cd backend && uv run cuunan-api"`).toBe(true);

  // Máy chủ sạch, để tin thử không gộp vào sự vụ của ca chạy trước.
  const reset = await request.post(`${API}/api/demo/reset`, { headers: { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" } });
  expect(reset.ok(), `Làm mới dữ liệu thất bại: ${reset.status()}`).toBe(true);

  // --- Phần đã có: dựng bốn sự vụ, mỗi mức một sự vụ, và cả bốn vào hàng đợi ---
  const made: { priority: string; ticket: string }[] = [];
  for (const c of CASES) {
    const out = await postMessage(request, c.text);
    expect(out.merged, `Tin thử của ${c.priority} bị gộp vào sự vụ khác; đổi xã trong tin.`).toBe(false);
    expect(out.priority, `Máy chủ xếp tin thử của ${c.priority} thành ${out.priority}`).toBe(c.priority);
    expect(out.ticket_code).toBeTruthy();
    made.push({ priority: c.priority, ticket: out.ticket_code as string });
  }

  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  for (const m of made) {
    await expect(queue.getByRole("option").filter({ hasText: m.ticket })).toHaveCount(1);
  }

  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  type MapHandle = {
    getStyle?: () => { sources?: object; layers?: unknown[] };
    querySourceFeatures?: (id: string) => unknown[];
  };
  await page.waitForFunction(
    (key) => {
      const map = (window as unknown as Record<string, MapHandle>)[key];
      try {
        return Boolean(map?.getStyle?.().sources) && (map?.querySourceFeatures?.("incidents").length ?? 0) > 0;
      } catch {
        return false;
      }
    },
    E2E_MAP_KEY,
    { timeout: 30_000 },
  );
  const hasIncidentLayers = await page.evaluate((key) => {
    const map = (window as unknown as Record<string, MapHandle>)[key];
    const layers = (map.getStyle?.().layers ?? []) as { source?: string }[];
    return layers.some((l) => l.source === "incidents");
  }, E2E_MAP_KEY);
  expect(hasIncidentLayers, "Bản đồ chưa có lớp nào trên nguồn sự vụ").toBe(true);

  // Bằng chứng: ảnh chụp trang ở thang xám.
  await page.addStyleTag({ content: "html{filter:grayscale(1)}" });
  await testInfo.attach("ban-truc-thang-xam", { body: await page.screenshot(), contentType: "image/png" });

  test.fail(true, "chờ F41 T028/T027: ghim chưa có bốn ảnh theo mức và hàng đợi chưa có chữ mức");

  // --- Phần chờ: lớp ghim dùng bốn ảnh khác nhau theo mức, đọc qua móc bản đồ ---
  const pins = await page.evaluate((key) => {
    type Layer = { id: string; type: string; source?: string; layout?: Record<string, unknown> };
    const map = (
      window as unknown as Record<string, { listImages: () => string[]; getStyle: () => { layers: Layer[] } }>
    )[key];
    const images = map.listImages();
    // Ảnh của các lớp khác: đội, nhóm sự vụ, nhãn P1.
    const pinImages = images.filter((n) => !n.startsWith("cluster:") && !n.startsWith("team-") && n !== "p1-tag");
    const symbols = map
      .getStyle()
      .layers.filter(
        (l) => l.type === "symbol" && l.source === "incidents" && l.layout != null && l.layout["icon-image"] !== undefined,
      );
    // Lớp ghim đơn: không phải lớp nhóm (ảnh "cluster:…"), và ưu tiên lớp có biểu thức đọc dữ liệu của sự vụ.
    const candidates = symbols.filter((l) => !JSON.stringify(l.layout?.["icon-image"]).includes("cluster:"));
    const pinLayer =
      candidates.find((l) => /"(get|match|case|step)"/.test(JSON.stringify(l.layout?.["icon-image"]))) ?? candidates[0];
    return {
      pinImages,
      symbolLayers: symbols.map((l) => l.id),
      iconImage: pinLayer ? JSON.stringify(pinLayer.layout?.["icon-image"]) : null,
    };
  }, E2E_MAP_KEY);

  expect(pins.symbolLayers.length, "Không thấy lớp ký hiệu nào trên nguồn sự vụ").toBeGreaterThan(0);
  expect(pins.iconImage, "Không thấy lớp ghim đơn có biểu thức icon-image trên nguồn sự vụ").not.toBeNull();
  expect(pins.pinImages.length, `Chỉ có ${pins.pinImages.length} ảnh ghim: ${pins.pinImages.join(", ")}`).toBeGreaterThanOrEqual(4);
  expect(new Set(pins.pinImages).size, "Các ảnh ghim phải khác nhau").toBeGreaterThanOrEqual(4);
  // Ảnh chọn theo mức: biểu thức đọc thuộc tính của sự vụ, không phải một ảnh cố định.
  expect(pins.iconImage, "Biểu thức icon-image phải đọc mức của sự vụ").toMatch(/"(get|match|case|step|concat)"/);
  expect(pins.iconImage, "Biểu thức icon-image phải đọc mức của sự vụ").toMatch(/"(key|priority|rank|pin|icon|image|name)"/);

  // --- Phần chờ: hàng đợi mỗi mức có ký hiệu riêng VÀ chữ mức ---
  const glyphs = new Map<string, string>();
  for (const m of made) {
    const row = queue.getByRole("option").filter({ hasText: m.ticket });
    await expect(row.getByText(levelLabel(m.priority)), `Hàng đợi chưa ghi chữ mức cho ${m.priority}`).toBeVisible();
    const glyph = row.locator("svg").first();
    expect(await glyph.count(), `Dòng ${m.priority} chưa có ký hiệu`).toBeGreaterThan(0);
    glyphs.set(m.priority, await glyph.evaluate((el) => el.outerHTML));
  }
  expect(new Set(glyphs.values()).size, "Bốn mức phải có bốn ký hiệu khác nhau").toBe(4);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("legend shows numbers", async ({ page, request }) => {
  const external = await blockExternal(page);
  const health = await request.get(`${API}/health`);
  expect(health.ok(), `Không với tới backend ở ${API}; chạy "cd backend && uv run cuunan-api"`).toBe(true);
  await postMessage(request, CASES[0].text);

  await page.goto("/");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").first()).toBeVisible();

  // --- Phần đã có: nút Chú giải mở được ---
  const toggle = page.getByRole("button", { name: "Chú giải" });
  await expect(toggle).toBeVisible();
  if ((await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  const panelId = await toggle.getAttribute("aria-controls");
  expect(panelId, "Nút Chú giải phải trỏ tới phần nội dung bằng aria-controls").toBeTruthy();
  const panel = page.locator(`[id="${panelId}"]`);
  await expect(panel).toBeVisible();

  test.fail(true, "chờ F41 T030: chú giải chưa có thang cấp độ rủi ro 1–5 kèm số cấp và màu");

  // --- Phần chờ: mỗi cấp 1–5 có số cấp cạnh một ô màu risk-* ---
  const legend = await panel.evaluate((el) => {
    const probe = document.createElement("span");
    el.appendChild(probe);
    const toRgb = (value: string) => {
      probe.style.color = value;
      return getComputedStyle(probe).color;
    };
    const levels = [1, 2, 3, 4, 5].map((n) => ({ n, color: toRgb(`var(--risk-${n})`) }));
    probe.remove();

    const nodes = Array.from(el.querySelectorAll("*"));
    const colorOf = (node: Element) => getComputedStyle(node).backgroundColor;
    const missing: number[] = [];
    const found: string[] = [];
    for (const { n, color } of levels) {
      const words = new RegExp(`(^|\\D)${n}(\\D|$)`);
      const hit = nodes.find((node) => {
        if (!words.test((node.textContent ?? "").trim())) return false;
        let at: Element | null = node;
        for (let depth = 0; depth < 3 && at; depth++) {
          if (colorOf(at) === color) return true;
          at = at.parentElement;
        }
        return false;
      });
      if (hit) found.push(`${n} → ${(hit.textContent ?? "").trim().slice(0, 80)}`);
      else missing.push(n);
    }
    return { missing, found };
  });

  expect(legend.missing, `Chú giải thiếu số cấp độ rủi ro: ${legend.missing.join(", ")}`).toEqual([]);
  expect(legend.found.length).toBe(5);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
