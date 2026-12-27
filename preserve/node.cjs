const fs = require('node:fs');
const lib = require('./bundle.cjs');
const [op,opts,probes] = JSON.parse(fs.readFileSync(0,'utf8'));
const f = op === 'plural' || op === 'singular' ? lib[op] : (lib.default || lib);
if (typeof f !== 'function') throw Error('unavailable operation');
const run = s => {
  try {
    // Some historical validators fill defaults into the options object.
    const v = Object.keys(opts).length ? f(s,structuredClone(opts)) : f(s);
    return v === undefined ? {exception:'undefined'} : v;
  } catch(e) {
    return {exception:e.name};
  }
};
process.stdout.write(JSON.stringify(probes.map(run)));
