#!/usr/bin/env node
// F41 · Đo tương phản WCAG 2.x và khác biệt màu CIEDE2000 từ tệp token.
// Hợp đồng: specs/041-design-system/contracts/design-checks.md mục 2 và data-model.md mục 3.1, 3.3.
//
// node scripts/check-contrast.mjs [--tokens <tệp>] [--pairs <tệp>] [--baseline <tệp>] [--write-design-md <tệp DESIGN.md>]
//
// Mã thoát: 0 khi mọi phép đạt; 1 khi có phép trượt hoặc có lỗi. Với `--baseline` thì 0 khi các phép trượt đúng bằng danh
// sách đã ghi nhận.

import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import {
  wcagContrast,
  differenceCiede2000,
  filterDeficiencyDeuter,
  filterDeficiencyProt,
  converter,
  formatHex,
} from 'culori';

const HERE = dirname(fileURLToPath(import.meta.url));
const DEFAULT_TOKENS = resolve(HERE, '../src/design/tokens.json');
const DEFAULT_PAIRS = resolve(HERE, '../src/design/contrast-pairs.json');

export const CONTRAST_THRESHOLDS = { text: 4.5, large: 3, ui: 3 };
export const DELTA_THRESHOLDS = { p1p2: 10, default: 15 };

const SURFACES = ['background', 'panel', 'chrome'];
const PRIORITIES = ['p1', 'review', 'p2', 'p3'];
const RISKS = ['risk-1', 'risk-2', 'risk-3', 'risk-4', 'risk-5'];
// Hộ chưa rõ và hộ mất liên lạc không được trông giống hộ an toàn (AC-F41-12).
const HOUSEHOLD_UNKNOWN = ['household-chua-ro', 'household-mat-lien-lac'];
const HOUSEHOLD_SAFE = ['household-o-lai-an-toan', 'household-da-so-tan'];
export const HUE_THRESHOLD = 60;
/** Dưới độ bão hòa này màu coi như không có sắc. */
const ACHROMATIC = 0.03;

const SIMULATIONS = [
  { key: 'normal', label: 'mắt thường', apply: (c) => c },
  { key: 'deutan', label: 'thiếu lục', apply: filterDeficiencyDeuter(1) },
  { key: 'protan', label: 'thiếu đỏ', apply: filterDeficiencyProt(1) },
];

const deltaE = differenceCiede2000();
const toRgb = converter('rgb');
const toOklch = converter('oklch');

const clip01 = (x) => Math.min(1, Math.max(0, x));

// WCAG tính trên sRGB đã kẹp trong [0,1]; OKLCH ngoài gamut được kẹp trước khi đo.
const asSrgb = (c) => {
  const rgb = toRgb(c);
  return { mode: 'rgb', r: clip01(rgb.r), g: clip01(rgb.g), b: clip01(rgb.b) };
};

const contrast = (a, b) => wcagContrast(asSrgb(a), asSrgb(b));

const hexOf = (c) => formatHex(asSrgb(c)).toLowerCase();

const chroma = (c) => toOklch(asSrgb(c)).c;

/** Chênh sắc OKLCH, 0–180°. Một màu xám với một màu có sắc là khác họ (180°); hai màu xám là cùng họ (0°). */
function hueGap(a, b) {
  const [x, y] = [a, b].map((c) => toOklch(asSrgb(c)));
  const grey = [x, y].filter((c) => c.c < ACHROMATIC).length;
  if (grey > 0) return grey === 1 ? 180 : 0;
  const gap = Math.abs(x.h - y.h) % 360;
  return Math.min(gap, 360 - gap);
}

function assertColorSyntax(rep, name) {
  if (rep.startsWith('#') || /^oklch\(/i.test(rep)) return;
  throw new Error(`màu của token ${name} không hỗ trợ (cần #rrggbb hoặc oklch(...)): ${rep}`);
}

function tokenColor(node, name) {
  if (typeof node.$value !== 'string') {
    throw new Error(`token màu ${name} thiếu $value dạng chuỗi`);
  }
  const fallback = node.$extensions?.cuunan?.fallback;
  const hasFallback = typeof fallback === 'string' && fallback.length > 0;
  if (/^oklch\(/i.test(node.$value) && !hasFallback) {
    throw new Error(`token màu ${name} dùng oklch nhưng thiếu $extensions.cuunan.fallback`);
  }
  const reps = hasFallback ? [node.$value, fallback] : [node.$value];
  for (const rep of reps) assertColorSyntax(rep, name);
  return { value: node.$value, fallback: hasFallback ? fallback : null, reps };
}

// Tên token là khóa lá; độ sâu nhóm bất kỳ.
function collectColors(branch) {
  const out = new Map();
  const walk = (node, name) => {
    if (!node || typeof node !== 'object' || Array.isArray(node)) return;
    if (typeof node.$value === 'string') {
      if (node.$type === 'color' && name && !out.has(name)) out.set(name, tokenColor(node, name));
      return;
    }
    for (const [key, child] of Object.entries(node)) {
      if (key.startsWith('$')) continue;
      walk(child, key);
    }
  };
  walk(branch, undefined);
  return out;
}

function missingToken(results, base, missing) {
  results.push({
    ...base,
    skipped: true,
    ok: null,
    missing,
    note: missing.map((name) => `chưa có token: ${name}`).join('; '),
    display: '—',
  });
}

/**
 * Đo toàn bộ phép của hợp đồng và trả mảng kết quả.
 * Cặp trong `pairs` trỏ tới token không có là lỗi (ném lỗi).
 * Phép khác biệt màu thiếu token thì ghi một dòng "chưa có token: <tên>" và bỏ qua.
 */
export function measure(tokens, pairs = []) {
  if (!tokens || typeof tokens !== 'object') throw new Error('tệp token rỗng hoặc sai định dạng');
  if (!Array.isArray(pairs)) throw new Error('tệp cặp tương phản phải là mảng');

  const themes = Array.isArray(tokens.$themes) && tokens.$themes.length ? tokens.$themes : ['light'];
  const colors = new Map(themes.map((theme) => [theme, collectColors(tokens[theme] ?? {})]));
  const results = [];

  const lookup = (theme, name, where) => {
    const map = colors.get(theme);
    if (!map) throw new Error(`chủ đề ${theme} không có trong tệp token — ${where}`);
    const token = map.get(name);
    if (!token) throw new Error(`chưa có token: ${name} — ${where}`);
    return token;
  };

  // 1. Cặp tương phản khai báo: tính trên cả OKLCH và dự phòng sRGB, lấy tỉ lệ thấp hơn.
  for (const pair of pairs) {
    const threshold = CONTRAST_THRESHOLDS[pair.kind];
    if (!threshold) throw new Error(`loại cặp không hợp lệ: ${pair.kind} (${pair.fg} trên ${pair.bg})`);
    const themeList = Array.isArray(pair.themes) && pair.themes.length ? pair.themes : themes;
    const check = `${pair.fg} trên ${pair.bg}`;
    for (const theme of themeList) {
      const fg = lookup(theme, pair.fg, `cặp ${check}`);
      const bg = lookup(theme, pair.bg, `cặp ${check}`);
      let measured = Infinity;
      for (const f of fg.reps) {
        for (const b of bg.reps) measured = Math.min(measured, contrast(f, b));
      }
      results.push({
        kind: 'contrast',
        fg: pair.fg,
        bg: pair.bg,
        pairKind: pair.kind,
        check,
        theme,
        sim: '—',
        measured,
        display: measured.toFixed(2),
        threshold,
        thresholdDisplay: String(threshold),
        ok: measured >= threshold,
      });
    }
  }

  // 2. Khác biệt màu CIEDE2000 (mục 3.3), ba trạng thái nhìn.
  const deltaChecks = [
    { a: 'p1', b: 'p2', threshold: DELTA_THRESHOLDS.p1p2 },
    { a: 'p1', b: 'review', threshold: DELTA_THRESHOLDS.default },
    { a: 'p1', b: 'p3', threshold: DELTA_THRESHOLDS.default },
  ];
  for (const priority of PRIORITIES) {
    for (const risk of RISKS) deltaChecks.push({ a: priority, b: risk, threshold: DELTA_THRESHOLDS.default });
  }
  for (let i = 0; i < RISKS.length - 1; i++) {
    deltaChecks.push({ a: RISKS[i], b: RISKS[i + 1], threshold: DELTA_THRESHOLDS.default });
  }
  const householdChecks = HOUSEHOLD_UNKNOWN.flatMap((a) => HOUSEHOLD_SAFE.map((b) => ({ a, b })));
  for (const pair of householdChecks) deltaChecks.push({ ...pair, threshold: DELTA_THRESHOLDS.default });

  for (const theme of themes) {
    const map = colors.get(theme);
    for (const check of deltaChecks) {
      const base = {
        kind: 'deltaE',
        a: check.a,
        b: check.b,
        check: `${check.a} ↔ ${check.b}`,
        theme,
        sim: '—',
        threshold: check.threshold,
        thresholdDisplay: String(check.threshold),
      };
      const missing = [check.a, check.b].filter((name) => !map.has(name));
      if (missing.length) {
        missingToken(results, base, missing);
        continue;
      }
      const a = map.get(check.a);
      const b = map.get(check.b);
      for (const simulation of SIMULATIONS) {
        let measured = Infinity;
        for (const ra of a.reps) {
          for (const rb of b.reps) {
            measured = Math.min(measured, deltaE(simulation.apply(ra), simulation.apply(rb)));
          }
        }
        results.push({
          ...base,
          sim: simulation.label,
          measured,
          display: measured.toFixed(2),
          ok: measured >= check.threshold,
        });
      }
    }
  }

  // Hộ chưa rõ và hộ an toàn còn phải khác họ sắc; đo ở mắt thường, vì mô phỏng mù màu chỉ còn hai họ sắc.
  for (const theme of themes) {
    const map = colors.get(theme);
    for (const { a, b } of householdChecks) {
      const base = {
        kind: 'hue', a, b, check: `${a} ↔ ${b}: chênh sắc`, theme, sim: '—',
        threshold: HUE_THRESHOLD, thresholdDisplay: `${HUE_THRESHOLD}°`,
      };
      const missing = [a, b].filter((name) => !map.has(name));
      if (missing.length) {
        missingToken(results, base, missing);
        continue;
      }
      let measured = Infinity;
      for (const ra of map.get(a).reps) for (const rb of map.get(b).reps) measured = Math.min(measured, hueGap(ra, rb));
      results.push({ ...base, measured, display: `${measured.toFixed(0)}°`, ok: measured >= HUE_THRESHOLD });
    }
  }

  // 3. Nền lớn không tuyền sắc (AC-F41-20).
  for (const theme of themes) {
    const map = colors.get(theme);
    for (const name of SURFACES) {
      const base = { kind: 'surface', name, check: `${name} không tuyền sắc`, theme, sim: '—', measured: null, thresholdDisplay: '≠ #000000, ≠ #ffffff' };
      const token = map.get(name);
      if (!token) {
        missingToken(results, base, [name]);
        continue;
      }
      const hexes = token.reps.map(hexOf);
      const pure = hexes.some((hex) => hex === '#000000' || hex === '#ffffff');
      results.push({ ...base, display: hexes.join(' / '), ok: !pure });
    }
  }

  // 4. Nhấn tối giảm bão hòa (AC-F41-20).
  const lightPrimary = colors.get('light')?.get('primary');
  const darkPrimary = colors.get('dark')?.get('primary');
  const saturationBase = { kind: 'saturation', name: 'primary', check: 'primary: tối < sáng', theme: 'light ↔ dark', sim: '—' };
  if (!lightPrimary || !darkPrimary) {
    const missing = [];
    if (!lightPrimary) missing.push('primary (light)');
    if (!darkPrimary) missing.push('primary (dark)');
    missingToken(results, saturationBase, missing);
  } else {
    const darkChroma = Math.max(...darkPrimary.reps.map(chroma));
    const lightChroma = Math.min(...lightPrimary.reps.map(chroma));
    results.push({
      ...saturationBase,
      measured: darkChroma,
      display: `${darkChroma.toFixed(2)} < ${lightChroma.toFixed(2)}`,
      threshold: lightChroma,
      thresholdDisplay: `< ${lightChroma.toFixed(2)}`,
      ok: darkChroma < lightChroma,
    });
  }

  return results;
}

export function renderTable(results) {
  const rows = results.filter((result) => !result.skipped);
  const lines = [
    '| Phép | Chủ đề | Mô phỏng | Số đo | Ngưỡng | Kết quả |',
    '|---|---|---|---|---|---|',
    ...rows.map(
      (result) =>
        `| ${result.check} | ${result.theme} | ${result.sim} | ${result.display} | ${result.thresholdDisplay} | ${result.ok ? 'đạt' : 'KHÔNG'} |`,
    ),
  ];
  return lines.join('\n');
}

/**
 * So các phép trượt với danh sách đã ghi nhận (`contrast` trong design-baseline.json). Trả mảng câu báo lệch, rỗng là khớp.
 * Chỉ phép khác biệt màu được ghi nhận, kèm mã mục H-NN của DESIGN.md; cặp chữ–nền trượt thì luôn đỏ. Số đo phải trùng
 * số đã ghi, và phép đã đạt phải được bỏ khỏi danh sách.
 */
export function compareKnown(results, known) {
  const problems = [];
  const keyOf = (row) => `${row.check} [${row.theme}, ${row.sim}]`;
  const recorded = new Map(known.map((row) => [keyOf(row), row]));
  for (const row of known) {
    if (!/^H-\d{2}$/.test(row.decision ?? '')) problems.push(`${keyOf(row)}: thiếu mã mục H-NN của DESIGN.md`);
  }
  for (const result of results) {
    if (result.ok !== false) continue;
    const key = keyOf(result);
    const row = recorded.get(key);
    recorded.delete(key);
    if (result.kind !== 'deltaE') problems.push(`${key}: ${result.display}, ngưỡng ${result.thresholdDisplay}; phép này không được ghi nhận, phải sửa màu`);
    else if (!row) problems.push(`${key}: ${result.display}, ngưỡng ${result.thresholdDisplay}; chưa ghi nhận`);
    else if (row.measured !== result.display) problems.push(`${key}: ghi ${row.measured}, nay ${result.display}; cập nhật số ghi và mục ${row.decision}`);
  }
  for (const key of recorded.keys()) problems.push(`${key}: đã đạt hoặc không còn đo, bỏ khỏi danh sách ghi nhận`);
  return problems;
}

export function renderNotes(results) {
  const seen = new Set();
  const notes = [];
  for (const result of results) {
    for (const name of result.missing ?? []) {
      const line = `chưa có token: ${name}`;
      if (seen.has(line)) continue;
      seen.add(line);
      notes.push(line);
    }
  }
  return notes;
}

const START_MARKER = '<!-- contrast:start -->';
const END_MARKER = '<!-- contrast:end -->';

export function replaceSection(text, table) {
  const startAt = text.indexOf(START_MARKER);
  const endAt = text.indexOf(END_MARKER);
  if (startAt === -1 || endAt === -1 || endAt < startAt) {
    throw new Error(`DESIGN.md thiếu dấu ${START_MARKER} hoặc ${END_MARKER}`);
  }
  return `${text.slice(0, startAt + START_MARKER.length)}\n${table}\n${text.slice(endAt)}`;
}

export function writeDesignMdSection(file, table) {
  const text = readFileSync(file, 'utf8');
  writeFileSync(file, replaceSection(text, table), 'utf8');
}

const USAGE = `Dùng: node scripts/check-contrast.mjs [--tokens <tệp>] [--pairs <tệp>] [--baseline <tệp>] [--write-design-md <tệp DESIGN.md>]
Mặc định: src/design/tokens.json, src/design/contrast-pairs.json
--baseline: chỉ đỏ khi các phép trượt khác danh sách đã ghi nhận (scripts/design-baseline.json).`;

function parseArgs(argv) {
  const options = { tokens: DEFAULT_TOKENS, pairs: DEFAULT_PAIRS, baseline: null, writeDesignMd: null, help: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      options.help = true;
    } else if (['--tokens', '--pairs', '--baseline', '--write-design-md'].includes(arg)) {
      const value = argv[++i];
      if (!value) throw new Error(`${arg} cần một đường dẫn`);
      if (arg === '--tokens') options.tokens = resolve(value);
      else if (arg === '--pairs') options.pairs = resolve(value);
      else if (arg === '--baseline') options.baseline = resolve(value);
      else options.writeDesignMd = resolve(value);
    } else {
      throw new Error(`tham số không nhận ra: ${arg}`);
    }
  }
  return options;
}

function main(argv) {
  const options = parseArgs(argv);
  if (options.help) {
    console.log(USAGE);
    return 0;
  }

  const tokens = JSON.parse(readFileSync(options.tokens, 'utf8'));
  const pairs = JSON.parse(readFileSync(options.pairs, 'utf8'));
  const results = measure(tokens, pairs);
  const table = renderTable(results);
  if (options.writeDesignMd) writeDesignMdSection(options.writeDesignMd, table);

  console.log(table);
  const notes = renderNotes(results);
  if (notes.length) {
    console.log('');
    for (const note of notes) console.log(note);
  }

  const failed = results.filter((result) => result.ok === false);
  const skipped = results.filter((result) => result.skipped).length;
  console.log('');
  console.log(`Tổng: ${results.length - skipped} phép đo, ${failed.length} trượt, ${skipped} bỏ qua.`);
  if (failed.length) {
    const names = failed.map((result) => `${result.check} [${result.theme}${result.sim === '—' ? '' : `, ${result.sim}`}]`);
    console.log(`Trượt: ${names.join('; ')}`);
  }
  if (options.baseline) {
    const { contrast: known } = JSON.parse(readFileSync(options.baseline, 'utf8'));
    if (!Array.isArray(known)) throw new Error('tệp ghi nhận thiếu phần "contrast"');
    const problems = compareKnown(results, known);
    for (const problem of problems) console.log(`Lệch: ${problem}`);
    if (!problems.length) console.log(`${known.length} phép trượt đã ghi nhận, không có phép mới.`);
    return problems.length ? 1 : 0;
  }
  return failed.length ? 1 : 0;
}

const invokedPath = process.argv[1] ? resolve(process.argv[1]) : '';
const selfPath = fileURLToPath(import.meta.url);
const samePath = process.platform === 'win32' ? invokedPath.toLowerCase() === selfPath.toLowerCase() : invokedPath === selfPath;

if (samePath) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (error) {
    console.error(`Lỗi: ${error.message}`);
    process.exitCode = 1;
  }
}
