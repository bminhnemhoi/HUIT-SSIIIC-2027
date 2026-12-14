#!/usr/bin/env node
// F41 · Kiểm tài liệu DESIGN.md khớp tệp token: bảng token, bảng tương phản, mục quyết định
// và từ vựng nghiệp vụ. Dùng lại phép đo của check-contrast.mjs, không chép công thức.
//
// node scripts/check-design-doc.mjs [--design <tệp>] [--tokens <tệp>] [--pairs <tệp>] [--write]
//
// Mã thoát: 0 khi khớp, 1 khi lệch hoặc thiếu tệp.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { measure, renderTable } from './check-contrast.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const DEFAULT_TOKENS = resolve(HERE, '../src/design/tokens.json');
const DEFAULT_PAIRS = resolve(HERE, '../src/design/contrast-pairs.json');
const DEFAULT_DESIGN = resolve(HERE, '../../DESIGN.md');

const TOKENS_START = '<!-- tokens:start -->';
const TOKENS_END = '<!-- tokens:end -->';
const SCALE_START = '<!-- scale:start -->';
const SCALE_END = '<!-- scale:end -->';
const CONTRAST_START = '<!-- contrast:start -->';
const CONTRAST_END = '<!-- contrast:end -->';

const HEADER = '| Token | Sáng | Tối | Tương phản thấp nhất (sáng / tối) | Dùng cho |';
const SEPARATOR = '|---|---|---|---|---|';

const SCALE_HEADER = '| Token | Giá trị | Chỗ dùng |';
const SCALE_SEPARATOR = '|---|---|---|';

const SECTION_NAMES = ['Hướng đã chốt', 'Chưa chốt', 'Ngoại lệ'];
const SECTION_H = 'Hướng đã chốt';
const SECTION_N = 'Chưa chốt';
const SECTION_X = 'Ngoại lệ';

const HOUSEHOLD = ['chua_ro', 'mat_lien_lac', 'o_lai_an_toan', 'da_so_tan', 'can_ho_tro', 'da_kiem_tra'];
const WATER = ['water-duoi-0-5m', 'water-0-5-1m', 'water-1-2m', 'water-tren-2m'];

// Giá trị nghiệp vụ → tên token phải có trong tokens.json. Thêm giá trị mới thì thêm ở đây.
export const VOCAB = [
  ['P1', 'p1'],
  ['CHO_NGUOI_DUYET', 'review'],
  ['P2', 'p2'],
  ['P3', 'p3'],
  ['live', 'source-live'],
  ['cached', 'source-cached'],
  ['rules', 'source-rules'],
  ['ONLINE', 'mode-online'],
  ['DEGRADED', 'mode-degraded'],
  ['OFFLINE', 'mode-offline'],
  ...['1', '2', '3', '4', '5'].map((level) => [level, `risk-${level}`]),
  ...HOUSEHOLD.map((value) => [value, `household-${value.replace(/_/g, '-')}`]),
  ...WATER.map((value) => [value, value]),
];

const CODE = { H: /\bH-(\d{2})\b/, N: /\bN-(\d{2})\b/, X: /\bX-(\d{2})\b/ };

const isToken = (node) =>
  node !== null && typeof node === 'object' && !Array.isArray(node) && typeof node.$value === 'string';

/** Danh sách [tên lá, token] của một nhánh, theo thứ tự trong tệp. */
function tokenList(branch) {
  const out = [];
  const walk = (node, name) => {
    if (!node || typeof node !== 'object' || Array.isArray(node)) return;
    if (isToken(node)) {
      if (name) out.push({ name, token: node });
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

/** Số tương phản thấp nhất theo từng chủ đề của mỗi token đứng ở vế fg. */
function contrastMinima(tokens, pairs) {
  const minima = new Map();
  for (const row of measure(tokens, pairs)) {
    if (row.kind !== 'contrast' || !Number.isFinite(row.measured)) continue;
    if (!minima.has(row.fg)) minima.set(row.fg, new Map());
    const perTheme = minima.get(row.fg);
    const previous = perTheme.get(row.theme);
    perTheme.set(row.theme, previous === undefined ? row.measured : Math.min(previous, row.measured));
  }
  return minima;
}

function contrastCell(minima, name) {
  const perTheme = minima.get(name);
  if (!perTheme) return '—';
  const value = (theme) => {
    const measured = perTheme.get(theme);
    return measured === undefined ? '—' : measured.toFixed(2);
  };
  return `${value('light')} / ${value('dark')}`;
}

function quote(value) {
  return value === '—' ? '—' : `\`${value}\``;
}

/** Các dòng của bảng token dưới dạng dữ liệu, theo thứ tự tokens.json. */
export function tokenTableRows(tokens, pairs = []) {
  const minima = contrastMinima(tokens, pairs);
  const dark = new Map(tokenList(tokens.dark ?? {}).map(({ name, token }) => [name, token.$value]));
  return tokenList(tokens.light ?? {}).map(({ name, token }) => ({
    name,
    light: token.$value,
    dark: dark.get(name) ?? '—',
    contrast: contrastCell(minima, name),
    description: typeof token.$description === 'string' ? token.$description : '',
  }));
}

/** Bảng token dạng markdown, không kèm dấu bao. */
export function tokenTable(tokens, pairs = []) {
  const rows = tokenTableRows(tokens, pairs).map(
    (row) => `| \`${row.name}\` | ${quote(row.light)} | ${quote(row.dark)} | ${row.contrast} | ${row.description} |`,
  );
  return [HEADER, SEPARATOR, ...rows].join('\n');
}

/** Các dòng của bảng thang (nhánh base) dưới dạng dữ liệu, theo thứ tự tokens.json. */
export function baseTableRows(tokens) {
  return tokenList(tokens.base ?? {}).map(({ name, token }) => ({
    name,
    value: token.$value,
    usage: Array.isArray(token.$extensions?.cuunan?.usage) ? token.$extensions.cuunan.usage.join(', ') : '',
  }));
}

/** Bảng thang chữ, khoảng cách, bo góc, bóng, chuyển động dạng markdown, không kèm dấu bao. */
export function baseTable(tokens) {
  const rows = baseTableRows(tokens).map((row) => `| \`${row.name}\` | \`${row.value}\` | ${row.usage} |`);
  return [SCALE_HEADER, SCALE_SEPARATOR, ...rows].join('\n');
}

function normalize(text) {
  const lines = text
    .replace(/\r\n/g, '\n')
    .split('\n')
    .map((line) => line.trimEnd());
  while (lines.length > 0 && lines[0].trim() === '') lines.shift();
  while (lines.length > 0 && lines[lines.length - 1].trim() === '') lines.pop();
  return lines.join('\n');
}

function sectionBody(markdown, startMarker, endMarker) {
  const startAt = markdown.indexOf(startMarker);
  const endAt = markdown.indexOf(endMarker);
  if (startAt === -1 || endAt === -1 || endAt < startAt) return null;
  return markdown.slice(startAt + startMarker.length, endAt);
}

/** Rows of a markdown table: header and separator dropped. */
function parseTable(body) {
  const rows = [];
  for (const raw of body.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line.startsWith('|')) continue;
    const cells = line
      .slice(1, line.endsWith('|') ? -1 : undefined)
      .split('|')
      .map((cell) => cell.trim());
    if (cells[0] === 'Token') continue;
    if (cells.every((cell) => /^:?-{3,}:?$/.test(cell))) continue;
    const name = cells[0].replace(/`/g, '').trim();
    if (!name) continue;
    rows.push({
      name,
      light: cells[1]?.replace(/`/g, '').trim() ?? '',
      dark: cells[2]?.replace(/`/g, '').trim() ?? '',
      contrast: cells[3] ?? '',
      description: cells[4] ?? '',
    });
  }
  return rows;
}

/** Rows of the scale table: name, value, usage. */
function parseScaleTable(body) {
  const rows = [];
  for (const raw of body.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line.startsWith('|')) continue;
    const cells = line
      .slice(1, line.endsWith('|') ? -1 : undefined)
      .split('|')
      .map((cell) => cell.trim());
    if (cells[0] === 'Token') continue;
    if (cells.every((cell) => /^:?-{3,}:?$/.test(cell))) continue;
    const name = cells[0].replace(/`/g, '').trim();
    if (!name) continue;
    rows.push({
      name,
      value: (cells[1] ?? '').replace(/`/g, '').trim(),
      usage: (cells[2] ?? '').trim(),
    });
  }
  return rows;
}

function matchSection(title) {
  const name = title
    .trim()
    .replace(/^\d+\.\s*/, '')
    .replace(/\s*\([^)]*\)\s*$/, '')
    .trim();
  return SECTION_NAMES.includes(name) ? name : null;
}

/** Gom dòng theo mục; dòng trước mục đầu tiên không thuộc mục nào. */
function collectSections(markdown) {
  const sections = new Map(SECTION_NAMES.map((name) => [name, []]));
  let current = null;
  for (const line of markdown.replace(/\r\n/g, '\n').split('\n')) {
    const heading = /^#{1,6}\s+(.*)$/.exec(line);
    if (heading) {
      current = matchSection(heading[1]);
      continue;
    }
    if (current) sections.get(current).push(line);
  }
  return sections;
}

const isBullet = (line) => /^\s*[-*]\s+/.test(line);

const bulletText = (line) => line.replace(/^\s*[-*]\s+/, '').trim();

function codeOf(line, prefix) {
  const match = CODE[prefix].exec(line);
  return match ? `${prefix}-${match[1]}` : null;
}

function fieldValue(line, label) {
  const match = new RegExp(`${label}:\\s*([^·]*)`).exec(line);
  return match ? match[1].trim() : '';
}

/** Kiểm tài liệu; trả mảng lỗi (rỗng là khớp). */
export function checkDoc({ tokens, pairs = [], markdown }) {
  const errors = [];
  const text = String(markdown ?? '');

  const tokenBody = sectionBody(text, TOKENS_START, TOKENS_END);
  const scaleBody = sectionBody(text, SCALE_START, SCALE_END);
  const contrastBody = sectionBody(text, CONTRAST_START, CONTRAST_END);
  if (tokenBody === null) errors.push(`thiếu dấu ${TOKENS_START}`);
  if (scaleBody === null) errors.push(`thiếu dấu ${SCALE_START}`);
  if (contrastBody === null) errors.push(`thiếu dấu ${CONTRAST_START}`);

  if (tokenBody !== null) {
    const expected = tokenTableRows(tokens, pairs);
    const actual = new Map(parseTable(tokenBody).map((row) => [row.name, row]));
    for (const row of expected) {
      const seen = actual.get(row.name);
      if (!seen) {
        errors.push(`thiếu dòng token \`${row.name}\``);
        continue;
      }
      actual.delete(row.name);
      if (seen.light !== row.light) {
        errors.push(`token \`${row.name}\` sai giá trị sáng: \`${seen.light}\` (cần \`${row.light}\`)`);
      }
      if (seen.dark !== row.dark) {
        errors.push(`token \`${row.name}\` sai giá trị tối: \`${seen.dark}\` (cần \`${row.dark}\`)`);
      }
      if (seen.contrast.trim() !== row.contrast) {
        errors.push(`token \`${row.name}\` sai tương phản: \`${seen.contrast.trim()}\` (cần \`${row.contrast}\`)`);
      }
      if (seen.description.trim() !== row.description) {
        errors.push(`token \`${row.name}\` sai mô tả: \`${seen.description.trim()}\` (cần \`${row.description}\`)`);
      }
    }
    for (const name of actual.keys()) errors.push(`dòng thừa \`${name}\` (không có token)`);
  }

  if (scaleBody !== null) {
    const expected = baseTableRows(tokens);
    const actual = new Map(parseScaleTable(scaleBody).map((row) => [row.name, row]));
    for (const row of expected) {
      const seen = actual.get(row.name);
      if (!seen) {
        errors.push(`thiếu dòng thang \`${row.name}\``);
        continue;
      }
      actual.delete(row.name);
      if (seen.value !== row.value) {
        errors.push(`thang \`${row.name}\` sai giá trị: \`${seen.value}\` (cần \`${row.value}\`)`);
      }
      if (seen.usage !== row.usage) {
        errors.push(`thang \`${row.name}\` sai chỗ dùng: \`${seen.usage}\` (cần \`${row.usage}\`)`);
      }
    }
    for (const name of actual.keys()) errors.push(`dòng thang thừa \`${name}\` (không có token)`);
  }

  if (contrastBody !== null) {
    const expected = normalize(renderTable(measure(tokens, pairs)));
    if (normalize(contrastBody) !== expected) errors.push('bảng tương phản khác kết quả hiện tại');
  }

  const sections = collectSections(text);
  const counts = new Map();
  const bump = (code) => counts.set(code, (counts.get(code) ?? 0) + 1);
  const settled = new Set();

  for (const line of sections.get(SECTION_H)) {
    if (!isBullet(line)) continue;
    const code = codeOf(line, 'H');
    if (!code) continue;
    settled.add(code);
    bump(code);
    if (!fieldValue(line, 'Người chốt')) errors.push(`dòng ${code} thiếu người chốt`);
    if (!/^\d{2}\/\d{2}\/\d{4}$/.test(fieldValue(line, 'Ngày'))) {
      errors.push(`dòng ${code} thiếu ngày dd/mm/yyyy`);
    }
  }

  for (const line of sections.get(SECTION_N)) {
    if (!isBullet(line)) continue;
    const code = codeOf(line, 'N');
    if (!code) continue;
    bump(code);
    if (!fieldValue(line, 'Người quyết')) errors.push(`dòng ${code} thiếu người quyết`);
  }

  for (const line of sections.get(SECTION_X)) {
    if (!isBullet(line)) continue;
    const code = codeOf(line, 'X');
    if (!code) {
      errors.push(`dòng trong "Ngoại lệ" không có mã X-NN: ${bulletText(line)}`);
      continue;
    }
    bump(code);
  }

  for (const [name, lines] of sections) {
    if (name === SECTION_X) continue;
    for (const line of lines) {
      if (!isBullet(line)) continue;
      const code = codeOf(line, 'X');
      if (code) errors.push(`mã ${code} nằm ngoài mục "Ngoại lệ"`);
    }
  }

  for (const [code, count] of counts) {
    if (count > 1) errors.push(`mã ${code} bị trùng`);
  }

  const lightTokens = [...tokenList(tokens.light ?? {}), ...tokenList(tokens.base ?? {})];
  const names = new Set(lightTokens.map(({ name }) => name));
  for (const { name, token } of lightTokens) {
    const decision = token.$extensions?.cuunan?.decision;
    if (typeof decision !== 'string') continue;
    if (CODE.N.test(decision)) {
      errors.push(`token \`${name}\` có decision ${decision} trỏ tới mục Chưa chốt`);
    } else if (CODE.H.test(decision) && !settled.has(decision)) {
      errors.push(`token \`${name}\` có decision ${decision} không có trong "Hướng đã chốt"`);
    }
  }

  for (const [value, tokenName] of VOCAB) {
    if (!names.has(tokenName)) errors.push(`thiếu token \`${tokenName}\` cho giá trị nghiệp vụ ${value}`);
  }

  return errors;
}

function fillSection(text, startMarker, endMarker, body) {
  const startAt = text.indexOf(startMarker);
  const endAt = text.indexOf(endMarker);
  if (startAt === -1 || endAt === -1 || endAt < startAt) {
    throw new Error(`thiếu dấu ${startMarker} hoặc ${endMarker}`);
  }
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const block = body.split('\n').join(eol);
  return `${text.slice(0, startAt + startMarker.length)}${eol}${block}${eol}${text.slice(endAt)}`;
}

/** Ghi cả hai bảng vào giữa hai cặp dấu, giữ nguyên phần còn lại và kiểu xuống dòng. */
export function fillTables({ tokens, pairs = [], markdown }) {
  const text = String(markdown);
  for (const [start, end] of [
    [TOKENS_START, TOKENS_END],
    [SCALE_START, SCALE_END],
    [CONTRAST_START, CONTRAST_END],
  ]) {
    const startAt = text.indexOf(start);
    const endAt = text.indexOf(end);
    if (startAt === -1 || endAt === -1 || endAt < startAt) {
      throw new Error(`thiếu dấu ${start} hoặc ${end}`);
    }
  }
  const withTokens = fillSection(text, TOKENS_START, TOKENS_END, tokenTable(tokens, pairs));
  const withScale = fillSection(withTokens, SCALE_START, SCALE_END, baseTable(tokens));
  return fillSection(withScale, CONTRAST_START, CONTRAST_END, renderTable(measure(tokens, pairs)));
}

const USAGE = `Dùng: node scripts/check-design-doc.mjs [--design <tệp>] [--tokens <tệp>] [--pairs <tệp>] [--write]
Mặc định: ../DESIGN.md (gốc kho), src/design/tokens.json, src/design/contrast-pairs.json`;

function parseArgs(argv) {
  const options = { design: DEFAULT_DESIGN, tokens: DEFAULT_TOKENS, pairs: DEFAULT_PAIRS, write: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      options.help = true;
    } else if (arg === '--write') {
      options.write = true;
    } else if (arg === '--design' || arg === '--tokens' || arg === '--pairs') {
      const value = argv[++i];
      if (!value) throw new Error(`${arg} cần một đường dẫn`);
      if (arg === '--design') options.design = resolve(value);
      else if (arg === '--tokens') options.tokens = resolve(value);
      else options.pairs = resolve(value);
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
  if (!existsSync(options.design)) {
    console.log('DESIGN.md: chưa có tệp này');
    return 1;
  }

  const tokens = JSON.parse(readFileSync(options.tokens, 'utf8'));
  const pairs = JSON.parse(readFileSync(options.pairs, 'utf8'));
  const markdown = readFileSync(options.design, 'utf8');

  if (options.write) {
    writeFileSync(options.design, fillTables({ tokens, pairs, markdown }), 'utf8');
    console.log('DESIGN.md: đã ghi bảng token và bảng tương phản');
    return 0;
  }

  const errors = checkDoc({ tokens, pairs, markdown });
  for (const error of errors) console.log(`DESIGN.md: ${error}`);
  return errors.length > 0 ? 1 : 0;
}

const invokedPath = process.argv[1] ? resolve(process.argv[1]) : '';
const selfPath = fileURLToPath(import.meta.url);
const samePath =
  process.platform === 'win32' ? invokedPath.toLowerCase() === selfPath.toLowerCase() : invokedPath === selfPath;

if (samePath) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (error) {
    console.error(`Lỗi: ${error.message}`);
    process.exitCode = 1;
  }
}
