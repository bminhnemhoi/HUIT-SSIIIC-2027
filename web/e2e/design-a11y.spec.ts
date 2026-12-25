import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

/**
 * F41 T034/T058: trợ năng của bàn trực. Gợi ý mở được bằng bàn phím, vòng tiêu điểm đủ tương phản ở hai chủ đề, vùng
 * bấm đủ lớn, chế độ tương phản cưỡng bức vẫn đọc được, và giảm chuyển động tắt hoạt ảnh trang trí.
 *
 * Kiểm thử "đỏ trước": phần đã có của sản phẩm kiểm TRƯỚC `test.fail`, phần chờ F41 đặt SAU. Chạy với backend thật
 * (`cd backend && uv run cuunan-api`, OFFLINE) như smoke.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const IDENTITY_KEY = "ban-truc.demo-identity";
/** Tin TỔNG HỢP, P1, ở xã khác với các tin của tệp kiểm thử F41 khác để không bị gộp trùng. */
const P1_TEXT =
  "Nhà em có bé mới sanh được 1 tháng rưỡi, nước lên ngang giường rồi mà vẫn còn lên, nhà không có gác, cúp điện tối thui. Khu phố 4 Hòa Hiệp Trung, nhà có 3 người";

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
  const res = await request.post(`${API}/api/messages`, { data: { text } });
  expect(res.status(), `POST /api/messages: ${await res.text()}`).toBe(201);
  return (await res.json()) as { incident_id: string; ticket_code: string | null; priority: string | null };
}

interface RingSample {
  skip: boolean;
  key: string;
  label: string;
  ring: string | null;
  contrast: number | null;
}

/**
 * Đi bằng phím Tab tới `want` phần tử đầu tiên của bàn trực, đo vòng tiêu điểm của từng phần tử.
 * Tương phản tính bằng công thức WCAG trong trang, đọc màu bằng `getComputedStyle`; màu vòng có độ mờ được
 * trộn lên nền kề trước khi so. Bỏ qua nút của chính thư viện bản đồ (không thuộc giao diện của đội).
 */
async function sampleTabs(page: Page, want: number): Promise<RingSample[]> {
  const seen = new Set<string>();
  const samples: RingSample[] = [];
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  for (let i = 0; i < want * 6 && samples.length < want; i++) {
    await page.keyboard.press("Tab");
    const info = (await page.evaluate((): RingSample | null => {
      const el = document.activeElement;
      if (!el || el === document.body || el === document.documentElement) return null;
      if (el.closest(".maplibregl-ctrl, .maplibregl-control-container")) {
        return { skip: true, key: "", label: "", ring: null, contrast: null };
      }
      const label = `${el.tagName.toLowerCase()}${el.getAttribute("aria-label") ? `[${el.getAttribute("aria-label")}]` : ""} "${(el.textContent ?? "").trim().slice(0, 40)}"`;
      const key = label;
      const cs = getComputedStyle(el);

      type Rgba = { r: number; g: number; b: number; a: number };
      // Chromium trả màu đã tính bằng oklab()/oklch() khi gốc là color-mix. Vẽ một điểm ảnh rồi đọc lại để có
      // đúng kênh RGB và độ mờ của mọi không gian màu CSS.
      const canvas = document.createElement("canvas");
      canvas.width = 1;
      canvas.height = 1;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      const parse = (value: string): Rgba | null => {
        if (!ctx) return null;
        ctx.clearRect(0, 0, 1, 1);
        ctx.fillStyle = "#010203";
        ctx.fillStyle = value;
        ctx.fillRect(0, 0, 1, 1);
        const [r, g, b, alpha] = ctx.getImageData(0, 0, 1, 1).data;
        return { r, g, b, a: alpha / 255 };
      };
      const blend = (top: Rgba, bottom: Rgba): Rgba => ({
        r: top.r * top.a + bottom.r * (1 - top.a),
        g: top.g * top.a + bottom.g * (1 - top.a),
        b: top.b * top.a + bottom.b * (1 - top.a),
        a: 1,
      });
      const luminance = (c: Rgba): number => {
        const channel = (v: number) => {
          const x = v / 255;
          return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
        };
        return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
      };
      const ratio = (a: Rgba, b: Rgba): number => {
        const l1 = luminance(a);
        const l2 = luminance(b);
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      };
      const effectiveBg = (): Rgba => {
        const chain: Element[] = [];
        let node: Element | null = el.parentElement;
        while (node) {
          chain.push(node);
          node = node.parentElement;
        }
        chain.reverse();
        let bg: Rgba = { r: 255, g: 255, b: 255, a: 1 };
        // Vòng lệch ra ngoài (offset > 0) nằm trên nền của phần tử cha, không nằm trên nền của chính nút.
        const outside = cs.outlineStyle !== "none" && parseFloat(cs.outlineOffset) > 0;
        for (const ancestor of outside ? chain : [...chain, el]) {
          const color = parse(getComputedStyle(ancestor).backgroundColor);
          if (color && color.a > 0) bg = blend(color, bg);
        }
        return bg;
      };

      const bg = effectiveBg();
      const contrastOf = (color: Rgba) => Math.round(ratio(blend(color, bg), bg) * 100) / 100;
      let source: string | null = null;
      let contrast: number | null = null;
      if (cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0) {
        const outline = parse(cs.outlineColor);
        if (outline) {
          source = `outline ${cs.outlineWidth} ${cs.outlineColor}`;
          contrast = contrastOf(outline);
        }
      }
      if (!source && cs.boxShadow && cs.boxShadow !== "none") {
        // Bóng có thể gồm bóng đổ và vòng tiêu điểm; lấy màu tương phản nhất (vòng nhìn thấy được).
        const colors = (cs.boxShadow.match(/rgba?\([^)]+\)|oklab\([^)]+\)|oklch\([^)]+\)|color\([^)]+\)/g) ?? [])
          .map(parse)
          .filter((c): c is Rgba => c !== null);
        let best: { color: Rgba; value: number } | null = null;
        for (const color of colors) {
          const value = contrastOf(color);
          if (!best || value > best.value) best = { color, value };
        }
        if (best) {
          source = `box-shadow (${colors.length} màu)`;
          contrast = best.value;
        }
      }
      return { skip: false, key, label, ring: source, contrast };
    })) as RingSample | null;
    if (!info || info.skip || seen.has(info.key)) continue;
    seen.add(info.key);
    samples.push(info);
  }
  return samples;
}

/** Chặn kiểm "vùng bấm": đọc mọi nút, liên kết, ô nhập nhìn thấy được (bỏ nút của chính thư viện bản đồ). */
async function measureTargets(page: Page): Promise<{ count: number; bad: string[] }> {
  return page.evaluate(() => {
    const insideMapControl = (el: Element) => Boolean(el.closest(".maplibregl-ctrl, .maplibregl-control-container"));
    const visuallyHidden = (el: Element) => {
      const cs = getComputedStyle(el);
      return cs.clip !== "auto" && cs.clip !== "";
    };
    const visible = (el: Element) => {
      const cs = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      return cs.display !== "none" && cs.visibility !== "hidden" && rect.width > 1 && rect.height > 1;
    };
    const nodes = Array.from(document.querySelectorAll("a[href], button, input, select, textarea"));
    const bad: string[] = [];
    let count = 0;
    for (const el of nodes) {
      if (insideMapControl(el) || visuallyHidden(el) || el.closest("[inert]") || !visible(el)) continue;
      count += 1;
      const rect = el.getBoundingClientRect();
      if (rect.width < 24 || rect.height < 24) {
        const name = (el.getAttribute("aria-label") ?? el.textContent ?? "").trim().slice(0, 40);
        bad.push(`${el.tagName.toLowerCase()} "${name}" ${Math.round(rect.width * 10) / 10}×${Math.round(rect.height * 10) / 10}`);
      }
    }
    return { count, bad };
  });
}

/** Ở khung hẹp: mục điều hướng và nút chính (biến thể mặc định của `Button`) phải ≥ 44 × 44. */
async function measureNarrowTargets(page: Page): Promise<{ count: number; bad: string[] }> {
  return page.evaluate(() => {
    const probe = document.createElement("span");
    document.body.appendChild(probe);
    probe.style.color = getComputedStyle(document.documentElement).getPropertyValue("--primary").trim();
    const primary = getComputedStyle(probe).color;
    probe.remove();
    const visible = (el: Element) => {
      const cs = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      return cs.display !== "none" && cs.visibility !== "hidden" && rect.width > 1 && rect.height > 1;
    };
    const navItems = Array.from(document.querySelectorAll('nav[aria-label="Màn hình"] a'));
    const primaryButtons = Array.from(document.querySelectorAll('[data-slot="button"][data-variant="default"]')).filter(
      (el) => getComputedStyle(el).backgroundColor === primary,
    );
    const nodes = [...navItems, ...primaryButtons].filter(visible);
    const bad: string[] = [];
    for (const el of nodes) {
      const rect = el.getBoundingClientRect();
      if (rect.width < 44 || rect.height < 44) {
        const name = (el.getAttribute("aria-label") ?? el.textContent ?? "").trim().slice(0, 40);
        bad.push(`${el.tagName.toLowerCase()} "${name}" ${Math.round(rect.width * 10) / 10}×${Math.round(rect.height * 10) / 10}`);
      }
    }
    return { count: nodes.length, bad };
  });
}

test("hint opens on keyboard focus", async ({ page, request }) => {
  const external = await blockExternal(page);
  expect((await request.get(`${API}/health`)).ok(), `Không với tới backend ở ${API}`).toBe(true);
  await postMessage(request, P1_TEXT);

  await page.goto("/");
  const detail = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await expect(detail).toBeVisible();
  // Phần đã có: nhãn mức của sự vụ đang mở có chữ "P1".
  const mark = detail.getByText("P1", { exact: true }).first();
  await expect(mark).toBeVisible();


  // Phần chờ: Tab tới nhãn mức thì gợi ý mở; Esc đóng.
  let reached = false;
  for (let i = 0; i < 160 && !reached; i++) {
    await page.keyboard.press("Tab");
    reached = await mark.evaluate((el) => {
      const active = document.activeElement;
      if (!active || active === document.body || active === document.documentElement) return false;
      return active === el || el.contains(active) || active.contains(el);
    });
  }
  expect(reached, "Không tới được nhãn mức ưu tiên bằng phím Tab: nhãn chưa nhận tiêu điểm bàn phím").toBe(true);

  const hint = page.getByRole("tooltip").first();
  await expect(hint, "Gợi ý không mở khi nhãn mức nhận tiêu điểm bàn phím").toBeVisible();
  expect(((await hint.textContent()) ?? "").trim().length, "Gợi ý mở nhưng rỗng").toBeGreaterThan(0);
  await page.keyboard.press("Escape");
  await expect(hint, "Esc không đóng gợi ý").toBeHidden();

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("focus ring visible", async ({ page, request }) => {
  const external = await blockExternal(page);
  expect((await request.get(`${API}/health`)).ok(), `Không với tới backend ở ${API}`).toBe(true);
  await postMessage(request, P1_TEXT);
  // Chủ đề sáng ("sổ sách") cho lượt đầu.
  await page.addInitScript(() => {
    try {
      window.localStorage.setItem("theme.console", "light");
    } catch {
      /* trình duyệt chặn bộ nhớ, hoặc trang about:blank */
    }
  });

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  const focusable = await page.evaluate(
    () => document.querySelectorAll("a[href], button, input, select, textarea, [tabindex='0']").length,
  );
  expect(focusable, "Bàn trực phải có đủ phần tử bấm được để đi 15 bước Tab").toBeGreaterThanOrEqual(15);


  const light = await sampleTabs(page, 15);
  expect(light.length, "Không đi đủ 15 phần tử bấm được bằng Tab").toBe(15);
  const noRing = light.filter((s) => !s.ring).map((s) => s.label);
  const lowestLight = light
    .filter((s): s is RingSample & { contrast: number } => s.contrast != null)
    .sort((a, b) => a.contrast - b.contrast)[0];
  expect(
    noRing,
    `Phần tử không có vòng tiêu điểm: ${noRing.join("; ")} (thấp nhất trong số có vòng: ${
      lowestLight ? `${lowestLight.contrast}:1 ở ${lowestLight.label}` : "không đo được"
    })`,
  ).toEqual([]);
  const lowLight = light.filter((s) => (s.contrast ?? 0) < 3).map((s) => `${s.label} (${s.contrast}:1)`);
  expect(lowLight, `Vòng tiêu điểm có tương phản < 3:1 ở chủ đề sáng: ${lowLight.join("; ")}`).toEqual([]);

  // Chủ đề tối: cùng phép đo.
  await page.getByRole("button", { name: "Chuyển sang chế độ tối" }).click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
  const dark = await sampleTabs(page, 15);
  expect(dark.length, "Không đi đủ 15 phần tử bấm được bằng Tab ở chủ đề tối").toBe(15);
  const noRingDark = dark.filter((s) => !s.ring).map((s) => s.label);
  const lowestDark = dark
    .filter((s): s is RingSample & { contrast: number } => s.contrast != null)
    .sort((a, b) => a.contrast - b.contrast)[0];
  expect(
    noRingDark,
    `Phần tử không có vòng tiêu điểm ở chủ đề tối: ${noRingDark.join("; ")} (thấp nhất trong số có vòng: ${
      lowestDark ? `${lowestDark.contrast}:1 ở ${lowestDark.label}` : "không đo được"
    })`,
  ).toEqual([]);
  const lowDark = dark.filter((s) => (s.contrast ?? 0) < 3).map((s) => `${s.label} (${s.contrast}:1)`);
  expect(lowDark, `Vòng tiêu điểm có tương phản < 3:1 ở chủ đề tối: ${lowDark.join("; ")}`).toEqual([]);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

/** Chờ giao diện vẽ lại sau khi đổi khung: hai khung hình kế tiếp, không dùng chờ mù. */
async function settleLayout(page: Page): Promise<void> {
  await page.evaluate(
    () => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))),
  );
}

test("target sizes", async ({ page, request }) => {
  const external = await blockExternal(page);
  expect((await request.get(`${API}/health`)).ok(), `Không với tới backend ở ${API}`).toBe(true);
  await postMessage(request, P1_TEXT);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();

  const wide: string[] = [];
  let measured = 0;
  for (const width of [768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.waitForFunction((w) => window.innerWidth === w, width);
    await settleLayout(page);
    const result = await measureTargets(page);
    expect(result.count, `Không đủ phần tử bấm được ở khung ${width}`).toBeGreaterThan(5);
    measured += result.count;
    wide.push(...result.bad.map((b) => `${width}px ${b}`));
  }
  expect(measured).toBeGreaterThan(10);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(() => window.innerWidth === 390);
  await settleLayout(page);
  // Khung hẹp: bàn trực không tự mở phiếu, nên chọn sự vụ đầu bằng phím J để màn có nút chính (biến thể mặc định).
  await page.keyboard.press("j");
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toBeVisible();
  await settleLayout(page);
  const narrow = await measureNarrowTargets(page);
  expect(narrow.count, "Ở khung 390 phải có mục điều hướng và nút chính để đo").toBeGreaterThan(0);


  expect(wide, `Vùng bấm < 24 × 24 ở 768/1440: ${wide.join("; ")}`).toEqual([]);
  expect(narrow.bad, `Vùng bấm < 44 × 44 ở 390: ${narrow.bad.join("; ")}`).toEqual([]);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("forced colors", async ({ page, request }) => {
  const external = await blockExternal(page);
  expect((await request.get(`${API}/health`)).ok(), `Không với tới backend ở ${API}`).toBe(true);
  await postMessage(request, P1_TEXT);
  await page.goto("/");
  await expect(page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").first()).toBeVisible();

  await page.emulateMedia({ forcedColors: "active" });
  const forced = await page.evaluate(() => window.matchMedia("(forced-colors: active)").matches);
  expect(forced, "Trình duyệt không nhận chế độ tương phản cưỡng bức").toBe(true);

  const detail = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await expect(detail).toBeVisible();
  // Nhãn nguồn "rules" nằm ở tab Lý do (quyết định Q5, 18/12/2026).
  await detail.getByRole("tab", { name: "Lý do" }).click();
  const checks: { name: string; locator: ReturnType<Page["locator"]> }[] = [
    { name: "ký hiệu mức", locator: detail.locator("svg").first() },
    { name: "chữ P1", locator: detail.getByText("P1", { exact: true }).first() },
    { name: "nhãn nguồn", locator: page.locator('[aria-label^="Nguồn kết quả"]').first() },
    {
      name: "nhãn chế độ",
      locator: page.getByLabel("Trạng thái hệ thống").getByText(/Offline|Trực tuyến|Suy giảm|Mất kết nối/).first(),
    },
  ];
  for (const check of checks) {
    await expect(check.locator, `${check.name} biến mất ở chế độ tương phản cưỡng bức`).toBeVisible();
  }
  // Đã đạt: cả bốn vẫn có kích thước > 0, không bị ẩn bởi kiểu forced-colors (T038 chưa cần cho ca này).
  const sizes: string[] = [];
  for (const check of checks) {
    const box = await check.locator.boundingBox();
    expect(box, `${check.name} không có hộp hiển thị`).not.toBeNull();
    if (box && (box.width <= 0 || box.height <= 0)) sizes.push(`${check.name} ${box.width}×${box.height}`);
  }
  expect(sizes, `Phần tử co về 0 ở chế độ tương phản cưỡng bức: ${sizes.join("; ")}`).toEqual([]);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("reduced motion", async ({ page, request }) => {
  const external = await blockExternal(page);
  expect((await request.get(`${API}/health`)).ok(), `Không với tới backend ở ${API}`).toBe(true);
  await postMessage(request, P1_TEXT);
  await page.addInitScript(
    ([key, value]) => {
      try {
        window.localStorage.setItem(key, value);
      } catch {
        /* trình duyệt chặn bộ nhớ */
      }
    },
    [IDENTITY_KEY, JSON.stringify({ role: "chi_huy", actorId: "chi-huy-demo" })] as const,
  );
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hàng đợi" })).toBeVisible();
  const reduced = await page.evaluate(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  expect(reduced, "Trình duyệt không nhận giảm chuyển động").toBe(true);

  const motion = await page.evaluate(() => {
    const durations = (value: string) =>
      value
        .split(",")
        .map((part) => part.trim())
        .filter(Boolean)
        .map((part) => (part.endsWith("ms") ? parseFloat(part) : parseFloat(part) * 1000))
        .filter((n) => !Number.isNaN(n));
    const nodes = Array.from(document.querySelectorAll('a[href], button, input, select, textarea, [role="button"], [role="tab"]'));
    const bad: string[] = [];
    let count = 0;
    for (const el of nodes) {
      const rect = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      if (rect.width <= 1 || rect.height <= 1 || cs.display === "none" || cs.visibility === "hidden") continue;
      count += 1;
      const total = [...durations(cs.transitionDuration), ...durations(cs.animationDuration)].reduce((a, b) => a + b, 0);
      if (total > 150) {
        const name = (el.getAttribute("aria-label") ?? el.textContent ?? "").trim().slice(0, 40);
        bad.push(`${el.tagName.toLowerCase()} "${name}" ${Math.round(total)} ms`);
      }
    }
    return { count, bad };
  });
  expect(motion.count, "Phải có phần tử bấm được để đo chuyển động").toBeGreaterThan(5);

  // Hộp xác nhận đang có (dùng ConfirmDialog): mở ở màn Diễn tập, không bấm xác nhận.
  await page.goto("/dien-tap");
  const trigger = page.getByRole("button", { name: /Làm mới dữ liệu demo/ }).first();
  await expect(trigger).toBeVisible();
  await expect(trigger).toBeEnabled();
  await trigger.click();
  await expect(page.getByRole("alertdialog")).toBeVisible();

  // Đã đạt: khối prefers-reduced-motion trong globals.css đã hạ mọi thời lượng và tắt hoạt ảnh trang trí.
  expect(motion.bad, `Chuyển động > 150 ms khi giảm chuyển động: ${motion.bad.join("; ")}`).toEqual([]);

  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const dialog = document.querySelector('[role="alertdialog"]');
          // Hoạt ảnh của chính hộp: nội dung hộp và lớp phủ của nó (Radix đặt hai phần tử cạnh nhau).
          const own = (target: Element | null) =>
            Boolean(target && (dialog?.contains(target) || target.closest('[data-slot="alert-dialog-overlay"]')));
          return document
            .getAnimations()
            .filter((animation) => animation.playState === "running")
            .filter((animation) => {
              const effect = animation.effect;
              const target = effect && "target" in effect ? (effect.target as Element | null) : null;
              return !own(target);
            })
            .map((animation) => {
              const effect = animation.effect;
              const target = effect && "target" in effect ? (effect.target as Element | null) : null;
              return `${target?.tagName ?? "?"} ${String(target?.getAttribute("class") ?? "").slice(0, 60)}`;
            });
        }),
      { timeout: 5_000 },
    )
    .toEqual([]);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
