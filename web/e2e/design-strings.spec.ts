import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import fixture from "./fixtures/long-strings.json";

/**
 * F41 T059 — chuỗi tiếng Việt dài trên các màn thật: không tràn khung ngang, không cắt dấu theo chiều dọc,
 * phóng to 200% vẫn xuống dòng, trang công khai dùng được ở 320 điểm ảnh.
 *
 * Chuỗi trong `fixtures/long-strings.json` là TỔNG HỢP (tên xã, địa chỉ, tên đội) và có các dấu chồng Ặ, Ẫ, Ỷ, Ỗ.
 * Dữ liệu vào sản phẩm qua `POST /api/messages` trên máy chủ thật, như các ca e2e khác.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const STRINGS = fixture.strings as { kind: string; text: string }[];
const LONGEST = STRINGS.reduce((a, b) => (b.text.length > a.text.length ? b : a));
const TEXT_LABEL = "Bạn ở đâu, chuyện gì đang xảy ra?";

interface Violation {
  page: string;
  width: number;
  kind: "horizontal" | "vertical" | "page-horizontal" | "table";
  selector: string;
  text: string;
  detail: string;
}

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

async function postMessage(request: APIRequestContext, text: string) {
  const res = await request.post(`${API}/api/messages`, { data: { text } });
  expect(res.status(), `POST /api/messages: ${await res.text()}`).toBe(201);
  return (await res.json()) as { incident_id: string; merged: boolean };
}

/**
 * Quét mọi phần tử có chữ trực tiếp: tràn ngang khi `scrollWidth > clientWidth + 1`, cắt dọc khi có
 * overflow ẩn/ellipsis mà `scrollHeight > clientHeight + 1`. Bỏ phần tử nằm trong vùng cuộn ngang (bảng dữ liệu
 * có cuộn) và phần tử không hiện.
 */
function scan(page: Page, label: string, width: number): Promise<Violation[]> {
  return page.evaluate(
    ({ label, width }) => {
      const out: Violation[] = [];
      const selectorOf = (el: Element) => {
        const tag = el.tagName.toLowerCase();
        const id = el.id ? `#${el.id}` : "";
        const cls = Array.from(el.classList)
          .slice(0, 3)
          .map((c) => `.${c}`)
          .join("");
        return `${tag}${id}${cls}`;
      };
      const visible = (el: Element) => {
        const cs = getComputedStyle(el);
        if (cs.display === "none" || cs.visibility === "hidden" || cs.opacity === "0") return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
      };
      const inHorizontalScroller = (el: Element) => {
        for (let p = el.parentElement; p; p = p.parentElement) {
          const cs = getComputedStyle(p);
          if (cs.overflowX === "auto" || cs.overflowX === "scroll") return true;
        }
        return false;
      };
      const skips = "svg, canvas, script, style, noscript, textarea, input, select, option, .sr-only";

      for (const el of Array.from(document.querySelectorAll("body *"))) {
        if (el.closest(skips)) continue;
        if (el.getAttribute("aria-hidden") === "true") continue;
        if (!visible(el)) continue;
        // Chữ chỉ cho trình đọc màn hình bị cắt còn 1 điểm ảnh là cố ý, không phải tràn khung.
        if (el.clientWidth <= 4 || el.clientHeight <= 4) continue;
        const ownText = Array.from(el.childNodes)
          .filter((n) => n.nodeType === Node.TEXT_NODE)
          .map((n) => (n.textContent ?? "").trim())
          .filter(Boolean)
          .join(" ");
        if (!ownText) continue;
        if (el.clientWidth <= 0 || el.clientHeight <= 0) continue;
        if (inHorizontalScroller(el)) continue;

        if (el.scrollWidth > el.clientWidth + 1) {
          out.push({
            page: label,
            width,
            kind: "horizontal",
            selector: selectorOf(el),
            text: ownText.slice(0, 120),
            detail: `scrollWidth ${el.scrollWidth} > clientWidth ${el.clientWidth}`,
          });
        }
        const cs = getComputedStyle(el);
        const clips = cs.overflowY === "hidden" || cs.overflow === "hidden" || cs.textOverflow === "ellipsis";
        if (clips && el.scrollHeight > el.clientHeight + 1) {
          out.push({
            page: label,
            width,
            kind: "vertical",
            selector: selectorOf(el),
            text: ownText.slice(0, 120),
            detail: `scrollHeight ${el.scrollHeight} > clientHeight ${el.clientHeight}`,
          });
        }
      }

      const doc = document.documentElement;
      if (doc.scrollWidth > doc.clientWidth + 1) {
        out.push({
          page: label,
          width,
          kind: "page-horizontal",
          selector: "html",
          text: "",
          detail: `documentElement.scrollWidth ${doc.scrollWidth} > clientWidth ${doc.clientWidth}`,
        });
      }
      return out;
    },
    { label, width },
  );
}

async function openRoute(page: Page, route: string) {
  const res = await page.goto(route);
  expect(res, `Không mở được ${route}`).not.toBeNull();
  expect(res!.status(), `${route} trả ${res!.status()}`).toBeLessThan(400);
  await expect(page.locator("main"), `${route} không có vùng nội dung`).toBeVisible();
}

/** Mở sự vụ đầu hàng đợi (phím J như smoke.spec.ts) để quét cả phiếu chi tiết. */
async function openFirstIncident(page: Page) {
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("j");
  await expect(page.getByRole("complementary", { name: /Phiếu sự vụ/ })).toBeVisible();
  const evidence = page.getByRole("tab", { name: /^Bằng chứng/ });
  if ((await evidence.count()) > 0) await evidence.click();
}

test("long vietnamese strings", async ({ page, request }, testInfo) => {
  const external = await blockExternal(page);

  // --- Dữ liệu TỔNG HỢP vào kho qua máy chủ thật: mỗi chuỗi dài kèm dấu hiệu tính mạng và một xã khác nhau ---
  for (const item of STRINGS) {
    await postMessage(request, `${item.text}. Nước lên tới mái, 3 người kẹt trên nóc nhà, cần cứu ngay.`);
  }

  const problems: Violation[] = [];
  const widths = [390, 768, 1440];
  for (const width of widths) {
    await page.setViewportSize({ width, height: 1000 });

    // S01 — cổng người dân: điền nguyên chuỗi dài nhất vào ô kể chuyện để chữ thật sự có trong DOM.
    await openRoute(page, "/gui-yeu-cau");
    await page.getByLabel(TEXT_LABEL).fill(LONGEST.text);
    problems.push(...(await scan(page, "/gui-yeu-cau", width)));

    // S05 — bàn trực: hàng đợi và phiếu sự vụ (tab Bằng chứng).
    await openRoute(page, "/");
    await openFirstIncident(page);
    problems.push(...(await scan(page, "/", width)));

    // S07 — điều động.
    await openRoute(page, "/dieu-dong");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    problems.push(...(await scan(page, "/dieu-dong", width)));

    // S09 — báo cáo và nhật ký.
    await openRoute(page, "/bao-cao");
    await expect(page.getByRole("heading", { name: /Báo cáo nhanh/ })).toBeVisible();
    problems.push(...(await scan(page, "/bao-cao", width)));
  }

  // Phóng to 200% (khung nhìn 720 điểm ảnh, bằng 1440 chia 2): bảng bằng chứng phải xuống dòng.
  await page.setViewportSize({ width: 720, height: 1000 });
  await openRoute(page, "/");
  await openFirstIncident(page);
  // Bảng điểm nằm ở tab Lý do (quyết định 18/12/2026).
  await page.getByRole("tab", { name: "Lý do" }).click();
  const table = page.locator("table").filter({ has: page.getByRole("columnheader", { name: "Tiêu chí" }) }).first();
  if ((await table.count()) === 0) {
    problems.push({
      page: "/",
      width: 720,
      kind: "table",
      selector: "table",
      text: "",
      detail: "không thấy bảng bằng chứng/tiêu chí",
    });
  } else {
    const tableFit = await table.evaluate((el) => ({ scroll: el.scrollWidth, client: el.clientWidth }));
    if (tableFit.scroll > tableFit.client + 1) {
      problems.push({
        page: "/",
        width: 720,
        kind: "table",
        selector: "table",
        text: "",
        detail: `bảng không xuống dòng: scrollWidth ${tableFit.scroll} > clientWidth ${tableFit.client}`,
      });
    }
  }
  problems.push(...(await scan(page, "/", 720)));

  // Trang công khai dùng được ở 320 điểm ảnh, không cuộn ngang.
  await page.setViewportSize({ width: 320, height: 900 });
  await openRoute(page, "/gui-yeu-cau");
  await page.getByLabel(TEXT_LABEL).fill(LONGEST.text);
  const docWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  if (docWidth > 320) {
    problems.push({
      page: "/gui-yeu-cau",
      width: 320,
      kind: "page-horizontal",
      selector: "html",
      text: "",
      detail: `documentElement.scrollWidth ${docWidth} > 320`,
    });
  }

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);

  console.log(`[F41 T059] ${problems.length} vi phạm:\n${JSON.stringify(problems, null, 2)}`);
  await testInfo.attach("chuoi-dai-vi-pham.json", {
    body: JSON.stringify(problems, null, 2),
    contentType: "application/json",
  });

  if (problems.length > 0) {
    test.fail(true, "chờ F41 T063: chữ tiếng Việt dài");
    expect(problems, `Vi phạm chữ dài: ${JSON.stringify(problems)}`).toEqual([]);
  }
});
