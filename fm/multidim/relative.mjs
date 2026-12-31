// Every old acceptance signature observed on the external corpus.
// Construct possible extensions from scratch. Never mutate the 127 source files.
import { warnings } from './probes.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';

const levels = [5, 10, 15, 20];
const corpus = fs.readFileSync('results/corpus.csv', 'utf8').trim().split('\n').slice(1);
const signatures = [
  ...new Set(
    corpus.map((line) =>
      line
        .split(',')
        .slice(2, 6)
        .map((s) => Math.min(4, Number(s)))
        .join(''),
    ),
  ),
].sort();
const shapes = fs
  .readFileSync('results/shapes.csv', 'utf8')
  .trim()
  .split('\n')
  .slice(1)
  .map((line) => line.split(',')[0]);
function scores(counts) {
  return [1, 2, 3, 4].map((j) => 1 + 5 * Array.from(counts, Number).filter((h) => h >= j).length);
}
const records = ['old,new,old_scores,new_scores,verified_old,verified_new'];
for (const old of signatures)
  for (const after of shapes) {
    if (Array.from(old).some((h, i) => h > after[i])) continue;
    const v = scores(old),
      w = scores(after);
    const code = v
      .map(
        (k, i) =>
          'function f' +
          i +
          '(a){' +
          'if(a){a=a.x;}'.repeat(k - 1) +
          'return a' +
          '?.x'.repeat(w[i] - k) +
          ';}',
      )
      .join('\n');
    const [pre, post] = [0, 1].map((t) => levels.map((x) => warnings(t, code, x).length).join(''));
    assert.equal(pre, old);
    assert.equal(post, after);
    records.push([old, after, v.join(':'), w.join(':'), pre, post].join(','));
  }
fs.writeFileSync('results/relative.csv', records.join('\n') + '\n');
console.log(signatures.length, 'prior signatures', records.length - 1, 'executable pairs');
