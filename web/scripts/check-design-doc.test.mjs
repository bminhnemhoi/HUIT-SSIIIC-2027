import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { measure, renderTable } from './check-contrast.mjs';
import { baseTable, checkDoc, tokenTable } from './check-design-doc.mjs';

const TOKENS_START = '<!-- tokens:start -->';
const TOKENS_END = '<!-- tokens:end -->';
const SCALE_START = '<!-- scale:start -->';
const SCALE_END = '<!-- scale:end -->';
const CONTRAST_START = '<!-- contrast:start -->';
const CONTRAST_END = '<!-- contrast:end -->';
const SCRIPT = fileURLToPath(new URL('./check-design-doc.mjs', import.meta.url));

const colour = (value) => value;

// Every business value the checker knows must have its token; the fixture carries them
// so a correct document scores zero errors, and each test breaks exactly one rule.
const SPECS = [
  ['p1-ink', '#a3262b', '#f29a92', 'Chữ mức P1 trên nền nhẹ cùng mức.'],
  ['p1-soft', '#f6dfdb', '#3a2220', 'Nền nhẹ cho mức P1.'],
  ['p1', '#b8322b', '#e0574f', 'Ghim P1.'],
  ['review', '#ddb02c', '#d9a92e', 'Dấu chờ duyệt.'],
  ['p2', '#cf6a1f', '#db7535', 'Ghim P2.'],
  ['p3', '#6e6a63', '#8f887c', 'Ghim P3.'],
  ['risk-1', '#6f9fd0', '#6f9fd0', 'Cấp rủi ro 1.'],
  ['risk-2', '#d6c16a', '#d6c16a', 'Cấp rủi ro 2.'],
  ['risk-3', '#d4843a', '#d4843a', 'Cấp rủi ro 3.'],
  ['risk-4', '#b02e4c', '#b02e4c', 'Cấp rủi ro 4.'],
  ['risk-5', '#7d4596', '#7d4596', 'Cấp rủi ro 5.'],
  ['source-live', '#111111', '#eeeeee', 'Nguồn live.'],
  ['source-cached', '#222222', '#dddddd', 'Nguồn cached.'],
  ['source-rules', '#333333', '#cccccc', 'Nguồn rules.'],
  ['mode-online', '#444444', '#bbbbbb', 'Chế độ online.'],
  ['mode-degraded', '#555555', '#aaaaaa', 'Chế độ degraded.'],
  ['mode-offline', '#666666', '#999999', 'Chế độ offline.'],
  ['household-chua-ro', '#070707', '#f0f0f0', 'Hộ chưa rõ.'],
  ['household-mat-lien-lac', '#080808', '#efefef', 'Hộ mất liên lạc.'],
  ['household-o-lai-an-toan', '#090909', '#eeeeee', 'Hộ ở lại an toàn.'],
  ['household-da-so-tan', '#0a0a0a', '#ededed', 'Hộ đã sơ tán.'],
  ['household-can-ho-tro', '#0b0b0b', '#ececec', 'Hộ cần hỗ trợ.'],
  ['household-da-kiem-tra', '#0c0c0c', '#ebebeb', 'Hộ đã kiểm tra.'],
  ['water-duoi-0-5m', '#5689b0', '#5689b0', 'Nước dưới 0,5 m.'],
  ['water-0-5-1m', '#6f9fd0', '#6f9fd0', 'Nước 0,5–1 m.'],
  ['water-1-2m', '#7fb0d6', '#7fb0d6', 'Nước 1–2 m.'],
  ['water-tren-2m', '#8fb8d8', '#8fb8d8', 'Nước trên 2 m.'],
];

function tokensFixture({ decisions = {}, omit = [] } = {}) {
  const light = {};
  const dark = {};
  for (const [name, lightValue, darkValue, description] of SPECS) {
    if (omit.includes(name)) continue;
    const decision = decisions[name] ?? 'H-01';
    light[name] = {
      $type: 'color',
      $value: colour(lightValue),
      $description: description,
      $extensions: { cuunan: { decision } },
    };
    dark[name] = { $type: 'color', $value: colour(darkValue), $extensions: { cuunan: { decision } } };
  }
  return {
    $themes: ['light', 'dark'],
    light: { color: light },
    dark: { color: dark },
    base: {
      space: {
        'space-4': {
          $type: 'dimension',
          $value: '16px',
          $description: 'Nhịp 16.',
          $extensions: { cuunan: { usage: ['queue'], decision: 'H-01' } },
        },
      },
    },
  };
}

const pairsFixture = () => [{ fg: 'p1-ink', bg: 'p1-soft', kind: 'text', themes: ['light', 'dark'] }];

function buildDoc(tokens, pairs) {
  return [
    '# Thiết kế',
    '',
    TOKENS_START,
    tokenTable(tokens, pairs),
    TOKENS_END,
    '',
    SCALE_START,
    baseTable(tokens),
    SCALE_END,
    '',
    CONTRAST_START,
    renderTable(measure(tokens, pairs)),
    CONTRAST_END,
    '',
    '## Hướng đã chốt',
    '- **H-01** · Người chốt: Lâm Tiến · Ngày: 14/12/2026 · Nền và chữ.',
    '',
    '## Chưa chốt',
    '- **N-01** · Người quyết: Lâm Tiến · Chọn phông.',
    '',
    '## Ngoại lệ',
    '- **X-01** · Bản đồ dùng màu riêng.',
    '',
  ].join('\n');
}

function base() {
  const tokens = tokensFixture();
  const pairs = pairsFixture();
  return { tokens, pairs, markdown: buildDoc(tokens, pairs) };
}

function replaceBody(doc, start, end, body) {
  const open = doc.indexOf(start) + start.length;
  const close = doc.indexOf(end);
  return `${doc.slice(0, open)}\n${body}\n${doc.slice(close)}`;
}

const runDoc = (doc, { tokens, pairs } = base()) => checkDoc({ tokens, pairs, markdown: doc });

test('token missing in DESIGN.md', () => {
  const { tokens, pairs, markdown } = base();
  const doc = markdown
    .split('\n')
    .filter((line) => !line.startsWith('| `p1-ink` |'))
    .join('\n');

  assert.deepEqual(checkDoc({ tokens, pairs, markdown: doc }), ['thiếu dòng token `p1-ink`']);
});

test('extra row in DESIGN.md', () => {
  const { markdown } = base();
  const doc = replaceBody(
    markdown,
    TOKENS_START,
    TOKENS_END,
    `${tokenTable(base().tokens, base().pairs)}\n| \`khong-co\` | \`#000000\` | \`#000000\` | — | Thêm. |`,
  );

  assert.deepEqual(runDoc(doc), ['dòng thừa `khong-co` (không có token)']);
});

test('base tokens are listed in DESIGN.md', () => {
  const { tokens, pairs } = base();
  const doc = buildDoc(tokens, pairs);
  assert.match(doc, /\| `space-4` \| `16px` \| queue \|/);
  assert.deepEqual(checkDoc({ tokens, pairs, markdown: doc }), []);

  const missing = doc
    .split('\n')
    .filter((line) => !line.startsWith('| `space-4` |'))
    .join('\n');
  assert.deepEqual(checkDoc({ tokens, pairs, markdown: missing }), ['thiếu dòng thang `space-4`']);

  const wrongValue = doc.replace('| `space-4` | `16px` |', '| `space-4` | `15px` |');
  assert.deepEqual(checkDoc({ tokens, pairs, markdown: wrongValue }), [
    'thang `space-4` sai giá trị: `15px` (cần `16px`)',
  ]);

  const wrongUsage = doc.replace('| `space-4` | `16px` | queue |', '| `space-4` | `16px` | — |');
  assert.deepEqual(checkDoc({ tokens, pairs, markdown: wrongUsage }), [
    'thang `space-4` sai chỗ dùng: `—` (cần `queue`)',
  ]);

  const withoutScale = doc.replace(SCALE_START, '<!-- scale-missing -->');
  assert.deepEqual(checkDoc({ tokens, pairs, markdown: withoutScale }), [
    `thiếu dấu ${SCALE_START}`,
  ]);
});

test('value mismatch is reported', () => {
  const { tokens, pairs, markdown } = base();
  assert.ok(markdown.includes('`#a3262b`'));
  const doc = markdown.replace('| `p1-ink` | `#a3262b` |', '| `p1-ink` | `#000000` |');

  assert.deepEqual(checkDoc({ tokens, pairs, markdown: doc }), [
    'token `p1-ink` sai giá trị sáng: `#000000` (cần `#a3262b`)',
  ]);
});

test('stale contrast table is reported', () => {
  const doc = replaceBody(base().markdown, CONTRAST_START, CONTRAST_END, '| Phép | Cũ |');

  assert.deepEqual(runDoc(doc), ['bảng tương phản khác kết quả hiện tại']);
});

test('settled item needs person and date', () => {
  const doc = base().markdown.replace(
    '- **H-01** · Người chốt: Lâm Tiến · Ngày: 14/12/2026 · Nền và chữ.',
    '- **H-01** · Nền và chữ.',
  );

  assert.deepEqual(runDoc(doc), ['dòng H-01 thiếu người chốt', 'dòng H-01 thiếu ngày dd/mm/yyyy']);
});

test('open item needs an owner', () => {
  const doc = base().markdown.replace(
    '- **N-01** · Người quyết: Lâm Tiến · Chọn phông.',
    '- **N-01** · Chọn phông.',
  );

  assert.deepEqual(runDoc(doc), ['dòng N-01 thiếu người quyết']);
});

test('exceptions use the X prefix', () => {
  const doc = base()
    .markdown.replace('- **X-01** · Bản đồ dùng màu riêng.', '- Bản đồ dùng màu riêng.')
    .replace('- **N-01** · Người quyết: Lâm Tiến · Chọn phông.', '- **N-01** · Người quyết: Lâm Tiến · Chọn phông.\n- **X-02** · Lạc mục.');

  assert.deepEqual(runDoc(doc), [
    'dòng trong "Ngoại lệ" không có mã X-NN: Bản đồ dùng màu riêng.',
    'mã X-02 nằm ngoài mục "Ngoại lệ"',
  ]);
});

test('decision points to open item', () => {
  const baseDoc = base();
  const openTokens = tokensFixture({ decisions: { p1: 'N-01' } });
  const openDoc = buildDoc(openTokens, baseDoc.pairs);
  assert.deepEqual(checkDoc({ tokens: openTokens, pairs: baseDoc.pairs, markdown: openDoc }), [
    'token `p1` có decision N-01 trỏ tới mục Chưa chốt',
  ]);

  const strayTokens = tokensFixture({ decisions: { p1: 'H-99' } });
  const strayDoc = buildDoc(strayTokens, baseDoc.pairs);
  assert.deepEqual(checkDoc({ tokens: strayTokens, pairs: baseDoc.pairs, markdown: strayDoc }), [
    'token `p1` có decision H-99 không có trong "Hướng đã chốt"',
  ]);
});

test('vocab value without token', () => {
  const pairs = pairsFixture();
  const tokens = tokensFixture({ omit: ['mode-online'] });
  const doc = buildDoc(tokens, pairs);

  assert.deepEqual(checkDoc({ tokens, pairs, markdown: doc }), [
    'thiếu token `mode-online` cho giá trị nghiệp vụ ONLINE',
  ]);
});

test('write fills both tables and keeps the rest', () => {
  const dir = mkdtempSync(join(tmpdir(), 'design-doc-'));
  try {
    const tokens = tokensFixture();
    const pairs = pairsFixture();
    const tokensFile = join(dir, 'tokens.json');
    const pairsFile = join(dir, 'pairs.json');
    const designFile = join(dir, 'DESIGN.md');
    writeFileSync(tokensFile, JSON.stringify(tokens));
    writeFileSync(pairsFile, JSON.stringify(pairs));

    const before = [
      '# Tài liệu riêng',
      '',
      'Đoạn giữ nguyên.',
      '',
      TOKENS_START,
      'cũ',
      TOKENS_END,
      '',
      SCALE_START,
      'cũ',
      SCALE_END,
      '',
      CONTRAST_START,
      'cũ',
      CONTRAST_END,
      '',
      '## Hướng đã chốt',
      '- **H-01** · Người chốt: Lâm Tiến · Ngày: 14/12/2026 · Nền và chữ.',
      '',
      '## Chưa chốt',
      '- **N-01** · Người quyết: Lâm Tiến · Chọn phông.',
      '',
      '## Ngoại lệ',
      '- **X-01** · Bản đồ dùng màu riêng.',
      '',
    ].join('\n');
    writeFileSync(designFile, before);

    execFileSync(
      process.execPath,
      [SCRIPT, '--design', designFile, '--tokens', tokensFile, '--pairs', pairsFile, '--write'],
      { stdio: 'pipe' },
    );

    const after = readFileSync(designFile, 'utf8');
    assert.ok(after.includes('# Tài liệu riêng'));
    assert.ok(after.includes('Đoạn giữ nguyên.'));
    assert.ok(after.includes('| `p1-ink` | `#a3262b` | `#f29a92` | 5.75 / 6.86 | Chữ mức P1 trên nền nhẹ cùng mức. |'));
    assert.ok(after.includes('| `space-4` | `16px` | queue |'));
    assert.ok(after.includes('| p1-ink trên p1-soft | light |'));
    assert.deepEqual(checkDoc({ tokens, pairs, markdown: after }), []);

    const brokenFile = join(dir, 'BROKEN.md');
    const broken = before.replace(CONTRAST_START, '<!-- contrast-missing -->');
    writeFileSync(brokenFile, broken);
    let status = 0;
    try {
      execFileSync(
        process.execPath,
        [SCRIPT, '--design', brokenFile, '--tokens', tokensFile, '--pairs', pairsFile, '--write'],
        { stdio: 'pipe' },
      );
    } catch (error) {
      status = error.status;
    }
    assert.equal(status, 1);
    assert.equal(readFileSync(brokenFile, 'utf8'), broken);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('repo DESIGN.md in sync', () => {
  const read = (path) => readFileSync(new URL(path, import.meta.url), 'utf8');
  const tokens = JSON.parse(read('../src/design/tokens.json'));
  const pairs = JSON.parse(read('../src/design/contrast-pairs.json'));
  const markdown = read('../../DESIGN.md');

  assert.deepEqual(checkDoc({ tokens, pairs, markdown }), []);

  // Mỗi phép màu còn trượt có một mục "Hướng đã chốt" ghi đúng số đo.
  const lines = markdown.split(/\r?\n/);
  const settled = lines.slice(lines.indexOf('## 12. Hướng đã chốt'), lines.indexOf('## 13. Chưa chốt'));
  for (const row of JSON.parse(read('./design-baseline.json')).contrast) {
    const entry = settled.find((line) => line.startsWith(`- **${row.decision}**`));
    assert.ok(entry, `DESIGN.md thiếu ${row.decision} cho ${row.check}`);
    const measured = row.measured.replace('.', ',');
    assert.ok(entry.includes(measured), `${row.decision} chưa ghi số đo ${measured} của ${row.check} [${row.theme}, ${row.sim}]`);
  }
});
