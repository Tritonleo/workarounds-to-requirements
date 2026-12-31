import {
  levels,
  thresholds,
  warnings,
  program,
  tiles,
  pixels,
  upstream,
  allThresholds,
} from './probes.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import styleOld from 'style-old';
import styleNew from 'style-new';
fs.mkdirSync('results', { recursive: true });
const sum = (x) => createHash('sha256').update(x).digest('hex');
function save(name, records) {
  fs.writeFileSync('results/' + name + '.json', JSON.stringify(records, null, 2) + '\n');
}
function lint(code, xs) {
  return [0, 1].map((i) => {
    const row = xs.map((x) => warnings(i, code, x).length);
    assert.deepEqual(row, allThresholds(i, code, xs));
    return row;
  });
}
async function css(code, opts) {
  const out = [];
  for (const engine of [styleOld, styleNew]) {
    const counts = [];
    for (const d of levels) {
      const res = await engine.lint({
        code,
        config: {
          rules: {
            'max-nesting-depth': [d, { ...opts, severity: 'warning' }],
          },
        },
      });
      const r = res.results[0];
      assert.equal(r.invalidOptionWarnings.length, 0);
      assert.equal(r.parseErrors.length, 0);
      assert.ok(r.warnings.every((m) => m.rule === 'max-nesting-depth' && m.severity === 'warning'));
      counts.push(r.warnings.length);
    }
    out.push(counts);
  }
  return out;
}
const issue18060 =
  "function a(x){return x?.a?.b?.c?.d?.e?.f;}\nfunction b(x){const {a='',b=0}=x;}\nfunction c(a='',b=0){}";
const issue18432 = 'function a(x){return a?.b?.c?.d;}';
const selectors =
  '.button {color:green; &:hover, &:focus {color:blue;} &[disabled] { &, &:hover, &:focus {color:grey;} }}';
const combined = { ignoreRules: ['&'], ignore: ['pseudo-classes'] };
const assets = upstream();
const upstreamRows = {
  eslint18060: lint(issue18060, levels),
  eslint18432: lint(issue18432, levels),
  style7873: await css(selectors, combined),
  styleControl: await css(selectors, { ignoreRules: ['&'] }),
  pixel: assets.map((t) =>
    [0, 1, 2, 3].map((i) => [0.05, ...thresholds].map((x) => pixels(i, t, x, false))),
  ),
};
assert.equal(upstreamRows.eslint18060[0][1], 0);
assert.equal(upstreamRows.eslint18060[1][1], 3);
assert.equal(upstreamRows.eslint18432[1][2], 1);
assert.equal(upstreamRows.style7873[0][0], 1);
assert.equal(upstreamRows.style7873[1][0], 0);
assert.equal(upstreamRows.styleControl[1][0], 1);
assert.equal(upstreamRows.pixel[0][0][0], 0);
assert.equal(upstreamRows.pixel[0][1][0], 6);
assert.equal(upstreamRows.pixel[1][1][0], 32896);
save('upstream', upstreamRows);
console.log(upstreamRows);

// Independent check of the two actual command-line warning thresholds.
const cli = [];
for (const v of [8, 9])
  for (const x of levels)
    for (const y of [0, 1, 2, 3]) {
      const argv = [
        'node_modules/eslint' + v + '/bin/eslint.js',
        v === 8 ? '--no-eslintrc' : '--no-config-lookup',
        '--stdin',
        '--max-warnings',
        String(y),
        '--rule',
        'complexity: [warn, ' + x + ']',
      ];
      if (v === 8) argv.push('--parser-options', '{"ecmaVersion":2022}');
      let status = 0;
      try {
        execFileSync(process.execPath, argv, { input: issue18060, stdio: 'pipe' });
      } catch (e) {
        if (e.status !== 1) throw e;
        status = e.status;
      }
      assert.equal(status, Number(upstreamRows.eslint18060[v - 8][x - 1] > y));
      cli.push([v, x, y, status]);
    }
save('cli', cli);
const rows = [['shape', 'heights', 'eslint8', 'eslint9', 'pixel6', 'pixel7', 'pixel72', 'pixel72_off']];
for (let a = 4; a >= 0; a--)
  for (let b = a; b >= 0; b--)
    for (let c = b; c >= 0; c--)
      for (let d = c; d >= 0; d--) {
        const shape = [a, b, c, d];
        const h = levels.map((j) => shape.filter((n) => n >= j).length);
        const [old, next] = lint(program(h), levels);
        const ps = [0, 1, 2, 3].map((v) => thresholds.map((t) => pixels(v, tiles(h), t)));
        const zeros = [0, 0, 0, 0];
        assert.deepEqual([old, next, ...ps], [zeros, shape, zeros, shape, shape, zeros]);
        rows.push([shape, h, old, next, ...ps].map((z) => z.join('')));
      }
assert.equal(rows.length, 71);
fs.writeFileSync('results/shapes.csv', rows.map((row) => row.join(',')).join('\n') + '\n');

// Census of a frozen external source tree. No filtering on whether a rule changed.
const dir = 'node_modules/style-new/lib/rules';
const files = fs
  .readdirSync(dir)
  .sort()
  .filter((d) => fs.existsSync(dir + '/' + d + '/index.mjs'));
const corpus = [];
for (const file of files) {
  const code = fs.readFileSync(dir + '/' + file + '/index.mjs', 'utf8');
  const [old, next] = lint(code, [5, 10, 15, 20]);
  corpus.push([file, sum(code), ...old, ...next]);
}
fs.writeFileSync(
  'results/corpus.csv',
  ['rule,sha256,a5,a10,a15,a20,b5,b10,b15,b20', ...corpus.map((row) => row.join(','))].join('\n') + '\n',
);
console.log(
  'Real inputs:',
  files.length,
  'constructed shapes:',
  rows.length - 1,
  'CLI status checks:',
  cli.length,
);
