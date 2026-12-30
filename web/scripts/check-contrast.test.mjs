import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { wcagContrast } from 'culori';
import { compareKnown, measure, renderTable, writeDesignMdSection } from './check-contrast.mjs';

const repo = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const REPO_TOKENS = repo('../src/design/tokens.json');
const REPO_PAIRS = repo('../src/design/contrast-pairs.json');
const REPO_KNOWN = repo('./design-baseline.json').contrast;
const REPO_RESULTS = measure(REPO_TOKENS, REPO_PAIRS);
const THEMES = ['light', 'dark'];
const SIMS = ['mắt thường', 'thiếu lục', 'thiếu đỏ'];

const color = ($value, fallback) => ({
  $type: 'color',
  $value,
  ...(fallback ? { $extensions: { cuunan: { fallback } } } : {}),
});

test('computes wcag ratio on fallback', () => {
  const tokens = {
    $themes: ['light'],
    light: {
      color: {
        paper: color('#ffffff'),
        black: color('#000000'),
        grey: color('oklch(0.55 0 0)', '#888888'),
      },
    },
  };
  const pairs = [
    { fg: 'black', bg: 'paper', kind: 'text', themes: ['light'] },
    { fg: 'grey', bg: 'paper', kind: 'text', themes: ['light'] },
  ];

  const results = measure(tokens, pairs);

  const blackOnWhite = results.find((r) => r.fg === 'black' && r.bg === 'paper');
  assert.equal(blackOnWhite.measured.toFixed(2), '21.00');
  assert.equal(blackOnWhite.ok, true);

  // oklch token: measure both the OKLCH value and its sRGB fallback, keep the lower ratio.
  const greyOnWhite = results.find((r) => r.fg === 'grey' && r.bg === 'paper');
  const onFallback = wcagContrast('#888888', '#ffffff');
  const onOklch = wcagContrast('oklch(0.55 0 0)', '#ffffff');
  assert.ok(greyOnWhite.measured <= onFallback + 1e-9);
  assert.ok(greyOnWhite.measured <= onOklch + 1e-9);
  assert.ok(Math.abs(greyOnWhite.measured - Math.min(onFallback, onOklch)) < 1e-9);
  assert.equal(greyOnWhite.ok, false);
});

test('flags delta E below threshold', () => {
  const tokens = {
    $themes: ['light'],
    light: {
      color: {
        priority: {
          p1: color('#b8322b'),
          p2: color('#b8322b'),
          p3: color('#6e6a63'),
          review: color('#7a5900'),
        },
      },
    },
  };

  const results = measure(tokens, []);

  const p1p2 = results.find(
    (r) => r.kind === 'deltaE' && r.a === 'p1' && r.b === 'p2' && r.sim === 'mắt thường',
  );
  assert.ok(p1p2, 'expected a p1–p2 delta E row');
  assert.equal(p1p2.ok, false);
  assert.ok(p1p2.measured < 10);

  const skippedRisk = results.find((r) => r.skipped && r.note === 'chưa có token: risk-1');
  assert.ok(skippedRisk, 'missing risk tokens must be reported as skipped');
  assert.equal(skippedRisk.ok, null);
  assert.equal(
    results.filter((r) => r.ok === false).every((r) => r.kind === 'deltaE'),
    true,
  );
});

test('writes table between markers', () => {
  const dir = mkdtempSync(join(tmpdir(), 'contrast-'));
  try {
    const file = join(dir, 'DESIGN.md');
    writeFileSync(
      file,
      '# Thiết kế\n\nTrước bảng.\n\n<!-- contrast:start -->\nnội dung cũ\n<!-- contrast:end -->\n\nSau bảng.\n',
    );
    const table = renderTable([
      {
        check: 'ink trên background',
        theme: 'light',
        sim: '—',
        display: '15.00',
        thresholdDisplay: '4.5',
        ok: true,
      },
    ]);

    writeDesignMdSection(file, table);
    const text = readFileSync(file, 'utf8');

    assert.ok(text.startsWith('# Thiết kế'));
    assert.ok(text.includes('<!-- contrast:start -->'));
    assert.ok(text.includes('<!-- contrast:end -->'));
    assert.ok(text.includes('| ink trên background | light |'));
    assert.ok(!text.includes('nội dung cũ'));
    assert.ok(text.includes('Trước bảng.'));
    assert.ok(text.includes('Sau bảng.'));

    const noMarkers = join(dir, 'NO-MARKERS.md');
    writeFileSync(noMarkers, '# Không có dấu\n');
    assert.throws(() => writeDesignMdSection(noMarkers, table), /contrast:start/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('no pure black or white', () => {
  const tokens = {
    $themes: ['light'],
    light: {
      color: {
        background: color('#000000'),
        panel: color('#211e1a'),
        chrome: color('#ffffff'),
      },
    },
  };

  const results = measure(tokens, []);
  const surface = (name) => results.find((r) => r.kind === 'surface' && r.name === name);

  assert.equal(surface('background').ok, false);
  assert.equal(surface('panel').ok, true);
  assert.equal(surface('chrome').ok, false);

  // Tệp token của kho: ba nền lớn ở cả hai chủ đề.
  const rows = REPO_RESULTS.filter((r) => r.kind === 'surface');
  assert.deepEqual(
    rows.map((r) => [r.theme, r.name, r.ok]),
    THEMES.flatMap((theme) => ['background', 'panel', 'chrome'].map((name) => [theme, name, true])),
  );
});

test('dark accent less saturated', () => {
  const tokens = {
    $themes: ['light', 'dark'],
    light: { color: { primary: color('#3f3a8f') } },
    dark: { color: { primary: color('#a9a4f0') } },
  };

  const row = measure(tokens, []).find((r) => r.kind === 'saturation');
  assert.ok(row, 'expected a saturation row');
  assert.equal(row.ok, true);

  const flipped = {
    $themes: ['light', 'dark'],
    light: { color: { primary: color('#5b5670') } },
    dark: { color: { primary: color('#8f5cf0') } },
  };
  assert.equal(measure(flipped, []).find((r) => r.kind === 'saturation').ok, false);

  const repoRow = REPO_RESULTS.find((r) => r.kind === 'saturation');
  assert.equal(repoRow.ok, true, `primary của kho: ${repoRow.display}`);
});

test('pair with unknown token fails', () => {
  const tokens = {
    $themes: ['light'],
    light: { color: { ink: color('#111111') } },
  };
  const pairs = [{ fg: 'ink', bg: 'khong-co', kind: 'text', themes: ['light'] }];

  assert.throws(() => measure(tokens, pairs), /khong-co/);
});

// Từ đây trở xuống đo tệp token thật của kho (F41 T023, T032), đủ hai chủ đề trong $themes.

const deltaRows = (a, b) => REPO_RESULTS.filter((r) => r.kind === 'deltaE' && r.a === a && r.b === b);

/** Mỗi cặp phải được đo đủ hai chủ đề và ba cách nhìn; phép trượt phải nằm trong danh sách đã ghi nhận. */
function assertMeasured(pairs) {
  assert.deepEqual(REPO_TOKENS.$themes, THEMES);
  for (const [a, b] of pairs) {
    const rows = deltaRows(a, b);
    assert.deepEqual(
      rows.map((r) => `${r.theme} ${r.sim}`),
      THEMES.flatMap((theme) => SIMS.map((sim) => `${theme} ${sim}`)),
      `${a} ↔ ${b} chưa được đo đủ`,
    );
  }
  const wanted = new Set(pairs.map(([a, b]) => `${a} ↔ ${b}`));
  assert.deepEqual(
    compareKnown(REPO_RESULTS.filter((r) => wanted.has(r.check)), REPO_KNOWN.filter((r) => wanted.has(r.check))),
    [],
  );
}

test('text pairs meet AA in both themes', () => {
  assert.deepEqual(REPO_TOKENS.$themes, THEMES);
  const rows = REPO_RESULTS.filter((r) => r.kind === 'contrast');
  const low = rows.filter((r) => !r.ok).map((r) => `${r.check} [${r.theme}] ${r.display} < ${r.threshold}`);
  assert.deepEqual(low, []);

  for (const pair of REPO_PAIRS) {
    const themes = rows.filter((r) => r.fg === pair.fg && r.bg === pair.bg).map((r) => r.theme);
    assert.deepEqual(themes, THEMES, `${pair.fg} trên ${pair.bg} phải đo ở cả hai chủ đề`);
  }
  // Chữ của giao diện phải được đo trên mọi nền thường dùng; thiếu cặp thì màu đó không được canh.
  const declared = new Set(REPO_PAIRS.filter((p) => p.kind === 'text').map((p) => `${p.fg} trên ${p.bg}`));
  const missing = ['ink', 'ink-soft', 'ink-faint', 'primary', 'p1-ink', 'review-ink', 'p2-ink', 'p3-ink', 'ok-ink']
    .flatMap((fg) => ['background', 'panel', 'card', 'sheet'].map((bg) => `${fg} trên ${bg}`))
    .filter((pair) => !declared.has(pair));
  assert.deepEqual(missing, []);

  // Token chữ còn lại phải có ít nhất một cặp. Chữ vẽ trên ảnh bản đồ (map-*, vnmap-*) không có một nền cố định.
  const measured = new Set(REPO_PAIRS.filter((p) => p.kind === 'text').map((p) => p.fg));
  const inks = Object.values(REPO_TOKENS.light.color)
    .flatMap((group) => Object.keys(group))
    .filter((name) => /^ink|foreground$|-ink$|^on-solid$/.test(name) && !/^(vn)?map-/.test(name));
  assert.ok(inks.length >= 15, inks.join(', '));
  assert.deepEqual(inks.filter((name) => !measured.has(name)), []);
});

test('priority vs risk delta E', () => {
  const risks = [1, 2, 3, 4, 5].map((level) => `risk-${level}`);
  assertMeasured([
    ...['p1', 'review', 'p2', 'p3'].flatMap((priority) => risks.map((risk) => [priority, risk])),
    ['p1', 'p2'],
    ['p1', 'review'],
    ['p1', 'p3'],
  ]);
});

test('adjacent risk levels', () => {
  assertMeasured([1, 2, 3, 4].map((level) => [`risk-${level}`, `risk-${level + 1}`]));
});

test('household unknown is not safe hue', () => {
  const pairs = ['household-chua-ro', 'household-mat-lien-lac'].flatMap((unknown) =>
    ['household-o-lai-an-toan', 'household-da-so-tan'].map((safe) => [unknown, safe]),
  );
  // Cặp này không có phép nào được ghi nhận trượt.
  assert.deepEqual(REPO_KNOWN.filter((r) => r.check.includes('household')), []);
  assertMeasured(pairs);
  for (const [a, b] of pairs) {
    const hues = REPO_RESULTS.filter((r) => r.kind === 'hue' && r.a === a && r.b === b);
    assert.deepEqual(hues.map((r) => [r.theme, r.ok]), THEMES.map((theme) => [theme, true]), `${a} ↔ ${b}`);
  }

  // Hộ chưa rõ mang màu xanh của hộ an toàn thì cả hai phép đều trượt.
  const twin = structuredClone(REPO_TOKENS);
  twin.dark.color.household['household-chua-ro'].$value = '#3fae8c';
  const bad = measure(twin, []).filter((r) => r.ok === false && r.a === 'household-chua-ro' && r.theme === 'dark');
  assert.ok(bad.some((r) => r.kind === 'deltaE') && bad.some((r) => r.kind === 'hue'));
});

test('recorded colour failures match the real ones exactly', () => {
  assert.deepEqual(compareKnown(REPO_RESULTS, REPO_KNOWN), []);

  const row = { kind: 'deltaE', check: 'a ↔ b', theme: 'dark', sim: 'thiếu lục', display: '12.00', thresholdDisplay: '15', ok: false };
  const known = { check: 'a ↔ b', theme: 'dark', sim: 'thiếu lục', measured: '12.00', decision: 'H-16' };
  const only = (results, list) => {
    const problems = compareKnown(results, list);
    assert.equal(problems.length, 1, problems.join('\n'));
    return problems[0];
  };
  assert.deepEqual(compareKnown([row], [known]), []);
  assert.match(only([row], []), /chưa ghi nhận/);
  assert.match(only([{ ...row, display: '11.00' }], [known]), /ghi 12\.00, nay 11\.00/);
  assert.match(only([{ ...row, ok: true }], [known]), /đã đạt/);
  assert.match(only([row], [{ ...known, decision: 'N-02' }]), /thiếu mã mục H-NN/);
  // Cặp chữ–nền không bao giờ được ghi nhận.
  assert.match(only([{ ...row, kind: 'contrast' }], [known]), /không được ghi nhận/);
});
