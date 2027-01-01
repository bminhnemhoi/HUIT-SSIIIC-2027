import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { expect, test, type Page } from "@playwright/test";
import type { IncidentView } from "../src/lib/api/types";
import { blockExternal, makeIncident, mockEmit, mockRestart } from "./fixtures/console";

/**
 * F12 T062, T056 (AC-F12-22): khả năng tiếp cận của bàn trực khi có đủ mọi mức và một ca P1 quá hạn. Quét tự động bằng
 * axe-core ở hai chủ đề và mọi khối hay mở, mỗi mức có nhãn chữ ở hàng đợi lẫn bản đồ, và đi hết các nút bằng phím Tab.
 *
 * Bộ quét là `axe-core` mà `eslint-config-next` đã kéo về sẵn (qua `eslint-plugin-jsx-a11y`): không thêm phụ thuộc nào, chỉ nạp
 * vào trang lúc kiểm thử, không đi cùng sản phẩm. Chỉ chạy với MÁY CHỦ GIẢ vì cần dựng đúng bốn mức. Mọi tin đều TỔNG HỢP.
 */
const nested = ["eslint-config-next", "eslint-plugin-jsx-a11y", "axe-core/axe.min.js"].reduce(
  (from, id) => createRequire(from).resolve(id),
  __filename,
);
const AXE = readFileSync(nested, "utf8");

interface AxeViolation {
  id: string;
  impact: string | null;
  help: string;
  nodes: { target: unknown[]; failureSummary?: string }[];
}
type AxeWindow = Window & { axe?: { run(root: Document, options: unknown): Promise<{ violations: AxeViolation[] }> } };

/** Các lỗi mức nặng (`serious`) và nghiêm trọng (`critical`) của cả trang, mỗi lỗi một dòng đọc được. */
async function severe(page: Page): Promise<string[]> {
  if (!(await page.evaluate(() => Boolean((window as AxeWindow).axe)))) await page.evaluate(AXE);
  const found = await page.evaluate(async () => {
    // Nút vừa bấm được còn đang chuyển từ mờ sang rõ (120 ms): đợi xong, không đo tương phản giữa chừng.
    const moving = document.getAnimations().filter((a) => a.effect?.getComputedTiming().iterations !== Infinity);
    await Promise.allSettled(moving.map((a) => a.finished));
    const res = await (window as AxeWindow).axe!.run(document, { resultTypes: ["violations"] });
    return res.violations;
  });
  return found
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .flatMap((v) => v.nodes.map((n) => `${v.id} (${v.impact}): ${n.target.join(" ")} | ${n.failureSummary?.split("\n")[1]?.trim() ?? v.help}`));
}

const at = (commune: string, lat: number, lon: number): Pick<IncidentView, "location"> => ({
  location: { ...makeIncident("x", "x").location, commune, lat, lon, resolution: "so_nha" },
});

async function open(page: Page, request: Parameters<typeof mockRestart>[0], theme: "dark" | "light") {
  await mockRestart(request, [
    makeIncident("inc-a-p1", "MUCP1A", { ...at("Hòa Thịnh", 12.88, 109.26), possible_duplicates: [{ incident_id: "inc-a-p2", ticket_code: "MUCP2A", score: 0.58, kind: "VUNG_BIEN", reasons: ["cùng Xã Hòa Thịnh"] }] }),
    makeIncident("inc-a-qua-han", "MUCP1B", { ...at("Hòa Mỹ", 12.95, 109.1), urgency: 0.8, verification: "da_xac_minh" }),
    makeIncident("inc-a-duyet", "MUCDUY", { ...at("Sơn Thành", 13.0, 109.05), priority: "CHO_NGUOI_DUYET", state: "REVIEW", urgency: 0.6 }),
    makeIncident("inc-a-p2", "MUCP2A", { ...at("Tây Hòa", 13.05, 109.2), priority: "P2", urgency: 0.5, verification: "goi_lai_bao_sai" }),
    makeIncident("inc-a-p3", "MUCP3A", { ...at("Phú Hòa", 13.1, 109.15), priority: "P3", urgency: 0.2 }),
  ]);
  // Giảm chuyển động: không đo tương phản giữa lúc khối đang mờ dần hiện ra.
  await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
  await page.addInitScript((t) => localStorage.setItem("theme.console", t), theme);
  await page.goto("/?id=inc-a-p1");
  await expect(page.getByLabel("Trạng thái hệ thống")).toContainText("Luồng trực tiếp đang mở");
  await mockEmit(request, "alert", { kind: "P1_QUA_HAN", incident_id: "inc-a-qua-han", message_vi: "Kiểm thử: P1 quá hạn chưa có đội." });
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option")).toHaveCount(5);
  await expect(page.locator('[data-id="inc-a-qua-han"]').getByText("Quá hạn", { exact: true })).toBeVisible();
  await expect(page.getByRole("complementary", { name: "Phiếu sự vụ MUCP1A" })).toBeVisible();
  // Thông báo nổi tự tắt: đợi hết để không đo nó giữa lúc đang trượt.
  await expect(page.locator("[data-sonner-toast]")).toHaveCount(0, { timeout: 20_000 });
  return queue;
}

for (const theme of ["dark", "light"] as const) {
  test(`kha nang tiep can: khong co loi nang hay nghiem trong, chu de ${theme}`, async ({ page, request }) => {
    test.setTimeout(180_000);
    const external = await blockExternal(page);
    await open(page, request, theme);
    const panel = page.getByRole("complementary", { name: "Phiếu sự vụ MUCP1A" });
    const bad: string[] = [];
    const scan = async (name: string) => bad.push(...(await severe(page)).map((line) => `[${name}] ${line}`));

    await scan("ba vùng");
    for (const tab of [/^Lý do/, /^Bằng chứng/, /^Nhật ký/]) {
      await panel.getByRole("tab", { name: tab }).click();
      await scan(`tab ${tab.source}`);
    }
    const actions = page.getByRole("region", { name: "Thao tác của người trực" });
    await actions.getByRole("tab", { name: "Gọi lại" }).click();
    await actions.getByLabel("Ai đang gặp nạn?").fill("bà Tư");
    await actions.getByText("Tin sai", { exact: true }).click();
    await scan("ô ghi gọi lại");
    await panel.getByRole("button", { name: "Gộp vào sự vụ này mã MUCP2A" }).click();
    await scan("gộp từ cờ");
    await page.getByRole("button", { name: /nơi cần gọi lại/ }).click();
    await expect(page.getByRole("list", { name: "Danh sách cần gọi lại" }).getByRole("listitem")).toHaveCount(3);
    await scan("danh sách cần gọi lại");
    await page.getByRole("button", { name: /Chú giải/ }).click();
    await scan("chú giải bản đồ");
    expect(bad).toEqual([]);
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });
}

test("kha nang tiep can: moi muc co nhan chu o hang doi va ban do", async ({ page, request }) => {
  await open(page, request, "dark");
  // Hàng đợi: tên đọc được của từng dòng nói mức bằng chữ; danh sách có tên và không lồng nút trong lựa chọn.
  const option = (id: string) => page.locator(`[data-id="${id}"]`);
  for (const [id, level] of [
    ["inc-a-p1", "Mức P1"],
    ["inc-a-qua-han", "Mức P1"],
    ["inc-a-duyet", "Mức Chờ người duyệt"],
    ["inc-a-p2", "Mức P2"],
    ["inc-a-p3", "Mức P3"],
  ]) {
    await expect(option(id)).toHaveAccessibleName(new RegExp(`${level},`));
  }
  await expect(page.getByRole("option").getByRole("button")).toHaveCount(0);

  // Bản đồ: nhãn chữ P1 vẽ ở mọi mức phóng to (không có ngưỡng), và chú giải gọi tên cả bốn mức.
  const tag = await page.waitForFunction(() => {
    const m = (window as unknown as { __cuunanMap?: { getLayer(id: string): { minzoom?: number; maxzoom?: number } | undefined } }).__cuunanMap;
    const layer = m?.getLayer("inc-p1-tag");
    return layer ? { min: layer.minzoom ?? 0, max: layer.maxzoom ?? 24 } : null;
  });
  const range = (await tag.jsonValue())!;
  expect(range.min).toBe(0);
  expect(range.max).toBeGreaterThanOrEqual(22);
  await page.getByRole("button", { name: /Chú giải/ }).click();
  const legend = page.locator("#desk-legend");
  for (const name of [/P1 · /, /P2 · /, /P3 · /, /[Cc]hờ (người )?duyệt/]) await expect(legend.getByText(name).first()).toBeVisible();
});

test("kha nang tiep can: di het nut bang phim Tab, cho nao cung thay vien tieu diem", async ({ page, request }) => {
  test.setTimeout(150_000);
  const queue = await open(page, request, "dark");
  // Mọi thứ bấm được đang hiện của trang; nút của thư viện bản đồ và ô radio cùng nhóm (đi bằng mũi tên) không tính.
  const wanted = await page.evaluate(() => {
    const all = document.querySelectorAll<HTMLElement>("a[href], button, input, select, textarea, summary, [tabindex='0']");
    let n = 0;
    const names: string[] = [];
    for (const el of all) {
      if (el.tabIndex < 0 || (el as HTMLButtonElement).disabled || el.closest("[inert], .maplibregl-map .maplibregl-control-container, nextjs-portal")) continue;
      if (el instanceof HTMLInputElement && el.type === "radio") continue;
      if (!el.checkVisibility({ visibilityProperty: true })) continue;
      el.dataset.tabWant = String(n++);
      names.push((el.getAttribute("aria-label") ?? el.innerText ?? el.tagName).trim().slice(0, 40));
    }
    (document.activeElement as HTMLElement | null)?.blur();
    return names;
  });
  expect(wanted.length).toBeGreaterThan(15);

  const reached = new Set<number>();
  const faint: string[] = [];
  let listFocused = false;
  for (let i = 0; i < wanted.length * 2 && reached.size < wanted.length; i++) {
    await page.keyboard.press("Tab");
    const got = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null;
      if (!el || el === document.body) return null;
      const s = getComputedStyle(el);
      return {
        want: el.dataset.tabWant,
        list: el.getAttribute("role") === "listbox",
        name: (el.getAttribute("aria-label") ?? el.innerText ?? el.tagName).trim().slice(0, 40),
        ring: (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) >= 2) || s.boxShadow !== "none",
      };
    });
    if (!got?.want) continue;
    reached.add(Number(got.want));
    listFocused ||= got.list;
    if (!got.ring) faint.push(got.name);
  }
  expect(wanted.filter((_, i) => !reached.has(i)), "Nút không tới được bằng phím Tab").toEqual([]);
  expect(faint, "Nút không có viền tiêu điểm").toEqual([]);
  expect(listFocused, "Hàng đợi tới được bằng phím Tab").toBe(true);

  // Ở hàng đợi, mũi tên đổi lựa chọn và trình đọc màn hình biết đang ở dòng nào.
  await queue.focus();
  await page.keyboard.press("ArrowDown");
  await expect(queue).toHaveAttribute("aria-activedescendant", "q-inc-a-qua-han");
  await expect(page.locator("#q-inc-a-qua-han")).toHaveAttribute("aria-selected", "true");
});
