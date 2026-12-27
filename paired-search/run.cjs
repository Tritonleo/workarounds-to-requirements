// Each request is a fresh parse. Return data only, never evaluate parser output.
const fs = require('node:fs');
const lib = require('./bundle.cjs');
const app = process.argv[2];
function run([text,opts]) {
  try {
    if (app === 'PapaParse') return lib.parse(text, opts).data;
    if (app === 'markdown-it') return (lib.default || lib)('commonmark').render(text);
    return new lib.HtmlRenderer().render(new lib.Parser().parse(text));
  } catch (e) { return {exception:e.name}; }
}
const docs = JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(docs.map(run)));
