'use strict'
const fs = require('node:fs')
const lib = require('./app.cjs')
const [name, cases] = JSON.parse(fs.readFileSync(0,'utf8'))
const match = name === 'minimatch' ? (lib.minimatch || lib.default || lib)
  : name === 'picomatch' ? lib.isMatch : lib.satisfies
if (typeof match !== 'function') throw Error('No match function')
const values = cases.map(([spec, input, options]) => {
  try {
    const result = match(input, spec, {...options})
    if (typeof result !== 'boolean') return 'nonboolean'
    return result
  } catch (e) { return e.name }
})
process.stdout.write(JSON.stringify(values))
