// Run separately from deterministic replays. Single process, warm timed loop.
import { thresholds, warnings, allThresholds, pixels, upstream } from './probes.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import { performance } from 'node:perf_hooks';

const js = fs
  .readFileSync('results/corpus.csv', 'utf8')
  .trim()
  .split('\n')
  .slice(1, 13)
  .map((row) =>
    fs.readFileSync('node_modules/style-new/lib/rules/' + row.split(',')[0] + '/index.mjs', 'utf8'),
  );
const assets = upstream();
const result = {
  node: process.version,
  cpu: os.cpus()[0].model,
  platform: process.platform,
  test: 'new version only; first 12 rule files sorted, both upstream PNG pairs; ms per full batch',
  samples: [],
};

for (const [name, inputs, xs, methods] of [
  ['eslint9', js, [5, 10, 15, 20], ['cell', 'row', 'scores']],
  ['pixel7', assets, thresholds, ['cell', 'row']],
]) {
  function run(mode) {
    const start = performance.now(),
      out = [];
    for (const src of inputs) {
      function count(t) {
        return name === 'pixel7' ? pixels(1, src, t, false) : warnings(1, src, t).length;
      }
      const scores = mode === 'scores' ? allThresholds(1, src, xs) : null;
      for (const [i, x] of xs.entries()) {
        const shared = mode === 'row' ? count(x) : scores?.[i];
        for (let y = 0; y < 4; y++) {
          out.push((mode === 'cell' ? count(x) : shared) > y);
        }
      }
    }
    return [performance.now() - start, out];
  }
  const [, reference] = run('row');
  for (const mode of methods) assert.deepEqual(run(mode)[1], reference);
  for (let block = 0; block < 12; block++) {
    for (let j = 0; j < methods.length; j++) {
      const mode = methods[(j + block) % methods.length];
      const [ms, out] = run(mode);
      assert.deepEqual(out, reference);
      result.samples.push({ name, block, order: j, mode, ms: Number(ms.toFixed(4)) });
    }
  }
  console.log(name, 'complete');
}
fs.writeFileSync(process.argv[2] || 'results/bench.json', JSON.stringify(result, null, 2) + '\n');
