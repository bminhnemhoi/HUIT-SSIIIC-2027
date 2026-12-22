import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { wcagContrast } from 'culori';
import { measure, renderTable, writeDesignMdSection } from './check-contrast.mjs';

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
});

test('pair with unknown token fails', () => {
  const tokens = {
    $themes: ['light'],
    light: { color: { ink: color('#111111') } },
  };
  const pairs = [{ fg: 'ink', bg: 'khong-co', kind: 'text', themes: ['light'] }];

  assert.throws(() => measure(tokens, pairs), /khong-co/);
});
