'use strict';
const $ = s => document.querySelector(s), TOKEN = $('meta[name=forge-token]').content;
const RARITY = { common: '#b6b3c2', uncommon: '#6fd08c', rare: '#6cb4f5', epic: '#c79af2', legendary: '#f2b544', mythic: '#ff6464', relic: '#e6e04c', exotic: '#ff82ea', divine: '#9d74ff', unobtainable: '#9a948a' };   // (the game's own)
const PARTS = ['#b9a2ff', '#e9bd63', '#7fdba5', '#6fb7ff', '#ff9aa8', '#ffb27a', '#7fe3e0', '#e79bf0', '#c5d96c', '#9aa6d6', '#d9c7a0'];
const SLOT_NAMES = { weapon: 'Weapon', helmet: 'Helmet', chestplate: 'Chestplate', leggings: 'Leggings', necklace: 'Necklace', earring: 'Earring', ring: 'Ring', belt: 'Belt', golem1: 'Golemite 1', golem2: 'Golemite 2' };
const MAIN = { necklace: 'Vitality %', earring: 'Weapon Damage %', ring: 'Lethality %', belt: 'Main stat %' };
const PAGES = [['home', 'Home'], ['calc', 'Calculator'], ['opt', 'Optimizer'], ['rank', 'Ranking'], ['gear', 'Gear'], ['loot', 'Loot'], ['stats', 'Stats'], ['guide', 'Guide'], ['settings', 'Settings']];
const ICONS = {   // drawn in a 24 x 24 box
  home: 'M4 11l8-7 8 7M6 10v10h4v-6h4v6h4V10',
  calc: 'M6 3h12v18H6zM9 7h6M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01',
  opt: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4',
  rank: 'M4 20h16M5 20v-6h5v6M10 20V6h5v14M15 20v-9h4v9',
  gear: 'M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z',
  loot: 'M6 3h12l3 6-9 12L3 9zM3 9h18M9 9l3 12 3-12',
  stats: 'M4 20h16M7 16v-5M12 16V6M17 16v-8',
  guide: 'M4 5c3-1 6-1 8 1 2-2 5-2 8-1v14c-3-1-6-1-8 1-2-2-5-2-8-1zM12 6v14',
  settings: 'M12 9a3 3 0 100 6 3 3 0 000-6zM12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1',
};
/* What the words mean: the "?" buttons and the Guide say the same */
const WORDS = {
  'Damage a second': 'Everything you deal in a second on average: normal hits with their crits, effects that trigger on hit, your Golemites, and skills if they are counted.',
  'On a dummy': 'What you deal to a training dummy: normal hits with crits, effects that trigger on hit, Golemites and skills. Standing still, and nothing that only starts in a real fight: getting hit, blocks, dashes, missing health, Constellation, Heaven\'s Ascent, a Demon\'s aura, or a Frost Wyrm\'s breath and bonus against slowed enemies.',
  'In combat': 'The average over a whole fight: every effect counted for as often as it triggers, bonuses that build up, your Golemites, the pause after a combo, and skills used as soon as they are ready. Skills, night and how often you are hit follow your settings on this page.',
  'Simulated fight': 'Your fight played hit by hit with dice, hundreds of times: every crit, burn, cooldown and skill happens at its own moment. "Damage a second" is worked out with averages instead. Both use the same stats and the same rules of the game.',
  'Gear score': 'The number on your profile in the game: the square root of damage a second × health with damage reduction. Skills, shields, dodging, effects that trigger on hit and what only works at night don\'t count. The game may count a little differently, so it is "about".',
  Health: 'What your armor gives, times (1 + Vitality).',
  EHP: 'Effective HP: how much damage it takes to bring you down, with damage reduction, shields and dodging counted. 60,000 EHP on 30,000 health means you take half of the damage.',
  'Healing a second': 'Life Steal from your normal hits, and regeneration. What only heals now and then (Soul Burn, Second Wind, Determination, Lucky Cyan) and hits of skills are not counted.',
  Lethality: 'More damage on your weapon\'s hits. Effects that trigger on hit (burn, meteors, lightning) don\'t get it: they go by the weapon\'s damage before enhancing.',
  'Critical Chance and Critical Damage': 'How often a hit is a critical hit, and how much more that hit does.',
  'Attack Speed': 'More hits a second, so also more chances for every effect that triggers on hit.',
  'Moon Knight': 'Extra weapon damage at night only, on top of Lethality.',
  Vitality: 'More health, in % of what your armor gives.',
  'Damage reduction': 'Every hit on you does this much less.',
  Shield: 'A chance that a hit does less. With more than one shield the highest chance counts, and what they block adds up.',
  'Life Steal': 'Each hit heals you a part of its damage, at most 8% of your health a hit.',
  Multiplier: 'The average of the multipliers of the ores in a piece, by how many of each you use. It decides the damage of a weapon and the health of armor. Bismuth, Ewalkerite and Fichilliumorite don\'t lower it.',
  'Share of an ore': 'An ore gives its traits from 10% of the mix, and they grow until 30%. More than 30% adds nothing to them. Bismuth in a weapon and Ewalkerite in armor are whole from 10%.',
  'Locking the type': 'With enough ores you are sure of the type (a Colossal Sword, a heavy chestplate). Molds then give you the exact item.',
  'Enhancing and sockets': 'Enhancing goes from +0 to +9 and makes a piece stronger. A socket for a rune opens at +3, +6 and +9. On an accessory it raises the main stat and the traits, and a new trait opens at those levels.',
  'Quality': 'How well you did the forging minigame: 100% is the best.',
  'Weapon mastery': 'Your level with this type of weapon (T, Mastery). It opens skills and gives bonuses at 30, 60, 90 and 100.',
  Golemite: 'It fights beside you, and passes a part of its ores\' traits on to you. How big a part depends on the rarity of its main ore: the one you use most of, or of equals the one with the highest multiplier. Divine gives the most, 30%.',
  Cap: 'Most stats stop at a maximum: what goes over it does nothing. "Where your stats come from" in the Calculator shows what is wasted. Kitsune\'s bonuses come on top of the caps.',
  'Gear, pieces and setups': 'Gear is everything you own. A setup says which piece you wear in each slot, so one piece can be in two setups: change it, and it changes in both, unless you press "Make it separate".',
};
let D, G, CAPS, BUILDS, store, setup, live = { job: null, state: 'stopped', label: '' }, log = [], since = 0, page = 'home', slot = 'weapon', lootData = null;
const ui = { folds: {}, guide: 'Basics', loot: 'raids', session: 0, gear: 'setup', kind: '', search: '', objective: 'dps', owned: false, find: '', stat: 'raids', range: 7, rank: 'best', rankGoal: 'dps', rankPlay: 'macro', rankOres: '', rankRolls: 'avg', rankStars: true, rankOwn: false, rankOpen: '', rankSkills: true, rankAll: false,
  one: false, build: { goal: 'balance', mine: false, weapon: '', enhance: 9, hp: null, race: true, keep: false, traits: '', deep: false } };

/* h('div', {class: 'x', onclick: f}, children...): text is always text, never HTML */
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  if (tag === 'th') e.scope = 'col';
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e[k] = v; else if (k === 'value' || k === 'checked' || k === 'selected') e[k] = v; else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kids.flat(9).filter(k => k != null && k !== false).map(k => k instanceof Node ? k : String(k)));
  return e;
}
const fmt = (n, d = 0) => n == null || !isFinite(n) ? '–' : n.toLocaleString('en-US', { maximumFractionDigits: d });
const colour = r => RARITY[String(r || '').toLowerCase().replace('mythical', 'mythic')] || '#8a7a62';
const uid = () => Math.random().toString(36).slice(2, 10);

async function api(name, body) {
  let r;
  try {
    r = await fetch('/api/' + name, { method: body ? 'POST' : 'GET', headers: { 'X-Forge': TOKEN }, body: body && JSON.stringify(body) });
  } catch { throw new Error('The app has closed. Open Forge again.'); }
  const j = await r.json();
  if (!r.ok) throw new Error(j.error);
  return j;
}
let toastTimer;
function toast(text, bad) {   // a popover: also in front of an open dialog
  const t = $('#toast');
  t.textContent = text; $('#say').textContent = text; t.classList.toggle('bad', !!bad);
  t.hidePopover(); t.showPopover();
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.hidePopover(), (bad ? 5000 : 3000) + 60 * text.length);
}
const act = f => async (...a) => { try { await f(...a); } catch (e) { toast(e.message, true); } };

/* ---- parts that every page uses */
const head = (title, intro, ...right) => [h('div', { class: 'head' }, navIcon(page), h('h2', { class: 'grow' }, title), right), intro && h('p', { class: 'dim intro' }, intro)];
const help = (word, text = WORDS[word]) => h('button', Object.assign({ type: 'button', class: 'help' }, hover(text), { 'aria-label': `${word}: ${text}`, onclick: e => tip(e, text) }), '?');
const seg = (name, list, now, set) => h('div', { class: 'seg', role: 'group', 'aria-label': name }, list.map(([k, t, off]) => h('button', { class: k === now ? 'on' : '', 'aria-pressed': String(k === now), disabled: off, onclick: () => { set(k); render(); } }, t)));
function described(control, hint) { if (!hint) return null; const id = 'h' + uid(); control.setAttribute('aria-describedby', id); return h('div', { class: 'dim small', id }, hint); }
const field = (name, control, hint) => h('div', { class: 'field' }, h('label', {}, h('span', {}, name), control), described(control, hint));
function tick(name, checked, set, hint) { const box = h('input', { type: 'checkbox', checked, onchange: e => set(e.target.checked) }); return h('div', { class: 'field tick' }, h('label', {}, box, h('span', {}, name)), described(box, hint)); }
/* Something to open, that stays open when the page is drawn again */
const fold = (key, open, summary, ...kids) => h('details', { class: 'fold', open: ui.folds[key] ?? open, ontoggle: e => { ui.folds[key] = e.target.open; } }, h('summary', {}, summary), kids);
const traitList = l => l.map(t => { const at = t.indexOf(':'); return h('div', { class: 'trait' }, at > 0 ? [h('b', {}, t.slice(0, at)), t.slice(at)] : t); });
const python = () => ['mining', 'abyss'].includes(live.job);   // the macros with a Run / Pause button and keys of your choice; the raids macro has F6 and F8
const gameKey = (id, or) => String(ui.setup.settings.find(s => s.id === 'hotkeys.' + id)?.value || or).toUpperCase();

let saveTimer;
function save() { clearTimeout(saveTimer); saveTimer = setTimeout(saveNow, 400); }
const saveNow = act(async () => { clearTimeout(saveTimer); saveTimer = null; remember(); await api('store', store); });
/* What the gear and setups were before each change (typing without a stop is one change), for Undo. Not kept when the app closes */
const past = [];
let was = '', wasAt = 0;
function remember() {
  const now = JSON.stringify([store.items, store.setups]);
  if (was && now !== was) { past.push([was, wasAt]); if (past.length > 50) past.shift(); }
  was = now; wasAt = store.current;
  document.querySelectorAll('.undo').forEach(b => { b.disabled = !past.length; });
}
function undo() {
  if (saveTimer) remember();   // (a change of just now that waits to be saved)
  if (!past.length) return;
  const found = store.setups.indexOf(ui.best?.setup), [then, at] = past.pop();
  [store.items, store.setups] = JSON.parse(then);
  store.current = Math.min(at, store.setups.length - 1); setup = store.setups[store.current]; was = then; wasAt = store.current;
  if (store.setups[found]) ui.best.setup = store.setups[found];   // (a build that was found stays to be seen)
  saveNow(); render(); toast('Took back your last change.');
}
const undoButton = () => h('button', { class: 'flat undo', disabled: !past.length, title: 'Takes back your last change to your gear or setups (Ctrl+Z)', onclick: undo }, 'Undo');
addEventListener('keydown', e => { if (e.ctrlKey && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'z' && ['calc', 'gear', 'opt'].includes(page) && !document.querySelector('dialog[open]') && !e.target.closest('input:not([type=checkbox]),textarea')) { e.preventDefault(); undo(); } });
addEventListener('pagehide', () => { if (saveTimer) fetch('/api/store', { method: 'POST', headers: { 'X-Forge': TOKEN }, body: JSON.stringify(store), keepalive: true }); });

function pic(image, name) {
  const box = h('span', { class: 'pic', 'aria-hidden': 'true' }, had.has(image) ? h('img', { alt: '', decoding: 'sync', src: '/icon/' + encodeURIComponent(image) }) : String(name || '?')[0]);
  if (image && !had.has(image)) seen.observe(Object.assign(box, { image }));
  return box;
}
/* Pictures load when they come into view, three at a time: a new one comes from the wiki, and the browser has only six connections for everything */
const waiting = [], had = new Set();   // (had: shown before, so it can be there at once after the page is drawn again)
let loading = 0;
const seen = new IntersectionObserver(l => l.forEach(e => { if (e.isIntersecting) { seen.unobserve(e.target); waiting.push(e.target); nextPic(); } }));
function nextPic() {
  while (loading < 3 && waiting.length) {
    const box = waiting.shift();
    if (!box.isConnected) continue;
    const i = h('img', { alt: '' });
    loading++;
    i.onload = i.onerror = e => { loading--; if (e.type === 'load') { had.add(box.image); box.replaceChildren(i); } nextPic(); };
    i.src = '/icon/' + encodeURIComponent(box.image);
  }
}
function thing(name) {   // picture and rarity of anything that can drop
  const ore = D.ores[name];
  if (ore) return ore;
  const rune = D.runes.find(r => name.startsWith(r.name));
  if (rune) return { image: rune.image, rarity: / III$/.test(name) ? 'Epic' : / II$/.test(name) ? 'Rare' : 'Uncommon' };
  return D.items[name] || D.items[name.replace(/ I$/, '')] || (name === 'Rune Enhancer' ? { image: 'RuneEnhancer.png', rarity: 'Mythic' } : {});
}

/* ---- gear: every piece you own is an item; a setup says which item is in which slot */
const kindOf = s => s.startsWith('golem') ? 'golem' : s;
const itemIn = s => store.items.find(i => i.id === setup.slots[s]);
const worn = (of = setup) => Object.fromEntries(Calc.SLOTS.map(s => [s, store.items.find(i => i.id === of.slots[s])]).filter(x => x[1]));
const minHp = () => ui.minhp ?? Math.floor(Calc.evaluate(G, worn(), setup.o).ehp / 1000) * 1000;   // to start with: what the setup has now
const GOALS = [['balance', 'Balanced', 'Damage, with skills, and survival'], ['dps', 'No skills', 'The most damage from normal attacks only'], ['skills', 'Max DPS', 'With your two best skills whenever they are ready'], ['nuke', 'Biggest hit', 'One charged-up skill (nuke)'], ['gs', 'Gear score', 'The number on your profile'], ['ehp', 'Tank', 'The highest EHP (effective HP)']];
const GEAR = ['weapon', ...Calc.ARMOR], KINDS = [...GEAR, ...Object.keys(Calc.ACCESSORIES), 'golem'], kindName = k => SLOT_NAMES[k] || 'Golemite';
const mainOre = i => i.ores.slice().sort((a, b) => b[1] - a[1])[0]?.[0];
const setOf = name => D.substats.sets.find(s => name.startsWith(s.set)) || {};
const rarityOf = i => i.kind in Calc.ACCESSORIES ? setOf(i.name).rarity : D.ores[mainOre(i)]?.rarity, tint = i => i ? colour(rarityOf(i)) : 'var(--line)';
const badge = i => i.enhance > 0 && h('span', { class: 'badge num' }, '+' + i.enhance);
const amounts = i => Calc.amounts(G, i), copyOf = (i, more) => Object.assign(JSON.parse(JSON.stringify(i)), { id: uid() }, more);
const mixBar = ores => h('div', { class: 'mix' }, ores.map((o, k) => h('i', { style: `flex:${o[1]} 0 0;background:${PARTS[k]}`, title: `${o[1]} ${o[0]}` })));
const imageOf = i => i.kind === 'golem' ? D.ores[mainOre(i)]?.image : i.kind === 'weapon' ? (D.weapons[i.name] || {}).image : (D.armor.find(a => a.name === i.name) || D.accessories.accessories.find(a => a.name === i.name) || {}).image;
function namesFor(kind) {
  if (kind === 'weapon') return D.calc.weapons.weapons.map(w => ({ name: w.name, image: (D.weapons[w.name] || {}).image, group: w.type, note: `${w.type} · ${fmt(w.damage, 2)} dmg · ${fmt(w.interval, 2)}s` }));
  if (Calc.ARMOR.includes(kind)) return D.armor.filter(a => Calc.pieceSlot(a.name) === kind).map(a => ({ name: a.name, image: a.image, group: a.category, note: `${a.category} · ${a.health} health` }));
  if (kind === 'golem') return [{ name: 'Golemite', note: '' }];
  return D.accessories.accessories.filter(a => a.slot.toLowerCase() === kind).map(a => ({ name: a.name, image: a.image, rarity: setOf(a.name).rarity, note: `${Calc.mainAt(G, a.name, 0)} to ${Calc.mainAt(G, a.name, setOf(a.name).maxUpgrade)}%` }));
}
function newItem(kind, name) {
  const i = { id: uid(), kind, name, ores: [], rows: [], quality: 100, enhance: 0 };
  if (!(kind in Calc.ACCESSORIES)) i.ratio = true;
  if (kind === 'golem') i.level = 1;
  if (kind === 'earring') i.stat = weaponType() || undefined;
  if (kind in Calc.ACCESSORIES) i.main = Calc.mainAt(G, name, 0);
  store.items.push(i);
  return i;
}
const enhance = (i, n) => Object.assign(i, Calc.enhanceTo(G, i, n));   // (accessories: the main stat and the traits go with the level)
const weaponType = () => (G.game._weapon_index.get(itemIn('weapon')?.name) || {}).type;
const mainName = i => i.kind === 'belt' ? statName(i.stat || 'lethality') : i.kind === 'earring' ? `${i.stat || 'Weapon'} Damage` : MAIN[i.kind].replace(' %', '');
const unit = k => /_time$|_cooldown$/.test(k) ? 's' : '%';
const inRunes = i => (i.runes || []).slice(0, Calc.sockets(i)).filter(Boolean);
const statsOf = i => [i.main ? `${mainName(i)} ${i.main}%` : '', ...(i.rows || []).filter(r => r[1]).map(r => `${statName(r[0])} ${r[1]}${unit(r[0])}`)].filter(Boolean).join(', ');
function describe(i) { return [amounts(i).map(o => `${o[1]} ${o[0]}`).join(', '), i.enhance ? '+' + i.enhance : '', inRunes(i).map(r => r.name).join(', '), statsOf(i), i.note].filter(Boolean).join(' · '); }

function pick(title, options, done, group = '') {   // options with a group get a row of buttons to filter by it
  const d = $('#picker'), box = h('div', { class: 'tiles' }), groups = [...new Set(options.map(o => o.group).filter(Boolean))], bar = h('div', { class: 'row chips' });
  const show = () => {
    const text = find.value.toLowerCase(), list = options.filter(o => (!group || o.group === group) && `${o.name} ${o.note || ''}`.toLowerCase().includes(text));
    bar.replaceChildren(...(groups.length > 1 ? ['', ...groups].map(g => h('button', { class: 'chip' + (g === group ? ' on' : ''), 'aria-pressed': String(g === group), onclick: () => { group = g; show(); } }, g || 'All')) : []));
    box.replaceChildren(...(list.length ? list.map(o =>
      h('button', { class: 'tile', style: `--r:${colour(o.rarity)}`, title: o.title, onclick: () => { d.close(); done(o.value === undefined ? o.name : o.value); } }, pic(o.image, o.name), h('span', { class: 'iname' }, o.name), h('div', { class: 'dim small' }, o.note))) : [h('p', { class: 'dim' }, 'Nothing found.')]));
  };
  const find = h('input', { type: 'search', placeholder: 'Search', 'aria-label': 'Search', class: 'grow', oninput: show, onkeydown: e => { if (e.key === 'Enter') box.querySelector('button')?.click(); } });
  d.replaceChildren(h('div', { class: 'row' }, h('b', {}, title), find, h('button', { onclick: () => d.close() }, 'Close')), bar, box);
  d.setAttribute('aria-label', title); show(); d.showModal(); find.focus();
}
const forging = () => D.calc.ores.ores.filter(o => D.ores[o.name] && !D.ores[o.name].old);   // what can be had in World 4
const oreOptions = kind => forging().map(o => {
  const x = D.ores[o.name], t = Calc.ARMOR.includes(kind) ? x.armor : kind === 'weapon' || kind === 'golem' ? x.weapon : [...x.weapon, ...x.armor];
  return { name: o.name, image: x.image, rarity: x.rarity, note: `×${o.multiplier}` + (t.length ? ' · ' + t.map(q => q.split(':')[0]).slice(0, 2).join(', ') : ''), title: t.join('\n'), m: o.multiplier };
}).sort((a, b) => b.m - a.m);

const number = (value, set, attrs) => h('input', Object.assign({ type: 'number', step: 'any', value: value ?? '', oninput: e => { set(e.target.value === '' ? 0 : +e.target.value); save(); soon(); } }, attrs));
const select = (value, options, set, attrs) => h('select', Object.assign({ onchange: e => set(e.target.value) }, attrs), options.map(o => { const [v, t] = Array.isArray(o) ? o : [o, o]; return h('option', { value: v, selected: String(v) === String(value) }, t); }));

/* Settings: when the guild boss comes. What is on the page is what is saved, so nothing has to be drawn again */
function guildCard(set) {
  const g = ui.setup.guild_boss, list = h('div', { class: 'row' }), loadouts = [[0, 'Don\'t change'], ...[1, 2, 3, 4, 5, 6].map(n => [n, 'Loadout ' + n])];
  const save = () => { set({ times: [...list.querySelectorAll('input')].map(i => i.value).filter(Boolean), boss: g.boss, after: g.after }); say(); };
  const add = t => { const box = h('span', { class: 'row', style: 'gap:4px;flex-wrap:nowrap' }, h('input', { type: 'time', value: t, 'aria-label': 'Time of the guild boss', onchange: save }), h('button', { class: 'flat', 'aria-label': 'Take this time away', onclick: () => { box.remove(); save(); } }, '\u00d7')); list.append(box); };
  const note = h('p', { class: 'dim small', style: 'margin-bottom:0' }), say = () => { note.textContent = !list.children.length ? 'Off: there are no times.' : !g.boss !== !g.after ? 'Choose both loadouts, or it changes neither.' : ''; };
  const pick = k => select(g[k], loadouts, v => { g[k] = +v; save(); });
  g.times.forEach(add); say();
  return h('div', { class: 'card' }, h('h3', {}, 'Guild boss'), h('p', { class: 'dim', style: 'margin-top:0' }, 'Raids, the Abyss and "Guild boss only" go to your guild\'s island before each of these times, hit the boss once somebody has summoned it, wait until it is dead and go back. Mining never does. Times are on your PC\'s clock, and change with it when you travel to another time zone.'),
    h('div', { class: 'row', style: 'margin-bottom:14px' }, list, h('button', { onclick: () => { add('20:00'); save(); list.lastChild.querySelector('input').focus(); } }, 'Add a time')),
    h('div', { class: 'fields' }, field('Loadout for the boss', pick('boss'), 'It is put on before the trip. Only pick loadouts you have unlocked and saved in the game.'), field('Loadout after it', pick('after'), 'The one you do raids with.')), note);
}

/* ---- pages */
const view = {
  home() {
    const busy = !!live.job, row = (what, name, note, cls) => h('button', { class: cls, onclick: act(() => start(what, name)) }, h('b', {}, name), h('span', { class: 'dim small' }, note));
    if (!lootData) loadLoot();
    const last = lootData?.raids[lootData.raids.length - 1], r = Object.keys(setup.slots).length && Calc.evaluate(G, worn(), setup.o), mine = worn();
    return [!ui.setup.ocr && h('div', { class: 'card row between' }, h('span', { class: 'grow' }, h('b', {}, 'One thing is missing: '), 'Windows cannot read English text on the screen yet. Raids and the loot page need that. It is a small free part of Windows.'),
        h('button', { class: 'go', onclick: act(async () => { await api('ocr', {}); toast('Windows asks for permission, then downloads it. Give it a few minutes and press Check again.'); }) }, 'Get it'), h('button', { onclick: act(async () => { ui.setup = await api('setup'); render(); }) }, 'Check again')),
      !ui.setup.exe && !ui.setup.git && !store.no_exe && h('div', { class: 'card row between' }, h('span', { class: 'grow' }, h('b', {}, 'There is a Forge.exe now: '), 'nothing to install, and it updates itself. Your gear and loot are in it already; settings of the macro you changed have to be set again.'),
        h('button', { class: 'go', onclick: () => open('https://github.com/lcs-ssangberg/forge-macro/releases/latest/download/Forge.zip', '_blank', 'noopener') }, 'Download it'), h('button', { onclick: () => { store.no_exe = true; save(); render(); } }, 'No thanks')),
      (ui.setup.exe || ui.setup.git || store.no_exe) && !ui.setup.shortcut && !store.no_icon && h('div', { class: 'card row between' }, h('span', { class: 'grow' }, h('b', {}, 'Open Forge without looking for its folder: '), 'put an icon on your desktop and in the Start menu.'),
        h('button', { class: 'go', onclick: makeIcon }, 'Add the icons'), h('button', { onclick: () => { store.no_icon = true; save(); render(); } }, 'No thanks')),
      h('div', { class: 'card hero' }, h('div', { class: 'row between' }, h('div', { class: 'row', style: 'gap:14px' }, h('span', { class: 'dot', id: 'dot' }), h('div', {}, h('h2', { class: 'big', id: 'status' }), h('div', { class: 'dim', id: 'statusnote' }))),
        h('div', { class: 'row' }, h('button', { id: 'toggle', hidden: !busy, onclick: act(() => api('toggle', {})) }, `Run / Pause (${gameKey('toggle', 'F6')})`), h('button', { id: 'restart', class: 'go', hidden: true, onclick: act(async () => { await saveNow(); await api('restart', {}); }) }, 'Restart to use the new version'), h('button', { id: 'stop', class: 'stop', hidden: !busy, onclick: act(() => api('stop', {})) }, `Stop (${python() ? gameKey('quit', 'F8') : 'F8'})`))),
        !busy && h('div', { class: 'modes starts', style: 'margin-top:18px' }, row('raids', 'Boss + raids', (ui.setup.raid_gather ? 'New mode: wait for the crowd (Settings, Raids). ' : '') + 'Boss, four raids, sell, again. Starts right away: have Roblox fullscreen on the island.', 'main'), row('abyss', 'Abyss', 'New, still being tested. Climbs the floors for Abyss Shards, picks the cards and starts again when it dies. Starts right away: Roblox fullscreen on the island, graphics on Potato (an aura hides the way).'), row('raids', 'Guild boss only', 'Waits for the times in Settings, goes to the boss, comes back and waits for the next one, until you stop it. You can use your PC in between.'), ui.setup.modes.map(m => row('mining', m[0], m[1]))),
        !busy && h('p', { class: 'dim small', style: 'margin:14px 0 0' }, `Raids and the Abyss start by themselves; mining waits until you press ${gameKey('toggle', 'F6')} in the game. ${gameKey('quit', 'F8')} in the game stops it at any time. Don't use the mouse or keyboard for something else while it runs.`)),
      lootData?.goal && h('div', { class: 'card row between' }, h('span', { class: 'grow' }, h('b', {}, 'Raids stop by themselves '), `once you have ${Object.entries(lootData.goal.need).map(([n, k]) => `${k} ${n}`).join(', ')}.`), h('button', { onclick: act(async () => { await setGoal({}); toast('The raids go on until you stop them.'); }) }, 'Keep raiding instead')),
      h('div', { id: 'today' }),
      h('div', { class: 'cols c2 homecols' },
        h('div', {}, h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('h3', { style: 'margin:0' }, `Your build: ${setup.name}`), h('button', { class: 'flat', onclick: () => { ui.gear = 'setup'; go('gear'); } }, 'Open')),
          r ? [h('div', { class: 'figures small4' }, figure('Gear score', fmt(r.gear_score)), (x => figure('Damage a second', x.text, x.note, 'gold'))(damageOf(r, worn(), setup.o)), figure('Health', fmt(r.hp), '', 'good'), figure('EHP', fmt(r.ehp))), loadout(s => { slot = s; itemIn(s) ? details(itemIn(s)) : go('calc'); })]
            : h('div', {}, h('p', { class: 'dim', style: 'margin-top:0' }, 'Fill in your weapon, armor and accessories to see your damage and health, or let the app find a build. Nothing here changes the game.'), h('div', { class: 'row' }, h('button', { class: 'go', onclick: () => go('calc') }, 'Fill in my gear'), h('button', { onclick: () => go('opt') }, 'Find the best build'))))),
        h('div', { class: 'card compact' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('h3', { style: 'margin:0' }, last ? `Last raid: ${when(last.t)}` : 'Last raid'), h('button', { class: 'flat', onclick: () => go('loot') }, 'All loot')),
          last ? [h('div', { class: 'figures small4' }, figure('Result', last.won ? 'Won' : 'Lost', '', last.won ? 'good' : 'bad'), last.gold > 0 && figure('Gold', '+$' + fmt(last.gold), '', 'gold'), last.secs && figure('Cleared in', mmss(last.secs)), last.tier && figure('Tier', last.tier)), tiles(total([last]), 1)] : h('p', { class: 'dim', style: 'margin:0' }, lootData ? 'What your raids give shows here.' : 'Reading the loot…'))),
      Object.values(mine).some(i => i.ores?.length && !i.made) && h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('h3', { style: 'margin:0' }, 'Still to farm for it'), h('button', { class: 'flat', onclick: () => { ui.gear = 'need'; go('gear'); } }, 'What I need')), needed(mine)),
      h('details', { class: 'card', open: busy || ui.log, ontoggle: e => { ui.log = e.target.open; drawLog(); } }, h('summary', {}, 'What the macro says'), h('div', { class: 'log', id: 'log', tabindex: 0, style: 'margin-top:12px' }))];
  },
  calc() {
    const o = setup.o, it = itemIn(slot);
    return [setupBar('Click a piece to change it: every number follows at once. The "?" says what a word means.'), h('div', { id: 'sum', class: 'sum' }), h('div', { class: 'cols c3' },
      loadout(s => { slot = s; render(); }, slot),
      h('div', {}, h('div', { class: 'card' }, it ? editor(it) : [h('div', { class: 'row' }, h('b', { class: 'grow' }, `${SLOT_NAMES[slot]}: empty`), slotButtons()), h('p', { class: 'dim', style: 'margin-bottom:0' }, '"New" picks it from everything in the game.' + (store.items.some(i => i.kind === kindOf(slot)) ? ' "From my gear" is a piece you filled in before.' : ''))]),
        Object.values(worn()).some(i => i.ores?.length) && h('div', { class: 'card', id: 'need' }, needed(worn())),
        h('div', { class: 'card' }, h('h3', {}, 'You'), h('div', { class: 'fields' },
          youFields(),
          tick('Simulate the fight too', !!o.sim, v => { o.sim = v; save(); render(); }, 'Plays it hit by hit and shows how far that is from the calculator, and why.'),
          o.sim && field('Length of the fight, seconds', number(o.sim_secs || 40, v => { o.sim_secs = v; }, { min: 10, max: 600 }), '10 to 600. A raid boss takes about 30 to 45.')),
          skillBox(o),
          fold('fight', false, 'What happens in the fight', h('p', { class: 'dim small' }, 'Some effects only work when you are hit, hurt or not alone, like Frost Core\'s blizzard. Leave these at 0 if you don\'t know.'), h('div', { class: 'fields' },
            [['hits_taken', 'Hits you take a second', 'Bizzarite, Lucky Cyan and others only work when you are hit.'], ['damage_taken', 'Damage of one hit on you'], ['hp_missing', 'Health you are missing, %'], ['allies', 'Allies near you'], ['blocks', 'Blocks or parries a second', 'For full Shogun armor, and a Wendigo\'s parries. Not when macroing.']].map(([k, t, hint]) => field(t, number(o[k], v => { o[k] = v; }, { min: 0 }), hint)))))),
      h('div', { id: 'results' })), h('div', { class: 'card', id: 'compare' })];
  },
  opt() {
    const it = itemIn(slot), can = GEAR;
    if (!can.includes(slot)) { slot = 'weapon'; return view.opt(); }
    const b = ui.build, o = setup.o, own = Object.values(store.ores).reduce((t, n) => t + n, 0), w = itemIn('weapon'), extras = Calc.SLOTS.some(s => !can.includes(s) && itemIn(s));
    const least = it && Calc.lockCount(G, it.name, true) || 3, count = ui.count || (it && it.ores.length && Calc.oreCount(G, it)) || it && Calc.lockCount(G, it.name) || 10;
    return [setupBar('Pick a goal, and the app finds a whole build to forge for it. For the best single upgrade of what you wear, see Gear.'), h('div', { class: 'card' }, h('h3', {}, 'What should the build be best at?'),
        h('div', { class: 'modes goals' }, GOALS.map(([k, name, text]) => h('button', { class: b.goal === k ? 'on' : '', 'aria-pressed': String(b.goal === k), onclick: () => { b.goal = k; b.hp = null; render(); } }, h('b', {}, name), h('span', { class: 'dim small' }, text)))),
        h('div', { class: 'row', style: 'margin:16px 0' }, seg('Which ores', [[false, 'Any ores'], [true, own ? `Only my ores (${fmt(own)})` : 'Only my ores: none filled in', !own]], b.mine && own > 0, v => { b.mine = v; }), !own && h('button', { class: 'flat', onclick: () => { ui.gear = 'ores'; go('gear'); } }, 'Fill in my ores')),
        h('h3', {}, 'Races I have'), h('div', { class: 'row', style: 'gap:7px' }, ['Relic', 'Mythical', ''].flatMap(x => D.races.filter(r => x ? r.rarity === x : r.name === o.race && !['Relic', 'Mythical'].includes(r.rarity))).map(r => { const mine = store.races || [], has = mine.includes(r.name);
          return h('button', { class: has ? 'on' : '', 'aria-pressed': String(has), title: r.traits.join('\n'), onclick: () => { store.races = has ? mine.filter(n => n !== r.name) : [...mine, r.name]; b.race = false; save(); render(); } }, h('span', { class: 'row', style: 'gap:6px' }, pic(r.image, ''), r.name)); })),
        h('p', { class: 'dim small', style: 'margin:8px 0 16px' }, b.race && o.race ? `Now only ${o.race} is used: "Keep my race and achievement" is on. Pick races here to change that.` : (store.races || []).length ? 'The build uses the best of the races you picked.' : 'None picked: the best of all races is used. Only Relic and Mythical races are shown, and the one you wear: the others hardly help a build.'),
        h('div', { class: 'fields' },
          field('Weapon', select(b.weapon, [['', 'Any'], ...(w ? [[w.name, `Mine (${w.name})`]] : []), ...Object.keys(D.mastery)], v => { b.weapon = v; })),
          field('Enhanced', select(b.enhance, Array.from({ length: 10 }, (_, n) => [n, '+' + n]), v => { b.enhance = +v; }), 'How far you will enhance the weapon and armor.'),
          field('EHP at least', h('input', { type: 'number', min: 0, step: 1000, value: leastHp(), onchange: e => { b.hp = Math.max(0, +e.target.value || 0); } }), 'EHP is health with damage reduction, shields and dodging counted. Without a minimum, the most damage can mean almost no health.'),
          field('Accessory rerolls', rerollSelect(), REROLLS[rerolls()][1]()),
          ['balance', 'dps', 'skills'].includes(b.goal) && field('Blocks or parries a second', number(o.blocks, v => { o.blocks = v; }, { min: 0, step: 0.1 }), 'With full Shogun armor, 3 of them make your next hit deal 150% more: one hit, whichever comes first, so mostly a normal swing. 0: not counted.'),
          (o.race || o.achievement) && tick('Keep my race and achievement', b.race, v => { b.race = v; render(); }, 'Off: the best ones are looked for too, the race from the ones you picked above.'), extras && tick('Keep my accessories and Golemites', b.keep, v => { b.keep = v; }, 'Off: new ones are looked for.'),
          tick('Search thoroughly', b.deep, v => { b.deep = v; render(); }, 'Starts from 24 different points instead of 3, then combines the best pieces of all of them. For when you are about to forge it.')),
        h('div', { class: 'row', style: 'margin-top:18px' }, searching(h('button', { class: 'go', id: 'buildgo', onclick: act(findBuild) }), ui.building, 'Find the best build'), ui.building != null && h('button', { onclick: () => { stopBuild(); render(); } }, 'Stop'), h('span', { class: 'dim small' }, `Counts with weapon mastery ${fmt(+o.mastery || 0)}, ${o.night === false ? 'by day' : 'at night'}, ${o.macro ? 'macroing' : 'playing'} (from the calculator). Skills have their Cooldown upgrades at ${[0, 1, 2].map(i => +o.cooldowns?.[i] || 0).join(' / ')} (5 is the most; change it under Skills in the calculator). A skill has one active upgrade at a time: Roll Dice gets Luck when that gives more, and Bleed, Execute and the others are not counted. Takes ${b.deep ? 'a few minutes; you can use the other pages meanwhile' : 'one to two minutes'}.`))),
      h('div', { id: 'best' }, best()),
      h('details', { class: 'card', open: ui.one, ontoggle: e => { ui.one = e.target.open; } }, h('summary', {}, 'Only better ores, another weapon, race or armor for the gear in this setup'),
        h('div', { class: 'row', style: 'margin-top:12px' }, can.map(s => h('button', { class: s === slot ? 'on' : '', 'aria-pressed': String(s === slot), onclick: () => { slot = s; ui.found = null; ui.count = 0; if (s !== 'weapon' && ui.objective === 'dps') ui.objective = 'ehp'; if (s === 'weapon') ui.objective = 'dps'; render(); } }, SLOT_NAMES[s]))),
        it ? h('div', { class: 'row', style: 'margin-top:12px' }, h('b', {}, it.name), h('label', {}, 'Ores to use ', h('input', { type: 'number', min: 3, max: 200, value: count, id: 'optcount', onchange: e => { ui.count = +e.target.value; } })), h('span', { class: 'dim' }, `${least} lock the type`),
          h('label', {}, 'Best for ', select(ui.objective, GOALS.filter(g => g[0] !== 'skills').map(g => [g[0], g[0] === 'dps' ? 'Max DPS' : g[1]]), v => { ui.objective = v; })), h('label', {}, 'EHP at least ', h('input', { type: 'number', min: 0, step: 1000, id: 'minhp', value: minHp(), onchange: e => { ui.minhp = Math.max(0, +e.target.value || 0); } })), h('label', { class: 'row' }, h('input', { type: 'checkbox', checked: ui.owned, onchange: e => { ui.owned = e.target.checked; } }), 'Only ores I have'),
          searching(h('button', { id: 'optgo', onclick: act(() => optimise(it)) }), mixAt(it), 'Find the best mix'),
          h('button', { onclick: () => { ui.found = { slot, id: it.id, races: Calc.races(G, worn(), setup.o, ui.objective) }; render(); } }, 'Compare all races'),
          slot === 'weapon' && it.ores.length > 0 && h('button', { onclick: () => { ui.found = { slot, id: it.id, weapons: Calc.weapons(G, worn(), setup.o, ui.objective) }; render(); } }, 'Compare all weapons'),
          slot !== 'weapon' && h('button', { onclick: act(() => compareArmor()) }, 'Compare all armor'))
          : h('p', { class: 'row' }, 'This slot is empty. ', slotButtons()),
        h('div', { id: 'found', style: 'margin-top:12px' }, found(it)))];
  },
  gear() {
    const tabs = seg('What to show', [['setup', 'My setup'], ['items', `All my gear (${store.items.length})`], ['need', 'What I need'], ['ores', `My ores (${Object.keys(store.ores).length})`], ['stash', 'My stash']], ui.gear, k => { ui.gear = k; ui.search = ''; });
    const box = h('div', { class: ui.gear === 'ores' ? 'tiles' : '' }), has = text => text.toLowerCase().includes(ui.search.toLowerCase());
    const find = h('input', { type: 'search', class: 'grow', placeholder: 'Search', 'aria-label': 'Search', value: ui.search, oninput: e => { ui.search = e.target.value; fill(); } });
    const top = kids => [head('Gear', ui.gear === 'ores' ? 'How many of each ore you have. The Optimizer can keep to these, and "What I need" tells you what is still missing.' : 'Every piece you own, also those of other setups. Click one to see everything about it, wear it, copy or delete it.', tabs), h('div', { class: 'row', style: 'margin-bottom:14px' }, kids)];
    let fill;
    if (ui.gear === 'setup') return [head('Gear', '', tabs), setupPage()];
    if (ui.gear === 'stash') return [head('Gear', 'Everything in your stash, read from the game by the macro.', tabs), stashPage()];
    if (ui.gear === 'need') return [head('Gear', 'What is still to be farmed for a setup. Tick the pieces you have forged already: their ores are not counted.', tabs), needPage()];
    if (ui.gear === 'ores') {
      const list = Object.keys(store.ores).sort();
      fill = () => box.replaceChildren(...list.filter(has).map(n => h('div', { class: 'tile', style: `--r:${colour(D.ores[n].rarity)}` }, h('button', { class: 'flat x', 'aria-label': 'Remove ' + n, onclick: () => { delete store.ores[n]; save(); render(); } }, '×'), pic(D.ores[n].image, n), oreName(n),
        h('input', { type: 'number', min: 0, value: store.ores[n], 'aria-label': 'How many ' + n, oninput: e => { store.ores[n] = Math.max(0, Math.floor(+e.target.value) || 0); save(); } }))));
      fill();
      return [top([h('button', { class: 'go', onclick: () => pick('Add an ore', oreOptions(''), n => { store.ores[n] = store.ores[n] || 1; save(); render(); }) }, 'Add an ore'), find]),
        lootData?.stash && h('div', { class: 'card' }, followTick()),
        !list.length && h('p', { class: 'dim' }, 'No ores yet. Add them here, or let the macro read them from your inventory: "My stash" above.'), box];
    }
    const kinds = KINDS.filter(k => store.items.some(i => i.kind === k));
    if (!kinds.includes(ui.kind)) ui.kind = '';
    fill = () => {
      const list = store.items.filter(i => (!ui.kind || i.kind === ui.kind) && has(`${i.name} ${describe(i)} ${usedIn(i)}`)).sort((a, b) => KINDS.indexOf(a.kind) - KINDS.indexOf(b.kind));
      const groups = [['Weapons', ['weapon']], ['Armor', Calc.ARMOR], ['Accessories', Object.keys(Calc.ACCESSORIES)], ['Golemites', ['golem']]].map(([t, k]) => [t, list.filter(i => k.includes(i.kind))]).filter(g => g[1].length);
      box.replaceChildren(...(groups.length ? groups.flatMap(([t, l]) => [h('h3', { class: 'group' }, t, h('span', { class: 'dim' }, l.length)), h('div', { class: 'gearcards' }, l.map(i => gearCard(i, 'All')))]) : [h('p', { class: 'dim' }, 'Nothing found.')]));
    };
    fill();
    const add = () => pick('Add gear', KINDS.flatMap(k => namesFor(k).map(n => Object.assign(n, { group: kindName(k), value: [k, n.name] }))), ([k, n]) => edit(newItem(k, n)), ui.kind && kindName(ui.kind));
    return [top([h('button', { class: 'go', onclick: add }, 'Add gear'), find]),
      kinds.length > 1 && h('div', { class: 'row chips', style: 'margin-bottom:14px' }, ['', ...kinds].map(k => h('button', { class: 'chip' + (k === ui.kind ? ' on' : ''), 'aria-pressed': String(k === ui.kind), onclick: () => { ui.kind = k; render(); } }, k ? kindName(k) : 'All'))),
      store.items.length ? box : h('p', { class: 'dim' }, 'No gear yet. Add your weapon and armor, then see what they do in the calculator.')];
  },
  loot() {
    if (!lootData) { loadLoot(); return [head('Loot', 'Reading the loot…')]; }
    const raids = ui.loot === 'raids', all = lootData[ui.loot], sessions = split(all), pickd = ui.session === 'all' ? all : sessions[ui.session] || [];
    const last = all[all.length - 1], hours = (ui.session === 'all' ? sessions : [pickd]).reduce((s, x) => s + span(x), 0), gold = pickd.reduce((s, r) => s + (r.gold || 0), 0), won = pickd.filter(r => r.won).length;
    return [head('Loot', raids ? 'What your raids gave, read from the win screen by the macro. The rarest first.' : 'What the rocks in the Eclipse Temple gave while the mining macro ran. The rarest first.', seg('Where from', [['raids', 'Raids'], ['eclipse', 'Eclipse Temple']], ui.loot, k => { ui.loot = k; ui.session = 0; })),
      lootData.problem && h('div', { class: 'card bad' }, lootData.problem),
      (() => {
        const n = Calc.newOres(G, [lootData.raids, lootData.eclipse], store.lootAt), sum = Object.values(n.ores).reduce((a, b) => a + b, 0);
        return sum > 0 && !store.follow && h('div', { class: 'card row between' }, h('div', { class: 'grow' }, h('b', {}, fmt(sum)), ' new ores since you last added them to My ores', fold('newores', false, 'Which ones', h('p', { class: 'small dim' }, Object.entries(n.ores).sort((a, b) => b[1] - a[1]).map(([o, c]) => `${c} ${o}`).join(', ')))),
          h('div', { class: 'row' }, h('button', { class: 'go', onclick: () => { for (const o in n.ores) store.ores[o] = (store.ores[o] || 0) + n.ores[o]; store.lootAt = n.last; save(); render(); toast('Added. Correct them in Gear, My ores, when you forge or sell.'); } }, 'Add to my ores'), h('button', { class: 'flat', onclick: () => { store.lootAt = n.last; save(); render(); } }, 'Skip these')));
      })(),
      !last ? h('div', { class: 'card' }, h('p', {}, raids ? 'No raids yet.' : 'Nothing from the Eclipse Temple yet. It fills up while the mining macro runs: each rock that breaks adds what its pop-up shows.')) : [
        h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('b', {}, raids ? `Last raid · ${when(last.t)}` + (last.tier ? ` · tier ${last.tier}` : '') + (last.secs ? ` · ${mmss(last.secs)}` : '') : `Last rock · ${when(last.t)}`),
          raids && h('span', { class: last.won ? 'gold' : 'bad' }, last.won ? (last.gold ? '+$' + fmt(last.gold) : 'won') : 'lost')), tiles(total([last]), 1)),
        h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('label', {}, 'Session ', select(ui.session, [...sessions.slice(0, 40).map((s, i) => [i, `${when(s[0].t)} · ${s.length} ${raids ? 'raids' : 'rocks'}`]), ['all', `Everything · ${all.length}`]], v => { ui.session = v === 'all' ? v : +v; render(); })),
          h('div', { class: 'row num', style: 'gap:22px' }, raids ? [h('span', {}, h('b', {}, `${won}/${pickd.length}`), ' won'), h('span', { class: 'gold' }, h('b', {}, '$' + fmt(gold))), hours > 0.2 && h('span', { class: 'gold' }, h('b', {}, '$' + fmt(gold / hours)), ' an hour')] : h('span', {}, h('b', {}, fmt(pickd.reduce((s, r) => s + r.items.reduce((q, i) => q + (i[1] || 1), 0), 0))), ' items'))),
          tiles(total(pickd), pickd.length), h('p', { class: 'dim small' }, 'The % is how often it dropped. Raids from before this app have names only, no amounts: they show in how many raids an item dropped. A + means some amounts could not be read, so there were more.'))]];
  },
  stats() {
    const s = ui.stats;
    if (!s || !lootData) { if (!lootData) loadLoot(); loadStats(); return [head('Stats', 'Reading…')]; }
    return [head('Stats', 'How the macro is doing. Point at a bar to see its numbers.', h('div', { class: 'row' }, seg('Raids or mining', [['raids', 'Raids'], ['mining', 'Mining']], ui.stat, k => { ui.stat = k; }), seg('Which days', [[1, 'Today'], [7, '7 days'], [30, '30 days'], [0, 'Everything']], ui.range, k => { ui.range = k; }))),
      ui.stat === 'raids' ? raidStats(s) : miningStats(s)];
  },
  rank() {   // every weapon, in the best build of its type or all in the same one (as AlohTea's lists in the Discord)
    const lists = [['best', 'Best builds'], ['all', 'All weapons'], ['end', 'Same build'], ['base', 'Bare weapon'], ['mine', 'My gear']], about = { all: 'The best one of each weapon\'s own type', end: "AlohTea's endgame build, on every weapon",
      base: 'Only the weapon at 100% quality: no ore traits, armor, accessories or race', mine: `What you wear in "${setup.name}", with your ores and runes on every weapon` }[ui.rank];
    const all = ui.rank === 'all', b = ui.rank === 'best' || all ? null : ui.rank === 'mine' ? { items: worn(), o: setup.o } : sameBuild(ui.rank), top = [head('Ranking', ui.rank === 'best' ? 'The best build of every weapon type.' : all ? 'Every weapon in the best build of its type, by damage a second.' : 'Every weapon in the same build, by damage a second.', seg('Which build', lists, ui.rank, k => { ui.rank = k; ui.rankAll = false; }))];
    if (ui.rank === 'best') return [top, bestBuilds()];
    if (b && !b.items.weapon) return [top, h('div', { class: 'card' }, h('p', { class: 'dim', style: 'margin-top:0' }, 'Fill in your weapon first: its ores and runes are used for all of them.'), h('button', { class: 'go', onclick: () => go('calc') }, 'Fill in my gear'))];
    const list = (x, type) => Calc.weapons(G, x.items, Object.assign({}, x.o, { with_skills: ui.rankSkills, stars: ui.rankStars, skill_delay: setup.o.skill_delay }), 'dps', type);
    const l = all ? BUILDS[ui.rankPlay + (ui.rankOres && '_' + ui.rankOres) + rollOption(1)].flatMap(r => list(r, r.type)).sort((x, y) => y.dps - x.dps) : list(b), digits = l[0].dps < 1000 ? 1 : 0, own = itemIn('weapon')?.name;
    const ores = all ? [] : Calc.SLOTS.filter(s => b.items[s]?.ores?.length && s !== 'golem2').map(s => h('div', { class: 'small' }, h('span', { class: 'dim' }, `${s === 'golem1' ? 'Golemites' : b.items[s].kind || s === 'weapon' ? SLOT_NAMES[s] : b.items[s].name}: `), b.items[s].ores.map(x => `${x[1]}${s === 'weapon' && ui.rank !== 'mine' ? '%' : ''} ${x[0]}`).join(', ')));
    return [top, h('div', { class: 'card' }, h('div', { class: 'row between' }, h('span', {}, h('span', { class: 'dim' }, 'Build used: '), h('b', {}, about)), h('span', { class: 'row' }, starsTick(), tick('Count skills', ui.rankSkills, v => { ui.rankSkills = v; render(); }))),
        (all || ui.rank === 'end') && h('div', { class: 'row', style: 'margin-top:12px' }, rollsSeg(), h('span', { class: 'dim small' }, rollsText())),
        all && h('div', { class: 'row', style: 'margin-top:12px' }, seg('How you play', [['macro', 'Macroing'], ['play', 'Playing']], ui.rankPlay, k => { ui.rankPlay = k; }), seg('Which ores', Object.entries(RANK_ORES).map(([k, x]) => [k, x[0]]), ui.rankOres, k => { ui.rankOres = k; })),
        ui.rank === 'end' && fold('rank', false, 'Show the ores and gear', ores, h('p', { class: 'dim small' }, 'Frost Wyrm, +20% Damage Boost, everything at +9, four Eclipse accessories, mastery and skill upgrades at their highest, standing still.'))),
      h('div', { class: 'card' }, h('table', {}, h('tr', {}, ['', '', 'Weapon', 'Type', 'In combat (DPS)', '', ui.rankSkills && 'Skills'].filter(t => t !== false).map(t => h('th', {}, t))),
          l.slice(0, ui.rankAll ? l.length : 20).map((w, i) => h('tr', {}, h('td', { class: 'dim num' }, i + 1), h('td', { style: 'width:50px' }, pic(D.weapons[w.name].image, w.name)), h('td', {}, h('b', {}, w.name), w.name === own && h('span', { class: 'gold small' }, ' yours')), h('td', { class: 'dim' }, w.type),
            h('td', { class: 'num' }, fmt(w.dps, digits)), h('td', { style: 'width:22%' }, h('div', { class: 'bar' }, h('i', { style: `width:${100 * w.dps / l[0].dps}%` }))), ui.rankSkills && h('td', { class: 'small dim' }, w.skills.join(', ') || '–')))),
        !ui.rankAll && h('button', { style: 'margin-top:12px', onclick: () => { ui.rankAll = true; render(); } }, `Show all ${l.length}`)),
      h('p', { class: 'dim small' }, (all ? 'The build is made for the best weapon of each type: the ores and gear are under "Best builds". ' : 'The best ores and armor differ for each weapon, so close ones can swap places in their own best build: see "All weapons". ') + 'Your skill delay counts as set in the Calculator.')];
  },
  guide() {
    const tabs = ['Basics', 'Ores', 'Weapons', 'Armor', 'Races', 'Runes', 'Accessories', 'Skills', 'Synergies', 'Stat caps'], match = x => JSON.stringify(x).toLowerCase().includes(ui.find.toLowerCase());
    const table = (heads, rows) => h('table', {}, h('tr', {}, heads.map(t => h('th', {}, t))), rows), named = (x, name, kind) => [h('td', { style: 'width:50px' }, pic(x.image, name)), h('td', {}, kind ? h('button', { class: 'flat iname', style: `color:${colour(x.rarity)}`, onclick: () => details({ kind, name, ores: [], rows: [], quality: 100, enhance: 0 }) }, name) : h('span', { class: 'iname', style: `color:${colour(x.rarity)}` }, name), h('div', { class: 'dim small' }, x.rarity || ''))];
    const start = [['Fill in your gear', 'In the Calculator, click each piece and set its ores, enhance level and runes as in the game. The bar on top shows your damage, health and gear score.', 'calc'], ['See what to do next', 'The Gear page lists every single upgrade with what it gives. The Optimizer finds a whole new build for your goal.', 'gear'],
      ['Let the macro farm', 'Start raids or mining on Home. Loot and Stats fill up by themselves.', 'home']];
    const body = () => ({
      Basics: () => [!ui.find && h('div', { class: 'steps' }, start.map(([t, text, p], i) => h('div', {}, h('b', {}, `${i + 1}. ${t}`), h('p', { class: 'dim' }, text), h('button', { onclick: () => go(p) }, 'Open ' + PAGES.find(x => x[0] === p)[1])))), h('h3', {}, 'What the words mean'), h('dl', { class: 'words' }, Object.entries(WORDS).filter(match).map(([w, t]) => h('div', {}, h('dt', {}, w), h('dd', {}, t))))],
      Ores: () => table(['', 'Ore', 'Multiplier', 'In a weapon (at 30%)', 'In armor (at 30%)', 'Where'], forging().filter(o => match([o.name, D.ores[o.name]])).sort((a, b) => b.multiplier - a.multiplier).map(o => { const x = D.ores[o.name]; return h('tr', {}, named(x, o.name), h('td', {}, '×' + o.multiplier), h('td', { class: 'small' }, traitList(x.weapon)), h('td', { class: 'small' }, traitList(x.armor)), h('td', { class: 'small pre dim' }, [x.where, x.chance].filter(Boolean).join('\n'))); })),
      Weapons: () => table(['', 'Weapon', 'Type', 'Damage', 'Seconds a hit', 'Damage a second', 'Chance'], D.calc.weapons.weapons.filter(match).sort((a, b) => b.damage / b.interval - a.damage / a.interval).map(w => h('tr', {}, named(D.weapons[w.name], w.name, 'weapon'), h('td', {}, w.type), h('td', {}, w.damage), h('td', {}, w.interval), h('td', {}, fmt(w.damage / w.interval, 1)), h('td', { class: 'dim' }, D.weapons[w.name].chance)))),
      Armor: () => table(['', 'Piece', 'Kind', 'Health', 'Chance', 'Price'], D.armor.filter(match).map(a => h('tr', {}, named(a, a.name, Calc.pieceSlot(a.name)), h('td', {}, a.category), h('td', {}, a.health), h('td', { class: 'dim' }, a.chance), h('td', { class: 'dim' }, a.price)))),
      Races: () => table(['', 'Race', 'Chance', 'Traits'], D.races.filter(match).map(r => h('tr', {}, named(r, r.name), h('td', {}, r.chance), h('td', {}, traitList(r.traits))))),
      Runes: () => table(['', 'Rune', 'Kind', 'What it does', 'From'], D.runes.filter(match).map(r => h('tr', {}, named(r, r.name), h('td', {}, r.kind), h('td', { class: 'pre small' }, r.text), h('td', { class: 'pre dim small' }, r.from)))),
      Skills: () => [table(['Weapon', 'Skill', 'Mastery', 'Damage', 'Cast', 'Every', 'What it does', 'Upgrades'], Object.entries(D.mastery).flatMap(([t, m]) => m.skills.map(s => [t, ...s])).filter(match).map(s => h('tr', {}, h('td', {}, s[0]), h('td', {}, h('b', {}, s[1])), h('td', { class: 'num' }, Calc.SKILLS[s[1]]?.[0]), h('td', { class: 'num', title: 'Of a normal hit' }, Calc.SKILLS[s[1]]?.[1] ? fmt(100 * Calc.SKILLS[s[1]][1]) + '%' : '–'), h('td', { class: 'num' }, (Calc.SKILLS[s[1]]?.[2] ?? '–') + ' s'), h('td', {}, s[3] + ' s'), h('td', {}, s[2]), h('td', {}, s[4]))))],
      Accessories: () => [table(['Set', 'With all four'], D.accessories.sets.filter(match).map(s => h('tr', {}, h('td', { style: `color:${colour(s.rarity)}` }, s.title), h('td', {}, s.bonuses.join(', ') || '–')))), h('br'), table(['', 'Piece', 'From', 'To'], D.accessories.accessories.filter(match).map(a => h('tr', {}, named(Object.assign({ rarity: setOf(a.name).rarity }, a), a.name, a.slot.toLowerCase()), h('td', {}, Calc.mainAt(G, a.name, 0) + '%'), h('td', {}, Calc.mainAt(G, a.name, setOf(a.name).maxUpgrade) + '%'))))],
      Synergies: () => table(['Ore', 'Needs', 'Gives'], CAPS.synergies.filter(match).map(r => h('tr', {}, r.map(t => h('td', {}, t))))),
      'Stat caps': () => table(['Kind', 'Trait', 'Most it can do'], CAPS.caps.filter(match).map(r => h('tr', {}, h('td', { class: 'dim' }, r[0]), h('td', {}, h('b', {}, r[1])), h('td', {}, r[2]))))
    })[ui.guide]();
    const box = h('div', { class: 'card' }, body());
    return [head('Guide', 'How forging works, and everything in the game with its numbers.'), h('div', { class: 'row chips', style: 'margin-bottom:14px' }, tabs.map(t => h('button', { class: 'chip' + (ui.guide === t ? ' on' : ''), 'aria-pressed': String(ui.guide === t), onclick: () => { ui.guide = t; render(); } }, t)), h('input', { type: 'search', class: 'grow', placeholder: `Search in ${ui.guide}`, 'aria-label': `Search in ${ui.guide}`, value: ui.find, oninput: e => { ui.find = e.target.value; box.replaceChildren(...[body()].flat(9).filter(Boolean)); } })), box,
      h('p', { class: 'dim small' }, `${D.source}, ${D.updated}. ${CAPS.source}.`)];
  },
  settings() {
    const set = (id, value) => act(async () => { await api('setting', { id, value }); ui.setup = await api('setup'); toast('Saved. The macro uses it from its next start.'); })();
    const all = ui.setup.settings, control = s => s.kind === 'int' ? h('input', { type: 'number', min: 1, value: s.value, 'aria-label': s.label, onchange: e => set(s.id, +e.target.value) }) : select(s.value, s.kind === 'key' ? ui.setup.keys.map(k => [k, k.toUpperCase()]) : [['walk', 'Walk to Greedy Cey'], ['stash', 'Stash gamepass (T menu)']], v => set(s.id, v));
    return [head('Settings', 'Saved right away. The macro uses a change from its next start.'),
      h('div', { class: 'card' }, h('h3', {}, 'Mining'), h('div', { class: 'fields' }, all.filter(s => s.kind !== 'bool').map(s => field(s.label.replace('every ... minutes', 'every (minutes)'), control(s)))),
        h('div', { class: 'ticks' }, all.filter(s => s.kind === 'bool').map(s => tick(s.label, s.value, v => set(s.id, v))))),
      h('div', { class: 'card' }, h('h3', {}, 'Tests and tools'), h('p', { class: 'dim', style: 'margin-top:0' }, 'For when something doesn\'t work. These need Roblox open.'), h('div', { class: 'modes' }, ui.setup.tools.map(t => h('button', { disabled: !!live.job, onclick: act(async () => { await start('tool', t[0]); go('home'); }) }, h('b', {}, t[0]), h('span', { class: 'dim small' }, t[1]))))),
      h('div', { class: 'card' }, h('h3', {}, 'Raids'), h('div', { class: 'fields' }, field('Stop by itself after (hours)', h('input', { type: 'number', min: 1, max: 24, value: ui.setup.raid_hours, onchange: e => set('raid_hours', +e.target.value) }), 'From 1 to 24.'),
        field('Raid mode', select(ui.setup.raid_gather ? 'new' : 'tested', [['tested', 'Tried and tested'], ['new', 'New: wait for the crowd']], v => set('raid_gather', v === 'new')), 'New, still being tested: in waves 1 to 7 it waits until the enemies are around you, then hits them all at once. For a weapon with Fireatacckite (Supernova); needs the new aiming below. The Abyss starts the raids in this mode too.'),
        tick('New aiming in raids', ui.setup.raid_turn_aim, v => set('raid_turn_aim', v), 'Shift lock, turn until it hits the boss, then both skills, the stronger one first. Turn on Shift Lock Switch in Roblox\'s own settings. Off: the old way, facing one side after the other.'))),
      guildCard(v => set('guild_boss', v)),
      h('div', { class: 'card' }, h('h3', {}, 'Abyss'), h('div', { class: 'fields' }, field('Vitality Totem for floor 90', select(ui.setup.abyss_totem, [['', 'Don\'t use one'], ...'1234567890'.split('').map(n => [n, 'Hotbar slot ' + n])], v => set('abyss_totem', v)), 'It uses up one totem each time it gets to the golem of floor 90. Your weapon has to be in slot 2.'))),
      h('div', { class: 'card' }, h('h3', {}, 'Discord messages'), h('p', { class: 'dim', style: 'margin-top:0' }, `Problems, the totals of your raids every 3 rounds (gold and the best drops), and rare drops right away, in a Discord channel of yours. Now ${ui.setup.discord ? 'on' : 'off'}. In Discord: channel settings, Integrations, Webhooks, New Webhook, Copy Webhook URL.`),
        h('div', { class: 'row' }, h('input', { id: 'hook', type: 'password', class: 'grow', placeholder: 'Paste the webhook link here', 'aria-label': 'Discord webhook link' }),
          h('button', { onclick: act(async () => { const url = $('#hook').value.trim(); if (!url) throw new Error('Paste the link first.'); await api('discord', { url }); ui.setup = await api('setup'); await start('tool', 'Discord test message'); go('home'); }) }, 'Save and send a test'),
          ui.setup.discord && h('button', { class: 'flat', onclick: act(async () => { await api('discord', { url: '' }); ui.setup = await api('setup'); render(); toast('Discord messages are off.'); }) }, 'Turn off'))),
      h('div', { class: 'card' }, h('h3', {}, 'Update'), h('p', { class: 'dim', style: 'margin-top:0' }, `This version: ${ui.setup.version}. ` + (ui.setup.git ? 'This is the development folder: update it with git.' : 'Forge.exe gets the newest version by itself when you open it. Your settings, gear and stats are kept.')),
        h('div', { class: 'row' }, h('button', { class: 'go', disabled: !!live.job || ui.setup.git, onclick: act(async () => { await start('tool', 'Update'); go('home'); }) }, 'Get the newest version'),
          h('button', { disabled: !!live.job || ui.setup.git, onclick: act(async () => { await start('tool', 'Update to the test version'); go('home'); }) }, 'Get the test version'))),
      h('div', { class: 'card' }, h('h3', {}, 'Logs'), h('div', { class: 'row' }, h('button', { onclick: act(() => api('logs', {})) }, 'Open the folder'), h('button', { disabled: !!live.job, onclick: act(async () => { await start('tool', 'Export logs'); go('home'); }) }, 'Put them in a zip on the desktop')),
        h('p', { class: 'dim' }, 'Something wrong? This sends the newest logs and problem screenshots to the maker of the macro on Discord.'),
        h('div', { class: 'row' }, h('input', { id: 'wrong', class: 'grow', maxlength: 500, placeholder: 'Your Discord name and what went wrong', 'aria-label': 'Your Discord name and what went wrong' }), h('button', { disabled: !!live.job, onclick: act(async () => { const note = $('#wrong').value.trim(); if (!note) throw new Error('Say who you are and what went wrong first.'); await api('start', { what: 'tool', name: 'Send logs', note }); go('home'); await poll(); }) }, 'Send logs'))),
      h('div', { class: 'card row' }, h('button', { onclick: makeIcon }, 'Add a desktop and Start menu icon'))];
  }
};

const start = async (what, name) => { await saveNow(); await api('start', { what, name }); await poll(); };
function sure(text, f, what = text) {   // asks once more, on the button itself
  const say = (t, name) => { b.textContent = t; b.setAttribute('aria-label', name); };
  const b = h('button', { class: 'flat', 'aria-label': what, onclick: () => { if (b.dataset.ask) return f(); b.dataset.ask = 1; say('Sure?', `${what}: press again to do it`); $('#say').textContent = 'Press again to do it.'; b.classList.add('bad'); setTimeout(() => { delete b.dataset.ask; say(text, what); b.classList.remove('bad'); }, 5000); } }, text);
  return b;
}
function edit(i) { slot = i.kind === 'golem' ? (Calc.SLOTS.find(s => setup.slots[s] === i.id) || 'golem1') : i.kind; setup.slots[slot] = i.id; save(); go('calc'); }

const setupSelect = () => select(store.current, store.setups.map((s, i) => [i, s.name]), v => { store.current = +v; setup = store.setups[store.current]; save(); render(); });
function setupBar(intro) {
  const which = setupSelect();
  return h('div', {}, ...head(page === 'opt' ? 'Optimizer' : 'Calculator', intro), h('div', { class: 'row setups' }, h('label', {}, 'Setup ', which),
    // (no new drawing here: it would take away the button that was clicked to leave this box)
    h('label', {}, 'Name ', h('input', { value: setup.name, maxlength: 60, onchange: e => { setup.name = e.target.value = e.target.value.trim() || 'Setup'; which.selectedOptions[0].textContent = setup.name; save(); results(); } })),
    h('button', { class: 'flat', onclick: () => { store.setups.push(Object.assign(JSON.parse(JSON.stringify(setup)), { name: setup.name + ' copy' })); store.current = store.setups.length - 1; setup = store.setups[store.current]; save(); render(); toast('This is the copy. It wears the same pieces: press "Make it separate" on one before you change it.'); } }, 'Copy setup'),
    h('button', { class: 'flat', title: 'Copies a code that someone else can paste into their app', onclick: act(async () => { await navigator.clipboard.writeText(shareCode()); toast('Copied. Someone else can paste it with Paste a build.'); }) }, 'Share'),
    h('button', { class: 'flat', title: 'A code from someone\'s Share button, or a build as people write it in the Discord', onclick: pasteBuild }, 'Paste a build'), undoButton(),
    store.setups.length > 1 && sure('Delete setup', () => { store.setups.splice(store.current, 1); store.current = 0; setup = store.setups[0]; save(); render(); })));
}
function skillBox(o) {   // the three skills of the weapon: known numbers, or typed in
  const type = (G.game._weapon_index.get(itemIn('weapon')?.name) || {}).type, skills = D.mastery[type]?.skills;
  if (!skills) return null;
  const mine = i => ((o.skills ||= {})[type] ||= [[0, 0], [0, 0], [0, 0]])[i];
  const now = i => o.skills?.[type]?.[i] || [0, 0];
  return fold('skills', false, `Skills of the ${type}`, h('p', { class: 'dim small' }, 'The two skills that add the most are counted (you have two slots), if your weapon mastery has opened them. While a skill is being used you do not swing: that time is taken off, but every hit of a skill can set off ore effects too, and they get its damage. The grey numbers are from build makers in the Discord, Mutilate and Roll Dice (its average) measured in the game; type your own over them if you measured something else. A skill has one active upgrade at a time: the app takes Cooldown, at the maximum unless you change it (set it to 0 if you use another one: what Bleed, Execute and the others do is not counted). Roll Dice gets Luck at its maximum in place of it when that gives more, from mastery 100 on. The Cooldown levels go for every weapon type, in the Optimizer too, as your mastery does.'),
    h('div', { class: 'fields' }, field('Delay before you press a skill (s)', number(o.skill_delay || '', v => { o.skill_delay = v; }, { min: 0, max: 5, step: 0.1, placeholder: 0 }), `0: the moment it is ready, which gives the most damage. That you start no swing in the last ${fmt(1 / Calc.evaluate(G, worn(), o).attack_rate, 2)} seconds before it (one swing with this setup) is counted already. The Optimizer uses it too.`)),
    skills.map((s, i) => h('div', { class: 'skill' }, h('div', {}, h('b', {}, s[0]), h('div', { class: 'dim small' }, `${s[1]} Every ${s[2]} s without upgrades.`)), h('div', { class: 'fields' },
      field('Damage, % of a normal hit', number(now(i)[0] || '', v => { mine(i)[0] = v; }, { min: 0, placeholder: Math.round(Calc.SKILLS[s[0]]?.[1] * 100) || '' })), field('Time it takes (s)', number(now(i)[1] || '', v => { mine(i)[1] = v; }, { min: 0, placeholder: Calc.SKILLS[s[0]]?.[2] || '' })),
      field('Cooldown upgrade, 0 to 5', number(o.cooldowns?.[i] || '', v => { (o.cooldowns ||= [5, 5, 5])[i] = v; }, { min: 0, max: 5, placeholder: 0 }), '6% shorter a level.')))));
}
function needed(items) {   // the ores still to get for these pieces
  if (!lootData) loadLoot();
  const todo = Object.entries(items).filter(([, i]) => i.ores?.length && !i.made), list = Calc.missing(Object.fromEntries(todo.map(([s, i]) => [s, { ores: amounts(i) }])), store.ores, lootData?.raids || []);
  if (!list.length) return h('p', { class: 'good', style: 'margin:0' }, todo.length ? 'You have all the ores for this.' : 'Nothing left to forge here.');
  return fold('needed', true, `Ores still needed: ${list.length} ${list.length === 1 ? 'kind' : 'kinds'}`, h('div', { style: 'overflow-x:auto', tabindex: 0, role: 'group', 'aria-label': 'Ores still needed' }, h('table', {}, h('tr', {}, ['Ore', 'You have', 'You need', 'Of raids', 'Raids to go'].map((t, i) => h('th', { class: i ? 'num' : '' }, t))),
    list.map(x => h('tr', {}, h('td', {}, h('span', { class: 'row', style: 'gap:9px;flex-wrap:nowrap', title: D.ores[x.ore].where }, pic(D.ores[x.ore].image, x.ore), h('div', { class: 'grow' }, oreName(x.ore), h('div', { class: 'bar' }, h('i', { style: `width:${100 * x.have / x.need}%` }))))), h('td', { class: 'num' }, x.have), h('td', { class: 'num' }, x.need), h('td', { class: 'num' }, x.rate ? fmt(100 * x.rate, x.rate < 0.1 ? 1 : 0) + '%' : 'no raid yet'), h('td', { class: 'num' }, x.raids ? fmt(x.raids) : '–'))))),
    h('p', { class: 'dim small' }, 'Counted against My ores (Gear). The number of raids shows once the app has read amounts from new raids.'), goalTick(list));
}
/* Off unless ticked: the raids macro ends by itself once these ores are there */
function goalTick(list) {
  const g = lootData?.goal, same = !!g && list.every(x => g.need[x.ore] === x.need) && Object.keys(g.need).length === list.length;
  return tick('Stop the raids when I have all of these', same, act(async on => {
    await setGoal(on ? { name: setup.name, need: Object.fromEntries(list.map(x => [x.ore, x.need])), have: store.ores, follow: !!store.follow } : {});
    toast(on ? 'The raids will stop by themselves once you have all of these ores.' : 'The raids go on until you stop them.');
  }), (g && !same ? `Now set for another list (${g.name}): ticking this replaces it. ` : '') + 'Normally off: the raids go on for gold and everything else until you stop them. On: after each round of 4 raids the macro counts your ores. When none of these is missing any more, it sends you a message and stops, also in the middle of the night.');
}
const oreName = n => h('span', { class: 'iname', style: `color:${colour(D.ores[n].rarity)}` }, n);
const madeTick = i => tick('Already forged', !!i.made, v => { i.made = v; save(); render(); });
const makeIcon = act(async () => { await api('shortcut', {}); ui.setup.shortcut = true; render(); toast('Forge is on your desktop and in the Start menu now.'); });
const setGoal = async goal => { try { await api('goal', goal); lootData = await api('loot'); } finally { render(); } };
function shareCode() { return 'FORGE1:' + btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify({ name: setup.name, o: setup.o, items: worn() })))); }
function openCode(text) {   // someone else's: only known names and plain numbers get in
  let c;
  try { c = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(text.trim().replace(/^FORGE1:/, '')), x => x.charCodeAt(0)))); } catch (e) { throw new Error('That is not a setup code.'); }
  const num = v => Number.isFinite(+v) ? Math.max(0, Math.min(1e6, +v)) : 0, stats = Calc.STATS.map(s => s[0]), slots = {}, made = [];
  for (const s of Calc.SLOTS) {
    const i = c?.items?.[s], kind = kindOf(s);
    if (!i || kind !== 'golem' && !namesFor(kind).some(n => n.name === i.name)) continue;
    const list = (l, ok) => (Array.isArray(l) ? l : []).filter(x => Array.isArray(x) && ok(x[0])).slice(0, 12).map(x => [x[0], num(x[1])]);
    const it = { id: uid(), kind, name: kind === 'golem' ? 'Golemite' : i.name, ores: list(i.ores, n => D.ores[n]), rows: list(i.rows, n => stats.includes(n)), quality: num(i.quality ?? 100), enhance: num(i.enhance), note: 'shared' };
    it.ratio = i.ratio === undefined ? Calc.looksLikeRatio(G, it) : i.ratio === true;
    if (it.ratio && num(i.total)) it.total = Math.round(num(i.total));
    if (i.main != null) it.main = num(i.main);
    if (GEAR.includes(kind)) it.runes = (Array.isArray(i.runes) ? i.runes : []).slice(0, 3).map(r => {
      if (!runesFor(kind).some(x => x.name === r?.name)) return null;
      const own = (Calc.RUNES[r.name] || []).map(m => m[0]), can = Calc.traits(G, it).map(t => t[0]);
      return { name: r.name, main: list(r.main, n => own.includes(n)), rows: list(r.rows, n => can.includes(n)).slice(0, 3) };
    });
    if (kind === 'golem') it.level = num(i.level);
    if (kind === 'belt' && Calc.BELT.includes(i.stat) || kind === 'earring' && D.mastery[i.stat]) it.stat = i.stat;
    if (kind in Calc.ACCESSORIES) enhance(it, Calc.accLevel(G, it));
    made.push(it); slots[s] = it.id;
  }
  if (!made.length) throw new Error('There is no gear in this code.');
  const o = { race: D.races.some(r => r.name === c.o?.race) ? c.o.race : '', achievement: G.achievements.includes(c.o?.achievement) ? c.o.achievement : '', night: c.o?.night !== false, with_skills: c.o?.with_skills === true, macro: c.o?.macro === true, dash: c.o?.dash !== false, stars: c.o?.stars !== false };
  for (const k of ['mastery', 'hits_taken', 'damage_taken', 'hp_missing', 'allies', 'blocks']) o[k] = num(c.o?.[k]);
  o.mastery = o.mastery || 100; o.skill_delay = Math.min(5, num(c.o?.skill_delay));
  o.cooldowns = Array.isArray(c.o?.cooldowns) ? [0, 1, 2].map(i => Math.min(5, num(c.o.cooldowns[i]))) : [5, 5, 5];
  store.items.push(...made);
  store.setups.push({ name: String(c.name || 'Shared').slice(0, 60), slots, o });
  store.current = store.setups.length - 1; setup = store.setups[store.current];
  save(); go('calc');
}
/* A code from Share, or a build as people write it in the Discord: what was read is shown first, with a choice for whatever isn't sure */
function pasteBuild() {
  const d = $('#picker'), box = h('textarea', { rows: 6, class: 'grow', 'aria-label': 'The build or code', placeholder: 'Weapon: 15 Fireatacckite, 15 Frost Star, 15 Kitsunite, 5 Bismuth\nHelmet: 12 Aidaite, 12 Takenokoishi, … (Dreadhorn)' }), out = h('div', { class: 'scroll', 'aria-live': 'polite' });
  const read = act(() => { if (/^\s*FORGE1:/.test(box.value)) { openCode(box.value); d.close(); } else out.replaceChildren(...readShown(Calc.readBuild(G, box.value), () => d.close())); });
  d.replaceChildren(h('div', { class: 'row between' }, h('b', {}, 'Paste a build'), h('button', { onclick: () => d.close() }, 'Close')), h('p', { class: 'dim small' }, 'A post from the Discord with the ores of each piece, or a code from someone\'s Share button. It becomes a new setup: yours stay as they are.'), h('div', { class: 'row' }, box), h('div', { class: 'row', style: 'margin:12px 0' }, h('button', { class: 'go', onclick: read }, 'Read it')), out);
  d.setAttribute('aria-label', 'Paste a build'); d.showModal(); box.focus();
}
function readShown({ groups, race }, close) {
  if (!groups.length) return [h('p', { class: 'bad' }, 'No ores with an amount found in this text. It should say something like "12 Aidaite, 12 Invertite".')];
  const ores = oreOptions('').map(x => x.name).sort(), usual = { weapon: "Executioner's Greataxe", helmet: "Dreadhorn's Helmet", chestplate: "Juggernaut's Chestplate", leggings: "Juggernaut's Leggings", golem: 'Golemite' }, seen = {};
  const list = groups.map(g => {
    const golems = groups.filter(x => x.slot === 'golem').length, kinds = g.slot ? [g.slot] : [...GEAR, 'golem'], kind = kinds[0], at = g.slot === 'golem' ? 2 : 1, name = g.name || itemIn(kind === 'golem' ? 'golem1' : kind)?.name || usual[kind];
    seen[kind] = (seen[kind] || 0) + 1;
    const use = h('input', { type: 'checkbox', checked: seen[kind] <= at, 'aria-label': `Use ${name}` });
    const piece = select(`${kind}|${name}`, kinds.flatMap(k => namesFor(k).map(n => [`${k}|${n.name}`, n.name])), () => {}, { 'aria-label': 'Which piece' });
    const mix = g.ores.map(o => ({ o, pick: o.ore && o.sure && !o.or && ores.includes(o.ore) ? null : select(o.ore || '', [['', 'Choose…'], ['-', 'Leave it out'], ...new Set(o.ore ? [o.ore, ...ores] : ores)], () => {}, { 'aria-label': `The ore for ${o.said}` }) }));
    return { g, golems, use, piece, mix };
  });
  const make = act(() => {
    const slots = {}, made = [];
    for (const { g, golems, use, piece, mix } of list) {
      if (!use.checked) continue;
      const [kind, name] = piece.value.split('|'), sum = {};
      for (const { o, pick } of mix) {
        const ore = pick ? pick.value : o.ore;
        if (!ore) { pick.focus(); throw new Error(`Choose the ore for "${o.said}", or leave it out.`); }
        if (ore !== '-') sum[ore] = (sum[ore] || 0) + o.n;
      }
      const mixed = Object.entries(sum);
      if (!mixed.length) continue;
      if (mixed.length > Calc.MAX_ORES) throw new Error(`${name} has ${mixed.length} kinds of ore, and at most ${Calc.MAX_ORES} fit: leave some out.`);
      const free = kind === 'golem' ? ['golem1', 'golem2'].filter(s => !slots[s]) : [kind].filter(s => !slots[s]);
      if (!free.length) throw new Error(`Two pieces for the same place (${kindName(kind).toLowerCase()}): untick one.`);
      for (const s of kind === 'golem' && golems < 2 ? free : free.slice(0, 1)) {
        const c = copyOf(itemIn(s) || { quality: 100, enhance: kind === 'golem' ? 0 : 9, rows: [], level: kind === 'golem' ? 25 : undefined }, { kind, name, ores: mixed.map(x => [...x]), made: false, note: 'pasted' });
        delete c.total; c.ratio = g.percent === true || Calc.looksLikeRatio(G, c);
        made.push(c); slots[s] = c.id;
      }
    }
    if (!made.length) throw new Error('Nothing is ticked.');
    store.items.push(...made);
    const n = JSON.parse(JSON.stringify(setup)); n.name = 'Pasted build'; Object.assign(n.slots, slots); if (race) n.o.race = race;
    store.setups.push(n); store.current = store.setups.length - 1; setup = store.setups[store.current];
    close(); save(); go('calc');
  });
  return [h('h3', {}, 'What it says'), list.map(({ g, use, piece, mix }) => h('div', { class: 'card compact' }, h('div', { class: 'row' }, h('label', { class: 'row' }, use, 'Use'), piece, !g.name && g.slot !== 'golem' && h('span', { class: 'bad small' }, 'The text doesn\'t say which piece: check this.')),
      mix.map(({ o, pick }) => h('div', { class: 'row', style: 'margin-top:8px' }, h('b', { class: 'num', style: 'min-width:44px;text-align:right' }, o.n + (g.percent ? '%' : '')), pick || [pic(D.ores[o.ore].image, o.ore), oreName(o.ore)], pick && h('span', { class: 'small ' + (o.ore ? 'dim' : 'bad') }, o.or ? `or ${o.or}, it says` : o.ore ? `it says "${o.said}"` : `Which ore is "${o.said}"?`))))),
    race && h('p', {}, 'Race: ', h('b', {}, race)), h('p', { class: 'dim small' }, `Everything it doesn't say stays as in ${setup.name}: accessories, runes, enhance levels, and you.`), h('div', { class: 'row' }, h('button', { class: 'go', onclick: make }, 'Make a new setup of it'))].flat(9).filter(Boolean);
}
function swapButton(s, text, attrs) {   // another piece of yours in this slot, with what it would change
  const mine = store.items.filter(i => i.kind === kindOf(s) && i.id !== setup.slots[s]), pc = (a, b) => b > 0 ? `${a >= b ? '+' : ''}${fmt(100 * (a / b - 1), 1)}%` : fmt(a);
  return mine.length > 0 && h('button', Object.assign({ onclick: () => {
    const now = Calc.evaluate(G, worn(), setup.o);
    pick(`${SLOT_NAMES[s]}: from my gear`, mine.map(i => { const r = Calc.evaluate(G, Object.assign(worn(), { [s]: i }), setup.o); return { name: i.name + (i.enhance ? ' +' + i.enhance : ''), value: i.id, image: imageOf(i), rarity: rarityOf(i), title: describe(i), note: `Damage ${pc(r.total_dps, now.total_dps)}, EHP ${pc(r.ehp, now.ehp)}` + (i.note ? ` · ${i.note}` : '') }; }), id => { setup.slots[s] = id; save(); render(); });
  } }, attrs), text);
}
function slotButtons() {
  const kind = kindOf(slot);
  return [swapButton(slot, 'From my gear'),
    h('button', { class: 'go', onclick: () => pick('New ' + SLOT_NAMES[slot], namesFor(kind), n => { setup.slots[slot] = newItem(kind, n).id; save(); render(); }) }, 'New')];
}
/* ---- one piece: its card on the Gear page, and everything about it */
const alone = i => Calc.evaluate(G, { [i.kind === 'golem' ? 'golem1' : i.kind]: i }, {});
const power = (i, r = alone(i)) => i.kind === 'weapon' ? ['Damage', fmt(r.forged_damage, 1)] : ['Health', fmt(r.defence.pieces[i.kind])];
const oreList = i => h('div', { class: 'orelist' }, amounts(i).map((o, k, l) => h('div', {}, h('span', { class: 'legend', style: `background:${PARTS[k]}` }), oreName(o[0]), h('span', { class: 'num' }, o[1]), h('span', { class: 'num dim' }, fmt(100 * o[1] / (l.reduce((t, x) => t + x[1], 0) || 1)) + '%'))));
function sameRunes(i) {   // [[rune, how many just like it]]
  const m = {};
  inRunes(i).forEach(r => { (m[JSON.stringify(r)] ||= [r, 0])[1]++; });
  return Object.values(m);
}
const usedIn = i => store.setups.filter(s => Object.values(s.slots).includes(i.id)).map(s => s.name);
// open sockets without a rune; stats typed in by hand on a weapon are taken for its runes (on armor they never hold a Ward Patch's shield)
const bareSockets = i => i.kind === 'weapon' && i.rows.some(r => r[1]) ? 0 : Calc.sockets(i) - inRunes(i).length;
function gearCard(i, slotOf) {   // on My setup (with its slot) or in the list of everything
  const real = GEAR.includes(i.kind) && i.ores.length > 0, free = bareSockets(i), all = slotOf === 'All';
  return h('div', { class: 'gearcard', style: `--r:${tint(i)}` },
    h('button', { class: 'open', 'aria-label': 'Everything about ' + i.name, title: describe(i), onclick: () => details(i) }, h('span', { class: 'framed' }, pic(imageOf(i), i.name), badge(i)),
      h('span', { class: 'grow' }, h('span', { class: 'iname' }, i.name), h('span', { class: 'dim small' }, (all ? G.game._weapon_index.get(i.name)?.type || kindName(i.kind) : SLOT_NAMES[slotOf]) + (i.level ? `, level ${i.level}` : ''), real && [' · ', power(i)[0].toLowerCase() + ' ', h('b', { class: 'num gold' }, power(i)[1])]),
        h('span', { class: 'small' }, i.ores.length ? i.ores.map((o, k) => [k ? ' · ' : '', h('span', { style: `color:${colour(D.ores[o[0]].rarity)}` }, o[0])]) : statsOf(i) || h('span', { class: 'dim' }, 'No ores or stats yet')),
        all ? h('span', { class: 'small ' + (usedIn(i).length ? 'gold' : 'dim') }, usedIn(i).length ? 'In ' + usedIn(i).join(', ') : 'Not worn') : GEAR.includes(i.kind) && [h('span', { class: 'small dim' }, [sameRunes(i).map(([r, n]) => `${n > 1 ? n + ' × ' : ''}${r.name}`).join(', '), statsOf(i)].filter(Boolean).join(', ')), free > 0 && h('span', { class: 'small bad' }, `${free} empty rune ${free === 1 ? 'socket' : 'sockets'}`)])),
    !all && swapButton(slotOf, 'Swap', { class: 'flat', 'aria-label': `Swap ${SLOT_NAMES[slotOf]}` }));
}
/* The setup you have open on one page: what it does, what is wrong with it, what you wear and who you are */
function setupPage() {
  const me = worn(), fix = toFix(me), part = (title, slots) => [h('h3', { class: 'group' }, title), h('div', { class: 'gearcards' }, slots.map(s => me[s] ? gearCard(me[s], s) : h('button', { class: 'gearcard none', onclick: () => { slot = s; go('calc'); } }, h('span', { class: 'framed' }, pic(null, '+')), h('span', {}, h('b', {}, SLOT_NAMES[s]), h('span', { class: 'dim small' }, ' Empty: press to add one')))))];
  return [h('div', { class: 'row setups' }, h('label', {}, 'Setup ', setupSelect()), h('button', { onclick: () => go('calc') }, 'Edit in the Calculator'), h('button', { onclick: () => go('opt') }, 'Find a whole new build'), undoButton()), h('div', { id: 'sum', class: 'sum' }),
    fix.length > 0 && h('div', { class: 'card fix' }, h('h3', {}, 'Worth fixing'), fix.map(([text, label, f]) => h('div', { class: 'line' }, h('span', {}, text), h('button', { onclick: f }, label)))),
    h('div', { id: 'improve' }), h('div', { id: 'next' }),   // (results() fills it: race and mastery change it too)
    h('div', { class: 'cols now' }, h('div', { class: 'first' }, part('Weapon and armor', GEAR), part('Accessories', Object.keys(Calc.ACCESSORIES)), part('Golemites', ['golem1', 'golem2']), h('h3', { class: 'group' }, 'All your numbers'), h('div', { id: 'results', class: 'wide' })),
      h('div', { class: 'card you' }, h('h3', {}, 'You'), h('div', { class: 'fields' }, youFields()), setup.o.race && fold('racetraits', true, `What ${setup.o.race} does`, h('div', { class: 'small', style: 'margin-top:8px' }, traitList(D.races.find(r => r.name === setup.o.race)?.traits || [])))))];
}
function youFields() {
  const o = setup.o, put = (k, v) => { o[k] = v; save(); results(); }, race = D.races.find(r => r.name === o.race);
  return [field('Race', h('button', { class: 'race', 'aria-label': `Race: ${o.race || 'none'}. Change it`, onclick: () => pick('Your race, and what this setup does with it', [...Calc.races(G, worn(), o, 'balance').map(r => { const x = D.races.find(q => q.name === r.name); return { name: r.name, image: x.image, rarity: x.rarity, title: x.traits.join('\n'), note: `${fmt(r.dps)} damage, ${fmt(r.ehp)} EHP` + (r.partial ? ' (partly counted)' : '') }; }), { name: 'None', value: '' }], v => { o.race = v; save(); render(); }) }, pic(race?.image, o.race || '–'), h('b', { class: 'grow' }, o.race || 'None'), h('span', { class: 'gold small' }, 'Change'))),
    field('Achievement', select(o.achievement, G.achievements.map(a => [a === 'None' ? '' : a, a]), v => put('achievement', v)), 'The one you wear (T, Mastery, Achievements).'),
    field('Weapon mastery', number(o.mastery, v => { o.mastery = v; }, { min: 0, max: 100 }), 'Your level with this weapon type: it opens skills and gives bonuses.'),
    field('How you play', select(o.macro ? 'macro' : o.dash === false ? 'still' : 'play', [['play', 'Playing: everything'], ['still', 'Playing without dashing'], ['macro', 'Macroing: standing still']], v => { o.dash = v !== 'still'; put('macro', v === 'macro'); }), 'Macroing: no movement, dashes, blocks or parries. Playing: also what your race does with those, as often as it can.'),
    tick('At night', o.night !== false, v => put('night', v), 'Moon Knight and other night bonuses count.'),
    tick('Count skills', !!o.with_skills, v => put('with_skills', v), 'Your two best skills, whenever they are ready.'),
    tick('Count constellations', o.stars !== false, v => put('stars', v), 'Aidaite in armor. On: your damage is a range, from the worst constellation to the best, each complete the whole fight. Everything that compares builds uses the average. How they really build up in a fight has not been measured.')];
}
function damageOf(r, items, o) {   // "180,000 – 210,000" when a constellation comes by chance, or one number
  const x = Calc.starRange(G, items, o);
  return x ? { text: `${fmt(x[0])} – ${fmt(x[1])}`, note: `${fmt(r.total_dps)} on average` } : { text: fmt(r.total_dps), note: '' };
}
/* What is missing or does nothing in the open setup: [text, button, what it does] */
function toFix(me) {
  const out = [], open = s => () => { slot = s; go('calc'); }, now = Calc.evaluate(G, me, setup.o), free = bareSockets;
  if (!Object.keys(me).length) return out;
  const bare = Calc.ARMOR.filter(s => me[s]?.ores.length && free(me[s]) > 0);
  if (bare.length) {
    const patched = i => ({ runes: Array.from({ length: Calc.sockets(i) }, (_, n) => i.runes?.[n] || { name: 'Ward Patch', main: Calc.bestRoll('Ward Patch'), rows: i.rows.some(r => r[0] === 'vitality') ? [] : [['vitality', 10]] }) });   // (Vitality typed in by hand is that of these runes)
    let ehp = now.ehp;
    const helps = [], next = Object.assign({}, me);   // (blocked damage stops at 80%: often one piece is enough)
    for (const s of bare) {
      const e = Calc.evaluate(G, Object.assign({}, next, { [s]: Object.assign({}, me[s], patched(me[s])) }), setup.o).ehp;
      if (e > ehp * 1.0005) { ehp = e; helps.push(s); next[s] = Object.assign({}, me[s], patched(me[s])); }
    }
    if (helps.length) out.push([`Empty rune sockets: Ward Patch in your ${helps.map(s => `${SLOT_NAMES[s].toLowerCase()} (${free(me[s])})`).join(', ')} gives ${fmt(ehp)} EHP, +${fmt(100 * (ehp / now.ehp - 1), 1)}%.${helps.length < bare.length ? ' More in the rest of your armor adds nothing.' : ''}`, 'Put them in', () => { helps.forEach(s => Object.assign(me[s], patched(me[s]))); save(); render(); toast('Ward Patch is in, with the best rolls. Set what yours have in the Calculator.'); }]);
  }
  if (me.weapon?.ores.length && free(me.weapon) > 0) out.push([`Empty rune sockets in your weapon: ${free(me.weapon)}.`, 'Add runes', open('weapon')]);
  const type = weaponType(), ear = me.earring;
  if (ear?.main && type && ear.stat !== type) out.push([ear.stat ? `Your ${ear.name} is for a ${ear.stat}: its main stat does nothing with your ${type}.` : `Your ${ear.name} has no weapon type filled in: its main stat only works with that type.`, 'Open it', open('earring')]);
  for (const [s, i] of Object.entries(me)) if (!i.ores.length && !(s in Calc.ACCESSORIES)) out.push([`No ores filled in for your ${i.name}.`, 'Fill them in', open(s)]);
  const none = Calc.SLOTS.filter(s => !me[s]);
  if (none.length) out.push([`Nothing in: ${none.map(s => SLOT_NAMES[s].toLowerCase()).join(', ')}.`, 'Add one', open(none[0])]);
  const over = Object.entries(Calc.breakdown(G, me, setup.o)).filter(([, b]) => b.cap && b.total > b.cap + 0.5);
  if (over.length) out.push([`Over the cap, so it does nothing: ${over.map(([k, b]) => `${fmt(b.total - b.cap, 1)}% ${k === 'moon' ? 'Moon Knight' : statName(k)}`).join(', ')}.`, 'See upgrades', () => $('#next').scrollIntoView({ block: 'center' })]);
  if (!setup.o.race) out.push(['No race chosen.', 'Choose', () => $('.race').click()]);
  return out;
}
function needPage() {
  const mine = worn(), list = Object.entries(mine).filter(([, i]) => i.ores?.length);
  return [h('div', { class: 'row setups' }, h('label', {}, 'Setup ', setupSelect())), !list.length ? h('div', { class: 'card' }, h('p', { class: 'dim', style: 'margin:0' }, 'No piece in this setup has ores yet. Fill them in in the Calculator, or let the Optimizer find a build.')) : h('div', { class: 'cols needs' },
    h('div', { class: 'card' }, h('h3', {}, 'To forge'), list.map(([s, i]) => h('div', { class: 'forge' + (i.made ? ' done' : ''), style: `--r:${tint(i)}` }, h('button', { class: 'open', 'aria-label': 'Everything about ' + i.name, onclick: () => details(i) }, h('span', { class: 'framed' }, pic(imageOf(i), i.name), badge(i)), h('span', { class: 'grow' }, h('span', { class: 'iname' }, i.name), h('span', { class: 'dim small' }, `${SLOT_NAMES[s]} · ${fmt(Calc.oreCount(G, i))} ores`))), oreList(i), madeTick(i)))),
    h('div', { class: 'card' }, h('h3', {}, 'Ores to get'), needed(mine)))];
}
/* Everything about a piece: yours, or (without an id) one from the Guide */
function details(i) {
  const d = $('#picker'), gear = GEAR.includes(i.kind), w = i.kind === 'weapon' && G.game._weapon_index.get(i.name), x = w ? D.weapons[i.name] : D.armor.find(a => a.name === i.name) || D.accessories.accessories.find(a => a.name === i.name) || {};
  const line = (t, v, word) => v != null && v !== '' && h('div', { class: 'line' }, h('span', { class: 'dim' }, t, word && [' ', help(word)]), h('span', { class: 'num' }, v)), block = (title, ...kids) => kids.flat(9).some(Boolean) && h('section', {}, h('h3', {}, title), kids);
  const at = i.kind === 'golem' ? Calc.SLOTS.find(s => setup.slots[s] === i.id) || 'golem1' : i.kind, me = worn(), on = i.id && setup.slots[at] === i.id, filled = i.ores.length > 0 || i.kind in Calc.ACCESSORIES && i.id, solo = alone(i), def = solo.defence;
  const total = Calc.oreCount(G, i), have = amounts(i), named = l => l.join(' or ');
  // what it does for the setup that is open: with it against without it, or against what is worn there now
  const swap = () => { const gone = Object.assign({}, me); delete gone[at]; const a = Calc.evaluate(G, Object.assign({}, me, { [at]: i }), setup.o), b = Calc.evaluate(G, on ? gone : me, setup.o);
    return block(on ? `What it adds to ${setup.name}` : me[at] ? `In ${setup.name}, instead of your ${me[at].name}` : `If you wear it in ${setup.name}`, h('div', { class: 'figures small4' }, [['Damage a second', 'total_dps'], ['Health', 'hp'], ['EHP', 'ehp'], ['Gear score', 'gear_score']].map(([t, k]) => { const v = (a[k] || 0) - (b[k] || 0); return Math.abs(v) < 0.5 ? figure(t, 'The same', '', 'dim') : figure(t, (v >= 0 ? '+' : '') + fmt(v), b[k] > 0 && `${v >= 0 ? '+' : ''}${fmt(100 * v / b[k], 1)}%`, v > 0 ? 'good' : 'bad'); })), h('p', { class: 'dim small' }, on ? 'The setup with it, against the same setup with this slot empty.' : 'Nothing changes until you wear it.')); };
  const gives = () => { const names = { lethality: 'Lethality', moon: 'Moon Knight (at night)', crit_chance: 'Critical Chance', crit_dmg: 'Critical Damage', atk_speed: 'Attack Speed', vitality: 'Vitality', life_steal: 'Life Steal' }, b = Calc.breakdown(G, { [at]: i }, {});
    return [Object.entries(b).map(([k, s]) => { const f = s.from.filter(q => !['Race', 'Mastery', 'Achievement'].includes(q[0])), sum = f.reduce((t, q) => t + q[1], 0); return Math.abs(sum) > 0.04 && line(names[k], `${sum > 0 ? '+' : ''}${fmt(sum, 1)}%` + (f.length > 1 ? ` (${f.map(q => `${q[0].replace(/^.* ores$/, 'ores').toLowerCase()} ${fmt(q[1], 1)}`).join(', ')})` : '')); }),
      [['Damage reduction', def.reduction], ['Chance to block (Shield)', def.shield_chance], ['Blocked of that hit', def.shield], ['Dodge', def.phantom], ['Phase', def.void_phase], ['Parry', def.parry], ['Skill Damage', def.skill_dmg], ['Health taken away', def.neg_vitality], ['Chance to hit twice', i.rows?.find(r => r[0] === 'reverberation')?.[1]]].map(([t, v]) => v > 0 && line(t, fmt(v, 1) + '%'))]; };
  const set = Calc.ARMOR.includes(i.kind) && Calc.setName(i.name), bonus = set && ForgeEngine.ARMOR_SETS[set], mine = G.game._weapon_index.get(me.weapon?.name), acc = i.kind in Calc.ACCESSORIES && setOf(i.name), accSet = acc && D.accessories.sets.find(s => s.title === acc.set), pieces = l => l.filter(Boolean).length;
  const does = o => (Calc.ARMOR.includes(i.kind) ? D.ores[o].armor : i.kind === 'golem' ? [...D.ores[o].weapon, ...D.ores[o].armor] : D.ores[o].weapon);
  const level = n => power(i, alone(Object.assign({}, i, { enhance: n })));
  const roll = (v, low, high) => `${fmt(v, 1)}% · rolls ${low} to ${high}` + (high > low ? ` · ${fmt(Math.max(0, Math.min(100, 100 * (v - low) / (high - low))))}% of the way up` : ''), can = acc ? Calc.traits(G, i) : [];
  d.replaceChildren(h('div', { class: 'row', style: `--r:${i.id ? tint(i) : colour(x.rarity || acc?.rarity)};flex-wrap:nowrap` }, h('span', { class: 'framed large' }, pic(imageOf(i) || x.image, i.name), badge(i)),
      h('div', { class: 'grow' }, h('div', { class: 'iname', style: 'font-size:24px;line-height:1.2' }, i.name), h('div', { class: 'dim' }, [w ? w.type : x.category ? `${x.category} ${SLOT_NAMES[i.kind].toLowerCase()}` : kindName(i.kind) + (i.level ? `, level ${i.level}` : ''), w && named(w.classes), set && set + ' set', accSet && `${accSet.title} set, ${accSet.rarity}`, i.note].filter(Boolean).join(' · '))),
      i.id && !on && h('button', { onclick: () => { d.close(); setup.slots[i.kind === 'golem' ? ['golem1', 'golem2'].find(s => !itemIn(s)) || 'golem1' : at] = i.id; save(); render(); toast(`You wear it in ${setup.name} now.`); } }, 'Wear'), h('button', { class: 'go', onclick: () => { d.close(); edit(i.id ? i : newItem(i.kind, i.name)); } }, i.id ? on ? 'Edit' : 'Wear and edit' : 'Try it in the calculator'), h('button', { onclick: () => d.close() }, 'Close')),
    h('div', { class: 'scroll', tabindex: 0, role: 'group', 'aria-label': 'Everything about ' + i.name },
      filled && swap(),
      h('div', { class: 'cols c2' }, h('div', {},
        block('The piece itself', w && [line('Base damage', fmt(w.damage, 2)), line('Seconds a hit', fmt(w.interval, 2)), line('Damage a second, bare', fmt(w.damage / w.interval, 1)), line('Range', x.range)], Calc.ARMOR.includes(i.kind) && line('Base health', x.health),
          filled && gear && [line('Ore multiplier', '×' + fmt(Calc.multiplier(G, i.ores), 2), 'Multiplier'), line('Quality', fmt(i.quality) + '%', 'Quality'), line('Enhanced', '+' + (i.enhance || 0) + `, ${Calc.sockets(i)} of 3 sockets open`, 'Enhancing and sockets'), line(`${power(i, solo)[0]} now`, h('b', { class: 'gold' }, power(i, solo)[1]))],
          acc && [i.id && line('Enhanced', `+${i.enhance} of +${acc.maxUpgrade}`, 'Enhancing and sockets'), i.id && line(mainName(i), h('b', { class: 'gold' }, (i.main || 0) + '%')), !i.id && line(MAIN[i.kind].replace(' %', ''), `${Calc.mainAt(G, i.name, 0)} to ${Calc.mainAt(G, i.name, acc.maxUpgrade)}%`), (i.rows || []).map(r => { const t = can.find(q => q[0] === r[0]); return line(statName(r[0]), t ? roll(r[1], t[1], t[2]) : r[1] + unit(r[0])); })]),
        filled && block('Stats it gives', gives(), i.kind === 'golem' && h('p', { class: 'dim small' }, 'Its own hits are counted in "Damage a second" above.'))),
        h('div', {}, gear && x.lock && block('Forging it', line('Ores to be sure of the type', x.lock, 'Locking the type'), line('Fewest ores it can come from', x.min), line('Chance without molds', x.chance), line('Molds for exactly this one', x.molds), line('Price', x.price)),
        bonus && block(`${set} set`, line('Pieces in the set', `${bonus.slots.map(s => SLOT_NAMES[s].toLowerCase()).join(', ')}`), line('Bonus of the full set', [bonus.lethality && `+${fmt(100 * bonus.lethality, 1)}% Lethality`, bonus.atk_speed && `+${fmt(100 * bonus.atk_speed, 1)}% Attack Speed`].filter(Boolean).join(', ')), line('Only with', named([...bonus.types, ...bonus.classes.map(c => c + ' weapons')])),
          line('You wear', `${pieces(Calc.ARMOR.map(s => me[s] && Calc.setName(me[s].name) === set))} of ${bonus.pieces}`), mine && h('p', { class: 'small ' + (bonus.types.includes(mine.type) || mine.classes.some(c => bonus.classes.includes(c)) ? 'good' : 'dim') }, bonus.types.includes(mine.type) || mine.classes.some(c => bonus.classes.includes(c)) ? `Your ${mine.name} gets this bonus. Each piece counts for its part.` : `Your ${mine.name} does not get this bonus.`)),
        accSet && block(`${accSet.title} set`, line('With all four', accSet.bonuses.join(', ')), line('You wear', `${pieces(Object.keys(Calc.ACCESSORIES).map(s => me[s] && setOf(me[s].name).set === acc.set))} of ${accSet.pieces}`), can.length > 0 && !i.id && [h('div', { class: 'dim small', style: 'margin-top:8px' }, 'Traits it can have that count here'), can.map(t => line(statName(t[0]), `${t[1]} to ${t[2]}%`))]),
          gear && inRunes(i).length > 0 && block('Runes', sameRunes(i).map(([r, n]) => { const q = D.runes.find(z => z.name === r.name); return h('div', { class: 'row part' }, pic(q?.image, r.name), h('div', { class: 'grow' }, n > 1 && h('b', { class: 'gold' }, n + ' × '), h('b', {}, r.name), h('div', { class: 'small' }, [...r.main, ...r.rows].map(m => `${statName(m[0])} ${m[1]}${unit(m[0])}`).join(' · ')), q && h('div', { class: 'dim small' }, q.text))); })))),
      have.length > 0 && block(`Ores: ${fmt(total)} in the forge`, mixBar(i.ores), have.map(([n, c], k) => { const s = c / (total || 1), o = D.ores[n], own = store.ores[n] || 0, full = Calc.strength(s); return h('div', { class: 'row part' }, pic(o.image, n), h('div', { class: 'grow' }, h('div', { class: 'row between' }, h('span', {}, h('span', { class: 'legend', style: `background:${PARTS[k]}` }), h('b', { class: 'num' }, c + ' '), oreName(n)), h('span', { class: 'dim small num' }, `${fmt(100 * s, 1)}% of the mix · traits at ${fmt(100 * full)}% · ×${G.game._ore_index.get(n)?.multiplier} · `, h('span', { class: i.made || own >= c ? 'good' : 'bad' }, i.made ? 'forged' : `you have ${fmt(own)}`))),
        h('div', { class: 'small' }, does(n).length ? traitList(does(n)) : h('span', { class: 'dim' }, 'No traits here, only its multiplier.')), o.where && h('div', { class: 'dim small' }, 'From: ' + o.where))); }), h('p', { class: 'dim small' }, 'The numbers in the traits are those at 30% of the mix. An ore gives nothing below 10%, and nothing extra above 30%.')),
      (acc || gear && i.ores.length > 0) && block('At every enhance level', h('div', { class: 'levels' }, Array.from({ length: acc ? acc.maxUpgrade + 1 : 10 }, (_, n) => h('div', { class: n === +i.enhance ? 'now' : '' }, h('b', {}, '+' + n), h('span', { class: 'num' }, acc ? Calc.mainAt(G, i.name, n) + '%' : level(n)[1]), h('span', { class: 'dim small' }, n && n % 3 === 0 ? acc ? 'trait' : 'socket' : '')))), acc && h('p', { class: 'dim small' }, 'The main stat at each level. Traits grow by the same 10% a level, and a new one opens at +3, +6 and +9.')),
      i.id && h('div', { class: 'row between foot' }, h('span', { class: 'dim small' }, usedIn(i).length ? 'Worn in ' + usedIn(i).join(', ') : 'Not worn in a setup'), h('div', { class: 'row' }, h('button', { onclick: () => { d.close(); store.items.push(copyOf(i)); save(); render(); toast('There is a copy in All my gear.'); } }, 'Copy'),
        sure('Delete', () => { d.close(); store.items = store.items.filter(q => q !== i); store.setups.forEach(s => { for (const q in s.slots) if (s.slots[q] === i.id) delete s.slots[q]; }); save(); render(); }, 'Delete ' + i.name)))));
  d.setAttribute('aria-label', i.name); d.showModal();
}
const runesFor = kind => D.runes.filter(r => r.kind === (kind === 'weapon' ? 'Weapon Runes' : 'Armor Runes'));
function loadout(open, now) {   // what is worn, as pictures
  return h('div', { class: 'loadout' }, Calc.SLOTS.map(s => { const i = itemIn(s); return h('button', { class: 'gearslot' + (s === now ? ' now' : '') + (i ? '' : ' empty'), style: `--r:${tint(i)}`, 'aria-pressed': now && String(s === now), title: i && describe(i), onclick: () => open(s) },
    h('span', { class: 'framed' }, pic(i && imageOf(i), i ? i.name : '+'), i && badge(i)), h('span', { class: 'dim small' }, SLOT_NAMES[s]), h('span', { class: 'name iname' }, i ? i.name : 'Empty')); }));
}
function roll(name, value, low, high, set, mark = '%') {   // a slider over what the game can roll, and the exact number beside it
  const put = v => { set(v); save(); soon(); };
  const bar = h('input', { type: 'range', min: low, max: Math.max(high, value), step: 0.1, value, 'aria-label': name, oninput: e => { box.value = e.target.value; put(+e.target.value); } });
  const box = h('input', { type: 'number', min: 0, step: 0.1, value, 'aria-label': name + ', exact', oninput: e => { bar.value = e.target.value; put(Math.max(0, +e.target.value || 0)); } });
  return h('div', { class: 'roll' }, h('span', {}, name), bar, box, h('span', { class: 'dim' }, mark), h('span', { class: 'dim small num' }, `${low} to ${high}`));
}
/* The traits a piece can have, as buttons: at most three. rows is the list to change; gives the parts to show, and which rows they are. */
function traitRows(can, rows) { const seen = {}; return rows.filter(r => can.some(t => t[0] === r[0]) && !seen[r[0]] && (seen[r[0]] = 1)); }
function traitPicker(can, rows, again, most = 3) {
  const on = traitRows(can, rows);
  return [h('div', { class: 'row chips' }, can.map(([k, low, high]) => { const r = on.find(x => x[0] === k);
    return h('button', { class: 'chip' + (r ? ' on' : ''), 'aria-pressed': String(!!r), disabled: !r && on.length >= most, onclick: () => { if (r) rows.splice(rows.indexOf(r), 1); else rows.push([k, high]); again(); } }, statName(k)); })),
    on.map(r => { const t = can.find(x => x[0] === r[0]); return roll(statName(r[0]), r[1], t[1], t[2], v => { r[1] = v; }); })];
}
function runeBox(i, again) {   // three sockets
  const open = Calc.sockets(i), can = Calc.traits(G, i), list = i.runes ||= [];
  const choose = (n, r) => pick((r ? 'Change the rune' : 'Add a rune') + ' (tier 3)', runesFor(i.kind).map(x => ({ name: x.name, image: x.image, rarity: x.rarity, title: x.text, note: x.text.split(/[:.]/)[0] + (Calc.RUNES[x.name] ? '' : ' (not counted)') })), name => {
    while (list.length < n) list.push(null);
    list[n] = { name, main: Calc.bestRoll(name), rows: r ? r.rows : i.kind === 'weapon' ? [] : can.map(t => [t[0], t[2]]) };
    again();
  });
  return [h('h3', { style: 'margin-top:18px' }, 'Runes'), [0, 1, 2].map(n => {
    const r = list[n], shut = n >= open, x = r && D.runes.find(q => q.name === r.name);
    if (!r) return h('div', { class: 'socket' }, h('div', { class: 'row' }, h('span', { class: 'gem' }), shut ? h('span', { class: 'dim' }, `Opens at +${3 * n + 3}`) : h('button', { onclick: () => choose(n) }, 'Add a rune')));
    return h('div', { class: 'socket full' }, h('div', { class: 'row' }, pic(x?.image, r.name), h('b', { class: 'grow' }, r.name), h('button', { class: 'flat', onclick: () => choose(n, r) }, 'Change'), h('button', { class: 'flat', 'aria-label': 'Remove ' + r.name, onclick: () => { list[n] = null; again(); } }, '×')), x && h('p', { class: 'dim small' }, x.text),
      shut ? h('p', { class: 'bad small' }, `Not counted: this socket opens at +${3 * n + 3}.`) : [
        r.main.map(m => { const t = (Calc.RUNES[r.name] || []).find(q => q[0] === m[0]); return t && roll(statName(m[0]), m[1], t[1], t[2], v => { m[1] = v; }, unit(m[0])); }),
        !Calc.RUNES[r.name] && h('p', { class: 'dim small' }, 'What this rune does is not in the calculator: only its traits count.'),
        h('div', { class: 'dim small', style: 'margin:8px 0 6px' }, can.length > 1 ? 'Its traits, at most three. They start at the best roll: set what yours has.' : 'Its trait. The other ones an armor rune can have do nothing for damage or health.'), traitPicker(can, r.rows, again)]);
  })];
}
const levels = (i, most, put) => [h('h3', { style: 'margin-top:18px' }, 'Enhanced ', help('Enhancing and sockets')), h('div', { class: 'row' }, h('div', { class: 'seg' }, Array.from({ length: most + 1 }, (_, n) => h('button', { class: +i.enhance === n ? 'on' : '', style: 'padding:5px 9px', 'aria-label': 'Enhance +' + n, 'aria-pressed': String(+i.enhance === n), onclick: () => put(n) }, '+' + n))))];
function editor(i) {
  const extra = i.kind in Calc.ACCESSORIES, again = () => { save(); render(); };
  const share = k => { const t = i.ores.reduce((s, x) => s + x[1], 0), p = t ? 100 * i.ores[k][1] / t : 0; return t ? (i.ratio ? `${amounts(i)[k][1]} ores · ` : '') + fmt(p) + '%' + (p < 10 ? ' · no traits' : '') : ''; };
  const lock = Calc.lockCount(G, i.name, true), locks = () => { const n = Calc.oreCount(G, i); return !lock ? '' : n < lock ? `${fmt(n)} ores: which piece you get is a gamble. ${lock} lock the type.` : `${fmt(n)} ores: you are sure of the type (from ${lock} on).`; };
  const shares = () => { document.querySelectorAll('.share').forEach((e, k) => { e.textContent = share(k); }); $('#locks').textContent = locks(); document.querySelectorAll('.mix i').forEach((e, k) => { e.style.flexGrow = i.ores[k][1]; }); };
  const does = x => Calc.ARMOR.includes(i.kind) ? x.armor : x.weapon;
  const can = extra ? Calc.traits(G, i) : [], shown = traitRows(can, i.rows).slice(0, 3), others = i.rows.filter(r => !shown.includes(r));
  const kind = i.kind === 'weapon' ? G.game._weapon_index.get(i.name)?.type : kindName(i.kind);
  const also = store.setups.filter(x => x !== setup && Object.values(x.slots).includes(i.id)).map(x => x.name);
  return [h('div', { class: 'row', style: `margin-bottom:14px;--r:${tint(i)}` }, h('span', { class: 'framed large' }, pic(imageOf(i), i.name), badge(i)), h('div', { class: 'grow' }, h('div', { class: 'iname', style: 'font-size:20px' }, i.name), h('div', { class: 'dim small' }, kind), h('div', { class: 'row', style: 'margin-top:8px;gap:6px' },
      i.kind !== 'golem' && h('button', { class: 'flat', onclick: () => pick('Change to another piece with the same ores and stats', namesFor(i.kind), n => { i.name = n; delete i.total; if (extra) enhance(i, i.enhance); again(); }) }, 'Change'), slotButtons(), h('button', { class: 'flat', onclick: () => details(i) }, 'Details'), h('button', { class: 'flat', onclick: () => { delete setup.slots[slot]; again(); } }, 'Take off')))),
    also.length > 0 && h('div', { class: 'note row' }, h('span', { class: 'grow' }, `Also worn in ${also.join(', ')}: what you change here changes there too.`), h('button', { onclick: () => { const c = copyOf(i); store.items.push(c); setup.slots[slot] = c.id; again(); } }, 'Make it separate')),
    extra ? [levels(i, setOf(i.name).maxUpgrade, n => { enhance(i, n); again(); }),
      h('h3', { style: 'margin-top:18px' }, 'Main stat'), i.kind === 'belt' && h('div', { class: 'row chips' }, Calc.BELT.map(k => h('button', { class: 'chip' + ((i.stat || 'lethality') === k ? ' on' : ''), 'aria-pressed': String((i.stat || 'lethality') === k), onclick: () => { i.stat = k; again(); } }, statName(k)))),
      i.kind === 'earring' && h('div', { class: 'row chips' }, Object.keys(D.mastery).map(k => h('button', { class: 'chip' + (i.stat === k ? ' on' : ''), 'aria-pressed': String(i.stat === k), onclick: () => { i.stat = k; enhance(i, i.enhance); again(); } }, k))),
      h('div', { class: 'line' }, h('span', {}, mainName(i)), h('b', { class: 'num gold' }, (i.main || 0) + '%')), i.main > 0 && h('p', { class: 'dim small', style: 'margin:0' }, 'It has no roll: the level decides it.'), i.kind === 'earring' && (i.stat ? weaponType() && i.stat !== weaponType() && h('p', { class: 'bad small' }, `Not counted: it is for a ${i.stat} and you wear a ${weaponType()}.`) : h('p', { class: 'dim small' }, 'Pick the weapon type it says in the game: its main stat only works with that. Until then it ' + (i.main ? 'counts for any weapon.' : 'is not counted.'))),
      h('h3', { style: 'margin-top:18px' }, 'Traits'), h('p', { class: 'dim small', style: 'margin:0 0 8px' }, `The ones ${/^[aeiou]/i.test(kind) ? 'an' : 'a'} ${kind.toLowerCase()} can have that count for damage or health. One opens at +3, +6 and +9. The ranges are those at +${i.enhance || 0}; a new one starts at the best roll: set what yours has.`), traitPicker(can, i.rows, again, Math.floor(i.enhance / 3)),
      i.shut?.length > 0 && h('p', { class: 'dim small' }, `Not open at +${i.enhance}, so not counted: ${i.shut.map(r => statName(r[0])).join(', ')}. Back when you enhance it further.`)]
    : [h('div', { class: 'row between', style: 'margin-bottom:10px' }, h('h3', { style: 'margin:0' }, 'Ores ', help('Share of an ore')), seg('How you type the ores', [[true, 'Ratio'], [false, 'Amounts']], !!i.ratio, v => {
        if (v) { const n = i.ores.map(o => o[1]).filter(Boolean), by = n.reduce((a, b) => { while (b) [a, b] = [b, a % b]; return a; }, 0) || 1; if (n.length) i.total = n.reduce((a, b) => a + b, 0); i.ores = i.ores.map(o => [o[0], o[1] / by]); }
        else { i.ores = amounts(i).map(o => [...o]); delete i.total; }
        i.ratio = v; save(); })),
      i.ratio && h('div', { class: 'row', style: 'margin-bottom:4px' }, h('label', {}, 'Ores in total ', number(Calc.oreCount(G, i), v => { i.total = Math.floor(v) || undefined; shares(); }, { min: 0, step: 1 })), h('span', { class: 'dim small' }, 'Type the parts below, like 3 / 3 / 3 / 1.')),
      h('p', { class: 'dim small', id: 'locks', style: 'margin:0 0 8px' }, locks()), i.ores.length > 0 && mixBar(i.ores), i.ores.map((o, k) => { const x = D.ores[o[0]]; return h('div', { class: 'orerow' }, pic(x.image, o[0]), h('div', {}, h('span', { class: 'legend', style: `background:${PARTS[k]}` }), oreName(o[0]), h('div', { class: 'dim small' }, does(x).map(t => t.split(':')[0]).join(', ') || 'No traits here, only its multiplier')),
        number(o[1], v => { o[1] = Math.max(0, Math.floor(v)); shares(); }, { min: 0, step: 1, 'aria-label': (i.ratio ? 'Parts of ' : 'How many ') + o[0] }), h('span', { class: 'share dim num' }, share(k)), h('button', { class: 'flat', 'aria-label': 'Remove ' + o[0], onclick: () => { i.ores.splice(k, 1); again(); } }, '×')); }),
      i.ores.length < Calc.MAX_ORES && h('button', { onclick: () => pick('Add an ore', oreOptions(i.kind).filter(x => !i.ores.some(o => o[0] === x.name)), n => { i.ores.push([n, i.ratio ? Math.max(1, ...i.ores.map(o => o[1])) : 1]); again(); }) }, 'Add an ore'),
      i.ores.length > 0 && h('div', { style: 'margin-top:12px' }, madeTick(i)),
      i.ores.some(o => does(D.ores[o[0]]).length) && fold('traits', false, 'What these ores do (numbers at 30% of the mix)', i.ores.filter(o => does(D.ores[o[0]]).length).map(o => h('div', { class: 'small', style: 'margin-top:10px' }, h('div', { style: `color:${colour(D.ores[o[0]].rarity)};font-weight:600` }, o[0]), traitList(does(D.ores[o[0]]))))),
      i.kind === 'golem' ? h('p', {}, h('label', {}, 'Level ', number(i.level, v => { i.level = v; }, { min: 1 })), ' ', help('Golemite')) : [levels(i, 9, n => { i.enhance = n; again(); }), h('div', { class: 'row', style: 'margin-top:10px' },
        h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('label', {}, 'Quality % ', number(i.quality, v => { i.quality = Math.min(100, Math.max(0, v)); }, { min: 0, max: 100 })), help('Quality'))), runeBox(i, again)]],
    i.kind !== 'golem' && [others.length > 0 && [h('h3', { style: 'margin-top:18px' }, 'Other stats'), h('p', { class: 'dim small', style: 'margin:0 0 8px' }, extra ? 'Typed in by hand.' : inRunes(i).length ? 'Typed in by hand and counted on top of the runes above. Are these the same runes? Then remove them here.' : 'Typed in by hand. Are these your runes? Add the runes above, then remove these.')],
      others.map(r => h('div', { class: 'row', style: 'margin-bottom:7px' }, select(r[0], Calc.STATS, v => { r[0] = v; again(); }, { 'aria-label': 'Stat' }), number(r[1], v => { r[1] = v; }, { 'aria-label': 'How much' }), h('span', { class: 'dim' }, unit(r[0])), h('button', { class: 'flat', 'aria-label': 'Remove this stat', onclick: () => { i.rows.splice(i.rows.indexOf(r), 1); again(); } }, '×'))),
      h('button', { class: 'flat', style: 'margin-top:8px', onclick: () => { i.rows.push([extra ? Calc.STATS.find(s => !can.some(t => t[0] === s[0]))[0] : 'lethality', 0]); again(); } }, 'Add another stat by hand')],
    h('p', { style: 'margin-bottom:0' }, h('input', { value: i.note || '', placeholder: 'Note', 'aria-label': 'Note', style: 'width:100%', onchange: e => { i.note = e.target.value; save(); } }))];
}
let due = 0, later;
function soon() { due ||= requestAnimationFrame(() => { due = 0; results(true); }); }   // while typing or sliding: once a frame, and the slow part when it stops
function results(quick) {
  const box = $('#results');
  if (!box) return;
  $('#next')?.replaceChildren(nextUp()); $('#improve')?.replaceChildren(...improveCard());
  const r = Calc.evaluate(G, worn(), setup.o), d = r.defence, dmg = damageOf(r, worn(), setup.o);
  const parts = Object.entries(r).filter(([k, v]) => /_dps$/.test(k) && v > 0 && !['total_dps', 'min_dps', 'max_dps'].includes(k)).sort((a, b) => b[1] - a[1]);
  const line = (t, v, word) => h('div', { class: 'line' }, h('span', { class: 'dim' }, t, word && [' ', help(word)]), h('span', { class: 'num' }, v)), big = (t, v, cls, about) => h('div', {}, h('div', { class: 'dim small' }, t, about, ' ', help(t)), h('div', { class: 'big num ' + (cls || '') }, fmt(v)));
  $('#sum').replaceChildren(big('On a dummy', Calc.evaluate(G, worn(), Object.assign({}, setup.o, { dummy: true })).total_dps, '', ' (DPS)'), h('div', {}, h('div', { class: 'dim small' }, 'In combat (DPS) ', help('In combat')), h('div', { class: 'big num gold' }, fmt(r.total_dps)), h('div', { class: 'dim small' }, r.skills_dps > 0 ? 'with skills' : 'no skills', dmg.note && `, ${dmg.text}`)), big('Gear score', r.gear_score, '', ' (about)'), big('Health', r.hp, 'good'), big('EHP', r.ehp), big('Healing a second', r.heal_ps));
  const cards = [h('div', { class: 'card' }, h('h3', {}, 'Damage'), line('Damage on the weapon', fmt(r.forged_damage, 1)), line('Ore multiplier', '×' + fmt(r.avg_power, 2), 'Multiplier'), line('Hits a second', fmt(r.attack_rate, 2)),
    setup.o.with_skills && line('Skills counted', r.skills_used.join(', ') || 'none: casting costs more than it adds'),
    r.skills_dps > 0 && line('Time not swinging, for skills', fmt(100 * r.skills_busy) + '%'),
    r.marked && r.skills_dps > 0 && line(`Enemy takes +${fmt(r.marked[0])}% damage`, fmt(r.marked[1]) + '% of the time'),
    r.skill_dmg > 0 && line('Skill Damage' + (r.defence.patience && r.skills_dps > 0 ? ' (average)' : ''), '+' + fmt(r.skill_dmg) + '%'),
    parts.length > 1 && fold('from', false, 'Where it comes from', parts.map(([k, v]) => line(effect(k.slice(0, -4)), `${fmt(v)} · ${fmt(100 * v / r.total_dps)}%`)))),
  h('div', { class: 'card' }, h('h3', {}, 'Health'), line('Armor × Vitality', `${fmt(d.flat)} × ${fmt(1 + d.vitality / 100, 2)}` + (d.neg_vitality ? ` × ${fmt(1 - d.neg_vitality / 100, 2)}` : ''), 'Vitality'),
    d.reduction > 0 && line('Damage reduction', fmt(d.reduction, 1) + '%', 'Damage reduction'), d.shield_chance > 0 && line('Shield', `${fmt(d.shield_chance)}% chance to take ${fmt(d.shield)}% less`, 'Shield'), [['Dodge', d.phantom], ['Phase', d.void_phase], ['Parry', d.parry]].filter(x => x[1] > 0).map(([t, v]) => line(`${t}: no damage at all`, fmt(v) + '%'))),
  r.heal_ps > 0 && h('div', { class: 'card' }, h('h3', {}, 'Healing'), r.life_steal > 0 && [line('Life Steal', fmt(r.life_steal, 1) + '%', 'Life Steal'), line('Healed by a hit', fmt(r.heal_per_hit)), line('At most a hit (8% of health)', fmt(r.heal_limit)), line('From hits, a second', fmt(r.steal_ps))], d.regen > 0 && line('Regeneration a second', fmt(d.regen, 1)),
    line('Your whole health back in', fmt(r.hp / r.heal_ps, 1) + ' s'), r.life_steal > 0 && r.heal_per_hit >= r.heal_limit && h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'At the limit: more Life Steal does nothing, more health does.'))].filter(Boolean);
  const mine = Calc.rolls(G, worn()), rolled = f => { const x = Calc.atRolls(G, worn(), setup.o, f); return `${fmt(x.total_dps)} damage · ${fmt(x.ehp)} EHP`; };
  if (mine != null) cards.push(h('div', { class: 'card' }, h('h3', {}, 'With other accessory rolls'), line('The lowest', rolled(0)), line('In the middle', rolled(0.5)), line('The highest', rolled(1)), h('p', { class: 'dim small', style: 'margin-bottom:0' }, `The same traits. Yours are at ${fmt(100 * mine)}% of the way from the lowest to the highest.`)));
  clearTimeout(later);
  const rest = () => { if (!box.isConnected) return; const c = $('#sources'), made = h('div', { class: 'card', id: 'sources' }, sources(worn(), setup.o)); c ? c.replaceWith(made) : box.append(made); if ($('#compare')) { compare(r); simulate(); } $('#need')?.replaceChildren(...[needed(worn())].flat().filter(Boolean)); };
  if (setup.o.sim && $('#compare')) cards.unshift($('#sim') || h('div', { class: 'card', id: 'sim' }, h('p', { class: 'dim', style: 'margin:0' }, 'Playing the fight…')));
  if (quick && $('#sources')) { box.replaceChildren(...cards, $('#sources')); later = setTimeout(rest, 150); }
  else { box.replaceChildren(...cards); rest(); }
}
const effect = k => k.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
let simmer, simId = 0;
function simulate() {   // the same fight hit by hit, in the worker; only the newest answer is shown
  const id = ++simId;
  if (!setup.o.sim) return;
  const show = (...kids) => { if (id === simId) $('#sim')?.replaceChildren(h('h3', {}, 'Simulated fight ', help('Simulated fight')), ...kids.flat(9).filter(Boolean)); }, failed = text => show(h('p', { class: 'bad', style: 'margin:0' }, text));
  if (!simmer) { simmer = new Worker('/worker.js'); simmer.onerror = () => { simmer = null; failed('The simulation stopped with an error.'); }; }
  simmer.onmessage = e => {
    if (e.data.id !== simId) return;
    if (e.data.error) return failed(e.data.error);
    const s = e.data.done;
    if (!s) return show(h('p', { class: 'dim', style: 'margin:0' }, 'Put on a weapon with ores first.'));
    const line = (t, v) => h('div', { class: 'line' }, h('span', { class: 'dim' }, t), h('span', { class: 'num' }, v)), off = (a, b) => { const x = 100 * (a / b - 1); return (x > 0 ? '+' : '') + fmt(x, 1) + '%'; };
    show(h('div', { class: 'dim small' }, `Damage a second in ${fmt(s.secs)} seconds`), h('div', { class: 'big num gold' }, fmt(s.dps)),
      line('The calculator says', fmt(s.calc)), line('Difference', off(s.dps, s.calc)), line('8 of 10 fights are between', `${fmt(s.low)} and ${fmt(s.high)}`), line('Fights played', `${fmt(s.fights)} (±${fmt(s.error, 1)}%)`),
      fold('simwhy', true, 'Why they differ', h('ul', { class: 'small', style: 'margin:8px 0 0;padding-left:18px' }, [
        s.skills.length > 0 && 'Your skills are ready when the fight starts, so a short fight gets more out of them. The calculator counts a fight without an end.',
        s.skills.length > 0 && 'A skill waits for the swing you are in, or you wait a moment for the skill. The calculator leaves that out: up to about 4% less with slow weapons.',
        s.timed && 'Bonuses that come and go (Polar Shift, sigils, Constellation) are all or nothing here. What goes over a cap in that moment is lost; the calculator spreads them out evenly.',
        'Burns and effects with a cooldown go off by chance. One of them can be 10% off or more while the total hardly moves.',
        s.steady > 1 && `${fmt(s.steady)} of it is added as the calculator has it: Golemite hits and auras (the same every second), and what needs a dash or a hit on you (an average).`].filter(Boolean).map(t => h('li', { style: 'margin-bottom:5px' }, t)))),
      fold('simparts', false, 'Effect by effect', h('table', { class: 'small' }, h('tr', {}, ['', 'Calculator', 'Simulated', ''].map((t, i) => h('th', { class: i ? 'num' : '' }, t))),
        s.parts.map(([k, a, b]) => h('tr', {}, h('td', {}, effect(k)), h('td', { class: 'num' }, fmt(a)), h('td', { class: 'num' }, fmt(b)), h('td', { class: 'num dim' }, off(b, a)))))),
      h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'Which one to use: this for how a fight of that length goes, the calculator for comparing gear. The Optimizer always uses the calculator. Both follow the same rules, so if a rule is wrong, both are.'));
  };
  simmer.postMessage({ sim: id, data: D, items: worn(), o: setup.o, secs: setup.o.sim_secs });
}
function compare(r) {   // this setup beside another one, in the same fight
  const box = $('#compare'), others = store.setups.filter(s => s !== setup), head = h('h3', { style: 'margin:0' }, 'Compare with another setup');
  if (!others.length) { box.replaceChildren(head, h('p', { class: 'dim', style: 'margin-bottom:0' }, 'You have one setup. Press "Copy setup" above, change a piece in the copy ("Make it separate" first), and see here what it does.')); return; }
  const b = others.includes(ui.other) ? ui.other : others[0], same = Object.fromEntries(['with_skills', 'stars', 'skill_delay', 'macro', 'dash', 'night', 'hits_taken', 'damage_taken', 'hp_missing', 'allies', 'blocks'].map(k => [k, setup.o[k]]));
  const x = Calc.evaluate(G, worn(b), Object.assign({}, b.o, same)), pc = k => e => 100 * e[k], mine = worn(), theirs = worn(b);
  const rows = [['Damage a second', e => e.total_dps], ['Biggest hit', e => e.nuke], ['Gear score (about)', e => e.gear_score], ['Health', e => e.hp], ['EHP (effective HP)', e => e.ehp], ['Healing a second', e => e.heal_ps], ['Hits a second', e => e.attack_rate, 2], ['Lethality', pc('lethality'), 1, '%'], ['Critical Chance', pc('crit_chance'), 1, '%'],
    ['Critical Damage', pc('crit_dmg'), 1, '%'], ['Attack Speed', pc('atk_speed'), 1, '%'], ['Vitality', e => e.defence.vitality, 1, '%'], ['Damage reduction', e => e.defence.reduction, 1, '%'], ['Life Steal', e => e.life_steal, 1, '%'], ['Skill Damage', e => e.skill_dmg, 1, '%']];
  const text = i => i ? [h('b', {}, i.name), h('div', { class: 'dim small' }, describe(i))] : h('span', { class: 'dim' }, 'Nothing'), plain = i => i && JSON.stringify([i.name, i.ores, i.rows.map(r => r.slice(0, 2)), inRunes(i), i.quality, i.enhance, i.main, i.stat, i.level]);
  const gear = Calc.SLOTS.filter(s => plain(mine[s]) !== plain(theirs[s])), you = [['Race', 'race'], ['Achievement', 'achievement'], ['Weapon mastery', 'mastery']].filter(([, k]) => (setup.o[k] || '') !== (b.o[k] || ''));
  box.replaceChildren(h('div', { class: 'row', style: 'margin-bottom:10px' }, head, select(others.indexOf(b), others.map((s, i) => [i, s.name]), v => { ui.other = others[v]; results(); }, { 'aria-label': 'The other setup' })),
    h('table', {}, h('tr', {}, ['', setup.name, b.name, 'This one has'].map((t, i) => h('th', { class: i ? 'num' : '' }, t))), rows.map(([t, f, n = 0, u = '']) => { const p = f(r) || 0, q = f(x) || 0, d = p - q, more = u ? fmt(d, n) + u : q ? fmt(100 * (p / q - 1), 1) + '%' : fmt(d, n);
      return (p || q) && h('tr', {}, h('td', {}, t), h('td', { class: 'num' }, fmt(p, n) + u), h('td', { class: 'num dim' }, fmt(q, n) + u), h('td', { class: 'num ' + (/^-?0%?$/.test(more) ? 'dim' : d > 0 ? 'good' : 'bad') }, /^-?0%?$/.test(more) ? 'the same' : (d > 0 ? '+' : '') + more)); }).filter(Boolean)),
    h('h3', { style: 'margin-top:18px' }, 'What is different'), gear.length + you.length ? h('table', {}, h('tr', {}, ['', setup.name, b.name].map((t, i) => h('th', { style: i ? 'width:43%' : '' }, t))), gear.map(s => h('tr', {}, h('td', { class: 'dim' }, SLOT_NAMES[s]), h('td', {}, text(mine[s])), h('td', {}, text(theirs[s])))), you.map(([t, k]) => h('tr', {}, h('td', { class: 'dim' }, t), h('td', {}, String(setup.o[k] || 'None')), h('td', {}, String(b.o[k] || 'None'))))) : h('p', { class: 'dim' }, 'Nothing: they wear the same.'),
    h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'Both are in the same fight: skills, night and what happens to you come from the setup you have open.'));
}
function sources(items, o) {   // each stat against its cap, and what gives it
  const b = Calc.breakdown(G, items, o), names = { lethality: 'Lethality', moon: 'Moon Knight (at night, on top of Lethality)', crit_chance: 'Critical Chance', crit_dmg: 'Critical Damage', atk_speed: 'Attack Speed', vitality: 'Vitality', life_steal: 'Life Steal' };
  return [h('h3', {}, 'Where your stats come from ', help('Cap')), Object.entries(b).filter(([k, s]) => !['moon', 'life_steal'].includes(k) || s.total > 0).map(([k, s]) => { const top = Math.max(s.cap || 0, s.from.reduce((t, f) => t + Math.max(0, f[1]), 0), 1), over = s.cap && s.total > s.cap + 0.05;
    return h('div', { class: 'stat' }, h('div', { class: 'row between' }, h('span', {}, names[k]), h('span', { class: 'num' }, fmt(over ? s.cap : s.total, 1) + '%', s.cap && h('span', { class: 'dim' }, ` of at most ${fmt(s.cap, 1)}%`))), h('div', { class: 'bar' }, s.from.filter(f => f[1] > 0).map(f => h('i', { style: `width:${100 * f[1] / top}%;background:${PARTS[ORDER.indexOf(f[0])]}` }))),
      s.from.length > 0 && h('div', { class: 'small dim' }, s.from.map((f, n) => [n ? ' · ' : '', h('span', { class: 'legend', style: `background:${PARTS[ORDER.indexOf(f[0])]}` }), `${f[0]} ${fmt(f[1], 1)}`])), over && h('div', { class: 'small bad' }, `${fmt(s.total - s.cap, 1)}% goes to waste over the cap`)); })];
}
const ORDER = ['Weapon ores', 'Helmet ores', 'Chestplate ores', 'Leggings ores', 'Armor set', 'Runes', 'Accessories', 'Golemites', 'Race', 'Achievement', 'Mastery'];

/* A search goes on while you are on another page, and every page is made new when you open it: how far it is stays in ui (0 to 1), not in the button */
function searching(button, at, idle) {
  if (button) { button.disabled = at != null; button.textContent = at == null ? idle : `Searching… ${fmt(100 * at)}%`; }
  return button;
}
const mixAt = it => it && ui.mixing?.id === it.id ? ui.mixing.at : null;
function setMix(m) { ui.mixing = m; searching($('#optgo'), mixAt(itemIn(slot)), 'Find the best mix'); }
let worker;
async function optimise(it) {
  const count = Math.floor(+$('#optcount').value);
  if (!(count >= 3 && count <= 200)) throw new Error('Use 3 to 200 ores.');
  if (ui.owned && !Object.keys(store.ores).length) throw new Error('Fill in the ores you have first (Gear, My ores).');
  worker?.terminate();
  worker = new Worker('/worker.js');
  const where = slot, objective = ui.objective;
  setMix({ id: it.id, at: 0 });
  ui.found = null;
  worker.onerror = () => { setMix(null); toast('The optimizer stopped with an error.'); };
  worker.onmessage = e => {
    if (e.data.progress) { setMix({ id: it.id, at: e.data.progress }); return; }
    setMix(null);
    if (e.data.error) toast(e.data.error);
    ui.found = { slot: where, objective, list: e.data.done || [], id: it.id };
    if (page === 'opt') render();
  };
  worker.postMessage({ data: D, items: worn(), o: setup.o, want: { slot: where, count, objective, min_ehp: +$('#minhp').value || 0, allowed: oreOptions('').map(o => o.name), have: ui.owned ? store.ores : null } });
}
const leastHp = () => ui.build.hp ?? (['dps', 'skills', 'nuke'].includes(ui.build.goal) ? 30000 : 0);   // (what damage builds in the Discord have at least)
let builders = [];
function stopBuild() { builders.forEach(w => w.terminate()); builders = []; ui.building = null; }
async function findBuild() {   // the same search from several random starts, then a second round that combines what they found
  stopBuild();
  const b = ui.build, mine = b.mine && Object.keys(store.ores).length > 0, lanes = Math.max(1, Math.min(b.deep ? 6 : 3, (navigator.hardwareConcurrency || 2) - 1)), starts = b.deep ? 24 : 3, jobs = starts + (b.deep ? 2 : 1) * lanes, at = Array(jobs).fill(0);
  const o = Object.assign({}, setup.o, b.race ? {} : { race: '', achievement: '' }, { with_skills: b.goal !== 'dps' });
  const want = { goal: b.goal, objective: b.goal === 'skills' ? 'dps' : b.goal, min_ehp: leastHp(), weapon: b.weapon, races: store.races || [], enhance: b.enhance, keep: b.keep, traits: rerolls() === 'mine' ? Calc.rolls(G, worn()) : rerolls(), allowed: oreOptions('').map(x => x.name), have: mine ? store.ores : null };
  const now = Calc.evaluate(G, worn(), Object.assign({}, setup.o, { with_skills: o.with_skills })), before = itemIn('weapon')?.ores.length ? now : null, home = setup;
  const stop = text => { stopBuild(); if (page === 'opt') render(); toast(text); };
  let next = 0, end = starts, got = [], best = null;
  const work = w => { if (next < end) { w.job = next++; w.postMessage({ data: D, items: worn(), o, want: Object.assign({ seed: 1 + 4 * w.job, from: w.job < starts ? null : best }, want), build: true }); } };
  builders = Array.from({ length: lanes }, () => {
    const w = new Worker('/worker.js');
    w.onerror = () => stop('The optimizer stopped with an error.');
    w.onmessage = e => {
      if (e.data.progress) { at[w.job] = Math.min(1, e.data.progress); ui.building = at.reduce((x, y) => x + y) / jobs; searching($('#buildgo'), ui.building); return; }
      if (e.data.error) return stop(e.data.error);
      at[w.job] = 1; got.push(e.data.done);
      if (got.length < (end > starts ? lanes : starts)) return work(w);
      const r = Calc.mergeBuilds(got.concat(best || []));
      if (!r) return stop('These are too few ores to forge anything: the smallest weapon needs 3.');
      if (end < jobs) { best = got.concat(best ? r : []).filter(Boolean); got = []; end += lanes; return builders.forEach(work); }
      stopBuild();
      ui.best = { r, want, before, setup: home };
      if (page === 'opt') { render(); $('#best').scrollIntoView({ block: 'start' }); } else toast('The best build is ready: see Optimizer.');
    };
    return w;
  });
  builders.forEach(work);
  ui.building = 0;
  render();
}
/* How far someone goes with rerolling: [name, what it means]. The kinds are Calc.LUCK's, and 'mine' is the average of the worn accessories */
const REROLLS = {
  mine: ['Like mine', () => `Three useful traits on each new accessory, with rolls as good as yours are on average: ${fmt(100 * Calc.rolls(G, worn()))}% of the way from the lowest to the highest.`],
  few: ['Few', () => 'Two useful traits on each new accessory, with rolls in the middle. The third can be anything.'],
  some: ['Some', () => 'Three useful traits on each new accessory, with rolls in the middle between the lowest and the highest.'],
  many: ['Many', () => 'Three useful traits, with rolls at 75% of the way to the highest: about the best of 3 tries for every single trait.'],
  limit: ['The limit (almost impossible)', () => 'Three useful traits, all with the highest roll there is. Only to see how far it could go: nobody gets this by rerolling.'] };
const rerolls = () => { const k = ui.build.traits, own = Calc.rolls(G, worn()) != null; return k && (k !== 'mine' || own) ? k : own ? 'mine' : 'some'; };
const rerollSelect = () => select(rerolls(), Object.keys(REROLLS).filter(k => k !== 'mine' || Calc.rolls(G, worn()) != null).map(k => [k, REROLLS[k][0]]), v => { ui.build.traits = v; render(); });
const rollOf = () => rerolls() === 'mine' ? Calc.rolls(G, worn()) : Calc.LUCK[rerolls()][1];
const oreRow = o => h('div', { class: 'row' }, o.slice().sort((x, y) => y[1] - x[1]).map(x => h('span', { class: 'row', style: 'gap:5px' }, pic(D.ores[x[0]].image, x[0]), `${x[1]} ${x[0]}`)));
const statName = k => Calc.STATS.find(s => s[0] === k)[1];
function wearBuild(r, from) {   // as a new setup, so nothing you had changes
  const n = store.setups.length;
  store.setups.push(Object.assign(JSON.parse(JSON.stringify(from)), { name: `Build ${n + 1}: ${r.items.weapon.name}` }));
  store.current = n; setup = store.setups[n]; setup.o = Object.assign({}, setup.o, r.o);
  for (const s of Calc.SLOTS) {
    const i = r.items[s];
    if (!i) { delete setup.slots[s]; continue; }
    if (i.id) continue;   // (kept from the setup)
    const c = Object.assign(newItem(kindOf(s), i.name), JSON.parse(JSON.stringify(i)), { ratio: false, note: 'from the optimizer' });
    if (GEAR.includes(s)) { const name = s === 'weapon' ? 'Drain Edge' : 'Ward Patch'; c.rows = []; c.runes = r.runes.map(l => ({ name, main: Calc.bestRoll(name), rows: s === 'weapon' ? l.map(x => x.slice()) : [['vitality', 10]] })); }
    if (s === 'earring') c.stat = G.game._weapon_index.get(r.items.weapon.name)?.type;   // (the search assumes the right one)
    setup.slots[s] = c.id;
  }
  save(); go('calc');
}
function best() {
  return ui.best && ui.best.setup === setup ? buildCard(ui.best) : null;
}
/* The Ranking page's best builds: worked out by tools/make_builds.js, their numbers by the calculator as it is now */
/* "My settings": the same lists, worked out in the app for how you play. store.rankSet: what is filled in, store.ranks: {goal: {set, list}}, the last answer for each goal */
const RANK_SET = { dash: true, parry: 3, stars: true, with_skills: true, night: true, hit: 2, damage_taken: 0, hp_missing: 0, allies: 0, skill_delay: 0, mastery: 100, cooldown: 5, enhance: 9, min_ehp: 0, traits: 'limit', ores: '', race: '' };
const RANK_ORES = { '': ['All ores', []], noinv: ['Without Invertite', ['Invertite']], late: ['Without Invertite, Aidaite, Ewalkerite', ['Invertite', 'Aidaite', 'Ewalkerite']] };
function rankOptions(s) {
  const least = v => Math.max(0, +v || 0), every = v => least(v) && 1 / v, level = Math.min(5, least(s.cooldown));
  return { dash: s.dash, macro: false, blocks: every(s.parry), stars: s.stars, with_skills: s.with_skills, night: s.night, hits_taken: every(s.hit), damage_taken: least(s.damage_taken), hp_missing: Math.min(99, least(s.hp_missing)), allies: least(s.allies),
    skill_delay: Math.min(5, least(s.skill_delay)), mastery: Math.min(100, least(s.mastery)), cooldowns: [level, level, level], race: s.race, achievement: '' };
}
const rankText = s => [s.dash ? 'dashing' : 'no dashing', +s.parry ? `a parry every ${s.parry} s` : 'no parries', s.stars ? 'constellations' : 'no constellations', s.with_skills ? 'skills' : 'no skills', !s.night && 'by day', +s.hit ? `hit every ${s.hit} s` : 'never hit', +s.damage_taken && `${fmt(+s.damage_taken)} damage a hit`,
  +s.hp_missing && `${s.hp_missing}% health missing`, +s.allies && `${s.allies} allies near`, +s.skill_delay && `skills ${s.skill_delay} s late`, `mastery ${s.mastery}`, `Cooldown upgrades ${s.cooldown}`, `+${s.enhance}`, +s.min_ehp && `at least ${fmt(+s.min_ehp)} EHP`, `accessory rolls: ${REROLLS[s.traits][0].toLowerCase()}`, RANK_ORES[s.ores][0].replace(/^./, c => c.toLowerCase()), s.race].filter(Boolean).join(', ');
let rankers = [];
function stopRank() { rankers.forEach(w => w.terminate()); rankers = []; ui.rankJob = null; }
async function rankSearch() {   // each type: a search of its own, then one that also starts from the ready-made builds
  stopRank();
  const goal = ui.rankGoal, set = Object.assign({}, store.rankSet), o = rankOptions(set), allowed = oreOptions('').map(x => x.name).filter(n => !RANK_ORES[set.ores][1].includes(n)), todo = BUILDS.gs.map(r => r.type), total = 2 * todo.length, list = [], lucky = Calc.LUCK[set.traits][0];
  const want = { objective: RANK_GOALS.find(g => g[0] === goal)[2], min_ehp: Math.max(0, +set.min_ehp || 0), allowed, traits: set.traits, enhance: set.enhance }, job = ui.rankJob = { at: {} };
  const ready = type => Object.values(BUILDS).flat().filter(r => r.type === type && Object.values(r.state.mix).flat().every(m => allowed.includes(m[0]))).map(({ state: x }) => ({ others: [], state: Object.assign({}, x, { race: set.race || x.race, runes: x.runes.slice(0, Math.floor(set.enhance / 3)), subs: Object.fromEntries(Object.entries(x.subs).map(([k, l]) => [k, l.slice(0, lucky)])) }) }));
  const run = (type, seed, from) => new Promise((good, bad) => {   // (a new worker each time: one keeps over 100 MB of every search it has done)
    const w = new Worker('/worker.js');
    rankers.push(w);
    w.onerror = () => bad(new Error('The search stopped with an error.'));
    w.onmessage = e => {
      job.at[type + seed] = Math.min(1, e.data.progress || 1);
      job.done = Object.values(job.at).reduce((x, y) => x + y) / total;
      if ($('#rankgo')) $('#rankgo').textContent = rankLabel();
      if (e.data.progress) return;
      w.terminate(); rankers = rankers.filter(x => x !== w);
      if (e.data.error) bad(new Error(e.data.error)); else good(e.data.done);
    };
    w.postMessage({ data: D, items: {}, o, want: Object.assign({ weapon: type, seed, from }, want), build: true });
  });
  render();
  try {
    await Promise.all(Array.from({ length: Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1)) }, async () => {
      for (let type; (type = todo.shift());) {
        const first = await run(type, 1), second = await run(type, 2, [first, ...ready(type)]);
        const r = [first, second].flatMap(x => [x, ...x.others]).filter(x => x.type === type).sort((x, y) => y.value - x.value)[0];   // ("Great Sword" is a type and also a Colossal Sword's name: that search gives both)
        list.push({ type, items: r.items, o: r.o, runes: r.runes, idle: r.idle });
      }
    }));
  } catch (e) { if (ui.rankJob === job) { stopRank(); render(); } throw e; }
  ui.rankJob = null; ui.rankOpen = '';
  store.ranks = Object.assign({}, store.ranks, { [goal]: { set, list } }); save();
  if (page === 'rank') render(); else toast('Your best builds are ready: see Ranking.');
}
const rankLabel = () => ui.rankJob ? `Searching… ${fmt(100 * (ui.rankJob.done || 0))}%` : 'Work out the best builds';
function rankForm() {
  const s = store.rankSet = Object.assign({}, RANK_SET, store.rankSet), n = (k, name, hint, attrs) => field(name, number(s[k], v => { s[k] = v; }, Object.assign({ min: 0 }, attrs)), hint), t = (k, name, hint) => tick(name, s[k], v => { s[k] = v; save(); }, hint), pick = (k, name, options, hint, whole) => field(name, select(s[k], options, v => { s[k] = whole ? +v : v; save(); }), hint);
  return h('div', { class: 'card' }, h('h3', {}, 'How you play'), h('div', { class: 'fields' },
      t('dash', 'You dash', 'A dash before each skill for full Voidstrider, and your race\'s dash moves.'), n('parry', 'A block or parry every … seconds', 'For full Shogun and Wendigo. 0: never.'), t('stars', 'Count constellations', 'Aidaite in armor, on average.'), t('with_skills', 'Count skills', 'Your two best skills, whenever they are ready.'), n('skill_delay', 'Delay before you press a skill (s)', null, { max: 5, step: 0.1 }), t('night', 'At night', 'Moon Knight and other night bonuses count.')),
    h('h3', { style: 'margin-top:18px' }, 'Combat'), h('div', { class: 'fields' }, n('hit', 'You are hit every … seconds', 'Bizzarite and others only work when you are hit. 0: never.'), n('damage_taken', 'Damage of one hit on you'), n('hp_missing', 'Health you are missing, %', null, { max: 99 }), n('allies', 'Allies near you')),
    h('h3', { style: 'margin-top:18px' }, 'The build'), h('div', { class: 'fields' }, pick('ores', 'Ores', Object.entries(RANK_ORES).map(([k, x]) => [k, x[0]])), pick('race', 'Race', [['', 'The best one'], ...D.races.filter(x => ['Relic', 'Mythical'].includes(x.rarity)).map(x => x.name)]), pick('traits', 'Accessory rerolls', Object.keys(Calc.LUCK).map(k => [k, REROLLS[k][0]])),
      pick('enhance', 'Enhanced', Array.from({ length: 10 }, (_, k) => [k, '+' + k]), null, true), n('min_ehp', 'EHP at least', null, { step: 1000 }), n('mastery', 'Weapon mastery', null, { max: 100 }), n('cooldown', 'Cooldown upgrades of your skills', '0 to 5.', { max: 5 })),
    h('div', { class: 'row', style: 'margin-top:18px' }, h('button', { class: 'go', id: 'rankgo', disabled: !!ui.rankJob, onclick: act(rankSearch) }, rankLabel()), ui.rankJob ? h('button', { onclick: () => { stopRank(); render(); } }, 'Stop') : h('button', { class: 'flat', onclick: () => { store.rankSet = null; save(); render(); } }, 'Back to the normal settings'),
      h('span', { class: 'dim small' }, 'For all 12 weapon types. Takes one to three minutes; you can use the other pages meanwhile.')));
}
/* How good the accessory rolls are: [name, end of the list's name in builds.json, the kind of Calc.LUCK, what it means]. Each has builds of its own, for other traits and ores win with lower rolls */
const RANK_ROLLS = { avg: ['Middle', '_avg', 'some', 'Halfway between the lowest and the highest roll: the average of what you get.'], high: ['High', '_high', 'many', '75% of the way to the highest: about the best of 3 tries for every trait.'], max: ['Max', '', 'limit', 'Every trait at its highest, which almost nobody gets.'] };
const rollOption = n => RANK_ROLLS[ui.rankRolls][n];
const rollsSeg = () => [h('span', { class: 'dim' }, 'Accessory rolls'), seg('Accessory rolls', Object.entries(RANK_ROLLS).map(([k, x]) => [k, x[0]]), ui.rankRolls, k => { ui.rankRolls = k; ui.rankOpen = ''; })];
const rollsText = () => rollOption(3);
const starsText = r => { const x = Calc.starRange(G, r.items, r.o); return x && h('div', { class: 'dim small', style: 'white-space:nowrap', title: 'From the worst constellation to the best' }, `${fmt(x[0])} – ${fmt(x[1])}`); };
const starsTick = () => tick('Count constellations', ui.rankStars, v => { ui.rankStars = v; render(); });
const sameBuild = name => { const b = Calc.rankingBuild(name); return Object.assign(b, { items: Calc.itemsAt(G, b.items, Calc.LUCK[rollOption(2)][1]) }); };
const RANK_GOALS = [['dps', 'Damage', 'dps', 'total_dps'], ['nuke', 'Biggest hit', 'nuke', 'nuke'], ['balance', 'Balanced', 'balance', 'balance'], ['tank', 'Tank', 'ehp', 'ehp'], ['gs', 'Gear score', 'gs', 'gear_score']];
function bestBuilds() {
  const [goal, name, objective, key] = RANK_GOALS.find(g => g[0] === ui.rankGoal), own = ui.rankOwn, saved = own && store.ranks?.[goal], two = !own && (goal === 'dps' || goal === 'balance'), play = two && ui.rankPlay === 'play', ores = !own && goal === 'dps' && ui.rankOres;
  const list = own ? saved?.list || [] : BUILDS[goal === 'dps' ? ui.rankPlay + (ores ? '_' + ores : '') + rollOption(1) : goal + (play ? '_play' : '') + rollOption(1)], pick = (k, v) => { ui[k] = v; ui.rankOpen = ''; };
  const rows = list.map(r => { const o = own ? r.o : Object.assign({ dash: true, damage_taken: 0, hp_missing: 0, allies: 0 }, r.o, { stars: ui.rankStars, skill_delay: setup.o.skill_delay }); return { r: Object.assign({ left: [], others: [] }, r, { o }), e: Calc.evaluate(G, r.items, o) }; }).sort((a, b) => b.e[key] - a.e[key]);
  const open = rows.find(x => x.r.type === ui.rankOpen), armor = r => { const n = Calc.ARMOR.map(s => r.items[s].name); return Calc.fullSet(n) || [...new Set(n.map(Calc.setName))].join(' + '); };
  const about = { dps: own ? 'The most damage a second.' : play ? 'You play yourself: a dash before each skill, your race\'s moves, and a parry every 3 seconds.' : 'You stand still and hit, as with a macro: no dashes, parries or movement.', nuke: 'The strongest skill, charged up, as an average between crit and no crit. Full Shogun has its 3 parries, Wendigo its dash and an enemy under half health.',
    balance: 'Damage and EHP count the same. ' + (own ? '' : play ? 'You dash before each skill and parry every 3 seconds.' : 'You stand still and hit, as with a macro.'), tank: 'The highest EHP. The weapon matters little here.', gs: 'The number on your profile.' }[goal];
  return [h('div', { class: 'card' }, !own && h('div', { class: 'row', style: 'margin-bottom:12px' }, rollsSeg(), starsTick(), h('span', { class: 'dim small' }, rollsText())), h('div', { class: 'row' }, seg('Best at what', RANK_GOALS.map(g => g.slice(0, 2)), ui.rankGoal, k => pick('rankGoal', k)), seg('Whose settings', [[false, 'Ready-made'], [true, 'My settings']], own, k => pick('rankOwn', k)), two && seg('How you play', [['macro', 'Macroing'], ['play', 'Playing']], ui.rankPlay, k => pick('rankPlay', k)),
      !own && goal === 'dps' && seg('Which ores', Object.entries(RANK_ORES).map(([k, x]) => [k, x[0]]), ui.rankOres, k => pick('rankOres', k))), h('p', { class: 'dim', style: 'margin-bottom:0' }, about)),
    own && rankForm(), saved && h('p', { class: 'dim small' }, 'These were worked out with: ' + rankText(saved.set) + '.'),
    rows.length > 0 && h('div', { class: 'card' }, h('div', { style: 'overflow-x:auto', tabindex: 0, role: 'group', 'aria-label': 'Best builds' }, h('table', {}, h('tr', {}, ['', '', 'Weapon', goal === 'dps' ? 'In combat (DPS)' : name, '', goal !== 'dps' && 'In combat (DPS)', goal !== 'tank' && 'EHP', 'Race and armor', 'Skills', ''].filter(t => t !== false).map(t => h('th', {}, t))),
      rows.map(({ r, e }, i) => h('tr', {}, h('td', { class: 'dim num' }, i + 1), h('td', { style: 'width:50px' }, pic(D.weapons[r.items.weapon.name].image, r.items.weapon.name)), h('td', {}, h('b', {}, r.items.weapon.name), h('div', { class: 'dim small' }, r.type)),
        h('td', { class: 'num' }, h('b', {}, fmt(e[key])), goal === 'dps' && starsText(r)), h('td', { style: 'width:14%' }, h('div', { class: 'bar' }, h('i', { style: `width:${100 * e[key] / rows[0].e[key]}%` }))), goal !== 'dps' && h('td', { class: 'num' }, fmt(e.total_dps), starsText(r)), goal !== 'tank' && h('td', { class: 'num' }, fmt(e.ehp)),
        h('td', { class: 'small' }, r.o.race, h('div', { class: 'dim' }, armor(r))), h('td', { class: 'small dim' }, e.skills_used.join(', ') || '–'), h('td', {}, h('button', { style: 'white-space:nowrap', 'aria-expanded': String(open?.r === r), onclick: () => { ui.rankOpen = open?.r === r ? '' : r.type; render(); if (ui.rankOpen) $('#rankbuild').scrollIntoView({ block: 'start' }); } }, open?.r === r ? 'Hide' : 'Show build'))))))),
    open && h('div', { id: 'rankbuild' }, buildCard({ r: open.r, want: { objective, goal: objective, traits: own ? saved.set.traits : rollOption(2), min_ehp: own ? +saved.set.min_ehp || 0 : 0 } })),
    h('p', { class: 'dim small' }, (own ? 'The accessories are Eclipse ones, weapon and armor have quality 100% and the best rune rolls.' : 'Everything at +9, quality 100% and the best rune rolls, four Eclipse accessories, mastery and skill upgrades at their highest. You are counted as being hit every 2 seconds, which Bizzarite needs.') + ' Each is the best of many searches, but not provably the best, so close ones can swap places.' + (own ? '' : ' Your skill delay counts as set in the Calculator.') + ((own ? saved?.set.stars : ui.rankStars) ? ' The two small numbers are the damage with the worst and the best constellation, the big one is the average.' : ''))];
}
function buildCard({ r, want, before }) {
  const e = Calc.evaluate(G, r.items, r.o), dmg = damageOf(e, r.items, r.o), set = Calc.fullSet(Calc.ARMOR.map(s => r.items[s]?.name));
  const goal = { balance: 'balance', dps: 'total_dps', nuke: 'nuke', gs: 'gear_score', ehp: 'ehp' }[want.objective];
  const figure = (k, name, title) => h('div', { class: 'figure' }, h('div', { class: 'dim small' }, name, title && [' ', help(name, title)]), h('div', { class: 'big num' + (k === goal ? ' gold' : '') }, k === 'total_dps' ? dmg.text : fmt(e[k])), k === 'total_dps' && dmg.note && h('div', { class: 'dim small' }, dmg.note), before && before[k] > 0 && h('div', { class: 'small num ' + (e[k] >= before[k] ? 'good' : 'bad') }, `${e[k] >= before[k] ? '+' : ''}${fmt(100 * (e[k] / before[k] - 1))}% against this setup`));
  const about = s => { const i = r.items[s], x = s === 'weapon' ? D.weapons[i.name] : D.armor.find(a => a.name === i.name), n = i.ores.reduce((t, m) => t + m[1], 0), type = s === 'weapon' ? G.game._weapon_index.get(i.name).type : `${x.category} ${SLOT_NAMES[s].toLowerCase()}`;
    return n < x.lock ? `${n} ores of 1 each: a gamble on the type (${x.lock} would lock it)` : `${n} ores lock the type (${type}), then ${x.molds ? x.molds + ' molds' : 'molds'} for this one`; };
  const shogun = ['balance', 'dps'].includes(want.objective) && set !== 'Shogun' && !(r.o.blocks > 0) && !r.o.macro;
  return h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('h3', { style: 'margin:0' }, `Best build found: ${GOALS.find(g => g[0] === want.goal)[1].replace(/^(?!Max DPS)./, c => c.toLowerCase())}${want.have ? ', from your ores' : ''}`), h('button', { class: 'go', onclick: () => wearBuild(r, setup) }, 'Open as a new setup')),
    e.ehp < want.min_ehp * 0.995 && h('p', { class: 'bad' }, `It can't reach ${fmt(want.min_ehp)} EHP with these choices: this is the closest.`),
    r.left.length > 0 && h('p', { class: 'bad' }, `Not enough ores for: ${r.left.map(s => SLOT_NAMES[s].toLowerCase()).join(', ')}.`),
    h('div', { class: 'figures', style: 'grid-template-columns:repeat(auto-fit,minmax(165px,1fr))' }, figure('total_dps', e.skills_used.length ? `In combat (DPS), with ${e.skills_used.join(' and ')}` : r.o.with_skills ? 'In combat (DPS)' : 'In combat (DPS), no skills'), figure('nuke', 'Biggest hit', 'The strongest skill your mastery has opened, with Ewalkerite charged up and full Shogun\'s bonus, as an average between crit and no crit'), figure('hp', 'Health'), figure('ehp', 'EHP', WORDS.EHP), figure('heal_ps', 'Healing a second', WORDS['Healing a second']), figure('gear_score', 'Gear score (about)', WORDS['Gear score'])),
    h('table', {}, h('tr', {}, ['Forge this', 'Ores', 'Multiplier', 'Runes'].map((x, i) => h('th', { class: i === 2 ? 'num' : '' }, x))),
      GEAR.filter(s => r.items[s]).map(s => { const i = r.items[s]; return h('tr', {}, h('td', {}, h('div', { class: 'row', style: 'flex-wrap:nowrap' }, pic(imageOf(Object.assign({ kind: s }, i)), i.name), h('div', {}, h('b', {}, i.name), i.enhance ? ` +${i.enhance}` : '', h('div', { class: 'dim small' }, about(s))))), h('td', {}, oreRow(i.ores)), h('td', { class: 'num' }, '×' + fmt(Calc.multiplier(G, i.ores), 2)),
        h('td', { class: 'small' }, s === 'weapon' ? r.runes.map((l, k) => h('div', {}, `${k + 1}. ` + l.map(([n, v], j) => r.idle?.[k]?.[j] ? `any trait (${statName(n)} is at its cap)` : `${statName(n)} ${v}%`).join(', '))) : r.runes.length > 0 && `${r.runes.length} × Ward Patch, Vitality 10%`)); })),
    h('p', { class: 'dim small' }, 'Quality 100% and the best roll of every rune line. The weapon gets Drain Edge, armor gets Ward Patch, whose blocked damage adds up to 80% with that of the ores, while only the highest block chance counts. Bismuth, Ewalkerite and Fichilliumorite do not lower the multiplier, and their effects are whole from 10%.'),
    h('div', { class: 'cols c2', style: 'margin-top:14px' }, h('div', {},
      h('h3', {}, 'Accessories and Golemites'), Object.keys(Calc.ACCESSORIES).filter(s => r.items[s]).map(s => { const i = r.items[s]; return h('div', { class: 'row', style: 'margin-bottom:7px;flex-wrap:nowrap' }, pic(imageOf(Object.assign({ kind: s }, i)), i.name), h('div', {}, i.name, i.id && h('span', { class: 'dim' }, ' (yours)'), h('div', { class: 'dim small' }, `${s === 'belt' ? statName(i.stat || 'lethality') : MAIN[s].replace(' %', '')} ${i.main}% · ` + i.rows.map(([k, v]) => `${statName(k)} ${v}%`).join(', ')))); }),
      ['golem1', 'golem2'].filter(s => r.items[s]).map(s => h('div', { style: 'margin-bottom:7px' }, h('div', { class: 'dim small' }, `${SLOT_NAMES[s]}, level ${r.items[s].level}`), oreRow(r.items[s].ores))),
      h('p', { class: 'dim small' }, 'New accessories are counted at +9 with ' + (want.traits === 'few' ? 'two' : 'three') + ` useful traits, each at ${fmt(100 * (typeof want.traits === 'number' ? want.traits : Calc.LUCK[want.traits][1]))}% of the way from its lowest to its highest roll ("Accessory rerolls" above).`),
      h('h3', {}, 'Race and achievement'), h('div', { class: 'row' }, pic((D.races.find(x => x.name === r.o.race) || {}).image, r.o.race), `${r.o.race || 'No race'} · ${r.o.achievement || 'no achievement'}`, set && h('span', { class: 'gold' }, `Full ${set} set`)),
      want.races?.length > 1 && want.races.includes(r.o.race) && h('p', { class: 'dim small' }, 'The same build with your other races: ' + want.races.filter(n => n !== r.o.race).map(n => { const x = Calc.evaluate(G, r.items, Object.assign({}, r.o, { race: n })); return `${n} ${fmt(x.total_dps)} damage a second, ${fmt(x.ehp)} EHP`; }).join('; ') + '.'),
      shogun && h('p', { class: 'dim small' }, 'Full Shogun\'s bonus (150% on the next hit after 3 blocks or parries) is not counted now. If you block a lot, fill in "Blocks or parries a second" above and search again.')),
      h('div', {}, sources(r.items, r.o))),
    needed(r.items),
    r.others.length > 0 && fold('others', false, 'With another weapon type (about)', h('table', {}, h('tr', {}, ['Weapon', 'Damage a second', 'Biggest hit', 'Health', 'EHP', ''].map((x, i) => h('th', { class: i ? 'num' : '' }, x))),
      r.others.map(x => h('tr', {}, h('td', {}, h('span', { class: 'row', style: 'gap:7px' }, pic(D.weapons[x.items.weapon.name].image, x.items.weapon.name), h('span', {}, x.items.weapon.name, h('div', { class: 'dim small' }, x.type)))), [x.dps, x.nuke, x.hp, x.ehp].map(v => h('td', { class: 'num' }, fmt(v))), h('td', { class: 'num' }, h('button', { onclick: act(async () => { ui.build.weapon = x.type; render(); await findBuild(); }) }, 'Work this one out')))))),
    h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'Found by trying about a hundred thousand builds: a very good one, not provably the best. Only ores you can get in World 4 are used.'));
}
let planner;
function nextUp() {   // what to upgrade first, worked out again when the build or the goal changed
  const goal = ui.build.goal, items = worn(), head = h('div', { class: 'row between' }, h('h3', {}, 'What should I upgrade next?'), h('div', { class: 'row' },
    h('label', {}, 'Best for ', select(goal, GOALS.map(g => [g[0], g[1]]), v => { ui.build.goal = v; ui.build.hp = null; render(); })), h('label', { title: REROLLS[rerolls()][1]() }, 'Accessory rerolls ', rerollSelect())));
  if (!items.weapon?.ores.length) return h('div', { class: 'card' }, head, h('p', { class: 'dim', style: 'margin-bottom:0' }, 'Put a weapon with its ores in this setup first (Calculator).'));
  const o = Object.assign({}, setup.o, { with_skills: goal !== 'dps' }), roll = rollOf(), on = Object.values(setup.slots), own = store.items.filter(i => !on.includes(i.id) && (i.made || i.note !== 'from the optimizer') && (i.ores.length || i.kind in Calc.ACCESSORIES)), key = JSON.stringify([items, o, goal, roll, own]);
  if (ui.next?.key !== key) {
    ui.next = { key };
    planner?.terminate();
    planner = new Worker('/worker.js');
    const done = x => { if (ui.next.key !== key) return; Object.assign(ui.next, x); $('#next')?.replaceChildren(nextUp()); };
    planner.onerror = () => done({ failed: true });
    planner.onmessage = e => done(e.data.error ? { failed: true } : { list: e.data.done });
    planner.postMessage({ data: D, items, o, want: { objective: goal === 'skills' ? 'dps' : goal, allowed: oreOptions('').map(x => x.name), roll, own }, upgrades: true });
  }
  const { list, failed } = ui.next, main = { dps: 'dps', skills: 'dps', ehp: 'ehp', gs: 'gs' }[goal], cell = (v, on) => h('td', { class: 'num ' + (Math.abs(v) < 0.05 ? 'dim' : v > 0 ? 'good' : 'bad') }, on ? h('b', {}, change(v)) : change(v)), change = v => Math.abs(v) < 0.05 ? '–' : (v > 0 ? '+' : '') + fmt(v, 1) + '%';
  if (failed || !list || !list.length) return h('div', { class: 'card' }, head, h('p', { class: 'dim', style: 'margin-bottom:0' }, failed ? 'This could not be worked out.' : list ? 'No single change makes this build better at this goal.' : 'Trying every single change…'));
  const first = {}, kindOfTip = x => !x.slot ? 'you' : x.slot === 'weapon' ? x.slot : Calc.ARMOR.includes(x.slot) ? 'armor' : x.slot in Calc.ACCESSORIES ? 'accessories' : 'golem';
  const mine = list.filter(x => !x.other), others = list.filter(x => x.other);   // (better versions of what you wear come first: a different piece is another plan)
  for (const x of mine) first[kindOfTip(x)] ||= x;   // (sorted: the best of each kind)
  const top = Object.values(first), rest = mine.filter(x => !top.includes(x));
  const other = !main, row = x => h('tr', {}, h('td', {}, h('div', { class: 'row', style: 'flex-wrap:nowrap' }, x.slot && pic(imageOf(Object.assign({ kind: kindOf(x.slot) }, x.item)), x.item.name), h('div', {}, h('b', {}, x.slot ? x.slot.startsWith('golem') ? SLOT_NAMES[x.slot] : x.item.name : 'You'), h('div', { class: 'dim small' }, x.text)))),
    other && cell(x.gain, true), cell(x.dps, main === 'dps'), cell(x.ehp, main === 'ehp'), cell(x.gs, main === 'gs'), h('td', { class: 'num' }, h('button', { onclick: () => {
      if (x.o) Object.assign(setup.o, { achievement: x.o.achievement, mastery: x.o.mastery });
      else if (store.items.some(i => i.id === x.item.id && !on.includes(i.id))) setup.slots[x.slot] = x.item.id;   // (one of yours: that one, not a copy)
      else { const c = Object.assign({ quality: 100, enhance: 0 }, copyOf(x.item, { made: false, note: 'tried from the upgrade list' })); store.items.push(c); setup.slots[x.slot] = c.id; }
      save(); render(); } }, 'Try it')));
  const table = l => h('table', {}, h('tr', {}, ['Upgrade', other && GOALS.find(g => g[0] === goal)[1], 'Damage', 'EHP', 'Gear score', ''].filter(t => t !== false).map((t, i) => h('th', { class: i ? 'num' : '' }, t))), l.map(row));
  return h('div', { class: 'card' }, head, h('p', { class: 'dim small' }, 'What you wear now, made better: the best single change of each kind, the biggest gain first. The gains don\'t add up exactly.'), top.length > 0 && table(top),
    rest.length > 0 && fold('smaller', false, `${rest.length} more for what you wear`, table(rest)), others.length > 0 && fold('otherpiece', false, `A different piece instead (${others.length})`, table(others)),
    h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'New ores mean forging the piece again: it is counted at the enhance level, quality and runes you have now. Rolls are the best ones possible. "Try it" puts a copy in this setup and keeps the piece you had.'));
}
/* The few swaps that help most together, for what is worn now */
let improver;
function improveCard() {
  const items = worn(), goal = ui.build.goal, o = Object.assign({}, setup.o, { with_skills: goal !== 'dps' });
  if (!items.weapon?.ores.length) return [];
  const now = Calc.evaluate(G, items, o), roll = rollOf(), key = JSON.stringify([items, o, goal, roll]), mine = ui.improve?.key === key ? ui.improve : null, field = Calc.OBJECTIVES[goal === 'skills' ? 'dps' : goal];
  const redo = () => $('#improve')?.replaceChildren(...improveCard()), least = h('input', { type: 'number', min: 0, step: 1000, value: ui.leastEhp ?? Math.floor(now.ehp / 1000) * 1000, onchange: e => { ui.leastEhp = e.target.value === '' ? null : Math.max(0, +e.target.value || 0); ui.improve = null; improver?.terminate(); redo(); } });
  const trying = j => `Trying swaps… ${fmt(100 * (j.at || 0))}%`, run = () => {
    const job = ui.improve = { key, busy: true }, done = x => { if (ui.improve !== job) return; Object.assign(job, { busy: false }, x); redo(); };
    improver?.terminate(); improver = new Worker('/worker.js');
    improver.onerror = () => done({ failed: true }); improver.onmessage = e => e.data.progress ? (job.at = e.data.progress, $('#swaps')?.disabled && ($('#swaps').textContent = trying(job))) : done(e.data.error ? { failed: true } : { list: e.data.done });
    improver.postMessage({ data: D, items, o, want: { objective: goal === 'skills' ? 'dps' : goal, allowed: oreOptions('').map(x => x.name), roll, min_ehp: +least.value || 0 }, improve: true });
    redo();
  };
  const wear = () => {
    const n = JSON.parse(JSON.stringify(setup)); n.name = (setup.name + ' improved').slice(0, 60);
    const last = {}; mine.list.forEach(x => { if (x.item) last[x.slot] = x.item; else Object.assign(n.o, { achievement: x.o.achievement }); });
    for (const [s, i] of Object.entries(last)) { const c = copyOf(i, { made: JSON.stringify(i.ores) === JSON.stringify(items[s].ores) && i.made, note: 'improved' }); store.items.push(c); n.slots[s] = c.id; }
    store.setups.push(n); store.current = store.setups.length - 1; setup = store.setups[store.current]; save(); go('calc');
  };
  const pc = (a, b) => (a >= b ? '+' : '') + fmt(100 * (a / b - 1), 1) + '%', end = mine?.list?.length ? mine.list[mine.list.length - 1] : null, other = !['total_dps', 'ehp'].includes(field);
  return [h('div', { class: 'card' }, h('div', { class: 'row between' }, h('h3', {}, 'Improve this build'), h('div', { class: 'row' }, h('label', {}, 'Best for ', select(goal, GOALS.map(g => [g[0], g[1]]), v => { ui.build.goal = v; ui.build.hp = null; render(); })), h('label', {}, 'EHP at least ', least), h('button', { class: 'go', id: 'swaps', disabled: mine?.busy, onclick: run }, mine?.busy ? trying(mine) : 'Find the best swaps'))),
    h('p', { class: 'dim small' }, 'A few other choices of ores, accessory traits and achievement that help most together, at the same enhance levels and with the "Accessory rerolls" below. No new pieces. Takes about 15 seconds.'),
    mine?.failed && h('p', { class: 'bad', style: 'margin-bottom:0' }, 'This could not be worked out.'), mine?.list && !end && h('p', { class: 'good', style: 'margin-bottom:0' }, 'Nothing to swap: no other choice makes this build better at this goal.'),
    end && [h('table', {}, h('tr', {}, ['Swap', 'Gain', 'Damage after it', 'EHP after it'].map((t, i) => h('th', { class: i ? 'num' : '' }, t))), mine.list.map((x, i) => h('tr', {}, h('td', {}, h('b', {}, `${i + 1}. ${x.slot ? x.slot.startsWith('golem') ? SLOT_NAMES[x.slot] : x.item.name : 'You'}`), h('div', { class: 'dim small' }, x.text)), h('td', { class: 'num ' + (x.free || x.gain >= 0 ? 'good' : 'bad') }, x.free ? field === 'ehp' ? 'free damage' : 'free EHP' : (x.gain >= 0 ? '+' : '') + fmt(x.gain, 1) + '%'), h('td', { class: 'num' }, fmt(x.dps)), h('td', { class: 'num' }, fmt(x.ehp))))),
      h('div', { class: 'row between', style: 'margin-top:12px' }, h('span', {}, 'All together: damage ', h('b', { class: end.dps >= now.total_dps * 0.999 ? 'good' : 'bad' }, pc(end.dps, now.total_dps)), ', EHP ', h('b', { class: end.ehp >= now.ehp * 0.999 ? 'good' : 'bad' }, pc(end.ehp, now.ehp)), other && ' (the gains above are for the goal you chose)', mine.list.some(x => x.gain < 0) && '. One that loses makes room for another'), h('button', { onclick: wear }, 'Open as a new setup'))])];
}
async function compareArmor() {
  if (!Calc.ARMOR.some(s => itemIn(s) && itemIn(s).ores.length)) throw new Error('Put ores in one of your armor pieces first.');
  worker?.terminate();
  worker = new Worker('/worker.js');
  setMix(null);
  const where = slot, objective = ui.objective;
  toast('Comparing every combination of armor…');
  worker.onerror = () => toast('The optimizer stopped with an error.');
  worker.onmessage = e => { if (e.data.error) return toast(e.data.error); ui.found = { slot: where, id: itemIn(where)?.id, objective, armors: e.data.done }; if (page === 'opt') render(); };
  worker.postMessage({ data: D, items: worn(), o: setup.o, want: { objective }, armors: true });
}
function wearArmor(names) {   // copies of what is worn, as other pieces
  const some = Calc.ARMOR.map(itemIn).find(i => i && i.ores.length);
  Calc.ARMOR.forEach((s, k) => {
    const i = itemIn(s);
    if (i && i.name === names[k] && i.ores.length) return;
    const from = i && i.ores.length ? i : { ores: some.ores, rows: i ? i.rows : [], runes: i ? i.runes : [], quality: some.quality, enhance: some.enhance, ratio: some.ratio };
    const c = copyOf(from, { kind: s, name: names[k], made: false, note: 'from the optimizer' });
    if (c.ratio) delete c.total;   // (another piece takes another number of ores)
    store.items.push(c); setup.slots[s] = c.id;
  });
  save(); go('calc');
}
function found(it) {
  const f = ui.found;
  if (!f || !it || f.id !== it.id || f.slot !== slot) return null;
  if (f.races) return h('div', { class: 'card' }, h('table', {}, h('tr', {}, ['Race', 'Damage a second', 'Health', 'EHP', ''].map((x, i) => h('th', { class: i ? 'num' : '' }, x))), f.races.map(r => h('tr', {}, h('td', { title: D.races.find(x => x.name === r.name).traits.join('\n') }, h('span', { class: 'row', style: 'gap:5px' }, pic(D.races.find(x => x.name === r.name).image, r.name), r.name, r.partial && h('span', { class: 'dim small' }, '(partly)'))),
    [r.dps, r.hp, r.ehp].map(v => h('td', { class: 'num' }, fmt(v))), h('td', { class: 'num' }, r.name === setup.o.race ? 'yours' : h('button', { onclick: () => { setup.o.race = r.name; save(); go('calc'); } }, 'Try it'))))), h('p', { class: 'dim small' }, 'Your setup as it is, with each race. "Partly": a newer race, of which only the bonuses that always work are counted, not the ones that trigger. A race that puts you over a cap can still win with other ores: "Find the best build" tries that.'));
  if (f.weapons) return h('div', { class: 'card' }, h('table', {}, h('tr', {}, ['Weapon', 'Damage a second', 'Biggest hit', 'EHP', ''].map((x, i) => h('th', { class: i ? 'num' : '' }, x))), f.weapons.map((w, n) => h('tr', {}, h('td', {}, h('span', { class: 'row', style: 'gap:7px;flex-wrap:nowrap' }, h('span', { class: 'num dim' }, n + 1 + '.'), pic(D.weapons[w.name].image, w.name), h('span', {}, w.name, h('div', { class: 'dim small' }, w.type)))),
    [w.dps, w.nuke, w.ehp].map(v => h('td', { class: 'num' }, fmt(v))), h('td', { class: 'num' }, w.name === it.name ? 'yours' : h('button', { onclick: () => { const c = copyOf(it, { name: w.name, ratio: true, made: false, note: 'from the optimizer' }); delete c.total; store.items.push(c); setup.slots.weapon = c.id; save(); go('calc'); } }, 'Try it'))))),
    h('p', { class: 'dim small' }, `Each with the mix of ores, runes and enhance level of your ${it.name}, the same mastery, ${itemIn('earring')?.stat ? 'an earring for that weapon type, ' : ''}and ${setup.o.with_skills ? 'its own skills' : 'no skills'}. Another mix can suit another weapon better: "Find the best build" looks for that.`));
  if (f.armors) return h('div', { class: 'card' }, h('table', {}, h('tr', {}, ['Armor', 'Full set', 'Damage a second', 'Health', 'EHP', ''].map((x, i) => h('th', { class: i > 1 ? 'num' : '' }, x))), f.armors.map(a => h('tr', {}, h('td', {}, h('div', { class: 'row' }, a.names.map(n => h('span', { class: 'row', style: 'gap:5px' }, pic((D.armor.find(x => x.name === n) || {}).image, n), n)))), h('td', { class: 'gold' }, Calc.fullSet(a.names) || '–'),
    [a.dps, a.hp, a.ehp].map(v => h('td', { class: 'num' }, fmt(v))), h('td', { class: 'num' }, h('button', { onclick: () => wearArmor(a.names) }, 'Try it'))))), h('p', { class: 'dim small' }, 'Each piece keeps the ores, quality and enhance level of what you wear in that slot. Each piece counts for its part of the set bonus. A full set also has its special effect, which is not in these numbers.'));
  if (!f.list.length) return h('div', { class: 'card' }, 'You do not have enough ores for this many: at most four kinds go into one piece.');
  const field = { dps: 'total_dps', nuke: 'nuke', hp: 'hp', ehp: 'ehp', balance: 'balance', gs: 'gear_score' }[f.objective], now = Calc.evaluate(G, worn(), setup.o), t = i => { const r = Calc.evaluate(G, Object.assign(worn(), { [slot]: Object.assign({}, it, { ores: i.ores }) }), setup.o); return [r.total_dps, r.forged_damage, r.hp, r.ehp]; };
  return h('div', { class: 'card' }, h('table', {}, h('tr', {}, ['Ores', 'Better than now', 'Damage a second', 'One hit', 'Health', 'EHP', ''].map((x, i) => h('th', { class: i ? 'num' : '' }, x))),
    f.list.map(i => h('tr', {}, h('td', {}, h('div', { class: 'row' }, i.ores.slice().sort((a, b) => b[1] - a[1]).map(o => h('span', { class: 'row', style: 'gap:5px', title: (slot === 'weapon' ? D.ores[o[0]].weapon : D.ores[o[0]].armor).join('\n') }, pic(D.ores[o[0]].image, o[0]), `${o[1]} ${o[0]}`)))),
      h('td', { class: 'num ' + (i.value > now[field] ? 'good' : 'dim') }, it.ores.length && now[field] ? (i.value >= now[field] ? '+' : '') + fmt(100 * (i.value / now[field] - 1), 1) + '%' : '–'), t(i).map(v => h('td', { class: 'num' }, fmt(v))),
      h('td', { class: 'num' }, h('button', { onclick: () => { const c = copyOf(it, { ores: i.ores, ratio: false, made: false, note: 'from the optimizer' }); store.items.push(c); setup.slots[slot] = c.id; save(); go('calc'); } }, 'Try it'))))),
    h('p', { class: 'dim small' }, '"Try it" puts a copy in your setup and keeps the piece you had. Traits that do nothing for damage or health (luck, speed) are not counted. Only ores you can get in World 4 are used.'));
}

/* ---- loot */
const time = t => new Date(t.replace(' ', 'T')).getTime(), span = s => s.length > 1 ? (time(s[s.length - 1].t) - time(s[0].t)) / 36e5 : 0;
const when = t => new Date(t.replace(' ', 'T')).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
const mmss = s => s == null ? '–' : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
function split(l) { const out = []; l.forEach((r, i) => { if (!i || time(r.t) - time(l[i - 1].t) > 45 * 6e4) out.push([]); out[out.length - 1].push(r); }); return out.reverse(); }
function total(l) { const m = {}; l.forEach(r => r.items.forEach(([n, a]) => { const x = m[n] ||= { n: 0, times: 0, unsure: 0 }; x.times++; x.n += a || 1; if (a == null) x.unsure++; })); return m; }
function tiles(m, of) {
  const order = Object.keys(RARITY), list = Object.entries(m).sort((a, b) => order.indexOf(String(thing(b[0]).rarity).toLowerCase()) - order.indexOf(String(thing(a[0]).rarity).toLowerCase()) || b[1].n - a[1].n);
  return list.length ? h('div', { class: 'tiles' }, list.map(([n, x]) => h('div', { class: 'tile', style: `--r:${colour(thing(n).rarity)}` }, pic(thing(n).image, n), h('b', { class: 'num' }, x.unsure < x.times ? `×${fmt(x.n)}${x.unsure ? '+' : ''}` : of > 1 ? `${x.times} ${x.times === 1 ? 'raid' : 'raids'}` : '×?'), h('span', { class: 'iname', style: `color:${colour(thing(n).rarity)}` }, n), of > 1 && h('div', { class: 'dim' }, fmt(100 * x.times / of) + '%')))) : h('p', { class: 'dim' }, 'No items read.');
}
/* The stash as the macro last read it. "My ores" follow it, unless you filled those in yourself and didn't ask for it. */
function takeStash() {
  const s = lootData?.stash;
  if (s) store.follow ??= !Object.keys(store.ores).length;
  if (!s || !store.follow || s.t === store.stashAt) return;
  store.ores = Object.fromEntries(s.items.filter(([n]) => D.ores[n]).map(([n, c]) => [n, c ?? store.ores[n] ?? 1]));   // (null: the number could not be read)
  store.stashAt = store.lootAt = s.t; save();
}
const followTick = () => tick('Keep My ores the same as my stash', !!store.follow, v => { store.follow = v; if (v) store.stashAt = ''; takeStash(); save(); render(); }, `Read ${when(lootData.stash.t)}. Each new reading replaces the numbers, also those you changed by hand. Ores in the Vault are not in the stash.`);
function stashPage() {
  const s = lootData?.stash, read = h('button', { class: 'go', disabled: !!live.job, onclick: act(async () => { await start('tool', 'Read my inventory'); toast('Click into Roblox: the macro opens your inventory and scrolls through it.'); render(); }) }, live.label === 'Read my inventory' && live.job ? 'Reading…' : 'Read it now');
  const how = h('p', { class: 'dim small', style: 'margin-bottom:0' }, 'It also reads it by itself after each sale through the inventory (raids, or mining with the sell-anywhere gamepass), at most every 15 minutes. Settings has a switch for that. It takes about 15 seconds and never clicks an item.');
  if (!lootData) return h('p', { class: 'dim' }, 'Reading…');
  if (!s) return h('div', { class: 'card' }, h('p', { style: 'margin-top:0' }, 'Nothing read yet. Stand still in the game, with no other macro running, and press the button.'), read, how);
  const unsure = s.items.filter(i => i[1] == null).length, of = test => tiles(total([{ items: s.items.filter(i => test(i[0])) }]), 1), group = (title, test) => s.items.some(i => test(i[0])) && h('div', { class: 'card' }, h('h3', {}, title), of(test));
  const ore = n => !!D.ores[n], rune = n => D.runes.some(r => n.startsWith(r.name)), useful = n => !ore(n) && !rune(n) && /Shard|Mold|Stone|Enhancer|Raid Ticket/.test(n), rest = n => !ore(n) && !rune(n) && !useful(n);
  return [h('div', { class: 'card' }, h('div', { class: 'row between', style: 'margin-bottom:12px' }, h('b', {}, 'Read ' + when(s.t)), read), lootData.problem && h('p', { class: 'bad' }, lootData.problem),
    unsure > 0 && h('p', {}, `The number of ${unsure} ${unsure === 1 ? 'item' : 'items'} could not be read: ×?.`), followTick(), how), group('Ores', ore), group('Runes', rune), group('Shards, molds and stones', useful), s.items.some(i => rest(i[0])) && h('div', { class: 'card' }, fold('stashrest', false, 'Everything else: essences, potions, totems...', of(rest)))];
}
let lootBusy = false;
async function loadLoot() {
  if (lootBusy) return;
  lootBusy = true;
  try { const l = await api('loot'), changed = !lootData || l.stash?.t !== lootData.stash?.t || l.raids.length !== lootData.raids.length || l.eclipse.length !== lootData.eclipse.length || JSON.stringify(l.raids.slice(-1)) !== JSON.stringify(lootData.raids.slice(-1)); lootData = l; takeStash(); if (changed && ['loot', 'home', 'gear'].includes(page)) render(); }
  catch (e) { toast(e.message); lootData ||= { raids: [], eclipse: [] }; } finally { lootBusy = false; }
}

/* ---- stats */
const mean = l => l.length ? l.reduce((a, b) => a + b, 0) / l.length : null, sumOf = l => l.reduce((a, b) => a + b, 0);
const hm = min => min >= 60 ? `${Math.floor(min / 60)} h ${Math.round(min % 60)} min` : `${Math.round(min)} min`;
const dayOf = t => t.slice(0, 10), dayName = d => new Date(d + 'T12:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
async function loadStats() {
  try { ui.stats = await api('stats'); if (page === 'stats' && lootData) render(); else today(); } catch (e) { toast(e.message); }
}
function since0(days) {   // the first day of the last so many days, as in the logs ('' = everything)
  if (!days) return '';
  const d = new Date(); d.setDate(d.getDate() - days + 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
const figure = (name, value, note, cls) => h('div', { class: 'figure' }, h('div', { class: 'dim small' }, name), h('div', { class: 'num value ' + (cls || '') }, value), h('div', { class: 'dim small' }, note || ''));
function tip(e, text) { const t = $('#tip'), r = e.currentTarget.getBoundingClientRect(); t.textContent = text; const half = t.offsetWidth / 2 + 8, up = r.top - t.offsetHeight - 6; t.style.left = Math.max(half, Math.min(innerWidth - half, r.left + r.width / 2)) + 'px'; t.style.top = (up < 4 ? r.bottom + 6 : up) + 'px'; t.classList.add('show'); }
addEventListener('keydown', e => { if (e.key === 'Escape') noTip(); }); addEventListener('scroll', () => noTip(), true);
const hover = text => ({ tabindex: 0, 'aria-label': text, onpointerenter: e => tip(e, text), onfocus: e => { const on = e.currentTarget; requestAnimationFrame(() => { if (document.activeElement === on) tip({ currentTarget: on }, text); }); }, onpointerleave: noTip, onblur: noTip });
function noTip() { $('#tip').classList.remove('show'); }
/* Columns: list = [[label, value, what it says when pointed at]] */
function columns(title, list, show) {
  const top = Math.max(...list.map(x => x[1] || 0), 1), most = list.findIndex(x => x[1] === top), every = Math.ceil(list.length / 9);
  return h('div', { class: 'card' }, h('h3', {}, title), h('div', { class: 'chart' }, list.map(([l, v, t], i) => h('div', Object.assign({ class: 'col', role: 'img' }, hover(t)),
    h('i', { style: `height:${v ? Math.max(2, 100 * v / top) : 0}%` }, i === most || i === list.length - 1 ? h('span', { class: 'small num' }, show(v)) : ''), h('span', { class: 'dim small lab' }, (list.length - 1 - i) % every ? '' : l)))));
}
function bars(title, list, show) {
  const top = Math.max(...list.map(x => x[1] || 0), 1);
  return h('div', { class: 'card' }, h('h3', {}, title), list.map(([l, v, t]) => h('div', Object.assign({ class: 'hbar', role: 'img' }, hover(t || `${l}: ${show(v)}`)), h('span', { class: 'dim' }, l), h('div', {}, h('i', { style: `width:${100 * (v || 0) / top}%` })), h('span', { class: 'num' }, show(v)))));
}
const byDay = (l, key) => Object.entries(l.reduce((m, x) => { (m[dayOf(x[key])] ||= []).push(x); return m; }, {})).sort((a, b) => a[0] < b[0] ? -1 : 1).slice(-30);
const table2 = (heads, rows) => h('table', {}, h('tr', {}, heads.map((t, i) => h('th', { class: i ? 'num' : '' }, t))), rows.map(r => h('tr', {}, r.map((v, i) => h('td', { class: i ? 'num' : '' }, v)))));

function raidStats(s) {
  const from = since0(ui.range), l = s.raids.filter(r => r.time >= from), won = l.filter(r => r.result === 'won'), loot = lootData.raids.filter(r => r.t >= from);
  if (!l.length) return h('div', { class: 'card' }, h('p', { class: 'dim' }, s.raids.length ? 'No raids in this time.' : 'No raids yet.'));
  const secs = (k, q = won) => q.map(r => +r[k]).filter(x => x > 0), avg = k => mean(secs(k)), gold = sumOf(loot.map(r => r.gold || 0)), hours = sumOf(split(loot).map(span)), bosses = s.bosses.filter(b => b[0] >= from), revives = s.revives.filter(t => t >= from).length;
  let run = 0, best = 0; l.forEach(r => { run = r.result === 'won' ? run + 1 : 0; best = Math.max(best, run); });
  const order = Object.keys(RARITY), rare = Object.fromEntries(Object.entries(total(loot)).filter(([n]) => order.indexOf(String(thing(n).rarity).toLowerCase()) >= order.indexOf('mythic')));
  const times = loot.filter(r => r.won && r.secs).map(r => r.secs), fast = times.length ? Math.min(...times) : null,   // (the game's own clock: raid_stats also has raids that were joined halfway)
     waves = ['wave8', 'wave9', 'wave10'].map(avg), days = byDay(l, 'time');
  const wins = d => d.filter(r => r.result === 'won'), took = d => mean(secs('secs', wins(d)));
  return [h('div', { class: 'figures' },
      figure('Raids won', `${fmt(won.length)} of ${fmt(l.length)}`, `${fmt(100 * won.length / l.length, 1)}% won`), figure('Average raid', mmss(avg('secs')), `fastest ${mmss(fast)}`),
      figure('Gold', '$' + fmt(gold), loot.length ? `$${fmt(gold / Math.max(1, loot.filter(r => r.gold).length))} a raid` : '', 'gold'), figure('Gold an hour', hours > 0.2 ? '$' + fmt(gold / hours) : '–', hours > 0.2 ? `${fmt(loot.length / hours, 1)} raids an hour` : 'after a few raids', 'gold'),
      figure('Most wins in a row', fmt(best), run ? `${fmt(run)} in a row now` : ''), figure('Time fighting in raids', hm(sumOf(secs('secs', l)) / 60), ''),
      figure('Bosses killed', fmt(bosses.length), bosses.length ? `${fmt(mean(bosses.map(b => b[1])))} s on average, fastest ${Math.min(...bosses.map(b => b[1]))} s` : ''), figure('Resurrection stones used', fmt(revives), `${fmt(revives / l.length, 2)} a raid`)),
    days.length > 1 && h('div', { class: 'cols c2' }, columns('Raids won a day', days.map(([d, x]) => [dayName(d), wins(x).length, `${dayName(d)}: ${wins(x).length} won, ${x.length - wins(x).length} lost`]), v => fmt(v)),
      columns('Average time of a won raid', days.map(([d, x]) => [dayName(d), took(x), `${dayName(d)}: ${mmss(took(x))}`]), mmss)),
    h('div', { class: 'cols c2' }, bars('Where the time of a raid goes', [['Waves 1 to 7', Math.max(0, avg('secs') - sumOf(waves))], ['Wave 8', waves[0]], ['Wave 9', waves[1]], ['Wave 10', waves[2]]], mmss),
      h('div', { class: 'card' }, h('h3', {}, 'Rarest drops (Mythic and up)'), h('div', { class: 'short', tabindex: 0, role: 'group', 'aria-label': 'Rarest drops' }, tiles(rare, loot.length)))),
    h('div', { class: 'card' }, h('h3', {}, 'Day by day'), table2(['Day', 'Raids', 'Won', 'Average', 'Wave 8', 'Wave 9', 'Wave 10'], days.slice().reverse().map(([d, x]) => [dayName(d), x.length, fmt(100 * wins(x).length / x.length, 1) + '%', mmss(took(x)), ...['wave8', 'wave9', 'wave10'].map(k => mmss(mean(secs(k, wins(x)))))])))];
}
function miningStats(s) {
  const from = since0(ui.range), l = s.mining.filter(r => r.started >= from), all = (k, q = l) => sumOf(q.map(r => +r[k] || 0));
  if (!l.length) return h('div', { class: 'card' }, h('p', { class: 'dim' }, s.mining.length ? 'No mining in this time.' : 'No mining runs yet.'));
  const min = all('active_min'), days = byDay(l, 'started'), rate = q => all('active_min', q) > 1 ? 60 * all('rocks', q) / all('active_min', q) : 0, part = k => min ? sumOf(l.map(r => (+r[k] || 0) * (+r.active_min || 0))) / min : 0;
  return [h('div', { class: 'figures' }, figure('Rocks mined', fmt(all('rocks')), `${fmt(all('yellow'))} yellow, ${fmt(all('grey'))} grey`), figure('Rocks an hour', fmt(rate(l), 1), ''), figure('Time mining', hm(min), `${l.length} runs`),
      figure('Kept by the ore hunt', fmt(all('hunt_kept')), `${fmt(all('half_left'))} yellow rocks left at half`), figure('Stash sold', fmt(all('sold')), `${fmt(all('sell_failed'))} tries failed`), figure('Longest run', hm(Math.max(...l.map(r => +r.active_min || 0))), '')),
    days.length > 1 && h('div', { class: 'cols c2' }, columns('Rocks a day', days.map(([d, x]) => [dayName(d), all('rocks', x), `${dayName(d)}: ${fmt(all('rocks', x))} rocks, ${fmt(all('yellow', x))} yellow`]), v => fmt(v)), columns('Rocks an hour, by day', days.map(([d, x]) => [dayName(d), rate(x), `${dayName(d)}: ${fmt(rate(x), 1)} rocks an hour`]), v => fmt(v))),
    bars('Where the time goes', [['Mining', part('mining_pct')], ['Walking', part('walking_pct')], ['Searching', part('searching_pct')], ['Selling', part('selling_pct')]], v => fmt(v) + '%'),
    h('div', { class: 'card' }, h('h3', {}, 'Runs'), table2(['Started', 'Mode', 'Minutes', 'Rocks', 'Yellow', 'Rocks an hour', 'Sold'], l.slice(-40).reverse().map(r => [when(r.started), r.mode.replace('_', ' '), r.active_min, r.rocks, r.yellow, r.rocks_per_hour, r.sold])))];
}
function today() {   // the few numbers of today on the first page
  const box = $('#today');
  if (!box) return;
  if (!ui.stats) return void loadStats();
  const from = since0(1), l = ui.stats.raids.filter(r => r.time >= from), won = l.filter(r => r.result === 'won'), rocks = sumOf(ui.stats.mining.filter(r => r.started >= from).map(r => +r.rocks || 0)), bosses = ui.stats.bosses.filter(b => b[0] >= from).length;
  if (!l.length && !rocks && !bosses) return void box.replaceChildren();
  box.replaceChildren(h('div', { class: 'figures' }, figure('Raids won today', `${won.length} of ${l.length}`), figure('Average raid', mmss(mean(won.map(r => +r.secs)))), figure('Bosses today', fmt(bosses)), figure('Rocks today', fmt(rocks))));
}

/* ---- running */
let lost = '';   // why the page can't reach the app any more
function status() {   // beside every page what runs, and on Home the big one
  const now = $('#now'), text = lost || (live.job ? `${live.label}: ${live.state}` : 'Nothing running');
  if (now.textContent !== text) now.replaceChildren(h('span', { class: 'dot ' + (live.job && !lost ? live.state : '') }), h('span', { class: lost ? 'bad' : '' }, text));
  if (page !== 'home') return;
  $('#dot').className = 'dot ' + (live.job ? live.state : '');
  $('#status').textContent = live.job ? live.label : 'Nothing running';
  $('#statusnote').textContent = { stopped: 'Pick what to start.', running: live.job === 'raids' ? 'Running. F6 in the game pauses it.' : 'Running', paused: python() ? `Paused: press Run / Pause, or ${gameKey('toggle', 'F6')} in the game` : 'Paused: press F6 in the game', stopping: 'Stopping…' }[live.state] || '';
  $('#toggle').hidden = !python(); $('#toggle').disabled = live.state === 'stopping';
  $('#restart').hidden = !live.updated || !!live.job;
  $('#stop').disabled = !live.job || live.state === 'stopping';
}
async function poll() {
  const s = await api('state?since=' + since), was = live.job;
  live = s;
  if (s.lines.length) {
    since = s.lines[s.lines.length - 1][0];
    log = log.concat(s.lines.map(l => l[1])).slice(-1500);
    drawLog();
  }
  if (was && !s.job) loadLoot();   // (it may just have read the inventory)
  if (was !== s.job && ['home', 'settings', 'gear'].includes(page)) render(); else status();
}
function drawLog() { const l = $('#log'); if (!l) return; const end = l.scrollTop + l.clientHeight > l.scrollHeight - 30 || !l.textContent; l.textContent = log.join('\n') || 'Nothing yet.'; if (end) l.scrollTop = l.scrollHeight; }

function timers() {
  const now = Date.now(), H = 36e5, day = now % (24 * H), left = (ms) => { const m = Math.ceil(ms / 6e4); return m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`; };
  const comet = (day - H + 24 * H) % (6 * H), rows = [comet < H / 2 ? ['Comet Star is here', H / 2 - comet, 1 - comet / (H / 2), 'left'] : ['Comet Star', 6 * H - comet, comet / (6 * H), ''], ['Fungi Shop', 24 * H - day, day / (24 * H), ''], ['World Event', H / 2 - now % (H / 2), (now % (H / 2)) / (H / 2), '']];
  const santa = (day - 155 * 6e4 + 24 * H) % (4 * H);   // from 02:35 UTC every 4 hours, 15 minutes long
  if (now < Date.UTC(2027, 0, 4, 22, 50)) rows.unshift(santa < H / 4 ? ['Santa is here', H / 4 - santa, 1 - santa / (H / 4), 'left'] : ['Santa', 4 * H - santa, santa / (4 * H), '']);   // the event's last drop ends then: this can go
  $('#timers').replaceChildren(...rows.map(([t, ms, p, s]) => h('div', {}, h('div', { class: 'row between' }, h('span', { class: s ? 'gold' : '' }, t), h('span', { class: 'dim num' }, `${left(ms)} ${s}`)), h('div', { class: 'bar' }, h('i', { style: `width:${100 * p}%` })))));
}

function navIcon(k) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ICONS[k]); s.append(p);
  return s;
}
function draw() {
  $('#tabs').replaceChildren(...PAGES.map(([k, t]) => h('button', { 'aria-current': k === page && 'page', class: k === page ? 'on' : '', onclick: () => go(k) }, navIcon(k), t)));
  const main = $('#page'), at = main.scrollTop;
  noTip();
  main.replaceChildren(...view[page]().flat(9).filter(Boolean));
  main.scrollTop = at;
  results(); drawLog(); status(); today();
}
function render() {   // everything is made new: put the focus back on the same thing, or on what took its place
  const a = document.activeElement, root = a?.closest('#page,#tabs');
  if (!root || a === root) return draw();
  const name = e => e.id || e.getAttribute('aria-label') || e.labels?.[0]?.textContent || e.textContent, mine = name(a), all = () => [...root.querySelectorAll(a.tagName)], same = l => l.filter(e => name(e) === mine);
  const nth = same(all()).indexOf(a), place = all().indexOf(a);
  draw();
  if (a.isConnected) return;
  const l = all();
  (same(l)[nth] || l[Math.min(place, l.length - 1)] || root).focus({ preventScroll: true });
}
function go(p) {
  const moved = p !== page && $('#page').contains(document.activeElement);
  page = p; history.replaceState(null, '', '#' + p);   // (F5 opens the same page)
  if (p === 'stats') ui.stats = null;
  if (p === 'loot') loadLoot();
  if (moved) { draw(); $('#page').focus({ preventScroll: true }); } else render();
  $('#page').scrollTop = 0;
}

(async () => {
  try {
    [D, CAPS, BUILDS, store, ui.setup] = await Promise.all([...['data', 'caps', 'builds'].map(n => fetch(`/${n}.json`).then(r => r.json())), api('store'), api('setup')]);
  } catch (e) { $('#page').textContent = 'The app could not start: ' + e.message; return; }
  G = Calc.load(D);
  if (!store.items) store = { items: [], setups: [{ name: 'My setup', slots: {}, o: { race: '', achievement: '', mastery: 100, hits_taken: 0.5 } }], current: 0, ores: {} };
  for (const s of store.setups) s.o.mastery = +s.o.mastery || 100;   // (0 was only what a new setup started with)
  for (const i of store.items) if (i.ratio === undefined && i.ores.length) i.ratio = Calc.looksLikeRatio(G, i);
  for (const i of store.items) if (i.kind in Calc.ACCESSORIES) enhance(i, Calc.accLevel(G, i));   // (from before they had a level)
  for (const s of store.setups) s.o.cooldowns ||= [5, 5, 5];   // (everyone has these maxed: the user, 2026-12-25)
  if (!store.hits) { for (const s of store.setups) if (!(s.o.hits_taken > 0)) s.o.hits_taken = 0.5; store.hits = true; }   // (once: nobody fights without being hit, and Bizzarite's mark needs it: the user, 2026-12-25)
  setup = store.setups[store.current] || store.setups[0];
  if (view[location.hash.slice(1)]) page = location.hash.slice(1);   // (http://127.0.0.1:47815/#stats)
  remember(); render(); loadLoot(); timers(); setInterval(timers, 15000);
  const loop = async () => { try { await poll(); if (lost) { lost = ''; status(); } } catch (e) { if (!lost) toast(e.message, true); lost = e.message; status(); } setTimeout(loop, 1500); };
  loop();
  setInterval(() => { if (page === 'loot' || live.job) loadLoot(); if (page === 'home' && live.job) { ui.stats = null; today(); } }, 20000);
})();
