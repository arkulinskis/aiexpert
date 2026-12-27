// Runs the browser's simulated systems on every combination of settings. stdin: {labs: [...]} from test_server.py
// -> {lab id: [[config, passes every visible + hidden test]...], bench: [...]}.  node tools/testing/twin.js < labs.json
const fs = require('fs'), path = require('path');
global.window = {};
require(path.join(__dirname, '..', '..', 'theme', 'assets', 'ax-r2.js'));
const AX = window.AX, given = JSON.parse(fs.readFileSync(0, 'utf8')), out = {};
for (const lab of given.labs) {
  let all = [{}];
  for (const s of lab.settings) all = all.flatMap(c => s.options.map(o => ({ ...c, [s.id]: o.v })));
  out[lab.id] = all.map(c => [c, lab.visible.concat(lab.hidden).map(t => AX.sim.run(lab, t, c).pass)]);
}
if (given.bench) out.bench = given.bench.map(b => AX.bench.score(b.items, b.rules));
if (given.cost) out.cost = given.cost.map(x => AX.bench.cost(x.model, x.use));
process.stdout.write(JSON.stringify(out));
