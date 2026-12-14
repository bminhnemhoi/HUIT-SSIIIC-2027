// Kiểm thử lệnh dựng token: dựng CSS/TS, tính tất định, luật kiểm và khớp với mã đang có.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { buildCss, buildTs, validate } from "./build-tokens.mjs";

const web = new URL("..", import.meta.url);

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
            $extensions: { cuunan: { usage: [], decision: "H-01" } },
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

test("map tokens equal MAP_COLORS", () => {
  const src = readFileSync(new URL("src/components/map/geo.ts", web), "utf8");
  const tokens = JSON.parse(readFileSync(new URL("src/design/tokens.json", web), "utf8"));

  const body = src.match(/MAP_COLORS\s*=\s*\{([\s\S]*?)\}\s*as const/);
  assert.ok(body, "thiếu MAP_COLORS trong geo.ts");
  const colors = {};
  for (const match of body[1].matchAll(/(\w+)\s*:\s*"(#[0-9a-fA-F]{6})"/g)) {
    colors[match[1]] = match[2];
  }
  assert.equal(Object.keys(colors).length, 14, "MAP_COLORS phải có 14 màu");

  const mapNames = {
    none: "map-incident-none",
    ink: "map-ink",
    cream: "map-label",
    primary: "map-primary",
    route: "map-route",
    flood: "map-flood",
    floodLine: "map-flood-line",
    paper: "map-paper",
    grid: "map-grid",
    gridMajor: "map-grid-major",
  };
  const dark = leafMap(tokens.dark);
  const light = leafMap(tokens.light);
  for (const [key, name] of Object.entries(mapNames)) {
    assert.ok(dark[name] && light[name], `tokens.json thiếu token map ${name}`);
    assert.equal(dark[name].$value, colors[key], `map tối ${name}`);
    assert.equal(light[name].$value, colors[key], `map sáng ${name}`);
  }

  const priority = { P1: "p1", CHO_NGUOI_DUYET: "review", P2: "p2", P3: "p3" };
  for (const [key, name] of Object.entries(priority)) {
    assert.equal(dark[name].$value, colors[key], `mức tối ${name}`);
  }
});
