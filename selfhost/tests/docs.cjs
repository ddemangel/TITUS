// Run from the checkout root with Node. The distributed CLI needs no host tools.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const { createHash } = require('node:crypto')
const { execFileSync } = require('node:child_process')
const read = f => fs.readFileSync(f, 'utf8')
const json = f => JSON.parse(read(f))
const cli = path.resolve('platforms/linux-x86_64/bin/titus')
const root = process.cwd()
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'titus-docs-'))
function run(name, ...args) {
  return execFileSync(name, args, {cwd: temp, env:{PATH:'/no-tools'}, encoding:'utf8', timeout:20000})
}
function program(name, text, expected) {
  const source = path.join(temp, name + '.titus')
  const output = path.join(temp, name)
  fs.writeFileSync(source, text)
  assert.equal(JSON.parse(run(cli, 'check', source, '--json')).ok, true)
  assert.equal(run(cli, 'run', source), expected, source)
  run(cli, 'build', source, '-o', output)
  assert.equal(run(output), expected, output)
}
try {
  const spec = json('selfhost/spec.json')
  assert.deepEqual(JSON.parse(run(cli, 'spec', '--json')), spec)
  assert.equal(run(cli, '--version'), 'TITUS ' + spec.version + '\n')
  assert.equal(json('editors/vscode/package.json').version, spec.version)
  for (const e of spec.examples) program('spec-' + e.name, e.source, e.stdout)
  const docs = ['README.md','MANUAL.md','docs/GUIDE_FR.md','SECURITY.md','CONTRIBUTING.md',
                'benchmarks/README.md','examples/README.md','platforms/NOTICE.md','selfhost/README.md','VERIFICATION-0.10.md']
  for (const name of fs.readdirSync('docs')) if (name.endsWith('.md')) docs.push(path.join('docs',name))
  for (const f of new Set(docs)) {
    for (const link of read(f).split('](').slice(1)) {
      const file = link.split(')')[0].split('#')[0]
      if (file && !file.includes('://')) assert.ok(fs.existsSync(path.resolve(path.dirname(f),file)), f + ' -> ' + file)
    }
  }
  const tutorial = ['1300\n8\n','applied\nreplay\nreplay\n8\n','True\nFalse\n']
  for (const heading of ['English', 'Français']) {
    const section = read('README.md').split('## ' + heading + '\n')[1].split('\n---\n')[0]
    assert.equal(section.split('```titus\n').length - 1, tutorial.length, heading)
  }
  for (const [file, wants] of [
    ['README.md', [...tutorial, ...tutorial]],
    ['docs/GUIDE_FR.md', ['1300\n8\n','True\nFalse\n','650\n']]
  ]) {
    const blocks = read(file).split('```titus\n').slice(1)
    assert.equal(blocks.length, wants.length)
    blocks.forEach((s,i) => program(path.basename(file) + i, s.split('```')[0], wants[i]))
  }
  const quick = path.join(root, 'examples/quickstart')
  const recipes = fs.readdirSync(quick).filter(s=>s.endsWith('.titus'))
  assert.equal(recipes.length,5)
  for (const src of recipes) {
    assert.equal(run(cli,'run',path.join(quick,src)),read('selfhost/tests/expected/' + src.slice(0,-6) + '.txt'))
  }
  const order = read('examples/quickstart/04_orders_with_signature.titus')
  for (const [qty, expected] of [[3,'7\n1\n1950\n'],[11,'10\n0\n0\n'],[0,'10\n0\n0\n']]) {
    const status = qty === 3 ? ['applied','replay','replay'] : Array(3).fill('rejected')
    const attempts = status.map((value,i) => (i+1) + '\n' + value + '\n').join('')
    program('shop-' + qty, order.replace('quantity = 2','quantity = ' + qty), attempts + expected)
  }
  const data = json('benchmarks/samples.json')
  const builds = json('benchmarks/builds.json')
  const digest = f => createHash('sha256').update(fs.readFileSync(f)).digest('hex')
  assert.equal(data.sha256.titus10, builds.measuredCompiler)
  assert.equal(digest(cli), builds.currentCompiler)
  for (const [file, hash] of Object.entries(builds.programs)) {
    const binary = path.join(temp, 'bench-' + file)
    run(cli, 'build', path.resolve('benchmarks', file), '-o', binary)
    assert.equal(digest(binary), hash, file)
  }
  const median = (task,key) => {
    const a = [...data.samples[task][key]].sort((a,b)=>a-b)
    return a[Math.floor(a.length / 2)]
  }
  const readme = read('README.md')
  const tag = 'v' + spec.version
  const release = read('docs/RELEASE_' + spec.version + '.md')
  assert.ok(release.startsWith('# TITUS ' + spec.version + ' ·'))
  assert.ok(readme.includes('(docs/RELEASE_' + spec.version + '.md)'))
  assert.ok(readme.includes('TITUS/releases/latest)'))
  assert.ok(read('selfhost/tests/package.sh').includes('version=' + spec.version + '\n'))
  assert.ok(read('.github/workflows/main.yml').includes('tag=' + tag + '\n'))
  for (const host of ['linux-arm64','linux-x86_64','macos-arm64','macos-x86_64','windows-x86_64']) {
    assert.deepEqual(json('platforms/' + host + '/lib/titus/spec.json'), spec)
  }
  const timings = read('benchmarks/release.tsv').trim().split('\n').slice(1).map(row => row.split('\t'))
  for (const [task, variant, n, scale] of [['batch','workers=1',3,1000],['batch','workers=4',3,1000],['find','direct',21,1]]) {
    const rows = timings.filter(r => r[0] === task && r[1] === variant)
    assert.equal(rows.length, 1)
    const [count, low, time, high] = rows[0].slice(2).map(Number)
    assert.ok(count === n && low > 0 && low <= time && time <= high)
    assert.ok(readme.includes((time / scale).toFixed(3)), task + '/' + variant)
  }
  for (const [task,ref,variant,scale] of [
    ['batch','batch1','batch4',1000],['build','c11_10','direct10',1],
    ['find','direct09','direct10',1],['identity','direct09','direct10',1]
  ]) {
    for(const key of [ref,variant]) assert.ok(readme.includes((median(task,key)/scale).toFixed(3)), task + '/' + key)
  }
  console.log('README, French guide, spec examples, links, recipes and published medians passed')
} finally {
  fs.rmSync(temp,{recursive:true,force:true})
}
