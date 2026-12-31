/* Works out app/builds.json: the best build of every weapon type, for each list on the Ranking page. Hours of computing, at low priority; what is done is kept in
   %LOCALAPPDATA%\ForgeMacro\build_search, so it can be stopped and started again. Run it again when the game's data or the damage formula has changed. Then: node tools/lift_builds.js write
     node tools/make_builds.js [threads, 6 unless given: 300 MB of memory each] [only the lists whose name has this in it, such as _avg: the others stay as they are] */
const fs = require('fs'), os = require('os'), path = require('path'), crypto = require('crypto'), { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const APP = path.join(__dirname, '..', 'app'), Calc = require(path.join(APP, 'calc.js')), G = Calc.load(JSON.parse(fs.readFileSync(path.join(APP, 'data.json'), 'utf8'))), D = G.data;
const PARRY = 1 / 3, INV = ['Invertite'], LATE = ['Invertite', 'Aidaite', 'Ewalkerite'];   // (a parry every 3 s when you play yourself: an assumption, said on the page)
const LISTS = {   // [goal, macroing, ores left out, the list to exchange builds with]
  macro: ['dps', true, [], 'play'], play: ['dps', false, [], 'macro'], macro_noinv: ['dps', true, INV, 'play_noinv'], play_noinv: ['dps', false, INV, 'macro_noinv'], macro_late: ['dps', true, LATE, 'play_late'], play_late: ['dps', false, LATE, 'macro_late'],
  nuke: ['nuke', false, []], tank: ['ehp', true, []], balance: ['balance', true, [], 'balance_play'], balance_play: ['balance', false, [], 'balance'], gs: ['gs', true, []]
};
for (const [end, luck] of [['_avg', 'some'], ['_high', 'many']]) for (const k of Object.keys(LISTS).filter(k => !/_(avg|high)$/.test(k))) { const l = LISTS[k]; LISTS[k + end] = [l[0], l[1], l[2], l[3] && l[3] + end, luck]; }   // (the same with lower accessory rolls: other traits and ores win there, a max build with average rolls was 10% behind)
const TYPES = [...new Set(D.calc.weapons.weapons.map(w => w.type))], ORES = D.calc.ores.ores.map(x => x.name).filter(n => n !== D.calc.ores.select_ore && D.ores[n] && !D.ores[n].old);
const optionsOf = list => ({ mastery: 100, cooldowns: [5, 5, 5], night: true, hits_taken: 0.5, with_skills: true, macro: LISTS[list][1], blocks: LISTS[list][1] ? 0 : PARRY });

function search({ list, weapon, seed, from }) {
  const [objective, , without, , traits = 'limit'] = LISTS[list];
  return Calc.bestBuild(G, {}, optionsOf(list), { objective, min_ehp: 0, weapon, allowed: ORES.filter(n => !without.includes(n)), traits, enhance: 9, seed, from });
}

if (!isMainThread) parentPort.postMessage(search(workerData));
else (async () => {
  os.setPriority(os.constants.priority.PRIORITY_LOW);
  const key = crypto.createHash('md5').update(fs.readFileSync(path.join(APP, 'data.json')) + fs.readFileSync(path.join(APP, 'engine.js')) + fs.readFileSync(path.join(APP, 'calc.js'))).digest('hex').slice(0, 10);
  const KEEP = path.join(process.env.LOCALAPPDATA, 'ForgeMacro', 'build_search', key), threads = Array(+process.argv[2] || 6).fill();
  fs.mkdirSync(KEEP, { recursive: true });
  const saved = name => path.join(KEEP, name.replace(/[^\w.-]/g, '_') + '.json'), t0 = Date.now();
  async function all(stage, jobs) {   // [{name, list, weapon, seed, from}] -> {name: result}
    const out = {}, todo = jobs.filter(j => { try { out[j.name] = JSON.parse(fs.readFileSync(saved(j.name), 'utf8')); return false; } catch { return true; } });
    let done = 0;
    await Promise.all(threads.map(async () => {
      for (let j; (j = todo.shift());) {
        // a new worker each time: the calculator remembers every Golemite it has seen, over 100 MB a search (10 lasting workers filled the memory, 2026-12-28)
        const r = await new Promise((ok, bad) => { let got; new Worker(__filename, { workerData: j }).once('message', m => { got = m; }).once('error', bad).once('exit', () => got ? ok(got) : bad(new Error('no answer: ' + j.name))); });
        fs.writeFileSync(saved(j.name) + '.part', JSON.stringify(r)); fs.renameSync(saved(j.name) + '.part', saved(j.name));
        out[j.name] = r;
        if (!(++done % 20) || !todo.length) console.log(`${stage}: ${done} done, ${todo.length} to go, ${Math.round((Date.now() - t0) / 60000)} min`);
      }
    }));
    return out;
  }
  const make = Object.keys(LISTS).filter(k => k.includes(process.argv[3] || ''));
  const cells = make.flatMap(list => TYPES.map(type => ({ list, type, id: `${list}.${type}` }))), seeds = [1, 2, 3, 4, 5, 6], best = {};
  const better = (id, r) => {   // ("Great Sword" is a type and also a Colossal Sword's name: that search gives both types)
    r = [r].concat(r.others).find(x => x.type === id.split('.')[1]);
    if (r && (!best[id] || r.value > best[id].value)) best[id] = r;
  };
  const a = await all('searches', seeds.flatMap(seed => cells.map(c => ({ name: `${c.id}.${seed}`, list: c.list, weapon: c.type, seed }))));
  const found = c => seeds.map(s => a[`${c.id}.${s}`]);
  cells.forEach(c => found(c).forEach(r => better(c.id, r)));
  const b = await all('refined', cells.map((c, i) => ({ name: `${c.id}.merged`, list: c.list, weapon: c.type, seed: 7, from: found(c).concat(LISTS[c.list][3] ? found({ id: `${LISTS[c.list][3]}.${c.type}` }) : []) })));
  cells.forEach(c => better(c.id, b[`${c.id}.merged`]));
  // the other weapons of the type that come close with the winner's gear: each its own search
  const close = cells.flatMap(c => { const r = best[c.id], goal = LISTS[c.list][0]; return Calc.weapons(G, r.items, r.o, goal).filter(w => w.type === c.type && w.name !== r.items.weapon.name && w.value > r.value * 0.95).flatMap(w => [11, 12, 13].map(seed => ({ name: `${c.id}.${w.name}.${seed}`, id: c.id, list: c.list, weapon: w.name, seed }))); });
  const n = await all('by name', close);
  close.forEach(j => better(j.id, n[j.name]));
  // (macroing is also a way to play: a playing list never does worse than the macro one)
  const value = (r, o, goal) => Calc.evaluate(G, r.items, o)[Calc.OBJECTIVES[goal]];
  const lists = process.argv[3] ? JSON.parse(fs.readFileSync(path.join(APP, 'builds.json'), 'utf8')) : {};
  for (const list of make) {
    const goal = LISTS[list][0], other = LISTS[list][3];
    lists[list] = TYPES.map(type => {
      let r = best[`${list}.${type}`];
      if (other) { const x = best[`${other}.${type}`], o = Object.assign({}, x.o, optionsOf(list)); if (value(x, o, goal) > r.value) r = Object.assign({}, x, { o, value: value(x, o, goal) }); }
      return { type, items: r.items, o: r.o, runes: r.runes, idle: r.idle, state: r.state, value: r.value };   // (state: what a new search in the app starts from)
    }).sort((x, y) => y.value - x.value);
    lists[list].forEach(r => { delete r.value; });
    console.log(list + ': ' + lists[list].map(r => `${r.items.weapon.name} ${Math.round(value(r, r.o, goal))}`).join(', '));
  }
  fs.writeFileSync(path.join(APP, 'builds.json'), JSON.stringify(lists));
  console.log('app/builds.json written');
  process.exit(0);
})();
