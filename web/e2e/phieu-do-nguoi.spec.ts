import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { expect, test, type Page } from "@playwright/test";

// F24 T032 (AC-F24-19): trang ghi phiếu của buổi đo người làm tay. Trang mở từ tệp trên máy, không cần máy chủ nào.
const TEMPLATE = path.join(__dirname, "../../eval/human-baseline/phieu-do.html");
const tin = (id: string, text: string) => ({ id, gio: "19/11 18:00", kenh: "zalo", nguoi_gui: "người thân", tin: text });
const DATA = {
  set: "T-GIA",
  seed: 1,
  items: [tin("T-1", "Nước lên mái, 3 người ở thôn 2"), tin("T-2", "Xin thêm nước uống </script>"), tin("T-3", "Nhà thôn 2 lúc nãy đã có người tới")],
  practice: [tin("TH-1", "Tin làm thử")],
  communes: [["22276", "Xã Hòa Thịnh", "Tỉnh Đắk Lắk"], ["00004", "Phường Ba Đình", "Thành phố Hà Nội"]],
  guide_html: "<h2>Chọn mức</h2><p>Lời hướng dẫn</p>",
};

let url = "";
test.beforeEach(async ({ page }, info) => {
  const file = info.outputPath("phieu-do.html");
  writeFileSync(file, readFileSync(TEMPLATE, "utf8").replace("__DU_LIEU__", () => JSON.stringify(DATA).replaceAll("<", "\\u003c")));
  url = pathToFileURL(file).href;
  await page.clock.install({ time: new Date("2026-12-28T09:00:00+07:00") });
  await page.goto(url);
});

async function start(page: Page) {
  await page.getByLabel(/Mã bí danh/).fill("ng-01");
  await page.getByLabel("Tôi đã ký phiếu đồng ý tham gia").check();
  await page.getByRole("button", { name: "Bắt đầu 3 tin" }).click();
}
const commit = (page: Page) => page.getByRole("button", { name: "Chốt, sang tin sau" }).click();

test("Làm đủ phiếu: máy bấm giờ, trừ lúc nghỉ, và tệp tải về có đủ cột", async ({ page }) => {
  const outside: string[] = [];
  page.on("request", (r) => { if (!/^(file|blob|data):/.test(r.url())) outside.push(r.url()); });

  await start(page);
  await expect(page.getByText("Tin 1 trên 3")).toBeVisible();
  await page.keyboard.press("1");
  await page.getByLabel(/Xã, phường hiện nay/).fill("Xã Hòa Thịnh, Tỉnh Đắk Lắk");
  await page.clock.fastForward(20_000);
  await page.getByRole("button", { name: "Tạm nghỉ" }).click();
  await expect(page.getByText(DATA.items[0].tin)).toBeHidden(); // nghỉ thì không đọc tiếp được
  await page.clock.fastForward(600_000);
  await page.getByRole("button", { name: "Làm tiếp" }).click();
  await page.clock.fastForward(10_000);
  await commit(page);

  await expect(page.getByText("Tin 2 trên 3")).toBeVisible();
  await commit(page); // chưa điền gì
  await expect(page.getByRole("alert").filter({ hasText: "Còn thiếu" })).toHaveText("Còn thiếu: chọn mức khẩn; chọn xã hoặc đánh dấu không rõ xã.");
  await page.getByRole("radio", { name: /^P3/ }).check();
  await page.getByLabel(/Xã, phường hiện nay/).fill("Hòa Thịnh");
  await commit(page);
  await expect(page.getByRole("alert").filter({ hasText: "Còn thiếu" })).toHaveText("Còn thiếu: chọn xã trong danh sách gợi ý.");
  await page.getByLabel("Không rõ xã nào").check();
  await page.getByLabel(/Ghi chú/).fill('hỏi lại "số nhà", gấp');
  await commit(page);

  // Tin 3 cùng vụ với tin 1: lọc rồi chọn
  await page.getByRole("searchbox", { name: "Lọc các tin đã xử lý" }).fill("thôn 2");
  await expect(page.getByRole("radio", { name: /Xin thêm nước uống/ })).toHaveCount(0);
  await page.getByRole("radio", { name: /Tin 1 \(P1\)/ }).check();
  await page.getByRole("radio", { name: /^P2/ }).check();
  await page.getByLabel("Tin sai, tin cũ, hoặc việc đã xong").check();
  await page.getByLabel(/Xã, phường hiện nay/).fill("Phường Ba Đình, Thành phố Hà Nội");
  await commit(page);
  await expect(page.getByRole("heading", { name: "Đã xong, cảm ơn bạn" })).toBeVisible();

  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Tải phiếu" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toBe("NG-01.csv");
  const text = readFileSync(await download.path(), "utf8");
  expect(text.startsWith("\ufeff")).toBe(true);
  const [head, one, two, three] = text.slice(1).split("\r\n");
  expect(head).toBe("bi_danh,item_id,opened_at,closed_at,seconds,priority,commune_code,same_as,false_or_stale,note");
  const cells = one.split(",");
  expect(cells[2]).toMatch(/^2026-12-28T\d\d:\d\d:\d\d[+-]\d\d:\d\d$/);
  expect(Number(cells[4])).toBeGreaterThanOrEqual(30);
  expect(Number(cells[4])).toBeLessThan(60); // mười phút nghỉ không tính
  expect([cells[0], cells[1], ...cells.slice(5)]).toEqual(["NG-01", "T-1", "P1", "22276", "", "", ""]);
  expect(Number(two.split(",")[4])).toBeLessThan(20); // giây của tin trước không cộng dồn sang
  expect(two.split(",").slice(5).join(",")).toBe('P3,khong_ro,,,"hỏi lại ""số nhà"", gấp"');
  expect(three.split(",").slice(5)).toEqual(["P2", "00004", "T-1", "x", ""]);
  expect(outside).toEqual([]);
});

test("Tắt trang giữa chừng rồi mở lại thì làm tiếp đúng chỗ; dừng sớm vẫn tải được phiếu", async ({ page }) => {
  await start(page);
  await page.keyboard.press("2");
  await page.getByLabel("Không rõ xã nào").check();
  await commit(page);
  await page.clock.fastForward(15_000);
  await page.goto("about:blank");
  await page.goto(url);
  await start(page);
  await expect(page.getByText("Tin 2 trên 3")).toBeVisible();
  await page.getByRole("button", { name: "Dừng và tải phiếu" }).click();
  await expect(page.getByText("Đã xử lý 1 trên 3 tin")).toBeVisible();
  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Tải phiếu", exact: true }).click();
  const partial = await downloading;
  expect(partial.suggestedFilename()).toBe("NG-01-moi-1-tin.csv"); // không lẫn với phiếu đã làm đủ
  const lines = readFileSync(await partial.path(), "utf8").trimEnd().split("\r\n");
  expect(lines).toHaveLength(2);
  expect(lines[1]).toMatch(/^NG-01,T-1,/);
  await page.getByRole("button", { name: "Làm tiếp các tin còn lại" }).click();
  await expect(page.getByText("Tin 2 trên 3")).toBeVisible();
});

test("Không nhận tên thật, không cho bắt đầu khi chưa ký đồng ý; làm thử không để lại gì", async ({ page }) => {
  await page.getByLabel(/Mã bí danh/).fill("Nguyễn Văn A");
  await page.getByRole("button", { name: "Bắt đầu 3 tin" }).click();
  await expect(page.getByText("Mã bí danh có dạng NG-01. Không ghi tên thật.")).toBeVisible();
  await page.getByLabel(/Mã bí danh/).fill("NG-01");
  await page.getByRole("button", { name: "Bắt đầu 3 tin" }).click();
  await expect(page.getByText("Cần ký phiếu đồng ý trước khi bắt đầu.")).toBeVisible();

  await page.getByRole("button", { name: /Làm thử 1 tin/ }).click();
  await expect(page.getByText("Làm thử: tin 1 trên 1")).toBeVisible();
  await page.getByRole("radio", { name: /^P3/ }).check();
  await page.getByLabel("Không rõ xã nào").check();
  await commit(page);
  await expect(page.getByRole("heading", { name: "Xong phần làm thử" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Tải phiếu" })).toBeHidden();
  expect(await page.evaluate(() => localStorage.length)).toBe(0);
});
