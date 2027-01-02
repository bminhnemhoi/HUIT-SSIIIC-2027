import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

import { blockExternal, postMessage } from "./helpers";

/**
 * Cờ nhật ký ở dải trạng thái (F02 T056, AC-F02-05). Chuỗi băm lỗi không dựng được qua API thật (nhật ký chỉ ghi thêm),
 * nên ca này sửa đúng một trường `ledger_valid` trong phản hồi `/health`, phần còn lại giữ nguyên của máy chủ.
 */
for (const valid of [true, false]) {
  test(valid ? "chuoi hop le thi hien so ban ghi" : "chuoi loi thi bao loi va chi sang Bao cao", async ({ page }) => {
    const external = await blockExternal(page);
    await page.route("**/health", async (route) => {
      const res = await route.fetch();
      const body = (await res.json()) as Record<string, unknown>;
      await route.fulfill({ response: res, json: { ...body, ledger_entries: 57, ledger_valid: valid } });
    });
    await page.goto("/bao-cao");
    const bar = page.getByLabel("Trạng thái hệ thống");
    const flag = bar.getByLabel(valid ? "Nhật ký hợp lệ" : "Nhật ký lỗi");
    await expect(flag).toBeVisible();
    await expect(bar.getByLabel(valid ? "Nhật ký lỗi" : "Nhật ký hợp lệ")).toHaveCount(0);
    await expect(bar.getByText("57", { exact: true })).toBeVisible();
    await flag.hover();
    await expect(page.getByRole("tooltip")).toContainText(
      valid ? "Nhật ký quyết định hợp lệ, 57 bản ghi" : "Chuỗi băm của nhật ký bị lỗi. Xem chi tiết ở Báo cáo.",
    );
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
    await page.unrouteAll({ behavior: "ignoreErrors" }); // lượt hỏi cuối có thể còn dở khi ca đã xong
  });
}

/**
 * Xuất nhật ký (F02 T034, T037): tệp tải về mang đúng đầu chuỗi đang hiện, nút chỉ có với vai được xuất. Chạy được với cả
 * máy chủ giả lẫn máy chủ thật; ở máy chủ thật, đầu chuỗi là băm SHA-256 thật của nhật ký.
 */
test("xuat nhat ky: dau chuoi trong tep trung dau chuoi dang hien", async ({ page, context, request }) => {
  await postMessage(request, { text: "Nước lên tới mái, 3 người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh, cứu với", channel: "web" });
  const external = await blockExternal(page);
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  await page.goto("/bao-cao");
  await expect(page.getByText(/^Đầu chuỗi sau \d+ bản ghi/), "Đầu chuỗi có sẵn khi mở màn, chưa cần bấm").toBeVisible();
  await page.getByRole("button", { name: "Kiểm tra chuỗi" }).click();
  await expect(page.getByText(/Chuỗi hợp lệ, \d+ dòng/)).toBeVisible();
  const shown = await page.getByText(/^Đầu chuỗi sau \d+ bản ghi/).innerText();
  const head = /[0-9a-f]{64}/.exec(shown)?.[0];
  expect(head, "Đầu chuỗi phải hiện đủ 64 ký tự").toBeTruthy();
  await page.getByRole("button", { name: /^Sao chép: đầu chuỗi sau/ }).click();
  await expect(page.getByRole("button", { name: /^Sao chép: đầu chuỗi sau/ })).toHaveText("Đã chép");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(head);

  const waiting = page.waitForEvent("download");
  await page.getByRole("button", { name: "Xuất nhật ký" }).click();
  const file = await waiting;
  expect(file.suggestedFilename()).toBe(`nhat-ky-${head!.slice(0, 12)}.jsonl`);
  const lines = readFileSync(await file.path(), "utf8").trimEnd().split("\n").map((l) => JSON.parse(l) as Record<string, unknown>);
  expect(lines[0]).toMatchObject({ kind: "summary", head, entries: lines.length - 1 });
  expect(JSON.stringify(lines), "Tệp nội bộ không mang số điện thoại").not.toMatch(/\b0\d{9}\b/);

  const said = page.getByRole("status").filter({ hasText: "Đã xuất" });
  await expect(said).toContainText(head!);
  await expect(said).toContainText("khớp");
  await expect(page.getByRole("list").filter({ hasText: "Xuất nhật ký" }).first(), "Lần xuất cũng vào nhật ký").toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("vai khong duoc xuat thi khong thay nut, van thay dau chuoi", async ({ page }) => {
  for (const role of ["truc_xa", "doi_truong"]) {
    await page.addInitScript((r) => localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: r, actorId: "e2e" })), role);
    await page.goto("/bao-cao");
    await expect(page.getByText(/^Đầu chuỗi sau \d+ bản ghi/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Xuất nhật ký" }), role).toHaveCount(0);
  }
});

test("chuoi dut thi khong co tep nao va noi ro ly do", async ({ page }) => {
  await page.addInitScript(() =>
    localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })),
  );
  await page.route("**/api/ledger/export**", (route) =>
    route.fulfill({ status: 409, json: { detail: "Chuỗi nhật ký đứt ở bản ghi 12 nên không xuất" }, headers: { "Access-Control-Allow-Origin": "*" } }),
  );
  let downloads = 0;
  page.on("download", () => (downloads += 1));
  await page.goto("/bao-cao");
  await page.getByRole("button", { name: "Xuất nhật ký" }).click();
  const alert = page.getByRole("alert").filter({ hasText: "chưa xuất tệp nào" });
  await expect(alert).toContainText("đứt ở bản ghi 12");
  expect(downloads).toBe(0);
});

test("chua co du lieu suc khoe thi khong noi nhat ky hop le", async ({ page }) => {
  // Bàn trực mở lúc máy chủ chưa trả lời: chưa kiểm chuỗi băm thì không được đọc là hợp lệ.
  await page.route("**/health", (route) => route.fulfill({ status: 503, json: { detail: "chưa sẵn sàng" } }));
  await page.goto("/bao-cao");
  const bar = page.getByLabel("Trạng thái hệ thống");
  await expect(bar.getByLabel("Chưa kiểm tra được nhật ký")).toBeVisible();
  await expect(bar.getByLabel("Nhật ký hợp lệ")).toHaveCount(0);
  await page.unrouteAll({ behavior: "ignoreErrors" });
});
