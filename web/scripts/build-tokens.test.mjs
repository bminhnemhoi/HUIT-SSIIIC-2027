// Kiểm thử lệnh dựng token: dựng CSS/TS, tính tất định, luật kiểm và khớp với mã đang có.
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

import { buildCss, buildTs, validate } from "./build-tokens.mjs";
import { scanSource } from "./check-design.mjs";

const web = new URL("..", import.meta.url);
const BUILD = fileURLToPath(new URL("./build-tokens.mjs", import.meta.url));

/** Bộ token tổng hợp nhỏ: đủ hai chủ đề, một màu oklch có fallback, một token không dùng cho bản đồ. */
function sampleTokens() {
  return {
    $themes: ["light", "dark"],
    light: {
      color: {
        surface: {
          background: {
            $type: "color",
            $value: "#f6f2e9",
            $description: "Nền mặt bàn.",
            $extensions: { cuunan: { usage: ["sandbox"], decision: "H-01" } },
          },
        },
        text: {
          ink: {
            $type: "color",
            $value: "oklch(0.2 0 0)",
            $description: "Chữ chính.",
            $extensions: { cuunan: { fallback: "#1f1c17", usage: ["atlas"], decision: "H-01" } },
          },
        },
        accent: {
          primary: {
            $type: "color",
            $value: "#3f3a8f",
            $description: "Màu nhấn.",
            $extensions: { cuunan: { usage: ["queue"], decision: "H-01" } },
          },
        },
        priority: {
          p1: {
            $type: "color",
            $value: "#b8322b",
            $description: "Mức P1.",
            $extensions: { cuunan: { usage: ["map"], decision: "H-01" } },
          },
        },
      },
    },
    dark: {
      color: {
        surface: {
          background: {
            $type: "color",
            $value: "#1a1814",
            $extensions: { cuunan: { decision: "H-01" } },
          },
        },
        text: {
          ink: {
            $type: "color",
            $value: "oklch(0.3 0 0)",
            $extensions: { cuunan: { fallback: "#ede7da", decision: "H-01" } },
          },
        },
        accent: {
          primary: {
            $type: "color",
            $value: "#a9a4f0",
            $extensions: { cuunan: { decision: "H-01" } },
          },
        },
        priority: {
          p1: {
            $type: "color",
            $value: "#e0574f",
            $extensions: { cuunan: { decision: "H-01" } },
          },
        },
      },
    },
    base: {
      space: {
        "space-4": {
          $type: "dimension",
          $value: "16px",
          $description: "Nhịp 16.",
          $extensions: { cuunan: { usage: ["queue"], decision: "H-04" } },
        },
      },
      motion: {
        "ease-out": {
          $type: "cubicBezier",
          $value: "cubic-bezier(0.23, 1, 0.32, 1)",
          $description: "Đường cong ra nhanh.",
          $extensions: { cuunan: { usage: ["chưa dùng"], decision: "H-04" } },
        },
      },
    },
  };
}

/** Gom token theo tên lá: { ten: token }. */
function leafMap(theme) {
  const out = {};
  const walk = (node) => {
    for (const [key, value] of Object.entries(node)) {
      if (key.startsWith("$")) continue;
      if (value && typeof value === "object") {
        if (typeof value.$value === "string") out[key] = value;
        else walk(value);
      }
    }
  };
  walk(theme);
  return out;
}

/** Các biến CSS có giá trị #rrggbb trong một khối: [[tên, giá trị]]. */
function hexVars(block) {
  const out = [];
  for (const match of block.matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)) {
    const value = match[2].trim();
    if (/^#[0-9a-fA-F]{6}$/.test(value)) out.push([match[1], value]);
  }
  return out;
}

test("generates css and ts", () => {
  const tokens = sampleTokens();
  const css = buildCss(tokens);

  assert.match(css, /^\/\* Tệp sinh tự động từ tokens\.json, không sửa tay\. \*\//);
  assert.match(css, /^:root \{$/m);
  assert.match(css, /--p1: #e0574f;/); // chủ đề tối
  assert.match(css, /^:root\[data-theme="light"\],$/m);
  assert.match(css, /^\.theme-light \{$/m);
  assert.match(css, /--p1: #b8322b;/); // chủ đề sáng
  assert.match(css, /^@media \(prefers-color-scheme: light\) \{$/m);
  assert.match(css, /--ink: #1f1c17;\n  --ink: oklch\(0\.2 0 0\);/); // fallback trước

  const ts = buildTs(tokens);
  assert.match(ts, /^\/\/ Tệp sinh tự động từ tokens\.json, không sửa tay\./);
  assert.match(ts, /export const TOKENS = \{/);
  assert.match(ts, /"p1": "#e0574f"/); // tối
  assert.match(ts, /"p1": "#b8322b"/); // sáng
  assert.match(ts, /"ink": "#1f1c17"/); // lấy fallback của oklch
  assert.match(ts, /"background": "#f6f2e9"/); // usage sandbox vẫn vào TS
  assert.doesNotMatch(ts, /"primary"/); // usage rỗng thì không vào TS
  assert.match(ts, /\} as const;/);
});

test("build is deterministic", () => {
  const tokens = sampleTokens();
  assert.equal(buildCss(tokens), buildCss(tokens));
  assert.equal(buildTs(tokens), buildTs(tokens));
});

test("fails on missing theme value", () => {
  const tokens = sampleTokens();
  delete tokens.dark.color.priority.p1;
  assert.deepEqual(validate(tokens), ['tokens.json: color.priority.p1: thiếu giá trị "dark"']);
});

test("decision pointing to open item fails", () => {
  const tokens = sampleTokens();
  tokens.light.color.priority.p1.$extensions.cuunan.decision = "N-02";
  const errors = validate(tokens).join("\n");
  assert.match(errors, /color\.priority\.p1/);
  assert.match(errors, /N-02/);
});

test("base tokens are emitted once in :root", () => {
  const tokens = sampleTokens();
  const css = buildCss(tokens);

  assert.equal((css.match(/--space-4:/g) ?? []).length, 1, "space-4 phải xuất đúng một lần");
  const rootBlock = css.slice(css.indexOf(":root {"), css.indexOf(':root[data-theme="light"]'));
  assert.match(rootBlock, /--space-4: 16px;/);
  assert.match(rootBlock, /--ease-out: cubic-bezier\(0\.23, 1, 0\.32, 1\);/);

  const lightBlock = css.slice(css.indexOf(':root[data-theme="light"]'), css.indexOf("@media"));
  assert.doesNotMatch(lightBlock, /--space-4:/, "base không lặp lại ở khối sáng");

  const ts = buildTs(tokens);
  assert.doesNotMatch(ts, /space-4/);
  assert.doesNotMatch(ts, /ease-out/);
});

test("token marked css: false stays out of tokens.css but not out of tokens.ts", () => {
  const tokens = sampleTokens();
  tokens.light.color.priority.p1.$extensions.cuunan.css = false;
  assert.doesNotMatch(buildCss(tokens), /--p1:/);
  assert.match(buildCss(tokens), /--primary:/);
  assert.match(buildTs(tokens), /"p1": "#b8322b"/);
});

test("fails on empty usage", () => {
  const light = sampleTokens();
  light.light.color.accent.primary.$extensions.cuunan.usage = [];
  assert.match(validate(light).join("\n"), /color\.accent\.primary: "usage" rỗng/);

  const inBase = sampleTokens();
  inBase.base.space["space-4"].$extensions.cuunan.usage = [];
  assert.match(validate(inBase).join("\n"), /space\.space-4: "usage" rỗng/);
});

test("fails on missing description", () => {
  const tokens = sampleTokens();
  delete tokens.base.space["space-4"].$description;
  assert.match(validate(tokens).join("\n"), /space\.space-4: thiếu "\$description"/);
});

test("fails on unknown type", () => {
  const tokens = sampleTokens();
  tokens.base.space["space-4"].$type = "spacing";
  assert.match(validate(tokens).join("\n"), /space\.space-4: "\$type" không hợp lệ: spacing/);
});

test("repo token scales match the F41 data model", () => {
  const tokens = JSON.parse(readFileSync(new URL("src/design/tokens.json", web), "utf8"));

  assert.deepEqual(tokens.$themes, ["light", "dark"]);
  assert.ok(!tokens.$themes.includes("base"), "base không phải một chủ đề");

  // data-model.md mục 2.2, hàng "Chữ", "Khoảng cách", "Bo góc", "Chuyển động".
  const expected = {
    "text-ui-xs": ["0.75rem", "dimension"],
    "text-ui-sm": ["0.8125rem", "dimension"],
    "text-ui-base": ["0.875rem", "dimension"],
    "text-ui-md": ["0.9375rem", "dimension"],
    "text-ui-lg": ["1.0625rem", "dimension"],
    "text-ui-xl": ["1.25rem", "dimension"],
    "text-ui-2xl": ["1.5rem", "dimension"],
    "text-ui-3xl": ["1.875rem", "dimension"],
    "leading-tight": ["1.25", "number"],
    "leading-base": ["1.45", "number"],
    "leading-vi-display": ["1.3", "number"],
    "space-1": ["4px", "dimension"],
    "space-2": ["8px", "dimension"],
    "space-3": ["12px", "dimension"],
    "space-4": ["16px", "dimension"],
    "space-6": ["24px", "dimension"],
    "space-8": ["32px", "dimension"],
    // --radius: 0.75rem trong globals.css; công thức ở @theme inline: sm ×0.6, md ×0.8, lg ×1.
    "radius-sm": ["0.45rem", "dimension"],
    "radius-md": ["0.6rem", "dimension"],
    "radius-lg": ["0.75rem", "dimension"],
    // H-05 (Tiến, 18/12/2026): góc khung và góc nút, luật nền số 3 của DESIGN.md.
    "radius-frame": ["18px", "dimension"],
    "radius-control": ["8px", "dimension"],
    "radius-full": ["999px", "dimension"],
    "duration-fast": ["120ms", "duration"],
    "duration-base": ["160ms", "duration"],
    "duration-slow": ["240ms", "duration"],
    "duration-theme": ["200ms", "duration"],
    "ease-out": ["cubic-bezier(0.23, 1, 0.32, 1)", "cubicBezier"],
    "ease-in-out": ["cubic-bezier(0.77, 0, 0.175, 1)", "cubicBezier"],
    // H-18: gạch chéo của ô vùng im lặng (T026).
    "pattern-silent-gap": ["6px", "dimension"],
    "pattern-silent-angle": ["45", "number"],
  };

  const actual = {};
  const walk = (node) => {
    for (const [key, value] of Object.entries(node)) {
      if (key.startsWith("$")) continue;
      if (value && typeof value === "object") {
        if (typeof value.$value === "string") actual[key] = [value.$value, value.$type];
        else walk(value);
      }
    }
  };
  walk(tokens.base ?? {});
  assert.deepEqual(actual, expected);

  // Bốn bóng vật liệu (kính, đổ, mặt nhám, ghim) thêm ở F41 T011/T018; `shadow-float` là bóng mềm của H-07.
  const SHADOWS = ["shadow-control", "shadow-drop", "shadow-float", "shadow-glass-rim", "shadow-overlay", "shadow-pin", "shadow-raised"];
  for (const theme of tokens.$themes) {
    const shadow = tokens[theme].shadow ?? {};
    assert.deepEqual(Object.keys(shadow).sort(), SHADOWS, `nhóm shadow ${theme}`);
    for (const name of SHADOWS) {
      assert.equal(shadow[name].$type, "shadow", `${name} ${theme}`);
      assert.ok(String(shadow[name].$value).length > 0, `${name} ${theme} thiếu giá trị`);
    }
  }
  assert.equal(tokens.dark.shadow["shadow-raised"].$value, "none");
  assert.equal(tokens.dark.shadow["shadow-overlay"].$value, "none");
  assert.notEqual(tokens.light.shadow["shadow-raised"].$value, "none");
  assert.notEqual(tokens.light.shadow["shadow-overlay"].$value, "none");
});

test("repo tokens equal globals.css", () => {
  const css = readFileSync(new URL("src/app/globals.css", web), "utf8");
  const tokens = JSON.parse(readFileSync(new URL("src/design/tokens.json", web), "utf8"));

  const darkBlock = css.match(/(?:^|\n):root\s*\{([^}]*)\}/);
  const lightBlock = css.match(/:root\[data-theme="light"\],\s*\.theme-light\s*\{([^}]*)\}/);
  assert.ok(darkBlock, "thiếu khối :root tối");
  assert.ok(lightBlock, "thiếu khối sáng :root[data-theme=light]");

  const dark = leafMap(tokens.dark);
  const light = leafMap(tokens.light);
  for (const [name, value] of hexVars(darkBlock[1])) {
    assert.ok(dark[name], `tokens.json thiếu token tối ${name}`);
    assert.equal(dark[name].$value, value, `token tối ${name}`);
  }
  for (const [name, value] of hexVars(lightBlock[1])) {
    assert.ok(light[name], `tokens.json thiếu token sáng ${name}`);
    assert.equal(light[name].$value, value, `token sáng ${name}`);
  }
});

test("one value drives css and map", () => {
  const dir = mkdtempSync(join(tmpdir(), "tokens-one-value-"));
  try {
    // Chép tệp token thật sang thư mục tạm rồi đổi hai màu đi cả CSS lẫn bản đồ.
    const tokens = JSON.parse(readFileSync(new URL("src/design/tokens.json", web), "utf8"));
    for (const theme of tokens.$themes) {
      tokens[theme].color.priority.p1.$value = "#010203";
      tokens[theme].color.map["map-primary"].$value = "#040506";
    }
    mkdirSync(join(dir, "src", "design"), { recursive: true });
    writeFileSync(join(dir, "src", "design", "tokens.json"), `${JSON.stringify(tokens, null, 2)}\n`);

    const built = spawnSync(process.execPath, [BUILD, "--root", dir], { encoding: "utf8" });
    assert.equal(built.status, 0, built.stderr);

    const css = readFileSync(join(dir, "src", "app", "tokens.css"), "utf8");
    const ts = readFileSync(join(dir, "src", "design", "tokens.ts"), "utf8");
    const darkBlock = css.slice(0, css.indexOf(':root[data-theme="light"]'));
    const lightBlock = css.slice(css.indexOf(':root[data-theme="light"]'), css.indexOf("@media"));
    for (const [block, theme] of [
      [darkBlock, "tối"],
      [lightBlock, "sáng"],
    ]) {
      assert.match(block, /--p1: #010203;/, `tokens.css ${theme} phải mang giá trị mới`);
      assert.match(block, /--map-primary: #040506;/, `tokens.css ${theme} phải mang giá trị mới`);
    }
    assert.equal(ts.match(/"p1": "#010203"/g)?.length, 2, "tokens.ts phải mang giá trị mới ở cả hai chủ đề");
    assert.equal(ts.match(/"map-primary": "#040506"/g)?.length, 2, "tokens.ts phải mang giá trị mới ở cả hai chủ đề");

    // Bản đồ đọc đúng tệp đó: không còn màu hex/rgb/hsl/oklch viết thẳng trong components/map.
    const mapDir = fileURLToPath(new URL("src/components/map", web));
    const hits = readdirSync(mapDir)
      .filter((name) => /\.(ts|tsx)$/.test(name))
      .flatMap((name) => scanSource(`src/components/map/${name}`, readFileSync(join(mapDir, name), "utf8"), ["D-COLOR"]));
    assert.deepEqual(
      hits.map((hit) => `${hit.path}:${hit.line}:${hit.col} ${hit.match}`),
      [],
      "components/map phải đọc màu từ token, không viết thẳng",
    );
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("map colours come from the token source", () => {
  const src = readFileSync(new URL("src/components/map/geo.ts", web), "utf8");
  const tokens = JSON.parse(readFileSync(new URL("src/design/tokens.json", web), "utf8"));

  const body = src.match(/MAP_COLORS\s*=\s*\{([\s\S]*?)\}\s*as const/);
  assert.ok(body, "thiếu MAP_COLORS trong geo.ts");
  const entries = [...body[1].matchAll(/(\w+)\s*:\s*TOKENS\.(\w+)\["([\w-]+)"\]/g)].map((match) => [
    match[1],
    match[2],
    match[3],
  ]);
  assert.equal(entries.length, 14, "MAP_COLORS phải có 14 màu trỏ về token");

  const perTheme = new Map(tokens.$themes.map((theme) => [theme, leafMap(tokens[theme])]));
  for (const [key, theme, name] of entries) {
    assert.ok(perTheme.has(theme), `MAP_COLORS.${key} trỏ tới chủ đề lạ "${theme}"`);
    for (const [branch, leaves] of perTheme) {
      const token = leaves[name];
      assert.ok(token, `tokens.json thiếu token \`${name}\` ở chủ đề ${branch} (MAP_COLORS.${key})`);
      assert.equal(token.$type, "color", `token \`${name}\` phải là màu`);
    }
  }

  // Mức ưu tiên dùng đúng token nhóm priority, không phải một bản màu chép tay.
  const priority = { P1: "p1", CHO_NGUOI_DUYET: "review", P2: "p2", P3: "p3" };
  for (const [key, name] of Object.entries(priority)) {
    assert.ok(entries.some(([entryKey, entryTheme, entryName]) => entryKey === key && entryTheme === "dark" && entryName === name));
  }
});
