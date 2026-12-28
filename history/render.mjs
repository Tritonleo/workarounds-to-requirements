import { readFileSync } from 'node:fs';
import { Marked } from './src/marked.ts';
const input = JSON.parse(readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(input.map(x => {
  try { return new Marked({gfm:false,pedantic:false}).parse(x); }
  catch { return null; }
})));
