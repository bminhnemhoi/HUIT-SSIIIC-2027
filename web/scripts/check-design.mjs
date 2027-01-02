#!/usr/bin/env node
/**
 * Bộ quét mã giao diện (F41 T006, T012): chỉ ra chỗ viết thẳng màu, cỡ chữ, khoảng cách, bo góc, chuyển động,
 * thuộc tính title và token ưu tiên trong `web/src`. Định nghĩa 7 luật: specs/041-design-system/contracts/
 * design-checks.md mục 1.
 *
 * Chạy: node scripts/check-design.mjs [--rules D-COLOR,D-SPACE] [--root <thư mục web>] [--baseline <tệp> [--update | --record]]
 * Mã thoát: 0 sạch, 1 có vi phạm, 2 cấu hình sai. Không thêm phụ thuộc: chỉ dùng mô-đun `node:`.
 *
 * `--baseline`: so với số vi phạm còn nợ của từng tệp (scripts/design-baseline.json). Đỏ khi một tệp có nhiều hơn số ghi,
 * và đỏ khi số ghi cao hơn thật, nên số nợ chỉ đi xuống. `--update` hạ số ghi về số thật, không bao giờ nâng. `--record`
 * ghi lại đúng số thật, cả chỗ tăng: chỉ dùng khi ghép một nhánh tách ra trước khi có tệp số ghi, hoặc khi đổi tên tệp còn nợ.
 * Bánh cóc đếm số chỗ, không nhớ từng chỗ: trong một tệp còn nợ, bỏ một chỗ cũ rồi thêm một chỗ mới cùng luật thì vẫn xanh.
 */
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

export const RULES = ["D-COLOR", "D-SPACE", "D-TYPE", "D-RADIUS", "D-TITLE", "D-MOTION", "D-PRIO"];

const MESSAGES = {
  "D-COLOR": "dùng token thay cho màu viết thẳng",
  "D-SPACE": "dùng thang 4/8/12/16/24/32 thay cho khoảng cách tùy ý",
  "D-TYPE": "dùng bậc cỡ chữ trong token thay cho cỡ chữ tùy ý",
  "D-RADIUS": "dùng token bán kính và độ dày thay cho giá trị tùy ý",
  "D-TITLE": "dùng nhãn truy cập thay cho thuộc tính title",
  "D-MOTION": "dùng token chuyển động và chỉ chuyển động thuộc tính rẻ",
  "D-PRIO": "chỉ tệp được khai báo mới dùng token ưu tiên trực tiếp",
};

const EXCLUDED = new Set(["src/app/tokens.css", "src/design/tokens.ts", "src/lib/api/schema.d.ts"]);
const EXTENSIONS = new Set([".ts", ".tsx", ".css"]);
const VALID_SPACE_PX = [4, 8, 12, 16, 24, 32];

// D-COLOR: màu viết thẳng.
const HEX = /#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9A-Za-z])/g;
// Không dùng `\b`: giá trị tùy ý của Tailwind viết `rgb(…)` ngay sau dấu gạch dưới, ví dụ `shadow-[…_rgb(…)]`.
const COLOR_FN = /(?<![A-Za-z0-9])(?:rgba?|hsla?|oklch)\(/g;
// Mọi tiện ích nhận màu của Tailwind, kể cả viền một cạnh (`border-l-…`); dùng chung cho D-COLOR và D-PRIO.
const COLOR_UTILITY =
  "text|bg|border(?:-[trblxyse])?|ring(?:-offset)?|fill|stroke|from|via|to|outline|shadow|divide|decoration|accent|caret|placeholder";
const PALETTE =
  "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose";
const SHADE = "50|[1-9]00|950";
const TAILWIND_COLOR = new RegExp(
  `(?<![\\w-])(?:${COLOR_UTILITY})-(?:white|black|(?:${PALETTE})-(?:${SHADE}))(?![\\w-])`,
  "g",
);

// D-SPACE: tiện ích khoảng cách dạng giá trị tùy ý, chỉ giá trị px/rem đơn; dấu trừ đứng trước (`-mt-[3px]`) cũng bắt.
const SPACING =
  "px|py|pt|pb|pl|pr|p|mx|my|mt|mb|ml|mr|m|gap-x|gap-y|gap|space-x|space-y|inset-x|inset-y|inset|top|right|bottom|left";
const SPACE_ARBITRARY = new RegExp(`(?<![\\w-])-?(?:${SPACING})-\\[(-?[\\d.]+)(px|rem)\\]`, "g");

// D-TYPE: cỡ chữ tùy ý.
const TYPE_ARBITRARY = /(?<![\w-])text-\[[\d.]+(?:px|rem)\]/g;

// D-RADIUS: bo góc, độ dày viền và vòng tùy ý.
const RADIUS_ARBITRARY = /(?<![\w-])(?:rounded(?:-[a-z]+)?-\[[^\]]*\]|(?:border|ring)(?:-[a-z]+)?-\[[\d.]+px\])/g;

// D-TITLE: thuộc tính title trên phần tử có tên viết thường, thẻ có thể trải nhiều dòng.
const TAG_OPEN = /<([a-z][a-zA-Z0-9-]*)/g;
const TITLE_ATTR = /(?<=[\s{(])title\s*=/g;

// D-MOTION: chuyển động đắt hoặc viết thẳng.
const TRANSITION_ALL = /(?<![\w-])transition-all(?![\w-])/g;
const TRANSITION_CSS_ALL = /\btransition\s*:\s*all\b/g;
const TRANSITION_ARBITRARY = /(?<![\w-])transition-\[([^\]]*)\]/g;
const DURATION = /(?<![\w-])duration-(?:\d+(?![\w-])|\[[\d.]+m?s\])/g;
const EASE_ARBITRARY = /(?<![\w-])ease-\[[^\]]*\]/g;
const LAYOUT_PROP =
  /^(?:width|height|min-width|max-width|min-height|max-height|margin(?:-[a-z]+)?|padding(?:-[a-z]+)?|inset(?:-[xy])?|top|right|bottom|left|gap(?:-[xy])?|font-size|line-height)$/;

// D-PRIO: token ưu tiên dùng ngoài tệp được khai báo, kể cả dạng biến `bg-(--p1)`, `text-[var(--p1-ink)]`.
const PRIORITY = new RegExp(
  `(?<![\\w-])(?:${COLOR_UTILITY})-(?:\\(--|\\[var\\(--)?(?:color-)?(?:p1|p2|p3|review)(?:-(?:ink|soft|solid))?\\)?\\]?(?:\\/\\d+)?(?![\\w-])`,
  "g",
);

function eachMatch(re, line, visit) {
  re.lastIndex = 0;
  let match;
  while ((match = re.exec(line)) !== null) {
    visit(match);
    if (match.index === re.lastIndex) re.lastIndex += 1;
  }
}

// Thay nội dung chú thích bằng dấu cách, giữ nguyên số dòng và cột. Trong `.ts`/`.tsx` chỉ coi `//` và `/*`
// là chú thích khi nằm ngoài chuỗi `"…"`, `'…'`, `` `…` ``; `"` và `'` tự kết thúc ở cuối dòng. `//` ngay sau
// `:` là địa chỉ web. Trong `.css` chỉ `/* */` là chú thích.
function stripComments(text, lang) {
  const blank = (chunk) => chunk.replace(/[^\n]/g, " ");
  let out = "";
  let i = 0;
  let quote = null;
  while (i < text.length) {
    const char = text[i];
    const next = text[i + 1];
    if (quote !== null) {
      if (char === "\\") {
        out += char + (next ?? "");
        i += 2;
        continue;
      }
      if (char === quote) quote = null;
      else if (char === "\n" && quote !== "`") quote = null;
      out += char;
      i += 1;
      continue;
    }
    if (lang === "ts" && (char === '"' || char === "'" || char === "`")) {
      quote = char;
      out += char;
      i += 1;
      continue;
    }
    if (char === "/" && next === "*") {
      const close = text.indexOf("*/", i + 2);
      const stop = close === -1 ? text.length : close + 2;
      out += blank(text.slice(i, stop));
      i = stop;
      continue;
    }
    if (lang === "ts" && char === "/" && next === "/" && !(i > 0 && text[i - 1] === ":")) {
      const close = text.indexOf("\n", i);
      const stop = close === -1 ? text.length : close;
      out += blank(text.slice(i, stop));
      i = stop;
      continue;
    }
    out += char;
    i += 1;
  }
  return out;
}

// Vị trí các chuỗi trong nguồn đã xóa chú thích; `href` đánh dấu chuỗi là giá trị của `href=`.
function findStrings(text) {
  const ranges = [];
  let quote = null;
  let start = -1;
  let href = false;
  let i = 0;
  while (i < text.length) {
    const char = text[i];
    if (quote !== null) {
      if (char === "\\") {
        i += 2;
        continue;
      }
      if (char === quote || (char === "\n" && quote !== "`")) {
        ranges.push({ start, end: i, href });
        quote = null;
      }
      i += 1;
      continue;
    }
    if (char === '"' || char === "'" || char === "`") {
      quote = char;
      start = i;
      href = /\bhref\s*=\s*\{?\s*$/.test(text.slice(Math.max(0, i - 24), i));
    }
    i += 1;
  }
  if (quote !== null) ranges.push({ start, end: text.length, href });
  return ranges;
}

function stringAt(ranges, index) {
  let low = 0;
  let high = ranges.length - 1;
  while (low <= high) {
    const mid = (low + high) >> 1;
    const range = ranges[mid];
    if (index <= range.start) high = mid - 1;
    else if (index >= range.end) low = mid + 1;
    else return range;
  }
  return null;
}

// Ký tự ngay trước `#` khi màu viết trong chuỗi; `#105`, `#add` ở chữ JSX hay sau `/` không phải màu.
const HEX_PRECEDERS = new Set(['"', "'", "`", " ", "\t", "[", "(", ",", ":", "_"]);

function isColourHex(strings, text, index) {
  if (strings === null) return true;
  const range = stringAt(strings, index);
  if (range === null || range.href) return false;
  return HEX_PRECEDERS.has(text[index - 1] ?? "");
}

// Tìm chỗ kết thúc thẻ JSX/HTML đang mở, bỏ qua `>` nằm trong chuỗi hoặc trong {…}.
function findTagEnd(text, from) {
  let depth = 0;
  let quote = null;
  for (let i = from; i < text.length; i += 1) {
    const char = text[i];
    if (quote) {
      if (char === quote) quote = null;
      continue;
    }
    if (char === '"' || char === "'" || char === "`") quote = char;
    else if (char === "{") depth += 1;
    else if (char === "}") depth = Math.max(0, depth - 1);
    else if (depth === 0 && char === ">") return i;
    else if (depth === 0 && char === "<") return i;
  }
  return -1;
}

function lineColumn(lineStarts, index) {
  let low = 0;
  let high = lineStarts.length - 1;
  while (low < high) {
    const mid = Math.ceil((low + high) / 2);
    if (lineStarts[mid] <= index) low = mid;
    else high = mid - 1;
  }
  return { line: low + 1, col: index - lineStarts[low] + 1 };
}

/**
 * Quét một nguồn và trả về các vi phạm: {rule, path, line, col, match}.
 * `path` chỉ để gắn nhãn kết quả; `rules` là mảng mã luật cần chạy.
 */
export function scanSource(filePath, text, rules = RULES) {
  const selected = new Set(rules);
  const lang = filePath.toLowerCase().endsWith(".css") ? "css" : "ts";
  const stripped = stripComments(text, lang);
  const strings = lang === "ts" ? findStrings(stripped) : null;
  const lineStarts = [0];
  for (let i = 0; i < stripped.length; i += 1) {
    if (stripped[i] === "\n") lineStarts.push(i + 1);
  }
  const hits = [];
  const push = (rule, line, col, match) => hits.push({ rule, path: filePath, line, col, match });

  for (let index = 0; index < lineStarts.length; index += 1) {
    const start = lineStarts[index];
    const stop = index + 1 < lineStarts.length ? lineStarts[index + 1] - 1 : stripped.length;
    const line = stripped.slice(start, stop);
    const lineNo = index + 1;
    if (line.length === 0) continue;

    if (selected.has("D-COLOR")) {
      eachMatch(HEX, line, (match) => {
        if (isColourHex(strings, stripped, start + match.index)) {
          push("D-COLOR", lineNo, match.index + 1, match[0]);
        }
      });
      eachMatch(COLOR_FN, line, (match) => push("D-COLOR", lineNo, match.index + 1, match[0]));
      eachMatch(TAILWIND_COLOR, line, (match) => push("D-COLOR", lineNo, match.index + 1, match[0]));
    }

    if (selected.has("D-SPACE")) {
      eachMatch(SPACE_ARBITRARY, line, (match) => {
        const px = Math.abs(Number(match[1])) * (match[2] === "rem" ? 16 : 1);
        if (!VALID_SPACE_PX.some((value) => Math.abs(value - px) < 0.001)) {
          push("D-SPACE", lineNo, match.index + 1, match[0]);
        }
      });
    }

    if (selected.has("D-TYPE")) {
      eachMatch(TYPE_ARBITRARY, line, (match) => push("D-TYPE", lineNo, match.index + 1, match[0]));
    }

    if (selected.has("D-RADIUS")) {
      eachMatch(RADIUS_ARBITRARY, line, (match) => push("D-RADIUS", lineNo, match.index + 1, match[0]));
    }

    if (selected.has("D-MOTION")) {
      eachMatch(TRANSITION_ALL, line, (match) => push("D-MOTION", lineNo, match.index + 1, match[0]));
      eachMatch(TRANSITION_CSS_ALL, line, (match) => push("D-MOTION", lineNo, match.index + 1, match[0].trim()));
      eachMatch(TRANSITION_ARBITRARY, line, (match) => {
        const layout = match[1].split(/[,\s_]+/).some((prop) => LAYOUT_PROP.test(prop));
        if (layout) push("D-MOTION", lineNo, match.index + 1, match[0]);
      });
      eachMatch(DURATION, line, (match) => push("D-MOTION", lineNo, match.index + 1, match[0]));
      eachMatch(EASE_ARBITRARY, line, (match) => push("D-MOTION", lineNo, match.index + 1, match[0]));
    }

    if (selected.has("D-PRIO")) {
      eachMatch(PRIORITY, line, (match) => push("D-PRIO", lineNo, match.index + 1, match[0]));
    }
  }

  if (selected.has("D-TITLE")) {
    eachMatch(TAG_OPEN, stripped, (match) => {
      const nameEnd = match.index + match[0].length;
      const tagEnd = findTagEnd(stripped, nameEnd);
      if (tagEnd === -1) return;
      TITLE_ATTR.lastIndex = nameEnd;
      const attr = TITLE_ATTR.exec(stripped);
      if (attr && attr.index < tagEnd) {
        const where = lineColumn(lineStarts, attr.index);
        push("D-TITLE", where.line, where.col, attr[0].trim());
      }
    });
  }

  hits.sort((a, b) => a.line - b.line || a.col - b.col);
  return hits;
}

function toPosix(value) {
  return value.replace(/\\/g, "/");
}

function pathKey(value) {
  const resolved = path.resolve(value);
  return process.platform === "win32" ? resolved.toLowerCase() : resolved;
}

function displayPath(root, file) {
  const rel = path.relative(path.dirname(root), file);
  return rel.startsWith("..") || path.isAbsolute(rel) ? toPosix(file) : toPosix(rel);
}

function die(message) {
  console.error(`check-design: ${message}`);
  process.exit(2);
}

function walk(dir, out) {
  if (!existsSync(dir)) return;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (entry.isFile() && EXTENSIONS.has(path.extname(entry.name))) out.push(full);
  }
}

function loadAllowlist(root) {
  const file = path.join(root, "src", "design", "design-allowlist.json");
  const result = { color: [], priority: new Set() };
  if (!existsSync(file)) return result;

  let data;
  try {
    data = JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    die(`không đọc được ${displayPath(root, file)}: ${error.message}`);
  }
  if (data === null || typeof data !== "object" || Array.isArray(data)) {
    die(`${displayPath(root, file)} phải là một đối tượng JSON`);
  }

  for (const [rule, entries] of Object.entries(data)) {
    if (!RULES.includes(rule)) die(`danh sách ngoại lệ có mã luật lạ: ${rule}`);
    if (!Array.isArray(entries)) die(`mục ${rule} của danh sách ngoại lệ phải là một mảng`);
    for (const entry of entries) {
      if (entry === null || typeof entry !== "object" || typeof entry.path !== "string" || entry.path === "") {
        die(`mục ${rule} có dòng ngoại lệ thiếu path`);
      }
      const targets = [
        ...new Set([path.resolve(entry.path), path.resolve(root, entry.path), path.resolve(root, "..", entry.path)]),
      ];
      if (!targets.some((target) => existsSync(target))) {
        die(`ngoại lệ ${rule} trỏ tới tệp không tồn tại: ${entry.path}`);
      }
      if (typeof entry.reason !== "string" || entry.reason.trim() === "") {
        die(`ngoại lệ ${rule} thiếu lý do: ${entry.path}`);
      }
      if (rule !== "D-PRIO" && (typeof entry.design_md !== "string" || entry.design_md.trim() === "")) {
        die(`ngoại lệ ${rule} thiếu design_md: ${entry.path}`);
      }
      if (rule === "D-PRIO") {
        for (const target of targets) result.priority.add(pathKey(target));
      } else {
        result.color.push({
          keys: targets.map(pathKey),
          lineContains: typeof entry.line_contains === "string" ? entry.line_contains : null,
        });
      }
    }
  }
  return result;
}

function isAllowedColor(hit, sourceLines, entries, fileKey) {
  const sourceLine = sourceLines[hit.line - 1] ?? "";
  return entries.some(
    (entry) =>
      entry.keys.includes(fileKey) && (entry.lineContains === null || sourceLine.includes(entry.lineContains)),
  );
}

const describe = (hit) => `${hit.rule} ${hit.path}:${hit.line}:${hit.col} "${hit.match}" — ${MESSAGES[hit.rule]}`;

/**
 * So số vi phạm thật với số ghi. `actual` và `recorded` cùng dạng `{ luật: { "src/…": số } }`; chỉ xét các luật trong `rules`.
 * Trả hai danh sách `{ rule, file, recorded, actual }`: `over` là tệp vượt số ghi, `stale` là số ghi cao hơn thật.
 */
export function compareBaseline(actual, recorded, rules = RULES) {
  const over = [];
  const stale = [];
  for (const rule of rules) {
    const now = actual[rule] ?? {};
    const then = recorded[rule] ?? {};
    for (const file of [...new Set([...Object.keys(now), ...Object.keys(then)])].sort()) {
      const row = { rule, file, recorded: then[file] ?? 0, actual: now[file] ?? 0 };
      if (row.actual > row.recorded) over.push(row);
      else if (row.actual < row.recorded) stale.push(row);
    }
  }
  return { over, stale };
}

function loadBaseline(file) {
  let data;
  try {
    data = JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    die(`không đọc được ${toPosix(file)}: ${error.message}`);
  }
  const design = data?.design;
  if (design === null || typeof design !== "object" || Array.isArray(design)) {
    die(`${toPosix(file)} thiếu phần "design"`);
  }
  for (const [rule, files] of Object.entries(design)) {
    if (!RULES.includes(rule)) die(`số ghi có mã luật lạ: ${rule}`);
    for (const [name, count] of Object.entries(files)) {
      if (!Number.isInteger(count) || count < 1) die(`số ghi ${rule} ${name} phải là số nguyên từ 1`);
    }
  }
  return data;
}

function runBaseline(file, write, rules, violations) {
  const data = loadBaseline(file);
  const actual = {};
  for (const hit of violations) {
    actual[hit.rule] ??= {};
    actual[hit.rule][hit.file] = (actual[hit.rule][hit.file] ?? 0) + 1;
  }
  const { over, stale } = compareBaseline(actual, data.design, rules);

  for (const row of write === "record" ? [] : over) {
    for (const hit of violations) {
      if (hit.rule === row.rule && hit.file === row.file) console.log(describe(hit));
    }
    console.log(`${row.rule} ${row.file}: ${row.actual} chỗ, số ghi ${row.recorded}. Sửa chỗ mới thêm, đừng nâng số ghi.`);
  }
  if (write !== null) {
    const changed = write === "record" ? [...stale, ...over] : stale;
    for (const { rule, file: name, actual: count } of changed) {
      const files = { ...data.design[rule], [name]: count };
      const kept = Object.entries(files).filter(([, value]) => value > 0);
      if (kept.length > 0) data.design[rule] = Object.fromEntries(kept.sort(([a], [b]) => (a < b ? -1 : 1)));
      else delete data.design[rule];
    }
    if (changed.length > 0) writeFileSync(file, `${JSON.stringify(data, null, 2)}\n`);
    console.log(`Đã sửa ${changed.length} số ghi.`);
  } else {
    for (const row of stale) {
      console.log(`${row.rule} ${row.file}: còn ${row.actual} chỗ, số ghi ${row.recorded}. Thêm --update vào lệnh này để hạ số ghi.`);
    }
  }
  const total = (rule) => Object.values(actual[rule] ?? {}).reduce((sum, count) => sum + count, 0);
  console.log(`Còn nợ: ${rules.map((rule) => `${rule} ${total(rule)}`).join(" · ")}`);
  const pending = write === "record" ? 0 : over.length + (write === null ? stale.length : 0);
  process.exitCode = pending > 0 ? 1 : 0;
}

function main(argv) {
  const here = path.dirname(fileURLToPath(import.meta.url));
  let root = path.resolve(here, "..");
  let rules = RULES;
  let baseline = null;
  let write = null;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--rules" || arg.startsWith("--rules=")) {
      const value = arg === "--rules" ? argv[(i += 1)] : arg.slice("--rules=".length);
      if (value === undefined) die("--rules cần một danh sách mã luật");
      const names = value
        .split(",")
        .map((name) => name.trim())
        .filter(Boolean);
      const unknown = names.filter((name) => !RULES.includes(name));
      if (unknown.length > 0) die(`mã luật không hợp lệ: ${unknown.join(", ")}`);
      if (names.length === 0) die("--rules cần ít nhất một mã luật");
      rules = RULES.filter((rule) => names.includes(rule));
    } else if (arg === "--root" || arg.startsWith("--root=")) {
      const value = arg === "--root" ? argv[(i += 1)] : arg.slice("--root=".length);
      if (value === undefined) die("--root cần một đường dẫn");
      root = path.resolve(value);
    } else if (arg === "--baseline" || arg.startsWith("--baseline=")) {
      const value = arg === "--baseline" ? argv[(i += 1)] : arg.slice("--baseline=".length);
      if (value === undefined) die("--baseline cần một đường dẫn");
      baseline = path.resolve(value);
    } else if (arg === "--update" || arg === "--record") {
      write = arg.slice(2);
    } else {
      die(`tham số không hợp lệ: ${arg}`);
    }
  }
  if (write !== null && baseline === null) die(`--${write} chỉ dùng cùng --baseline`);

  if (!existsSync(root)) die(`không thấy thư mục: ${root}`);

  const allow = loadAllowlist(root);
  const files = [];
  walk(path.join(root, "src"), files);

  const counts = Object.fromEntries(rules.map((rule) => [rule, 0]));
  const violations = [];

  for (const file of files.sort()) {
    const relPosix = toPosix(path.relative(root, file));
    if (EXCLUDED.has(relPosix)) continue;

    const text = readFileSync(file, "utf8");
    const fileKey = pathKey(file);
    const sourceLines = text.split(/\r?\n/);
    for (const hit of scanSource(displayPath(root, file), text, rules)) {
      if (hit.rule === "D-PRIO" && allow.priority.has(fileKey)) continue;
      if (hit.rule === "D-COLOR" && isAllowedColor(hit, sourceLines, allow.color, fileKey)) continue;
      violations.push({ ...hit, file: relPosix });
      counts[hit.rule] += 1;
    }
  }

  violations.sort((a, b) => a.path.localeCompare(b.path) || a.line - b.line || a.col - b.col);
  if (baseline !== null) {
    runBaseline(baseline, write, rules, violations);
    return;
  }
  for (const hit of violations) console.log(describe(hit));
  console.log(`Tổng: ${rules.map((rule) => `${rule} ${counts[rule]}`).join(" · ")}`);
  process.exitCode = violations.length > 0 ? 1 : 0;
}

const selfPath = path.resolve(fileURLToPath(import.meta.url));
const entryPath = process.argv[1] === undefined ? "" : path.resolve(process.argv[1]);
const invokedDirectly =
  entryPath === selfPath ||
  (process.platform === "win32" && entryPath.toLowerCase() === selfPath.toLowerCase());

if (invokedDirectly) main(process.argv.slice(2));
