// Kiểm thử cho bộ quét mã giao diện (F41 T006, T012). Chạy: node --test scripts/check-design.test.mjs
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { scanSource } from "./check-design.mjs";

const SCRIPT = fileURLToPath(new URL("./check-design.mjs", import.meta.url));
const WEB_ROOT = fileURLToPath(new URL("..", import.meta.url));
const BASELINE = fileURLToPath(new URL("./design-baseline.json", import.meta.url));

const scan = (text, rules, filePath = "src/x.tsx") => scanSource(filePath, text, rules);

const runCli = (args) => spawnSync(process.execPath, [SCRIPT, ...args], { encoding: "utf8" });

test("D-COLOR flags violation and accepts valid code", () => {
  const text = [
    'const a = "#c4342c";',
    'const b = "text-red-500 bg-white";',
    'const c = "rgba(0,0,0,.4)";',
    'const d = "#12345";',
    'const e = "shadow-[0_1px_3px_rgb(0_0_0/0.35)]";',
    'const ok = "text-foreground bg-card border-border";',
  ].join("\n");

  const hits = scan(text, ["D-COLOR"]);

  assert.equal(hits.length, 5);
  assert.deepEqual(hits[0], { rule: "D-COLOR", path: "src/x.tsx", line: 1, col: 12, match: "#c4342c" });
  assert.deepEqual(
    hits.slice(1).map((hit) => [hit.line, hit.match]),
    [
      [2, "text-red-500"],
      [2, "bg-white"],
      [3, "rgba("],
      [5, "rgb("],
    ],
  );
});

test("D-SPACE flags violation and accepts valid code", () => {
  const text = [
    'const a = "p-[3px]";',
    'const b = "mt-[0.45rem]";',
    'const c = "gap-[16px] px-[8px]";',
    'const d = "top-[calc(var(--x)+12px)]";',
    'const e = "py-1.5 gap-1.5";',
  ].join("\n");

  const hits = scan(text, ["D-SPACE"]);

  assert.equal(hits.length, 2);
  assert.deepEqual(hits[0], { rule: "D-SPACE", path: "src/x.tsx", line: 1, col: 12, match: "p-[3px]" });
  assert.deepEqual(
    hits.map((hit) => [hit.line, hit.match]),
    [
      [1, "p-[3px]"],
      [2, "mt-[0.45rem]"],
    ],
  );
});

test("D-TYPE flags violation and accepts valid code", () => {
  const text = [
    'const a = "text-[1.0625rem]";',
    'const b = "text-[8px]";',
    'const ok = "text-sm font-semibold";',
  ].join("\n");

  const hits = scan(text, ["D-TYPE"]);

  assert.equal(hits.length, 2);
  assert.deepEqual(hits[0], { rule: "D-TYPE", path: "src/x.tsx", line: 1, col: 12, match: "text-[1.0625rem]" });
  assert.deepEqual(
    hits.map((hit) => hit.match),
    ["text-[1.0625rem]", "text-[8px]"],
  );
});

test("D-RADIUS flags violation and accepts valid code", () => {
  const text = [
    'const a = "rounded-[2px]";',
    'const b = "border-[3px] ring-[1.5px]";',
    'const ok = "rounded-md border border-border";',
  ].join("\n");

  const hits = scan(text, ["D-RADIUS"]);

  assert.equal(hits.length, 3);
  assert.deepEqual(hits[0], { rule: "D-RADIUS", path: "src/x.tsx", line: 1, col: 12, match: "rounded-[2px]" });
  assert.deepEqual(
    hits.map((hit) => hit.match),
    ["rounded-[2px]", "border-[3px]", "ring-[1.5px]"],
  );
});

test("D-TITLE flags violation and accepts valid code", () => {
  const text = [
    "const view = (",
    "  <div>",
    "    <button",
    '      title="Xoá"',
    "      onClick={() => remove()}",
    "    >",
    "      x",
    "    </button>",
    '    <Block title="Khối" />',
    "    <svg><title>Bản đồ</title></svg>",
    "  </div>",
    ");",
  ].join("\n");

  const hits = scan(text, ["D-TITLE"]);

  assert.equal(hits.length, 1);
  assert.deepEqual(hits[0], { rule: "D-TITLE", path: "src/x.tsx", line: 4, col: 7, match: "title=" });
});

test("D-MOTION flags violation and accepts valid code", () => {
  const text = [
    'const a = "transition-all";',
    'const b = "transition-[left]";',
    'const c = "transition-[opacity,transform]";',
    'const d = "duration-150";',
    'const e = "ease-[ease-out]";',
    'const ok = "transition-colors ease-out";',
  ].join("\n");

  const hits = scan(text, ["D-MOTION"]);

  assert.equal(hits.length, 4);
  assert.deepEqual(hits[0], { rule: "D-MOTION", path: "src/x.tsx", line: 1, col: 12, match: "transition-all" });
  assert.deepEqual(
    hits.map((hit) => hit.match),
    ["transition-all", "transition-[left]", "duration-150", "ease-[ease-out]"],
  );
});

test("D-PRIO flags violation and accepts valid code", () => {
  const text = [
    'const a = "text-p1";',
    'const b = "bg-review-solid";',
    'const c = "ring-p1/50 text-p2-ink";',
    'const ok = "text-foreground bg-card text-p1x";',
  ].join("\n");

  const hits = scan(text, ["D-PRIO"]);

  assert.equal(hits.length, 4);
  assert.deepEqual(hits[0], { rule: "D-PRIO", path: "src/x.tsx", line: 1, col: 12, match: "text-p1" });
  assert.deepEqual(
    hits.map((hit) => [hit.line, hit.match]),
    [
      [1, "text-p1"],
      [2, "bg-review-solid"],
      [3, "ring-p1/50"],
      [3, "text-p2-ink"],
    ],
  );
});

test("side borders, negative offsets and variable forms do not slip through", () => {
  const cases = [
    ["D-COLOR", "border-l-red-500"],
    ["D-COLOR", "caret-white"],
    ["D-COLOR", "hsla("],
    ["D-SPACE", "-mt-[3px]"],
    ["D-MOTION", "duration-[150ms]"],
    ["D-PRIO", "border-l-p1"],
    ["D-PRIO", "divide-review/40"],
    ["D-PRIO", "bg-(--p1-soft)"],
    ["D-PRIO", "text-[var(--p1-ink)]"],
  ];
  for (const [rule, match] of cases) {
    assert.deepEqual(scan(`const a = "x ${match} y";`, [rule]).map((hit) => hit.match), [match]);
  }

  const ok = 'const a = "border-l-rule -mt-[8px] duration-[var(--duration-base)] needs-review inc-p1";';
  assert.deepEqual(scan(ok), []);
});

test("comments are ignored", () => {
  const text = [
    "const a = 1; // #c4342c",
    "/* text-red-500 */",
    'const ok = "text-foreground";',
    "/*",
    " * #ffffff",
    " */",
  ].join("\n");

  assert.deepEqual(scan(text, ["D-COLOR"]), []);

  const urlHits = scan('const u = "https://example.com"; const c = "#c4342c";', ["D-COLOR"]);
  assert.equal(urlHits.length, 1);
  assert.equal(urlHits[0].match, "#c4342c");
});

test("double slash inside a string is not a comment", () => {
  const hits = scan('const a = "x//y"; const c = "#ff0000";', ["D-COLOR"]);

  assert.equal(hits.length, 1);
  assert.equal(hits[0].match, "#ff0000");

  // Dấu nháy đơn trong chữ JSX tự kết thúc ở cuối dòng, không nuốt các dòng sau.
  const jsx = ["<p>Dân không sao'</p>", 'const d = "#abcdef";'].join("\n");
  const jsxHits = scan(jsx, ["D-COLOR"]);

  assert.equal(jsxHits.length, 1);
  assert.deepEqual([jsxHits[0].line, jsxHits[0].match], [2, "#abcdef"]);
});

test("issue numbers and anchors are not colours", () => {
  const text = [
    "<p>PR #105</p>",
    '<a href="#add">x</a>',
    '<a href="/trang#abc">y</a>',
    'const u = "https://a.vn/#abc";',
  ].join("\n");

  assert.deepEqual(scan(text, ["D-COLOR"]), []);

  const colours = ['const a = "#fff";', 'const b = className="bg-[#1d1b17]";', 'const c = "1px solid #abcdef";'].join(
    "\n",
  );
  const hits = scan(colours, ["D-COLOR"]);

  assert.deepEqual(
    hits.map((hit) => hit.match),
    ["#fff", "#1d1b17", "#abcdef"],
  );
});

test("allowlist entry needs a reason", () => {
  const dir = mkdtempSync(join(tmpdir(), "check-design-"));
  try {
    mkdirSync(join(dir, "src", "design"), { recursive: true });
    writeFileSync(
      join(dir, "src", "design", "design-allowlist.json"),
      JSON.stringify({ "D-COLOR": [{ path: "src/x.tsx", design_md: "X-01" }] }),
    );
    writeFileSync(join(dir, "src", "x.tsx"), 'const a = "#fff";\n');

    const result = runCli(["--root", dir]);

    assert.equal(result.status, 2);
    assert.match(result.stderr, /lý do/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

/** Dựng cây tạm một tệp `src/x.tsx` và tệp số ghi, chạy bộ quét với `--baseline`. */
function runBaseline(source, design, extra = []) {
  const dir = mkdtempSync(join(tmpdir(), "check-design-"));
  try {
    mkdirSync(join(dir, "src"), { recursive: true });
    writeFileSync(join(dir, "src", "x.tsx"), source);
    const file = join(dir, "baseline.json");
    writeFileSync(file, JSON.stringify({ design, contrast: [{ giữ: "nguyên" }] }));
    const result = runCli(["--root", dir, "--baseline", file, ...extra]);
    return { ...result, saved: JSON.parse(readFileSync(file, "utf8")) };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("baseline: a new violation fails and prints file and line", () => {
  const known = runBaseline('const a = "#fff";\n', { "D-COLOR": { "src/x.tsx": 1 } });
  assert.equal(known.status, 0, known.stdout + known.stderr);

  const added = runBaseline('const a = "#fff";\nconst b = "#ff0000";\n', { "D-COLOR": { "src/x.tsx": 1 } });
  assert.equal(added.status, 1);
  assert.match(added.stdout, /D-COLOR \S*src\/x\.tsx:2:12 "#ff0000"/);
  assert.match(added.stdout, /2 chỗ, số ghi 1/);

  // Tệp không có trong số ghi thì số ghi là 0.
  assert.equal(runBaseline('const a = "#fff";\n', {}).status, 1);
});

test("baseline: a count above the real one fails and --update only lowers it", () => {
  const source = 'const a = "#fff";\nconst b = "p-[3px]";\n';
  const design = { "D-COLOR": { "src/x.tsx": 3 }, "D-TYPE": { "src/da-xoa.tsx": 2 } };

  const stale = runBaseline(source, { ...design, "D-SPACE": { "src/x.tsx": 1 } });
  assert.equal(stale.status, 1);
  assert.match(stale.stdout, /D-COLOR src\/x\.tsx: còn 1 chỗ, số ghi 3/);
  assert.match(stale.stdout, /D-TYPE src\/da-xoa\.tsx: còn 0 chỗ, số ghi 2/);

  // D-SPACE chưa có trong số ghi: --update hạ hai luật kia, không thêm luật này, và vẫn đỏ.
  const updated = runBaseline(source, design, ["--update"]);
  assert.equal(updated.status, 1);
  assert.deepEqual(updated.saved, { design: { "D-COLOR": { "src/x.tsx": 1 } }, contrast: [{ giữ: "nguyên" }] });

  // --record ghi đúng số thật, kể cả chỗ tăng (dùng khi ghép nhánh).
  const recorded = runBaseline(source, design, ["--record"]);
  assert.equal(recorded.status, 0, recorded.stdout);
  assert.deepEqual(recorded.saved.design, { "D-COLOR": { "src/x.tsx": 1 }, "D-SPACE": { "src/x.tsx": 1 } });
});

test("baseline: --rules leaves the other rules out", () => {
  const result = runBaseline('const a = "#fff";\n', { "D-TYPE": { "src/x.tsx": 9 } }, ["--rules", "D-TITLE"]);
  assert.equal(result.status, 0, result.stdout);
});

// Bốn ca "cây mã sạch" (T016, T025, T033, T060) đọc cây mã thật và chạy theo kiểu bánh cóc: design-baseline.json ghi số chỗ
// còn nợ của từng tệp, thêm một chỗ là đỏ, sửa bớt mà không hạ số ghi cũng đỏ. Một luật chỉ thật sự sạch khi không còn dòng
// nào trong tệp đó.
for (const [group, rules, tasks] of [
  ["colour, space, type, radius", "D-COLOR,D-SPACE,D-TYPE,D-RADIUS", "T020"],
  ["priority tokens", "D-PRIO", "T029"],
  ["native tooltips", "D-TITLE", "T035"],
  ["motion", "D-MOTION", "T062"],
]) {
  test(`src tree is clean (${group}), apart from the recorded debt of ${tasks}`, () => {
    const result = runCli(["--root", WEB_ROOT, "--rules", rules, "--baseline", BASELINE]);

    assert.equal(result.status, 0, result.stdout + result.stderr);
    for (const rule of rules.split(",")) assert.match(result.stdout, new RegExp(`${rule} \\d+`));
  });
}

test("unknown rule exits 2", () => {
  const result = runCli(["--rules", "D-NOPE"]);

  assert.equal(result.status, 2);
  assert.match(result.stderr, /D-NOPE/);
});

test(
  "public path prefixes cover every (public) page",
  { todo: "chờ F41 T044: chưa có PUBLIC_PATH_PREFIXES" },
  () => {
    // Mọi trang dưới src/app/(public) phải bắt đầu bằng một tiền tố trong PUBLIC_PATH_PREFIXES, để đoạn mã chặn
    // trong <head> biết trang nào luôn theo thiết lập của hệ điều hành (data-model.md mục 4).
    const publicDir = join(WEB_ROOT, "src", "app", "(public)");
    const pages = readdirSync(publicDir, { recursive: true })
      .map(String)
      .filter((file) => file.split(/[\\/]/).at(-1) === "page.tsx")
      .map((file) => {
        const dirs = file.split(/[\\/]/).slice(0, -1).filter((dir) => !(dir.startsWith("(") && dir.endsWith(")")));
        return dirs.length > 0 ? `/${dirs.join("/")}` : "/";
      })
      .sort();
    assert.ok(pages.length > 0, "không thấy trang nào trong src/app/(public)");

    const srcDir = join(WEB_ROOT, "src");
    const sourceFiles = readdirSync(srcDir, { recursive: true })
      .map(String)
      .filter((file) => /\.(ts|tsx|js|mjs|json)$/.test(file));
    let foundIn = null;
    let prefixes = [];
    for (const file of sourceFiles) {
      const text = readFileSync(join(srcDir, file), "utf8");
      if (!text.includes("PUBLIC_PATH_PREFIXES")) continue;
      foundIn = file;
      const tail = text.slice(text.indexOf("PUBLIC_PATH_PREFIXES"));
      prefixes = [...tail.matchAll(/["'`](\/[^"'`\n]*)["'`]/g)].map((match) => match[1]);
      break;
    }

    assert.ok(foundIn, `chưa có PUBLIC_PATH_PREFIXES trong web/src; trang công khai: ${pages.join(", ")}`);
    assert.ok(prefixes.length > 0, `${foundIn}: PUBLIC_PATH_PREFIXES không có tiền tố đường dẫn nào`);
    const missing = pages.filter((page) => !prefixes.some((prefix) => page.startsWith(prefix)));
    assert.deepEqual(missing, [], `trang chưa có trong PUBLIC_PATH_PREFIXES: ${missing.join(", ")}`);
  },
);
