// Extract only data from the two human-authored fixture arrays at PapaParse 4.1.3.
const src = require('node:fs').readFileSync(0,'utf8');
const cases = {};
for (const name of ['CORE_PARSER_TESTS', 'PARSE_TESTS']) {
  const source = src.split('var '+name+' = [')[1].split('\n];')[0];
  const rows = require('node:vm').runInNewContext('['+source+']', {
    RECORD_SEP: String.fromCharCode(30), UNIT_SEP: String.fromCharCode(31), Papa: {}
  });
  rows.forEach((r,i) => {
    if (r.expected?.data && !r.expected?.errors?.length) {
      cases[name[0].toLowerCase()+(i+1)] = [r.input, r.config || {}, r.expected.data];
    }
  });
}
process.stdout.write(JSON.stringify(cases));
