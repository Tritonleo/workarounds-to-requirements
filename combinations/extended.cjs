// Fixed parser options across all snapshots in each history.
const fs = require('node:fs')
const app = require(process.argv[2])
const convert = process.argv[3] === 'marked'
  ? text => app(text, {headerIds:false, mangle:false, gfm:false, breaks:false})
  : text => new (app.Converter || app.converter)({noHeaderId:true}).makeHtml(text)
for (const text of fs.readFileSync(0,'utf8').split('\0').slice(0,-1)) {
  process.stdout.write(convert(text)+'\0')
}
