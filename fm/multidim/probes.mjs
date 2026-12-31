// Node 24. Pinned engines operate on local data only.
import { Linter as Old } from 'eslint8';
import { Linter as New } from 'eslint9';
import oldPixels from 'pixel-old';
import newPixels from 'pixel-new';
import switchPixels from 'pixel-switch';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import { PNG } from 'pngjs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';

export const levels = [1, 2, 3, 4],
  thresholds = [0.04, 0.1, 0.2, 0.3];
const engines = [Old, New].map((L) => new L({ configType: 'eslintrc' }));
export function warnings(which, code, max) {
  const messages = engines[which].verify(
    code,
    {
      parserOptions: { ecmaVersion: 2024, sourceType: 'module' },
      rules: { complexity: ['warn', max] },
    },
    { allowInlineConfig: false },
  );
  for (const m of messages) {
    assert.equal(m.ruleId, 'complexity', JSON.stringify(m));
    assert.equal(m.severity, 1);
  }
  return messages;
}
export function allThresholds(which, code, xs) {
  const list = warnings(which, code, Math.min(...xs)).map((m) => {
    const hit = m.message.match(/complexity of (\d+)/);
    assert.ok(hit, m.message);
    return Number(hit[1]);
  });
  return xs.map((x) => list.filter((v) => v > x).length);
}
export function program(heights) {
  return heights
    .map((h, i) => 'function f' + i + '(obj) { return obj' + '?.x'.repeat(h) + '; }')
    .join('\n');
}
export function tiles(heights) {
  const a = new Uint8Array(64).fill(255),
    b = a.slice();
  for (const [idx, h] of heights.entries()) {
    b[4 * [1, 2, 5, 6][idx] + 3] = [255, 232, 207, 174, 123][h];
  }
  return [a, b, 16, 1];
}
export function pixels(which, tuple, threshold, includeAA = true) {
  const [a, b, w, h] = tuple;
  const fn = [oldPixels, newPixels, switchPixels, switchPixels][which];
  const options = { threshold, includeAA };
  if (which === 3) options.checkerboard = false;
  return fn(a, b, null, w, h, options);
}

export function upstream() {
  const ref = '28b188930264f529255d1a390175f90ddc0e6c0f';
  const sums = {
    '5a': '4471266bd8207228789873bea8e7ec758ecea534be4716653e500e02d5089213',
    '5b': '8fa9b806d3b54ba311f97c083580f3d3045719e06411d12d4855b858d31d0681',
    '8a': '11b3e2bd17a519d1f4421559946432a844ba9412a334358da8f1a6a259940a17',
  };
  fs.mkdirSync('.work', { recursive: true });
  const files = {};
  for (const [key, sha] of Object.entries(sums)) {
    const path = '.work/' + key + '.png';
    if (!fs.existsSync(path))
      execFileSync('curl', [
        '-fsSL',
        '--max-time',
        '30',
        '--retry',
        '2',
        'https://raw.githubusercontent.com/mapbox/pixelmatch/' + ref + '/test/fixtures/' + key + '.png',
        '-o',
        path,
      ]);
    const buf = fs.readFileSync(path);
    assert.equal(createHash('sha256').update(buf).digest('hex'), sha);
    files[key] = PNG.sync.read(buf);
  }
  return ['5a', '8a'].map((id) => {
    const a = files[id],
      b = files['5b'];
    assert.equal(a.width, b.width);
    assert.equal(a.height, b.height);
    return [a.data, b.data, a.width, a.height];
  });
}
