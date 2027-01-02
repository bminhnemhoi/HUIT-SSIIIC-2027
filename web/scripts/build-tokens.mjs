// Dựng CSS và TypeScript từ tokens.json. Chỉ dùng thư viện chuẩn của Node.
// `node scripts/build-tokens.mjs` ghi hai tệp; thêm `--check` để so mà không ghi;
// `--root <thư mục>` đổi gốc (mặc định là thư mục web này).
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const DEFAULT_ROOT = resolve(here, "..");

const SOURCE = join("src", "design", "tokens.json");
const CSS_OUT = join("src", "app", "tokens.css");
const TS_OUT = join("src", "design", "tokens.ts");
const FILE = "tokens.json: ";
const TS_USAGES = new Set(["map", "sandbox", "atlas"]);

/** $type hợp lệ theo data-model.md mục 2.1. */
export const ALLOWED_TYPES = new Set([
  "color",
  "dimension",
  "duration",
  "cubicBezier",
  "fontFamily",
  "fontWeight",
  "number",
  "shadow",
]);

/** Một nút là token khi có $value dạng chuỗi. */
function isToken(node) {
  return node !== null && typeof node === "object" && !Array.isArray(node) && typeof node.$value === "string";
}

/** Duyệt cây token theo thứ tự khóa, gọi visit(token, đường dẫn). */
function walkTokens(node, path, visit) {
  if (isToken(node)) {
    visit(node, path);
    return;
  }
  for (const [key, value] of Object.entries(node)) {
    if (key.startsWith("$")) continue;
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      walkTokens(value, [...path, key], visit);
    }
  }
}

/** Danh sách [tên lá, token] của một chủ đề, theo thứ tự trong tệp gốc; bỏ các tên trong `skip`. */
function themeEntries(theme, skip) {
  const out = [];
  walkTokens(theme ?? {}, [], (token, path) => {
    const name = path[path.length - 1];
    if (!skip.has(name)) out.push([name, token]);
  });
  return out;
}

/**
 * Token đã có giá trị, đã được đo và nằm trong DESIGN.md nhưng chưa màn nào dùng qua CSS: `"css": false` ở nhánh `light`
 * hoặc `base` giữ chúng ngoài tokens.css. Nối vào giao diện thì bỏ cờ rồi chạy `pnpm tokens`.
 */
function notInCss(tokens) {
  const names = new Set();
  for (const branch of [tokens.light, tokens.base]) {
    walkTokens(branch ?? {}, [], (token, path) => {
      if (token.$extensions?.cuunan?.css === false) names.add(path[path.length - 1]);
    });
  }
  return names;
}

/** Kiểm cấu trúc tokens.json, trả mảng chuỗi lỗi (rỗng là hợp lệ). */
export function validate(tokens) {
  const errors = [];
  const themes = tokens?.$themes;
  if (!Array.isArray(themes) || themes.length === 0) {
    return [`${FILE}$themes: thiếu danh sách chủ đề`];
  }
  if (themes.includes("base")) {
    errors.push(`${FILE}$themes: "base" là nhánh chung, không phải chủ đề`);
  }

  const perTheme = new Map();
  for (const theme of themes) {
    const map = new Map();
    walkTokens(tokens[theme] ?? {}, [], (token, path) => map.set(path.join("."), token));
    perTheme.set(theme, map);
  }

  const paths = new Set();
  for (const map of perTheme.values()) {
    for (const path of map.keys()) paths.add(path);
  }
  for (const path of paths) {
    for (const theme of themes) {
      if (!perTheme.get(theme).has(path)) {
        errors.push(`${FILE}${path}: thiếu giá trị "${theme}"`);
      }
    }
  }

  // Nhánh `base`: token không theo chủ đề (cỡ chữ, khoảng cách, bo góc, chuyển động).
  const base = new Map();
  walkTokens(tokens.base ?? {}, [], (token, path) => base.set(path.join("."), token));

  // `requireNote`: nhánh khai một lần nên phải có $description và usage không rỗng.
  const branches = [
    ...themes.map((theme) => [theme, perTheme.get(theme), theme === "light"]),
    ["base", base, true],
  ];

  const leaves = new Map();
  for (const [, map, requireNote] of branches) {
    for (const [path, token] of map) {
      const where = `${FILE}${path}: `;
      const cuunan = token.$extensions?.cuunan ?? {};
      const decision = cuunan.decision;

      if (!token.$type) {
        errors.push(`${where}thiếu "$type"`);
      } else if (!ALLOWED_TYPES.has(token.$type)) {
        errors.push(`${where}"$type" không hợp lệ: ${token.$type} (cho phép: ${[...ALLOWED_TYPES].join(", ")})`);
      }
      if (!token.$value) errors.push(`${where}thiếu "$value"`);
      if (!decision) {
        errors.push(`${where}thiếu "decision"`);
      } else if (String(decision).startsWith("N-")) {
        errors.push(`${where}"decision" trỏ tới ${decision} (mục Chưa chốt)`);
      }
      if (token.$value && String(token.$value).startsWith("oklch(") && !cuunan.fallback) {
        errors.push(`${where}"$value" là oklch nhưng thiếu "$extensions.cuunan.fallback"`);
      }
      if (requireNote) {
        if (!token.$description) errors.push(`${where}thiếu "$description"`);
        if (!Array.isArray(cuunan.usage)) {
          errors.push(`${where}thiếu "usage"`);
        } else if (cuunan.usage.length === 0) {
          errors.push(`${where}"usage" rỗng`);
        }
      }

      const leaf = path.split(".").pop();
      if (!leaves.has(leaf)) leaves.set(leaf, new Set());
      leaves.get(leaf).add(path);
    }
  }
  for (const [leaf, set] of leaves) {
    if (set.size > 1) errors.push(`${FILE}${leaf}: trùng tên lá (${[...set].join(", ")})`);
  }
  return errors;
}

/** Hai dòng khai báo cho một token; màu oklch ghi fallback trước. */
function declaration(name, token, indent = "  ") {
  const value = token.$value;
  if (value.startsWith("oklch(")) {
    const fallback = token.$extensions?.cuunan?.fallback;
    return [`${indent}--${name}: ${fallback};`, `${indent}--${name}: ${value};`];
  }
  return [`${indent}--${name}: ${value};`];
}

/** Sinh nội dung tokens.css: :root tối, khối sáng, rồi khối tự động theo máy. */
export function buildCss(tokens) {
  const lines = ["/* Tệp sinh tự động từ tokens.json, không sửa tay. */", ""];
  const skip = notInCss(tokens);

  lines.push(":root {");
  for (const [name, token] of themeEntries(tokens.dark, skip)) lines.push(...declaration(name, token));
  // Nhánh base không theo chủ đề: ghi một lần, không lặp lại ở khối sáng.
  for (const [name, token] of themeEntries(tokens.base, skip)) lines.push(...declaration(name, token));
  lines.push("}", "");

  lines.push(':root[data-theme="light"],', ".theme-light {");
  for (const [name, token] of themeEntries(tokens.light, skip)) lines.push(...declaration(name, token));
  lines.push("}", "");

  lines.push("@media (prefers-color-scheme: light) {", "  .theme-auto {");
  for (const [name, token] of themeEntries(tokens.light, skip)) {
    lines.push(...declaration(name, token, "    "));
  }
  lines.push("  }", "}", "");

  return lines.join("\n") + "\n";
}

/** Sinh nội dung tokens.ts: chỉ token dùng cho bản đồ, giá trị #rrggbb. */
export function buildTs(tokens) {
  // `usage` chỉ khai ở nhánh light; chủ đề khác đọc lại theo cùng đường dẫn.
  const usages = new Map();
  walkTokens(tokens.light ?? {}, [], (token, path) => {
    usages.set(path.join("."), token.$extensions?.cuunan?.usage ?? []);
  });

  const lines = ["// Tệp sinh tự động từ tokens.json, không sửa tay.", "", "export const TOKENS = {"];
  for (const theme of tokens.$themes) {
    lines.push(`  ${JSON.stringify(theme)}: {`);
    const entries = [];
    walkTokens(tokens[theme] ?? {}, [], (token, path) => {
      entries.push([path.join("."), path[path.length - 1], token]);
    });
    for (const [path, name, token] of entries) {
      const usage = token.$extensions?.cuunan?.usage ?? usages.get(path) ?? [];
      if (!Array.isArray(usage) || !usage.some((item) => TS_USAGES.has(item))) continue;
      const value = token.$value.startsWith("oklch(")
        ? token.$extensions?.cuunan?.fallback
        : token.$value;
      lines.push(`    ${JSON.stringify(name)}: ${JSON.stringify(value)},`);
    }
    lines.push("  },");
  }
  lines.push("} as const;", "");
  return lines.join("\n") + "\n";
}

function main(argv) {
  const args = argv.slice(2);
  const check = args.includes("--check");
  const rootIndex = args.indexOf("--root");
  const root = rootIndex >= 0 ? resolve(args[rootIndex + 1]) : DEFAULT_ROOT;

  let tokens;
  try {
    tokens = JSON.parse(readFileSync(join(root, SOURCE), "utf8"));
  } catch (error) {
    console.error(`${FILE}không đọc được (${error.message})`);
    process.exit(1);
  }

  const errors = validate(tokens);
  if (errors.length > 0) {
    for (const error of errors) console.error(error);
    process.exit(1);
  }

  const css = buildCss(tokens);
  const ts = buildTs(tokens);

  if (check) {
    const stale = [];
    for (const [file, expected] of [[CSS_OUT, css], [TS_OUT, ts]]) {
      let actual = null;
      try {
        actual = readFileSync(join(root, file), "utf8");
      } catch {
        actual = null;
      }
      if (actual === null || actual.replace(/\r\n/g, "\n") !== expected) stale.push(file);
    }
    if (stale.length > 0) {
      for (const file of stale) console.error(`${file} khác với tokens.json`);
      process.exit(1);
    }
    return;
  }

  mkdirSync(join(root, dirname(CSS_OUT)), { recursive: true });
  mkdirSync(join(root, dirname(TS_OUT)), { recursive: true });
  writeFileSync(join(root, CSS_OUT), css);
  writeFileSync(join(root, TS_OUT), ts);
  console.log(`[tokens] đã ghi ${CSS_OUT} và ${TS_OUT}`);
}

const entry = process.argv[1] ? resolve(process.argv[1]) : "";
if (entry === fileURLToPath(import.meta.url)) main(process.argv);
