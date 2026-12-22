// Nhãn trung thực dùng chung (F41 T050; contracts/shared-components.md mục 1): chữ hiển thị, nhãn trợ năng
// và `data-design-component` cho bộ kiểm hình thức, chế độ tương phản cưỡng bức. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";

// `register-ts.mjs` chỉ đọc `.ts`; `labels.tsx` là JSX nên mượn `typescript` để dịch, cùng cách với `test/needs-review.test.mjs`.
const require = createRequire(import.meta.url);
const ts = require("typescript");
const SRC = new URL("../src/", import.meta.url).href;
const hasFile = (url) => {
  try {
    readFileSync(fileURLToPath(url));
    return true;
  } catch {
    return false;
  }
};
registerHooks({
  resolve(specifier, context, nextResolve) {
    let base = null;
    if (specifier.startsWith("@/")) base = new URL(specifier.slice(2), SRC).href;
    else if (
      (specifier.startsWith("./") || specifier.startsWith("../")) &&
      context.parentURL?.startsWith("file:") &&
      context.parentURL.includes("/src/")
    ) {
      base = new URL(specifier, context.parentURL).href;
    }
    if (base) {
      for (const cand of [base, `${base}.ts`, `${base}.tsx`, `${base}/index.ts`, `${base}/index.tsx`]) {
        if (hasFile(cand)) {
          return { url: cand, format: cand.endsWith(".tsx") ? "module" : "module-typescript", shortCircuit: true };
        }
      }
    }
    return nextResolve(specifier, context);
  },
  load(url, context, nextLoad) {
    if (url.endsWith(".tsx")) {
      const file = fileURLToPath(url);
      const out = ts.transpileModule(readFileSync(file, "utf8"), {
        fileName: file,
        compilerOptions: {
          jsx: ts.JsxEmit.ReactJSX,
          module: ts.ModuleKind.ESNext,
          target: ts.ScriptTarget.ES2022,
          verbatimModuleSyntax: true,
        },
      });
      return { format: "module", source: out.outputText, shortCircuit: true };
    }
    return nextLoad(url, context);
  },
});

const React = (await import("react")).default;
const { renderToStaticMarkup } = await import("react-dom/server");
const { TooltipProvider } = await import("@/components/ui/tooltip");
const { SourceLabel, ModeBadge, SimulatedLabel, TargetLabel } = await import("@/components/design/labels");

const render = (element) => renderToStaticMarkup(React.createElement(TooltipProvider, null, element));

describe("nhãn trung thực dùng chung (F41 T050)", () => {
  test("SourceLabel mang data-design-component và tên trợ năng tiếng Việt", () => {
    for (const source of ["live", "cached", "rules"]) {
      const html = render(React.createElement(SourceLabel, { source }));
      assert.match(html, /data-design-component="source"/, `${source} thiếu data-design-component`);
      assert.match(html, new RegExp(`aria-label="Nguồn kết quả: [^"]+"`), `${source} thiếu aria-label`);
    }
    assert.match(render(React.createElement(SourceLabel, { source: "rules" })), />rules</);
  });

  test("ModeBadge giữ chữ đang dùng trên dải trạng thái, không đổi sang mã chữ hoa", () => {
    const online = render(React.createElement(ModeBadge, { mode: "ONLINE" }));
    assert.match(online, /data-design-component="mode"/);
    assert.match(online, />Trực tuyến</);
    assert.doesNotMatch(online, />ONLINE</);
    assert.match(render(React.createElement(ModeBadge, { mode: "DEGRADED" })), /Suy giảm/);
    assert.match(render(React.createElement(ModeBadge, { mode: "OFFLINE" })), /Offline/);
  });

  test("ModeBadge tách trạng thái kết nối khỏi chế độ", () => {
    const html = render(React.createElement(ModeBadge, { mode: "ONLINE", connection: "lost" }));
    assert.match(html, /Mất kết nối/);
    assert.doesNotMatch(html, /Trực tuyến/);
  });

  test("ModeBadge đặt chữ phụ trong ngoặc cạnh chữ chế độ", () => {
    const html = render(React.createElement(ModeBadge, { mode: "ONLINE", note: "không có mô hình đám mây" }));
    assert.match(html, /Trực tuyến/);
    assert.match(html, /\(không có mô hình đám mây\)/);
  });

  test("SimulatedLabel và TargetLabel mang nhãn dùng chung, chữ mặc định đúng", () => {
    const simulated = render(React.createElement(SimulatedLabel));
    assert.match(simulated, /data-design-component="simulated"/);
    assert.match(simulated, /mô phỏng/);
    const target = render(React.createElement(TargetLabel));
    assert.match(target, /data-design-component="target"/);
    assert.match(target, /mục tiêu/);
  });
});
