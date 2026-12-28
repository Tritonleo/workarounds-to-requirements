"use strict";
const fs = require("node:fs");
const [dir, app] = process.argv.slice(2);
const pkg = require(dir + "/lib/index.js");
function render(text) {
  try {
    const y = app === "commonmark.js"
      ? new pkg.HtmlRenderer().render(new (pkg.Parser || pkg.DocParser)().parse(text))
      : new pkg("commonmark").render(text);
    return typeof y === "string" ? y : null;
  } catch { return null; }
}
process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0, "utf8")).map(render)));
