import { test } from "@playwright/test";
test("dbl", async ({ page, request }) => {
  await request.post("http://127.0.0.1:8100/__mock/reset");
  const t0 = Date.now();
  page.on("request", (r) => { if (r.url().includes("/api/replay/")) console.log(Date.now() - t0, "REQ", r.method(), r.url(), r.isNavigationRequest(), r.serviceWorker() ? "sw" : "", r.redirectedFrom()?.url() ?? ""); });
  page.on("response", (r) => { if (r.url().includes("/api/replay/")) console.log(Date.now() - t0, "RES", r.status(), r.request().method(), r.url()); });
  page.on("requestfailed", (r) => { if (r.url().includes("/api/replay/")) console.log(Date.now() - t0, "FAIL", r.method(), r.failure()?.errorText); });
  await page.addInitScript(() => localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ role: "chi_huy", actorId: "e2e-chi-huy" })));
  await page.goto("/dien-tap");
  await page.getByLabel("Tốc độ tùy chọn").fill("60");
  await page.getByRole("button", { name: "Bắt đầu phát" }).click();
  await page.waitForTimeout(3000);
});
