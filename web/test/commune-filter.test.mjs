// Lọc nhiều xã cho hàng đợi (F12 T042, AC-F12-17): `applyFilters` trong `queue.tsx` chỉ giữ sự vụ của các xã đã
// chọn, luôn giữ sự vụ chưa gán xã, và so tên không phân biệt dấu hay hoa thường. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";

// `register-ts.mjs` chỉ đọc `.ts` (Node không đọc được JSX). `queue.tsx` cần nạp được ở đây nên mượn `typescript`
// (đã có trong devDependencies) để dịch JSX sang JS; không thêm phụ thuộc nào.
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

const { DEFAULT_FILTERS, applyFilters, byCommunes } = await import("@/components/console/queue");

let seq = 0;
function incident(commune, over = {}) {
  seq += 1;
  return {
    incident_id: `inc-loc-${seq}`,
    ticket_code: `LOC${seq}`,
    state: "TRIAGED",
    priority: "P2",
    location: { commune, old_admin: null, province: "Đắk Lắk" },
    ...over,
  };
}

const rows = [
  incident("Hòa Thịnh"),
  incident("Hòa Mỹ"),
  incident("Sơn Thành"),
  incident(null), // chưa gán xã (chỉ có tọa độ)
  incident(""), // chưa gán xã, dạng chuỗi rỗng
];

const ids = (list) => list.map((r) => r.location.commune);
const withCommunes = (communes) => ({ ...DEFAULT_FILTERS, communes });

describe("applyFilters — lọc nhiều xã (F12 AC-F12-17)", () => {
  test("chọn hai xã thì chỉ giữ sự vụ của hai xã đó (cộng sự vụ chưa gán xã)", () => {
    const out = applyFilters(rows, withCommunes(["Xã Hòa Mỹ", "Xã Sơn Thành"]));
    assert.deepEqual(ids(out), ["Hòa Mỹ", "Sơn Thành", null, ""]);
  });

  test("sự vụ chưa gán xã luôn còn, không bị bộ lọc ẩn", () => {
    const out = applyFilters(rows, withCommunes(["Xã Hòa Mỹ"]));
    assert.deepEqual(ids(out), ["Hòa Mỹ", null, ""]);
  });

  test("không chọn xã nào thì như cũ: giữ mọi sự vụ đang mở", () => {
    assert.deepEqual(applyFilters(rows, DEFAULT_FILTERS), rows);
    assert.deepEqual(applyFilters(rows, withCommunes([])), rows);
  });

  test("tên khác dấu và hoa thường vẫn khớp; có hay không tiền tố 'Xã' đều khớp", () => {
    const out = applyFilters(rows, withCommunes(["xa hoa my", "XÃ HÒA THỊNH"]));
    assert.deepEqual(ids(out), ["Hòa Thịnh", "Hòa Mỹ", null, ""]);
    // Sự vụ ghi tên đầy đủ "Xã Hòa Mỹ" cũng khớp lựa chọn tên ngắn.
    const full = [incident("Xã Hòa Mỹ"), incident("Hòa Mỹ"), incident("Hòa Thịnh")];
    assert.deepEqual(
      applyFilters(full, withCommunes(["Hòa Mỹ"])).map((r) => r.location.commune),
      ["Xã Hòa Mỹ", "Hòa Mỹ"],
    );
  });

  test("lọc xã vẫn đi cùng các bộ lọc khác (mức ưu tiên, nhóm trạng thái)", () => {
    const mixed = [
      incident("Hòa Mỹ", { priority: "P1" }),
      incident("Hòa Mỹ", { priority: "P3" }),
      incident("Hòa Mỹ", { state: "RESOLVED" }),
      incident("Hòa Thịnh", { priority: "P1" }),
    ];
    const out = applyFilters(mixed, { ...withCommunes(["Xã Hòa Mỹ"]), priorities: ["P1"] });
    assert.equal(out.length, 1);
    assert.equal(out[0].priority, "P1");
    assert.equal(out[0].location.commune, "Hòa Mỹ");
  });

  test("byCommunes dùng chung với applyFilters: chỉ lọc xã, giữ sự vụ chưa gán xã, không chọn xã thì trả mảng cũ", () => {
    assert.deepEqual(ids(byCommunes(rows, ["Xã Hòa Mỹ", "Xã Sơn Thành"])), ["Hòa Mỹ", "Sơn Thành", null, ""]);
    assert.deepEqual(ids(byCommunes(rows, ["xa hoa thinh"])), ["Hòa Thịnh", null, ""]);
    assert.equal(byCommunes(rows, []), rows);
    // Bản đồ dùng byCommunes nên cũng khớp đúng tập hàng đợi sau bộ lọc xã, kể cả tên đầy đủ và tên ngắn.
    const full = [incident("Xã Hòa Mỹ"), incident("Hòa Mỹ"), incident("Hòa Thịnh")];
    assert.deepEqual(
      byCommunes(full, ["Hòa Mỹ"]).map((r) => r.location.commune),
      ["Xã Hòa Mỹ", "Hòa Mỹ"],
    );
    assert.deepEqual(
      byCommunes(full, ["Hòa Mỹ"]).map((r) => r.incident_id),
      applyFilters(full, withCommunes(["Hòa Mỹ"])).map((r) => r.incident_id),
    );
  });
});
