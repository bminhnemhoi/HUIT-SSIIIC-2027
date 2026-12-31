import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement as h } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import { makeIncident } from "../e2e/fixtures/console.ts";
import { qk } from "@/lib/api/keys";

// register-ts.mjs nạp .ts. Chỉ mở rộng cho các thành phần .tsx được kết xuất trong kiểm thử này.
const src = new URL("../src/", import.meta.url);
const jsx = registerHooks({
  resolve(name, context, next) {
    const path = name.startsWith("@/") ? new URL(name.slice(2), src) :
      name.startsWith(".") && context.parentURL?.startsWith(src.href) ? new URL(name, context.parentURL) : null;
    if (path && existsSync(new URL(`${path}.tsx`))) {
      return { url: `${path}.tsx`, format: "module", shortCircuit: true };
    }
    return next(name, context);
  },
  load(url, context, next) {
    if (!url.endsWith(".tsx")) return next(url, context);
    const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
      compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
    });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const { IncidentDetailPanel } = await import("@/components/console/incident-detail");
const { TooltipProvider } = await import("@/components/ui/tooltip");
jsx.deregister();

function renderDetail(last_seen) {
  const client = new QueryClient();
  const id = "inc-battery";
  client.setQueryData([...qk.incident(id), "truc_xa", "truc-xa-demo"], {
    ...makeIncident(id, "PIN001"),
    criteria: {}, evidence: [], requests: [], ledger: [], override_reason: null, pending_review: false,
    last_seen,
  });
  const panel = h(IncidentDetailPanel, { id, part: null, pin: { active: false, pending: null } });
  return renderToStaticMarkup(h(QueryClientProvider, { client }, h(TooltipProvider, null, panel))).replace(/<[^>]*>/g, " ");
}

const battery = { at: "2026-12-29T23:08:00Z", battery_pct: 15, low_battery: true, source: "tra_loi_pin" };

test("F16 T048 · phiếu hiển thị giờ Việt Nam và cờ pin yếu kể cả khi pin cạn", () => {
  for (const battery_pct of [0, 15, 20]) {
    const text = renderDetail({ ...battery, battery_pct });
    assert.match(text, /Lần cuối thấy\s+06:08 30\/12/);
    assert.match(text, /Pin yếu/);
    assert.ok(text.includes(`${battery_pct}%`));
  }
});

test("F16 T048 · giữ giờ và lượng pin khi máy chủ đã gỡ cờ, không hiện dữ liệu khi chưa có tin", () => {
  const text = renderDetail({ ...battery, battery_pct: 65, low_battery: false });
  assert.match(text, /Lần cuối thấy/);
  assert.match(text, /65%/);
  assert.doesNotMatch(text, /Pin yếu/);
  for (const missing of [null, undefined]) {
    assert.doesNotMatch(renderDetail(missing), /Pin yếu|Lần cuối thấy/);
  }
});
