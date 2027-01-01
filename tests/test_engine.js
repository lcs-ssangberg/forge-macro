// The app's calculator against numbers known from the game and from other calculators: node tests/test_engine.js   (or its slow searches in five
// processes beside each other: test_engine.js 1 to 5; the quick checks run in each)
const assert = require('assert'), fs = require('fs'), path = require('path');
const Calc = require('../app/calc.js');
const data = JSON.parse(fs.readFileSync(path.join(__dirname, '../app/data.json'), 'utf8'));
const G = Calc.load(data);
const near = (a, b, tol = 0.001) => assert(Math.abs(a - b) <= tol * Math.abs(b), `${a} is not ${b}`);
const only = process.argv[2], part = (n, f) => { if (!only || only === String(n)) f(); };
assert(!only || /^[1-5]$/.test(only), 'part 1 to 5');
const x27 = data.calc.ores.ores.find(o => o.multiplier > 5 && !Object.keys(o.stats).length);

// Devil's Deed, quality 100%, an x27 mix: 1,663.2 damage, 2,494.8 at +9 (read off a screenshot of another calculator)
const deed = (enhance, extra) => Calc.evaluate(G, Object.assign({ weapon: { name: "Devil's Deed", ores: [[x27.name, 20]], quality: 100, enhance } }, extra));
near(deed(0).forged_damage / x27.multiplier * 27, 1663.2);
near(deed(9).forged_damage / x27.multiplier * 27, 2494.8);

// seconds a hit have the whole combo in them (measured for all 100 weapons, 2026-12-30): Excalibur 3 hits in 4.41 s, Washi-maru 5 in 3.13 s
for (const [n, s] of [['Excalibur', 4.41 / 3], ['Washi-maru', 3.13 / 5]]) near(data.calc.weapons.weapons.find(w => w.name === n).interval, s);

// the simulated fight: near the calculator in a long fight, the same answer each time, skills ready at the start, and Kitsune's bonuses on top of the caps
{
  const Sim = require('../app/sim.js'), ores = [['Fireatacckite', 15], ['Frost Star', 15], ['Kitsunite', 15], ['Bismuth', 5]], items = { weapon: { name: 'Excalibur', ores, enhance: 9, rows: [['lethality', 300], ['atk_speed', 150], ['crit_chance', 60]] } };
  for (const race of ['Dragon', 'Kitsune']) for (const with_skills of [false, true]) {
    const o = { race, mastery: 100, with_skills }, r = Sim.run(G, items, o, 600); near(r.dps, r.calc, 0.06); near(r.calc, Calc.evaluate(G, items, o).total_dps);
    assert(r.low < r.dps && r.dps < r.high && r.timed && r.error < 0.5 && (r.skills.length > 0) === with_skills); assert.deepStrictEqual(Sim.run(G, items, o, 600), r);
    near(r.steady + r.parts.reduce((t, p) => t + p[1], 0), r.calc); near(r.steady + r.parts.reduce((t, p) => t + p[2], 0), r.dps);
  }
  assert(Calc.evaluate(G, items, { race: 'Kitsune' }).lethality > 3 && Calc.CAP && require('../app/engine.js').CAPS.lethality === 3);   // (and it leaves the caps as they were)
  const o = { mastery: 100, with_skills: true }; assert(Sim.run(G, items, o, 10).parts.find(p => p[0] === 'skills')[2] > Sim.run(G, items, o, 600).parts.find(p => p[0] === 'skills')[2]);
  assert.strictEqual(Sim.run(G, {}, {}, 40), null);
}

// Frost Slash: at most every 8 s, in the simulated fight too (a build maker in the Discord, 2026-12-27)
{ const Sim = require('../app/sim.js'), items = { weapon: { name: 'Dagger', ores: [['Frost Star', 40]] } }, r = Calc.evaluate(G, items, {}), row = Sim.run(G, items, {}, 600).parts.find(p => p[0] === 'frost_slash');
  assert(r.frost_slash_dps > 0 && r.frost_slash_dps < r.unforged_damage * 0.25 / 8); near(row[2], row[1], 0.06); }

// on a dummy: nothing that needs a real fight counts, whatever the settings say; a plain weapon deals the same
{ const w = { weapon: { name: 'Excalibur', ores: [['Fireatacckite', 15], ['Frost Star', 15], ['Kitsunite', 15], ['Bismuth', 5]] }, chestplate: { name: "Juggernaut's Chestplate", ores: [['Aidaite', 20], ['Bizzarite', 20]] } };
  const on = (race, o) => Calc.evaluate(G, w, { race, with_skills: true, mastery: 100, dummy: true, ...o }), hard = { hits_taken: 5, damage_taken: 500, hp_missing: 90, allies: 4, blocks: 1 };
  for (const race of ['Frost Wyrm', 'Demon', 'Wendigo', 'Krampus', 'ArchAngel']) { near(on(race, hard).total_dps, on(race).total_dps); assert(on(race).total_dps < Calc.evaluate(G, w, { race, with_skills: true, mastery: 100 }).total_dps); assert(on(race).explosion_dps > 0 && !on(race).race_moves_dps && !on(race).cursed_aura_dps); }
  near(on('', { stars: false }).total_dps, on('').total_dps); assert(G.still.game._ore_index.get('Bizzarite') && !data.calc.ores.ores.some(x => { const t = G.still.game._ore_index.get(x.name)?.armor_stats || {}; return t.constellation || t.heavens_ascent; }));   // (Constellation and Heaven's Ascent do not)
  { const less = Calc.evaluate(G, { ...w, weapon: { ...w.weapon, ores: [['Fireatacckite', 15], ['Kitsunite', 30], ['Bismuth', 5]] } }, { dummy: true }), r = on(''); assert(r.atk_speed > less.atk_speed && r.crit_dmg > less.crit_dmg && r.prismatic_shift_dps > 0); }   // (Polar Shift and Prismatic Shift do work on it: the user, 2026-12-30)
  near(deed(0, {}).total_dps, Calc.evaluate(G, { weapon: { name: "Devil's Deed", ores: [[x27.name, 20]], quality: 100, enhance: 0 } }, { dummy: true }).total_dps); }

// Armorbreaker: 30% more damage for 5 s after the cast, on everything; without it nothing changes, and the parts still add up
{
  const Sim = require('../app/sim.js'), glaive = { weapon: { name: "Royal Guardian's Glaive", ores: [['Fireatacckite', 12], ['Frost Star', 12], ['Kitsunite', 12], ['Bismuth', 4]], enhance: 9 }, golem1: { kind: 'golem', ores: [['Aidaite', 10]], level: 50 } };
  const parts = r => Object.entries(r).filter(([k]) => /_dps$/.test(k) && !/^(total|min|max)_/.test(k)).reduce((t, x) => t + x[1], 0);
  const alone = { Halberd: [null, null, [720, 1.964]] }, m = Calc.evaluate(G, glaive, { mastery: 100, skills: alone }), bare = Calc.evaluate(G, glaive, { mastery: 100 });   // (only Armorbreaker: every 17 s)
  near(m.marked[0], 30); near(m.marked[1], 100 * 5 / 17); const cast = 1.964 + 0.5 / bare.attack_rate; near(m.weapon_dps, bare.weapon_dps * (1 - cast / 17) * (1 + 0.3 * 5 / (17 - cast)));   // (no swings during the cast and half a swing before it)
  near(m.golemite_dps, bare.golemite_dps * (1 + 0.3 * 5 / 17));
  near(m.skills_dps, bare.weapon_dps / bare.attack_rate * 7.2 / 17 * (1 + m.skill_dmg / 100));   // (its own hits come before the 30%; the Golemite gives Skill Damage)
  for (const race of ['Dragon', 'Demon']) { const o = { race, mastery: 100, with_skills: true }, r = Calc.evaluate(G, glaive, o); assert(r.skills_used.includes('Armorbreaker')); near(parts(r), r.total_dps); near(Sim.run(G, glaive, o, 600).dps, r.total_dps, 0.05); }
  assert(!Calc.evaluate(G, glaive, { mastery: 60, with_skills: true }).marked);
}

// a typed stat reaches the damage, and stops at its cap
const row = r => ({ ring: { rows: [r] } });
near(deed(0, row(['atk_speed', 50])).atk_speed - deed(0).atk_speed, 0.5);
assert.strictEqual(deed(0, row(['crit_dmg', 900])).crit_dmg, 1.5);
// an earring's main stat adds up with Lethality, to the same cap
near(deed(0, { earring: { main: 20 } }).lethality, deed(0).lethality + 0.2); near(deed(0, { earring: { main: 20 }, ring: { main: 290 } }).lethality, 3);
// an earring's main stat is for one weapon type (Devil's Deed is a Colossal Sword)
near(deed(0, { earring: { main: 20, stat: 'Colossal Sword' } }).lethality, deed(0).lethality + 0.2); near(deed(0, { earring: { main: 20, stat: 'Gauntlet' } }).lethality, deed(0).lethality);

// Moon Knight multiplies on top of Lethality, at night only
const moon = (night, lethality) => Calc.evaluate(G, { weapon: { name: "Devil's Deed", ores: [['Invertite', 22]] }, ring: { main: lethality } }, { night }).weapon_dps;
near(moon(true, 0) / moon(false, 0), 1.15);
near(moon(true, 100) / moon(false, 0), 2 * 1.15);

// traits: nothing under 10% of the mix, a tenth at 10%, all at 30%
assert.deepStrictEqual([0.09, 0.1, 0.2, 0.3, 0.9].map(s => +Calc.strength(s).toFixed(3)), [0, 0.1, 0.55, 1, 1]);

// armor: 100 + piece x2 (quality 100%) x multiplier, then vitality; a shield and reduction make each health count for more
const plain = data.calc.ores.ores.find(o => o.name === 'Gold');
const helm = data.armor.find(a => a.name === "Dreadhorn's Helmet");
const h = Calc.evaluate(G, { helmet: { name: helm.name, ores: [['Gold', 10]], quality: 100 } });
near(h.hp, 100 + helm.health * 2 * plain.multiplier);
near(h.ehp, h.hp / (1 - 0.013));
const sen = Calc.evaluate(G, { helmet: { name: helm.name, ores: [['Sentira', 10]] } }).defence;
assert.deepStrictEqual([sen.shield_chance, sen.shield, sen.vitality], [50, 50, 5]);

// what takes health away works after all Vitality: ores add up (three Vanegos: 40% left), a race's too
const van = Object.fromEntries(Calc.ARMOR.map((s, i) => [s, { name: ["Dreadhorn's Helmet", "Dreadhorn's Chestplate", "Dreadhorn's Leggings"][i], ores: [['Vanegos', 10]] }]));
van.necklace = { main: 50 };
const v3 = Calc.evaluate(G, van, {}), vz = Calc.evaluate(G, van, { race: 'Shadow' });
near(v3.hp, v3.defence.flat * 1.5 * 0.4);
near(vz.hp, v3.defence.flat * 1.5 * 0.3);

// a whole build with its numbers, from the Discord's forge-legends ("Maybe Best new build", 2026-12-21)
const gol = { ores: [['Aidaite', 3], ['Moon Stone', 3], ['Invertite', 3], ['Bismuth', 1]], level: 1 };
const legend = { weapon: { name: "Executioner's Greataxe", ores: [['Fireatacckite', 12], ['Invertite', 12], ['Frost Star', 12], ['Bismuth', 4]] },
  helmet: { name: "Dreadhorn's Helmet", ores: [['Invertite', 12], ['Takenokoishi', 12], ['Aidaite', 12], ['Galaxite', 4]], enhance: 9 },
  chestplate: { name: "Juggernaut's Chestplate", ores: [['Aidaite', 18], ['Fierce Jade', 18], ['Invertite', 18], ['Bizzarite', 6]], enhance: 9 },
  leggings: { name: "Juggernaut's Leggings", ores: [['Aidaite', 15], ['Invertite', 15], ['Fierce Jade', 15], ['Ewalkerite', 5]], enhance: 9 },
  golem1: gol, golem2: gol };
const L = Calc.evaluate(G, legend, {});
near(L.forged_damage, 1560);
near(L.defence.pieces.helmet, 2482.35); near(L.defence.pieces.chestplate, 3625.2); near(L.defence.pieces.leggings, 2767.5);
near(L.moon, 0.84);
near(L.defence.vitality, 40.8 + 25 + 25 + 2 * 7.5);
near(L.defence.reduction, 1.3 + 5 + 5 + 8 + 18);
// (the post's "EHP" counts Takenokoishi's shield as 80% less damage; it is 25% (the wiki and the user), so ours is lower)
assert.deepStrictEqual([L.defence.shield_chance, L.defence.shield].map(Math.round), [70, 30]);
legend.belt = { rows: [['vitality', 180.8 - 105.8]] };
near(Calc.evaluate(G, legend, {}).hp, 25202);

// every stat's sources add up to its total (no source counted twice), and looking doesn't change the caps
const set = { weapon: { name: "Devil's Deed", ores: [['Kokorite', 6], [x27.name, 14]], rows: [['crit_chance', 12]] }, ring: { main: 15 },
  helmet: { name: helm.name, ores: [['Fierce Jade', 5], ['Kokorite', 5]] },
  chestplate: { name: "Dreadhorn's Chestplate", ores: [['Aidaite', 10]] } };
const o = { race: 'Orc', achievement: 'Crit Chance +35%' };
for (const [k, s] of Object.entries(Calc.breakdown(G, set, o))) near(s.from.reduce((t, f) => t + f[1], 0) + 1e-6, s.total + 1e-6, 0.01);
assert.strictEqual(deed(0, row(['crit_dmg', 900])).crit_dmg, 1.5);

// the optimizer: right count, only what's owned, at least as good as any plain two-ore mix
const allowed = data.calc.ores.ores.map(q => q.name).filter(n => n !== data.calc.ores.select_ore);
const items = { weapon: { name: "Devil's Deed", quality: 100 } };
let t = Date.now();
const now = allowed.filter(n => data.ores[n] && !data.ores[n].old);

assert.deepStrictEqual([["Dreadhorn's Helmet", "Juggernaut's Chestplate", "Juggernaut's Leggings"], ['Shogun Helmet', 'Shogun Chestplate', 'Wolf Leggings'],
  ['Shogun Helmet', 'Shogun Chestplate', 'Shogun Leggings']].map(Calc.fullSet), ['Juggernaut', '', 'Shogun']);

// mastery gives its bonuses at their levels, and a skill's activation time is taken off the swings
const m60 = Calc.evaluate(G, legend, { mastery: 60 }), m0 = Calc.evaluate(G, legend, {});
near(m60.crit_dmg, m0.crit_dmg + 0.08); near(m60.life_steal, m0.life_steal + 2); near(m60.defence.vitality, m0.defence.vitality);
const sk = Calc.evaluate(G, legend, { skills: { 'Great Axe': [[1000, 2], [0, 5], null] } }), hit1 = m0.weapon_dps / m0.attack_rate * 1.72 * (1 + 0.04 * 8);   // Mightfall: every 8 s from the press, 2 of them casting; Aidaite's 72% Skill Damage, 8 s of Ewalkerite (from press to press: the user, 2026-12-24)
const stop = 0.5 / m0.attack_rate / 8;   // half a swing is lost before every skill (measured, 2026-12-28)
near(sk.skills_dps, hit1 * 10 / 8); near(sk.skills_busy, 0.25 + stop); near(sk.weapon_dps, m0.weapon_dps * (0.75 - stop));
assert(sk.total_dps > m0.total_dps * (0.75 - stop) + hit1 * 1.25 && sk.total_dps < m0.total_dps + hit1 * 1.25 + 1.25 * (m0.total_dps - m0.weapon_dps) / m0.attack_rate); near(sk.gear_score, m0.gear_score); near(Calc.evaluate(G, legend, {}).total_dps, m0.total_dps);
// the known skills: every one has numbers, only the ones mastery has opened count, at most two, and typed numbers win
const skillNames = Object.values(data.mastery).flatMap(m => m.skills.map(s => s[0]));
assert.deepStrictEqual(skillNames.filter(n => !Calc.SKILLS[n]), []); assert.strictEqual(skillNames.length, 36);
const bare = { weapon: { name: "Executioner's Greataxe", ores: [['Bismuth', 40]] } }, p0 = Calc.evaluate(G, bare, {}), every = 8;
const s0 = Calc.evaluate(G, bare, { with_skills: true });
assert.deepStrictEqual(s0.skills_used, ['Mightfall']); near(s0.skills_dps, p0.weapon_dps / p0.attack_rate * 3.68 / every); assert(s0.total_dps > p0.total_dps);
assert.deepStrictEqual(Calc.evaluate(G, bare, { with_skills: true, mastery: 100 }).skills_used.sort(), ['Mightfall', 'Windcaller']);
assert.strictEqual(Calc.evaluate(G, bare, { mastery: 100, skills: { 'Great Axe': [[900, 1], [900, 1], [900, 1]] } }).skills_used.length, 2);
const ls = Calc.evaluate(G, legend, { with_skills: true });   // every hit of a skill sets off effects like a swing, worth that hit's damage
assert.deepStrictEqual(ls.skills_used, ['Mightfall']); near(ls.weapon_dps, m0.weapon_dps * (1 - 1.55 / every - stop));
near(ls.arcane_missile_dps, m0.arcane_missile_dps * (1 - 1.55 / every - stop + 3.68 / every / m0.attack_rate), 0.02); assert(ls.meteor_shower_dps > m0.meteor_shower_dps);
near(Object.keys(ls).filter(k => /_dps$/.test(k) && !/^(total|min|max)_/.test(k)).reduce((t, k) => t + ls[k], 0), ls.total_dps);
const dear = Calc.evaluate(G, legend, { skills: { 'Great Axe': [[1, 9]] } }); near(dear.total_dps, m0.total_dps);   // a skill that costs more than it adds is not used

// the user's own Excalibur +8, 1,670 (2,338) in the game, with a meteor of about 8 thousand: enhancing, Lethality, Crit Damage and weapon damage raise no effect
const EFFECTS = ['meteor_shower', 'arcane_missile', 'fire', 'explosion', 'lightning', 'smite', 'starfall', 'stellar_mark', 'glacier_explosion', 'frost_slash', 'prismatic_shift', 'soul_burn'].map(k => k + '_dps');
const exca = (enhance, rows, ores = [['Fireatacckite', 15], ['Kitsunite', 15], ['Frost Star', 15], ['Bismuth', 5]]) => Calc.evaluate(G, { weapon: { name: 'Excalibur', ores, quality: 100, enhance, rows } }, {});
near(exca(0).forged_damage, 1670); near(exca(8).forged_damage, 2338);
const more = [['crit_chance', 100], ['lethality', 100], ['crit_dmg', 50], ['weapon_damage', 20]], e0 = exca(0, [['crit_chance', 100]]), e8 = exca(8, more);
for (const k of EFFECTS.slice(0, -1)) { assert(e0[k] > 0, k); near(e8[k], e0[k]); }
const inv = [['Invertite', 10]]; assert(exca(0, [], inv).soul_burn_dps > 0); near(exca(8, more, inv).soul_burn_dps, exca(0, [], inv).soul_burn_dps);

// The forge-legends post "Maybe Best Dps Build" (forge-legends, 2026-12-15) with its final stats: 91,819 damage a second without skills, theirs without Prismatic Shift, Soul Burn and Trick or Treat
const gm = { ores: [['Aidaite', 3], ['Moon Stone', 3], ['Invertite', 3], ['Bismuth', 1]], level: 1 }, post = { weapon: { name: "Executioner's Greataxe", ores: [['Fireatacckite', 12], ['Invertite', 12], ['Kitsunite', 12], ['Bismuth', 4]], enhance: 9 }, golem1: gm, golem2: gm,
  helmet: { name: 'Shogun Helmet', ores: [['Invertite', 12], ['Aidaite', 12], ['Kokorite', 12], ['Galaxite', 4]] }, chestplate: { name: 'Shogun Chestplate', ores: [['Aidaite', 18], ['Fierce Jade', 18], ['Invertite', 18], ['Bizzarite', 6]] },
  leggings: { name: 'Shogun Leggings', ores: [['Aidaite', 15], ['Invertite', 15], ['Kokorite', 15], ['Ewalkerite', 5]] } };
const night = { race: 'Kitsune', night: true }, a0 = Calc.evaluate(G, post, night);
post.weapon.rows = [['lethality', 305 - 100 * a0.lethality], ['atk_speed', 170 - 100 * a0.atk_speed], ['crit_dmg', 165 - 100 * a0.crit_dmg], ['crit_chance', 100]];
const a1 = Calc.evaluate(G, post, night); console.log('the post 91819, ours', Math.round(a1.total_dps), 'without Prismatic Shift', Math.round(a1.total_dps - a1.prismatic_shift_dps));
near(a1.weapon_dps, 2332.5 * 4.05 * 3.1 * 1.84 * a1.attack_rate); near(a1.total_dps - a1.prismatic_shift_dps - a1.soul_burn_dps - a1.trick_or_treat_dps, 91819, 0.03);
// ... its Skill Damage (72%, before Ewalkerite) and Windcaller for 602,418 (with the sheet's 6.5, before its writer found out it is 5.2)
near(a1.defence.skill_dmg, 72); near(431.21 / 82.9, Calc.SKILLS.Windcaller[1], 0.002); near(a1.weapon_dps / a1.attack_rate * 6.5 * (1 + a1.defence.skill_dmg / 100), 602418);
// Ewalkerite: 4% a second between two casts, up to 140%, on top of the other Skill Damage; cooldown reduction makes casts come sooner
const wind = (o, rows) => Calc.evaluate(G, Object.assign({}, post, { belt: { rows } }), Object.assign({ skills: { 'Great Axe': [null, [650, 1.786], null] } }, night, o)), w1 = wind({}, []), free = 7.5;
assert.deepStrictEqual(w1.skills_used, ['Windcaller']); near(w1.skill_dmg, 100 * (1.72 * (1 + 0.04 * free) - 1)); near(w1.skills_dps, a1.weapon_dps / a1.attack_rate * 6.5 * 1.72 * (1 + 0.04 * free) / 7.5);
near(wind({}, [['skill_cdr', 20]]).skills_dps, a1.weapon_dps / a1.attack_rate * 6.5 * 1.72 * (1 + 0.04 * 6) / 6); assert(wind({}, [['skill_dmg', 50]]).skills_dps > w1.skills_dps);
// the Cooldown upgrade of a skill: 6% shorter a level, 30% at most; it goes by the skill's place, and more than 5 levels don't exist
[[5, 5.25], [2, 6.6], [9, 5.25]].forEach(([level, every]) => near(wind({ cooldowns: [0, level, 0] }, []).skills_dps, a1.weapon_dps / a1.attack_rate * 6.5 * 1.72 * (1 + 0.04 * every) / every)); near(wind({ cooldowns: [5, 0, 5] }, []).skills_dps, w1.skills_dps);
// a delay before pressing a skill comes on top of its cooldown, and Ewalkerite charges on; less than none does not exist
near(wind({ skill_delay: 0.5 }, []).skills_dps, a1.weapon_dps / a1.attack_rate * 6.5 * 1.72 * (1 + 0.04 * 8) / 8); near(wind({ skill_delay: -3 }, []).skills_dps, w1.skills_dps);
// two skills: the stronger one gets most of the build-up of Ewalkerite and the other follows right behind it, when that beats using each as soon as it is ready
{
  const two = Calc.evaluate(G, Object.assign({}, post, { belt: { rows: [] } }), Object.assign({ skills: { 'Great Axe': [[400, 1], [1000, 1], null] } }, night)), h = a1.weapon_dps / a1.attack_rate;   // Mightfall every 8 s, Windcaller every 7.5 s: both every 8 s, pressed 7 s and 1 s after the other
  assert.deepStrictEqual(two.skills_used, ['Windcaller', 'Mightfall']); near(two.skills_busy, 2 / 8 + 0.5 / a1.attack_rate / 8); near(two.skills_dps, h * 1.72 * (10 * (1 + 0.04 * 7) + 4 * (1 + 0.04 * 1)) / 8);
  const apart = Calc.evaluate(G, Object.assign({}, post, { belt: { rows: [] } }), Object.assign({ skills: { 'Great Axe': [[1000, 1], null, [1000, 1]] } }, night));   // every 8 s and every 12 s: waiting for each other would cost too much
  assert(apart.skills_dps > h * 1.72 * (10 * (1 + 0.04 * 11) + 10 * (1 + 0.04 * 1)) / 12 * 1.05);
}
// Frost Wyrm: +22% on swings and skills against slowed enemies (Frost Star, or a Chill Dust rune in an open socket), not on effects, gear score or the weapon's own number
{ const prey = (n, x, race = 'Frost Wyrm') => Calc.evaluate(G, { weapon: Object.assign({ kind: 'weapon', name: "Executioner's Greataxe", ores: [['Aidaite', 40 - n], ['Frost Star', n]], enhance: 9 }, x) }, { race, mastery: 100, with_skills: true }), chill = { runes: [{ name: 'Chill Dust', main: [], rows: [] }] };
  const hit = r => r.weapon_dps / r.attack_rate / (1 - r.skills_busy) / r.forged_damage / (1 + r.lethality) / r.crit_blend, slow = prey(12, {}), not = prey(3, {});
  near(hit(slow), 1.22); near(hit(not), 1); near(hit(prey(12, {}, 'Ice Dwarf')), 1); near(prey(0, chill).skills_dps / prey(0, {}).skills_dps, 1.22); near(prey(0, Object.assign({ enhance: 2 }, chill)).weapon_dps, prey(0, { enhance: 2 }).weapon_dps);
  near(prey(0, chill).gear_score, prey(0, {}).gear_score); near(prey(0, chill).forged_damage, prey(0, {}).forged_damage); }
// the pair with the most damage is used, never one that costs more than it adds
const pairs = [[0, 1], [0, 2], [1, 2], [0], [1], [2]].map(p => Calc.evaluate(G, post, Object.assign({ skills: { 'Great Axe': [[460, 1.55], [650, 1.786], [300, 1]].map((s, i) => p.includes(i) ? s : null) } }, night)).total_dps);
near(Calc.evaluate(G, post, Object.assign({ skills: { 'Great Axe': [[460, 1.55], [650, 1.786], [300, 1]] } }, night)).total_dps, Math.max(...pairs), 0.005);
// mastery's damage adds up with Lethality, as the game's profile shows it
near(Calc.evaluate(G, post, Object.assign({ mastery: 100 }, night)).lethality, a1.lethality + 0.1); near(Calc.evaluate(G, bare, { mastery: 50 }).lethality, 0.05);

// Kitsune's bonuses come on top of the caps
const over = Object.assign({}, legend, { ring: { rows: [['lethality', 900], ['atk_speed', 900], ['crit_dmg', 900]] } }), kit = Calc.evaluate(G, over, { race: 'Kitsune' }), dull = Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Kitsunite', 50]] }, ring: over.ring }, { race: 'Kitsune' });
near(dull.lethality, 3.2); near(dull.atk_speed, 1.7); near(dull.crit_dmg, 1.65);
// Foxfire set off again while it is active does nothing: 3 s on, then the wait for the next one (a build maker, 2026-12-24)
near(kit.foxfire_dps, kit.unforged_damage * 0.3 * 3 / (3 + 1 / (0.5 * kit.attack_rate)));
const list = Calc.races(G, legend, {}, 'dps');
assert(list.length === data.races.length && list.every((r, i) => !i || r.value <= list[i - 1].value));
console.log('races', list.slice(0, 5).map(r => `${r.name} ${Math.round(r.dps)}`).join(', '));

// gear score: the weapon's own hits by day and health with lasting damage reduction (not the shield, Ewalkerite's 18% of stacks, or Aidaite's 8% with 2 enemies close by)
const day = Calc.evaluate(G, legend, { night: false }); assert(m0.gear_score < Math.sqrt(day.weapon_dps * m0.hp / (1 - 0.113)) && m0.gear_score > 0.85 * Math.sqrt(day.weapon_dps * m0.hp / (1 - 0.113))); near(day.gear_score, m0.gear_score); assert(day.weapon_dps < m0.weapon_dps);
const dusk = Object.assign({}, legend, Object.fromEntries(Object.keys(Calc.ACCESSORIES).map(s => [s, { name: 'Dusk ' + s, main: 0, rows: [] }]))); near(Calc.evaluate(G, dusk, {}).gear_score, Calc.evaluate(G, dusk, { night: false }).gear_score);

// from loot to builds: what is still missing and how many raids that is; loot is added to the ores once
const runs = [{ t: '2026-01-01 10:00:00', items: [['Invertite', 2], ['Thunder Shard II', 3]] }, { t: '2026-01-01 10:05:00', items: [['Invertite', 4]] }, { t: '2026-01-01 10:09:00', items: [['Aidaite', null]] }, { t: '2026-01-01 10:12:00', items: [] }];
const miss = Calc.missing({ helmet: { ores: [['Invertite', 12], ['Aidaite', 5], ['Bismuth', 2]] }, weapon: { ores: [['Invertite', 3]] } }, { Invertite: 3, Bismuth: 9 }, runs);
assert.deepStrictEqual(miss.map(x => [x.ore, x.need, x.rate, x.raids]), [['Aidaite', 5, 0.25, null], ['Invertite', 15, 0.5, 8]]);
assert.deepStrictEqual(Calc.newOres(G, [runs, []], undefined), { ores: { Invertite: 6 }, last: '2026-01-01 10:12:00' });
assert.deepStrictEqual(Calc.newOres(G, [runs, []], '2026-01-01 10:00:00').ores, { Invertite: 4 });

// ores typed in as a ratio: the real amounts are parts of what the piece takes
const parts = (name, n, more) => Calc.amounts(G, Object.assign({ name, ratio: true, ores: n.map((x, k) => [['Aidaite', 'Invertite', 'Takenokoishi', 'Galaxite'][k], x]) }, more)).map(x => x[1]);
assert.deepStrictEqual(parts("Dreadhorn's Helmet", [3, 3, 3, 1]), [12, 12, 12, 4]);
assert.deepStrictEqual(parts("Juggernaut's Chestplate", [30, 30, 30, 10]), [18, 18, 18, 6]);
assert.deepStrictEqual(parts("Dreadhorn's Helmet", [1, 1, 1], { total: 35 }), [12, 12, 11]);
assert.deepStrictEqual(parts("Dreadhorn's Helmet", [3, 3, 3, 1], { ratio: false }), [3, 3, 3, 1]);
assert.deepStrictEqual([parts('Golemite', [3, 3, 3, 1]), parts("Dreadhorn's Helmet", [0, 0]), parts("Dreadhorn's Helmet", [])], [[3, 3, 3, 1], [0, 0], []]);
assert.deepStrictEqual([["Dreadhorn's Helmet", 10], ["Dreadhorn's Helmet", 40], ['Falchion', 4], ['Golemite', 10], ["Dreadhorn's Helmet", 0]].map(([name, n]) => Calc.looksLikeRatio(G, { name, ores: [['Aidaite', n]] })), [true, false, false, false, false]);

// Fireatacckite's sigil: 8 of every 15 s one of five buffs (+20% Lethality, +15% Attack Speed and Critical Damage, +50% explosions), a tenth of it at 10% of the mix
const sigil = n => { const r = Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Fireatacckite', n], ['Aidaite', 50 - n]] } }, {}); return ['lethality', 'atk_speed', 'crit_dmg'].map(k => +(100 * r[k]).toFixed(2)); };
assert.deepStrictEqual([0, 5, 15].map(sigil), [[0, 0, 0], [0.21, 0.16, 0.16], [2.13, 1.6, 1.6]]);
const bang = n => { const r = Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Fireatacckite', 15 * n], ['Aidaite', 35 - 15 * n], ['Kitsunite', 15]] } }, {}); return r.explosion_dps / r.unforged_damage / r.attack_rate; }; near(bang(1) / bang(0), 1 + 0.5 * 8 / 75);

{
// what only works in a fight stays out of gear score, a Golemite's part of it and a race's too
const sword = { name: 'Excalibur', ores: [['Aidaite', 35], ['Galaxite', 15]] }, withGolem = n => ({ weapon: sword, golem1: { ores: n, level: 25 } }), bare = Calc.evaluate(G, { weapon: sword }, {});
['Fireatacckite', 'Frost Star'].forEach(n => near(Calc.evaluate(G, withGolem([[n, 10]]), {}).gear_score, bare.gear_score));
near(Calc.evaluate(G, { weapon: sword }, { race: 'Orc Lord', hp_missing: 60 }).gear_score, Calc.evaluate(G, { weapon: sword }, { race: 'Orc Lord' }).gear_score);
// low health: Orc Lord +7.5% Lethality for every 10% missing, Minotaur +30% under half
[['Orc Lord', 60, 0.45], ['Minotaur', 60, 0.3], ['Minotaur', 40, 0], ['Human', 60, 0]].forEach(([race, hp_missing, more]) =>
  near(Calc.evaluate(G, { weapon: sword }, { race, hp_missing }).lethality - Calc.evaluate(G, { weapon: sword }, { race }).lethality, more));
// Dryad's Vital Power: 5% per 1,000 health on burn, poison, black hole and lightning
const wood = { weapon: { name: 'Excalibur', ores: [['Galaxite', 15], ['Kitsunite', 15], ['Aidaite', 20]] }, chestplate: { name: 'Dark Knight Chestplate', ores: [['Aidaite', 20]], enhance: 9 } }, tree = Calc.evaluate(G, wood, { race: 'Dryad' }), man = Calc.evaluate(G, wood, { race: 'Human' });
assert(tree.hp >= 1000); ['fire_dps', 'blackhole_dps', 'lightning_dps'].forEach(k => near(tree[k] / man[k], 1 + 0.05 * Math.min(10, Math.floor(tree.hp / 1000)))); near(tree.explosion_dps, man.explosion_dps);
// Glacier Explosion: 50% on a crit (the ore's text); a Golemite's Starfall doesn't get the weapon's Galaxite on top
near(G.game._ore_index.get('Frost Star').stats.glacier_chance.max, 50);
const falls = w => { const r = Calc.evaluate(G, { weapon: w, golem1: { ores: [['Frost Star', 5], ['Galaxite', 5]], level: 25 } }, {}); return r.starfall_dps / r.unforged_damage; };
near(falls(sword), falls({ name: 'Excalibur', ores: [['Aidaite', 50]] }));
}

// the newer races: what always works
{
  const as = (race, name, ores = [['Aidaite', 40]], x = {}) => Calc.evaluate(G, Object.assign({ weapon: { kind: 'weapon', name, ores, enhance: 9 } }, x), { race, with_skills: true }), axe = "Executioner's Greataxe";
  const lash = (race, with_skills) => Calc.evaluate(G, { weapon: { kind: 'weapon', name: axe, ores: [['Aidaite', 40]], enhance: 9 } }, { race, with_skills, macro: true }), k0 = lash('Krampus', false), k1 = lash('Krampus', true);
  near(k0.chain_lash_dps, k0.unforged_damage * 0.75 * 0.35 * k0.attack_rate); near(k0.total_dps, lash('Human', false).total_dps + k0.chain_lash_dps + k0.race_moves_dps); near(k1.total_dps, lash('Human', true).total_dps + k1.chain_lash_dps + k1.race_moves_dps); assert(k1.chain_lash_dps > k0.chain_lash_dps); near(lash('Human', true).chain_lash_dps, 0);
  near(as('Ice Dwarf', axe).lethality, as('Ice Dwarf', "Devil's Deed").lethality + 0.1); near(as('Ice Dwarf', axe).atk_speed, as('Ice Dwarf', "Devil's Deed").atk_speed + 0.1);
  const light = n => Object.fromEntries([['helmet', 'Light Helmet'], ['chestplate', 'Light Chestplate'], ['leggings', 'Light Leggings']].slice(0, n).map(([k, v]) => [k, { kind: k, name: v, ores: [] }]));
  const w2 = as('Wendigo', axe, undefined, light(2)), w3 = as('Wendigo', axe, undefined, light(3)); near(w3.lethality, w2.lethality + 0.1); near(w3.life_steal, w2.life_steal + 5); near(w3.forged_damage, w2.forged_damage);
  near(w2.weapon_dps / w2.attack_rate / (1 - w2.skills_busy) / w2.forged_damage / (1 + w2.lethality) / w2.crit_blend, 2 / (1 + 1 / 1.14));
  const fw = ores => { const r = as('Frost Wyrm', axe, ores); return r.weapon_dps / r.attack_rate / (1 - r.skills_busy) / r.forged_damage / (1 + r.lethality) / r.crit_blend; }; near(fw([['Gargantuan', 40]]), 1.1); near(fw([['Aidaite', 40]]), 1);
}
// how you play: macroing leaves out dashes, blocks and parries, not heavy attacks
{
  const play = (race, o = {}, g = legend) => Calc.evaluate(G, g, Object.assign({ race }, o)), extra = r => r.race_moves_dps / r.unforged_damage;
  near(extra(play('Krampus')), 0.5); near(extra(play('Frost Wyrm')), 0.525); near(extra(play('Demon')), 0.1575); near(extra(play('Human')), 0);
  const wd = play('Wendigo', { blocks: 0.1 }); near(wd.race_moves_dps, (wd.total_dps - wd.race_moves_dps) * 0.05 + wd.unforged_damage * 0.1);
  for (const r of ['Krampus', 'Wendigo']) { const a = play(r, { macro: true, blocks: 1 }); near(extra(a), r === 'Krampus' ? 0.25 : 0); near(a.gear_score, play(r).gear_score); assert(a.total_dps < play(r).total_dps); }
  near(play('Human', { macro: true }).total_dps, play('Human').total_dps); near(play('Human').total_dps, m0.total_dps);   // (Constellation only needs a fight: the user, 2026-12-24)
}
// Echotite's echo is a full second swing, crit and Lethality too (the user, 2026-12-24), more often with a Dagger; getting hit makes a Krampus' skills come back sooner
const echo = (name, rows, n = 15) => { const r = Calc.evaluate(G, { weapon: { name, ores: [['Aidaite', 50 - n], ['Echotite', n]], rows } }, {}); return r.reverberation_dps / r.weapon_dps; }; near(echo('Excalibur', []), 9 / 101); near(echo('Excalibur', [['lethality', 100]]), 9 / 101); near(echo('Dagger', []), 21 / 101); near(echo('Dagger', [], 5), 3 / 101); assert.strictEqual(echo('Dagger', [], 4), 0);   // (a tenth of it at 10% of the mix: the user, 2026-12-25)
   // (the engine's rolls are 0 to 100)
// ... and every hit of a skill can echo, only that hit and never the whole skill (the user, 2026-12-27); the simulated fight agrees, with a skill of many hits (Mutilate) as well
const echoed = Calc.evaluate(G, { weapon: { name: "Executioner's Greataxe", ores: [['Aidaite', 28], ['Echotite', 12]] } }, { mastery: 100, with_skills: true }); assert(echoed.skills_dps > 0); near(echoed.reverberation_dps / (echoed.weapon_dps + echoed.skills_dps), 9 / 101);
{ const Sim = require('../app/sim.js'), items = { weapon: { name: 'Dagger', ores: [['Aidaite', 28], ['Echotite', 12]] } }, o = { mastery: 100, with_skills: true }, r = Calc.evaluate(G, items, o), row = Sim.run(G, items, o, 600).parts.find(p => p[0] === 'reverberation');
  assert(r.skills_used.includes('Mutilate')); near(r.reverberation_dps / (r.weapon_dps + r.skills_dps), 21 / 101); near(row[2], row[1], 0.06); }
const kr = hits_taken => Calc.evaluate(G, bare, { with_skills: true, race: 'Krampus', hits_taken }); near(kr(1).skills_dps / kr(0).skills_dps, 1.3);

// sigils, Polar Shift and Constellation go past the caps (the build maker, 2026-12-25), everything else stops there; the gear score has none of them
{ const full = [['lethality', 1000], ['crit_dmg', 1000], ['atk_speed', 1000]], at = (ores, x) => Calc.evaluate(G, Object.assign({ weapon: { name: 'Excalibur', ores, rows: full } }, x), {}), plain = at([['Kitsunite', 50]]), both = at([['Fireatacckite', 15], ['Frost Star', 15], ['Kitsunite', 20]]);
  [['lethality', 3, 0.0213, 0.025], ['crit_dmg', 1.5, 0.016, 0.025], ['atk_speed', 1.5, 0.016, 0.025]].forEach(([k, cap, sigils, polar]) => { near(plain[k], cap); near(both[k], cap + sigils + polar, 1e-3); });
  near(at([['Kitsunite', 50]], { golem1: { ores: [['Frost Star', 10]], level: 25 } }).crit_dmg, 1.5 + 0.025 * 0.28); assert(at([['Kitsunite', 50]], { helmet: { name: "Dreadhorn's Helmet", ores: [['Aidaite', 40]] } }).atk_speed > 1.5); }

// Bizzarite at 10% (the game's forge preview, 2026-12-25): marks 3% of hits for 1.5%, dodges 1.2%; all of it at 30%. With Galaxite the dodge is 15% and the mark 22.5% at any share from 10%; less than 10% does nothing
{ const biz = (n, o, gal) => Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Kitsunite', 50]] }, chestplate: { name: "Juggernaut's Chestplate", ores: [['Bizzarite', n], ['Kitsunite', 60 - n]] }, helmet: { name: "Dreadhorn's Helmet", ores: gal ? [['Galaxite', 4], ['Kitsunite', 36]] : [['Kitsunite', 40]] } }, Object.assign({ hits_taken: 0.5 }, o));
  const mark = (n, gal) => biz(n, {}, gal).weapon_dps / biz(n, { hits_taken: 0 }, gal).weapon_dps;
  [[5, 0], [6, 1.2], [18, 12]].forEach(([n, want]) => near(biz(n).defence.void_phase, want)); assert.deepStrictEqual([5, 6, 18].map(n => biz(n, {}, true).defence.void_phase), [0, 15, 15]);
  near(mark(5), 1); assert(mark(6) > 1 && mark(6) < 1.015 && mark(18) > 1.05 && mark(18) < 1.15 && mark(6, true) > mark(6) && mark(18, true) > mark(6, true)); }

// Graven Might in Golemites: 1.8% Lethality and Attack Speed each, with a Graveyard weapon only (a build maker, 2026-12-25)
{ const adds = name => { const w = { weapon: { name, ores: [['Kitsunite', 40]] } }, r = Calc.evaluate(G, Object.assign({ golem1: gol, golem2: gol }, w), {}), n = Calc.evaluate(G, w, {}); return [r.lethality - n.lethality, r.atk_speed - n.atk_speed]; };
  const grave = adds("Executioner's Greataxe"), other = adds("Devil's Deed"); near(grave[0], 0.045); near(other[0], 0.009); near(grave[1] - other[1], 0.036); }

// on the DPS dummy (the user, 2026-12-27): a hit of 225.87, a Frost Wyrm at mastery 70 with nothing else on
{ const r = Calc.evaluate(G, { weapon: { name: 'Cultist Dagger', quality: 98, enhance: 0, ores: [['Singularity', 3]] } }, { race: 'Frost Wyrm', mastery: 70 }), hit = r.forged_damage * (1 + r.lethality); near(hit, 225.87);
  // Luck in place of Cooldown on Roll Dice: from mastery 100 on, whichever gives more, never both. It doubles the chance of a 6, then of a 5, and so on
  const dice = (mastery, cooldowns, skills) => Calc.evaluate(G, { weapon: { name: 'Cultist Dagger', enhance: 9, ores: [['Singularity', 3]] } }, { mastery, cooldowns, skills, with_skills: true });
  assert(dice(100, [5, 5, 0]).skills_used.includes('Roll Dice (Luck)')); assert(dice(99, [0, 0, 0]).skills_used.includes('Roll Dice')); assert.strictEqual(dice(100, [5, 5, 5]).skills_used.filter(n => /^Roll Dice/.test(n)).length, 1);
  let left = 1, mean = 0; for (const n of [6, 5, 4, 3, 2, 1]) { const c = Math.min(1, 2 / n) * left; mean += n * c; left -= c; }
  const typed = dice(100, [5, 5, 0], { Dagger: [null, null, [464 + 174 * (mean + 2 + 1 / 3), 1.392]] }); near(dice(100, [5, 5, 0]).total_dps, typed.total_dps); assert(dice(100, [5, 5, 5]).total_dps >= typed.total_dps * 0.9999);
  near(hit * Calc.SKILLS['Roll Dice'][1], 1048 + 393 * [1, 2, 3, 4, 5, 7].reduce((t, n) => t + n + 2, 0) / 6, 0.003); }   // (the first hit, then 393 for each eye of the die and 2 more; a 6 counts as 7)

// Reverberation on an accessory: Eclipse only, 1 to 4% at every level, the highest one counts, on swings and on every hit of a skill
{ const wear = (...v) => Object.assign({}, legend, Object.fromEntries(['ring', 'necklace'].slice(0, v.length).map((k, n) => [k, { kind: k, name: 'Eclipse ' + k[0].toUpperCase() + k.slice(1), enhance: 9, rows: [['reverberation', v[n]]] }]))), at = (v, o) => Calc.evaluate(G, wear(...v), Object.assign({ mastery: 100 }, o));
  const none = at([0]), one = at([4]), can = (name, n) => Calc.traits(G, { kind: 'ring', name, enhance: n }).filter(t => t[0] === 'reverberation');
  near(one.reverberation_chance, 0.04); near(one.total_dps - none.total_dps, one.reverberation_dps); assert(one.reverberation_dps > 0); near(at([4, 2]).total_dps, one.total_dps); { const s = at([4], { with_skills: true }), n = at([0], { with_skills: true }); near(s.skills_dps, n.skills_dps); near(s.reverberation_dps, 5 / 101 * (s.weapon_dps + s.skills_dps)); near(s.total_dps - n.total_dps, s.reverberation_dps); }
  assert.deepStrictEqual([can('Eclipse Ring', 0), can('Eclipse Ring', 9), can('Dusk Ring', 9)], [[['reverberation', 1, 4]], [['reverberation', 1, 4]], []]); assert.strictEqual(Calc.enhanceTo(G, wear(3).ring, 3).rows[0][1], 3); }

// a Golemite is as rare as its main ore, and one of 9 Kitsunite and 1 Bismuth has what the game shows (the user's screenshots, 2026-12-25)
const golem = (...ores) => require('../app/engine.js').golem(ores.map(([name, amount]) => ({ name, amount })), G.game);
assert.strictEqual(golem(['Invertite', 4], ['Aidaite', 3], ['Moon Stone', 3]).rarity, 'Mythic'); assert.strictEqual(golem(['Fierce Jade', 3], ['Aidaite', 3], ['Moon Stone', 3], ['Bismuth', 1]).rarity, 'Divine'); assert.strictEqual(golem(['Fierce Jade', 9], ['Bismuth', 1]).rarity, 'Rare');
{ const s = golem(['Kitsunite', 9], ['Bismuth', 1]).stats; [['smite_dmg', 0.15], ['smite_chance', 0.15], ['fire_dmg', 0.12], ['fire_chance', 0.15], ['blast_dmg', 0.21], ['blast_chance', 0.12], ['lightning_dmg', 0.24], ['lightning_chance', 0.18], ['atk_speed', 0.054]].forEach(([k, v]) => near(s[k], v)); }

// more attack speed never means less damage
let before = 0;
for (let v = 0; v <= 100; v += 5) {
  const r = Calc.evaluate(G, Object.assign({}, legend, { weapon: { name: "Executioner's Greataxe", ores: legend.weapon.ores }, ring: { rows: [['atk_speed', v]] } }), {});
  assert(r.total_dps >= before - 1e-6, `attack speed ${v}`); before = r.total_dps;
}

// a belt has one main stat; a Kitsune's bonuses are not in the gear score, another race's are
const belt = stat => Calc.evaluate(G, Object.assign({}, legend, { belt: { main: 20, stat } }), {});
near(belt().lethality, m0.lethality + 0.2); near(belt().crit_dmg, m0.crit_dmg); near(belt('crit_dmg').crit_dmg, m0.crit_dmg + 0.2); near(belt('crit_dmg').lethality, m0.lethality);
near(Calc.evaluate(G, legend, { race: 'Kitsune' }).gear_score, m0.gear_score); assert(Calc.evaluate(G, legend, { race: 'Frost Wyrm' }).gear_score > m0.gear_score * 1.02);
// Bismuth in armor: its regeneration and Vital Power are whole from 10% on, its damage stats a tenth
const bis = n => Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Aidaite', 50]], rows: [['fire_dmg', 30], ['fire_chance', 50], ['fire_time', 3]] }, chestplate: { name: "Juggernaut's Chestplate", ores: [['Aidaite', 60 - n], ['Bismuth', n]], enhance: 9 } }, {});
const fromOres = r => (r.defence.regen - r.hp / 100) / (1 + r.defence.vitality / 100); near(fromOres(bis(6)), 6); near(fromOres(bis(18)), 6); near(bis(6).lethality - bis(0).lethality, 0.015);
const vital = Math.floor(bis(6).hp / 500) / 100; assert(vital > 0.05 && bis(6).fire_dps > 0); near(bis(6).fire_dps / bis(0).fire_dps, 1 + vital);
// full Shogun: three blocks make the next hit deal 150% more, one hit only, with skills too; nothing without blocks or with a piece missing
{ const o = { mastery: 100, with_skills: true }, a = Calc.evaluate(G, post, o), b = Calc.evaluate(G, post, { ...o, blocks: 0.3 }), swing = a.weapon_dps / (a.attack_rate * (1 - a.skills_busy)), gain = (b.total_dps - a.total_dps) / 0.1 / 1.5;
  assert(a.skills_used.length === 2 && gain > swing && gain < swing * 3);   // (between a swing and a skill's hit, mostly swings)
  near(Calc.evaluate(G, post, { ...o, blocks: 1e6 }).focus_dps, 1.5 * (a.weapon_dps + a.skills_dps)); }   // (never more than every hit)
const shogun = Calc.evaluate(G, post, { blocks: 0.3 }), still = Calc.evaluate(G, post, {}); near(shogun.total_dps - still.total_dps, 0.1 * 1.5 * still.weapon_dps / still.attack_rate); near(Calc.evaluate(G, legend, { blocks: 0.3 }).total_dps, m0.total_dps);
// full Voidstrider: the first hit after a dash deals 30% more: with skills the first hit of each one, without them one swing every 3 s; a Wendigo's dash is 15% on the biggest hit. Neither when macroing
{ const at = (n, o) => Calc.evaluate(G, { weapon: post.weapon, ...Object.fromEntries([['helmet', "'s Helmet"], ['chestplate', "'s Chestplate"], ['leggings', "'s Leggings"]].map(([k, x], i) => [k, { name: i < n ? 'Voidstrider' + x : 'Light ' + x.slice(3), ores: [['Aidaite', 15]] }])) }, o);
  const dash = at(3, {}), stand = at(3, { macro: true }); near(dash.nuke, stand.nuke * 1.15);   // (Mightfall hits twice, and only the first gets the 30%)
  near(dash.total_dps - stand.total_dps, 0.3 / 3 * stand.weapon_dps / stand.attack_rate); near(at(2, {}).nuke, at(2, { macro: true }).nuke);
  near(at(2, { race: 'Wendigo' }).nuke, at(2, { race: 'Wendigo', macro: true }).nuke * 1.15);
  { const s = { mastery: 100, with_skills: true, cooldowns: [5, 5, 5], fight: true }, d = at(3, s), m = at(3, { ...s, macro: true }), p = d.fight.pick;
    assert(p.casts.length && d.skills_dps); near(d.focus_dps, 0.3 * p.first); assert(p.first <= p.dps); near(at(2, s).focus_dps || 0, 0);
    if (d.skills_used.join() === m.skills_used.join()) { near(d.total_dps - m.total_dps, d.focus_dps); } }
  const w = at(3, { race: 'Wendigo' }); near(w.nuke * w.attack_rate / w.weapon_dps, dash.nuke * dash.attack_rate / dash.weapon_dps * 1.15 * 1.14 / (2 / (1 + 1 / 1.14))); }   // (the enemy is under half health; a normal hit has the average of that)
// ores that lock the type, in tens; straight swords are gambled on with 1/1/1/1
assert.deepStrictEqual(["Devil's Deed", 'Falchion', 'Dagger', "Juggernaut's Chestplate", 'Shogun Helmet', 'Shogun Leggings', 'Grave Maker'].map(n => Calc.lockCount(G, n)), [50, 4, 3, 60, 40, 50, 20]);

// the best build: the right amounts, every rune and accessory filled, no stat far over its cap, and better than the builds in the Discord
const you = { mastery: 100, night: true }, count = i => i.ores.reduce((t, x) => t + x[1], 0);
t = Date.now();
// Armor Smith's Vitality is an achievement too, and the best one for a tank
const smith = Calc.evaluate(G, legend, { achievement: 'Vitality +25%' }); near(smith.defence.vitality, m0.defence.vitality + 25); near(smith.total_dps, m0.total_dps, 0.02); assert(G.achievements.includes('Vitality +25%'));
// a real build against the game's own numbers (2026-12-24): 29,941 health, gear score 32,673. Its Kokorite Golemite takes 1.5% off, and bonuses that need a fight are not in the gear score
const real = {"weapon": {"name": "Excalibur", "ores": [["Fireatacckite", 15], ["Frost Star", 15], ["Kitsunite", 15], ["Bismuth", 5]], "rows": [["lethality", 26], ["crit_dmg", 28], ["life_steal", 55], ["atk_speed", 31]], "enhance": 8}, "helmet": {"name": "Dreadhorn's Helmet", "ores": [["Aidaite", 3], ["Invertite", 3], ["Takenokoishi", 3], ["Galaxite", 1]], "rows": [["vitality", 10], ["vitality", 10]], "enhance": 7}, "chestplate": {"name": "Juggernaut's Chestplate", "ores": [["Aidaite", 3], ["Invertite", 3], ["Bizzarite", 1], ["Fierce Jade", 3]], "rows": [["vitality", 10], ["vitality", 10]], "enhance": 7}, "leggings": {"name": "Juggernaut's Leggings", "ores": [["Aidaite", 3], ["Invertite", 3], ["Fierce Jade", 3], ["Ewalkerite", 1]], "rows": [["vitality", 20]], "enhance": 7}, "necklace": {"name": "Eclipse Necklace", "rows": [["atk_speed", 13.3], ["crit_dmg", 12.3], ["lethality", 11.8]], "main": 33.3}, "earring": {"name": "Eclipse Earring", "rows": [["vitality", 18.6], ["lethality", 11.3]]}, "ring": {"name": "Eclipse Ring", "rows": [["atk_speed", 12.8], ["crit_dmg", 22.7], ["vitality", 16]], "main": 33.3}, "belt": {"name": "Eclipse Belt", "rows": [["atk_speed", 0], ["vitality", 16.2], ["lethality", 12.1]], "main": 24.7, "stat": "crit_chance"}, "golem1": {"name": "Golemite", "ores": [["Aidaite", 3], ["Fierce Jade", 3], ["Bismuth", 1], ["Moon Stone", 3]], "level": 1}, "golem2": {"name": "Golemite", "ores": [["Aidaite", 3], ["Fierce Jade", 3], ["Kokorite", 3], ["Bismuth", 1]], "level": 1}};
const seen = Calc.evaluate(G, real, { race: 'Dragon', achievement: 'Attack Speed +16%', mastery: 100 }); near(seen.hp, 29941); near(seen.gear_score, 32673); near(seen.defence.lasting, 15.3);
// ... and with a piece taken off
[['helmet', 25250, 18164], ['chestplate', 19965], ['leggings', 21493], ['ring', 28000], ['golem2', 30668]].forEach(([s, gs, hp]) => {
  const r = Calc.evaluate(G, Object.assign({}, real, { [s]: undefined }), { race: 'Dragon', achievement: 'Attack Speed +16%', mastery: 100 }); near(r.gear_score, gs); if (hp) { near(r.hp, hp); near(r.defence.lasting, 14); }
});
// ... with the belt off, belt and ring off (the real numbers of the game, 2026-12-24), its gauntlet earring, and another weapon
const dragon = { race: 'Dragon', achievement: 'Attack Speed +16%', mastery: 100 }, noBelt = Object.assign({}, real, { belt: undefined });
near(Calc.evaluate(G, noBelt, dragon).gear_score, 30483); near(Calc.evaluate(G, noBelt, dragon).hp, 28647); near(Calc.evaluate(G, Object.assign({}, noBelt, { ring: undefined }), dragon).gear_score, 26065);
near(Calc.evaluate(G, Object.assign({}, real, { earring: Object.assign({}, real.earring, { main: 24.7, stat: 'Gauntlet' }) }), dragon).gear_score, 32673);
near(Calc.evaluate(G, Object.assign({}, real, { weapon: { name: 'Coffin Lid', ores: [['Echotite', 50]], quality: 98 } }), dragon).gear_score, 18772);
near(Calc.evaluate(G, real, { race: 'Dragon', achievement: '', mastery: 100 }).gear_score, 31494);   // (no achievement)
// Eclipse's +20% explosion damage starts at two pieces
const boom = n => Calc.evaluate(G, Object.assign({ weapon: { name: 'Excalibur', ores: [['Echotite', 50]] } }, Object.fromEntries(['necklace', 'ring', 'belt'].slice(0, n).map(s => [s, { name: 'Eclipse ' + s, main: 0 }]))), {}).explosion_dps;
near(boom(1), boom(0)); near(boom(2), boom(0) * 1.2); near(boom(3), boom(2));
// constellations: off = none, on = the average, with a range from the worst (no damage at all) to the best; the shared list stays as it was
{ const E = require('../app/engine.js'), list = JSON.stringify(E.CONSTELLATIONS), items = { weapon: { name: 'Excalibur', ores: [['Aidaite', 45]] }, chestplate: { name: "Juggernaut's Chestplate", ores: [['Aidaite', 60]] } }, dps = o => Calc.evaluate(G, items, o).total_dps;
  const [low, high] = Calc.starRange(G, items, {}); near(low, dps({ stars: false })); assert(low < dps({}) && dps({}) < high); near(dps({ stars: true }), dps({}));
  assert.strictEqual(Calc.starRange(G, items, { stars: false }), null); assert.strictEqual(Calc.starRange(G, { weapon: items.weapon }, {}), null); assert.strictEqual(JSON.stringify(E.CONSTELLATIONS), list);
  assert(require('../app/sim.js').run(G, items, { stars: false }, 600).dps < require('../app/sim.js').run(G, items, {}, 600).dps); }
// Super Nova is whole from 10% Fireatacckite (three build makers in the Discord, 2026-12-31)
[[5, 0.6], [10, 0.6], [15, 0.6]].forEach(([n, chance]) => near(Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Galaxite', 15], ['Fireatacckite', n], ['Aidaite', 35 - n]] } }, {}).parts.procs.supernova_chance, chance));
// Fireatacckite with Galaxite: Super Nova only, no Black Hole or Rainbow Wave
{ const r = Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Galaxite', 15], ['Fireatacckite', 15], ['Bismuth', 5], ['Aidaite', 15]] } }, {}); assert(r.supernova_dps > 0); assert.strictEqual(r.blackhole_dps, 0);
  assert(Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Galaxite', 15], ['Bismuth', 5], ['Aidaite', 30]] } }, {}).blackhole_dps > 0); }
// all four: Super Nova and Black Hole x1.6, but not Bismuth's Rainbow Wave (60% of the weapon's damage is the hole, 125% the wave); in the simulated fight too
{ const four = ['necklace', 'earring', 'ring', 'belt'], wear = (ores, n) => Object.assign({ weapon: { name: 'Excalibur', ores } }, Object.fromEntries(four.slice(0, n).map(s => [s, { name: 'Eclipse ' + s, main: 0 }]))), on = (ores, n) => Calc.evaluate(G, wear(ores, n), {});
  const up = (ores, k) => { const a = on(ores, 0), b = on(ores, 4); assert(a[k] > 0); near(on(ores, 3)[k], a[k]); near(b.total_dps - a.total_dps, b[k] - a[k]); return b[k] / a[k]; };
  near(up([['Galaxite', 15], ['Fireatacckite', 15], ['Aidaite', 20]], 'supernova_dps'), 1.6); near(up([['Galaxite', 15], ['Aidaite', 35]], 'blackhole_dps'), 1.6); near(up([['Galaxite', 15], ['Bismuth', 5], ['Aidaite', 30]], 'blackhole_dps'), (0.6 * 1.6 + 1.25) / 1.85);
  for (const [k, ores] of [['supernova', [['Galaxite', 15], ['Fireatacckite', 15], ['Aidaite', 20]]], ['blackhole', [['Galaxite', 15], ['Bismuth', 5], ['Aidaite', 30]]]]) { const [bare, set] = [0, 4].map(n => require('../app/sim.js').run(G, wear(ores, n), {}, 600).parts.find(p => p[0] === k)); assert(set[1] > bare[1] * 1.15); near(set[2] / bare[2], set[1] / bare[1], 0.02); } }
// a Golemite with 10% Bismuth passes on 30% of Vital Power, two of them no more than one (the burn of the boss fight on 2026-12-24: 489 a tick from 1,025.38 and Dragon's 45%)
const lid = x => Calc.evaluate(G, Object.assign({}, real, { weapon: { name: 'Coffin Lid', ores: [['Echotite', 50]], quality: 98, rows: [['atk_speed', 900]] } }, x), dragon).fire_dps, plainG = { ores: [['Aidaite', 10]], level: 1 };
near(lid({}) / lid({ golem1: plainG, golem2: plainG }), 489 / (1025.38 * 0.45), 0.01);
// Lightning stops at 250%; a Golemite's Ancient Poison, Starfall or Stellar Mark doesn't add to the weapon's (trait caps sheet)
const bolt = { ores: [['Marblite', 4], ['Kitsunite', 3], ['Tetrinite', 3]], level: 1 }, bolts = (n, x) => Calc.evaluate(G, Object.assign({ weapon: { name: 'Excalibur', ores: [['Marblite', 17], ['Kitsunite', 17], ['Tetrinite', 16]], rows: [['lightning_dmg', n]] } }, x), {}).lightning_dmg;
near(bolts(10), 2.2); near(bolts(100), 2.5); near(bolts(30, { golem1: bolt, golem2: bolt }), 2.5);
[['Tetrinite', 'ancient_poison_dmg', 0.5], ['Frost Star', 'starfall_dmg', 1.25], ['Frost Star', 'stellar_mark_dmg', 1.5]].forEach(([ore, stat, most]) => {
  const g = { ores: [[ore, 10]], level: 1 }, of = (w, x) => Calc.evaluate(G, Object.assign({ weapon: { name: 'Excalibur', ores: [[w, 50]] } }, x), {})[stat];
  near(of(ore, { golem1: g, golem2: g }), most); assert(of('Echotite', { golem1: g }) > 0); near(of('Echotite', { golem1: g, golem2: g }), of('Echotite', { golem1: g }));
});
// a burn doesn't start again while it burns: 5 s of it, then the wait for the next
const burn = Calc.evaluate(G, { weapon: { name: 'Excalibur', ores: [['Kitsunite', 10]] } }, {}); near(burn.fire_dps, burn.unforged_damage * 0.4 * 5.5 / (5 + 1 / (0.5 * burn.attack_rate)), 0.01);
// accessory traits: two on each piece with few rerolls, better rolls at the limit
// only the ores there are: never more than there is; with few of them only what they can lock, and nothing from almost none
const bag = { Fireatacckite: 14, Kitsunite: 14, Invertite: 60, 'Fierce Jade': 45, Aidaite: 45, Bismuth: 20, Galaxite: 9 };
const spend = r => { const m = {}; Object.values(r.items).forEach(p => (p.ores || []).forEach(([n, a]) => { m[n] = (m[n] || 0) + a; })); return m; };

// comparing armor: every combination, best first; the winner is what the calculator says it is, and its set bonus counts
const worn = { weapon: { name: "Devil's Deed", ores: [['Galaxite', 22]] }, helmet: { name: 'Light Helmet', ores: [['Aidaite', 10]] } };
t = Date.now();
const arm = Calc.armors(G, worn, {}, 'dps');
console.log('armor', Date.now() - t, 'ms', arm[0].names.join(' + '), Math.round(arm[0].dps));
const as = n => Calc.evaluate(G, Object.assign({}, worn, Object.fromEntries(Calc.ARMOR.map((s, i) => [s, { name: n[i], ores: [['Aidaite', 10]] }])))).total_dps;
near(as(arm[0].names), arm[0].dps);
assert(arm[0].dps > as(['Light Helmet', 'Wolf Chestplate', 'Dreadhorn\'s Leggings']));
assert.strictEqual(Calc.armors(G, { weapon: worn.weapon }, {}, 'dps').length, 0);
const have = { Kokorite: 5, Gold: 30, Aidaite: 4 };
const own = Calc.optimize(G, items, {}, { slot: 'weapon', count: 22, objective: 'dps', allowed, have });
assert(own[0].ores.every(m => m[1] <= have[m[0]]));
assert.strictEqual(Calc.optimize(G, items, {}, { slot: 'weapon', count: 99, objective: 'dps', allowed, have }).length, 0);
// accessories: the level gives the main stat (the wiki's own +0 and +9 numbers) and the range of the traits; going up and down changes nothing
{
  for (const a of data.accessories.accessories) near(Calc.mainAt(G, a.name, 9), parseFloat(a.max), 0.01);
  const old = { kind: 'ring', name: 'Eclipse Ring', enhance: 0, main: 33.3, rows: [['atk_speed', 12.8], ['crit_dmg', 22.7], ['vitality', 16]] }, at = (i, n) => ({ ...i, ...Calc.enhanceTo(G, i, n) }), plain = i => i.rows.map(r => r.slice(0, 2));
  assert.strictEqual(Calc.accLevel(G, old), 9); const nine = at(old, 9); assert.deepStrictEqual([nine.main, plain(nine)], [33.3, old.rows]);
  const four = at(nine, 4); assert.deepStrictEqual([four.main, plain(four), four.shut.length], [24.5, [['atk_speed', 9.4]], 2]);   // (12.8 / 1.9 x 1.4)
  assert.deepStrictEqual(plain([0, 7, 2, 9].reduce(at, nine)), old.rows); assert.strictEqual(Calc.accLevel(G, at(nine, 0)), 0);
  assert.strictEqual(Calc.accLevel(G, { kind: 'earring', name: 'Eclipse Earring', enhance: 0, main: 0, rows: [['vitality', 18.6], ['lethality', 11.3]] }), 9);   // (its main stat was never filled in: from its traits)
  assert.strictEqual(at({ kind: 'ring', name: 'Silver Ring', enhance: 9, main: 8.6, rows: [] }, 9).enhance, 6);
  assert.deepStrictEqual(Calc.traits(G, { ...old, enhance: 6 }).find(t => t[0] === 'crit_dmg'), ['crit_dmg', 9.6, 19.2]);
  const up = Calc.upgrades(G, { ring: four }, {}, 'ehp', []).find(u => /^Enhance \+4 to \+9/.test(u.text)); assert(!up || up.item.main === 33.3);
}
// runes: the same as their lines typed in, only in open sockets (+3, +6, +9), and only traits a piece can roll
const rune = (n, rows) => ({ name: n, main: [], rows }), sword = x => ({ weapon: Object.assign({ kind: 'weapon', name: 'Excalibur', ores: [['Bismuth', 22]], rows: [], quality: 100, enhance: 6 }, x) });
const inlaid = [rune('Drain Edge', [['lethality', 15]]), rune('Drain Edge', [['atk_speed', 18]])], dpsOf = x => Calc.evaluate(G, sword(x), {}).total_dps;
assert.strictEqual(dpsOf({ runes: inlaid }), dpsOf({ rows: [['lethality', 15], ['atk_speed', 18]] }));
assert.strictEqual(dpsOf({ runes: inlaid.concat(rune('Drain Edge', [['crit_dmg', 15]])) }), dpsOf({ runes: inlaid }));
assert.strictEqual(dpsOf({ runes: [null, inlaid[1]] }), dpsOf({ rows: [['atk_speed', 18]] }));
assert(!Calc.traits(G, { kind: 'ring', name: 'Eclipse Ring' }).some(t => t[0] === 'lethality'));
assert(!Calc.traits(G, { kind: 'necklace', name: 'Eclipse Necklace' }).some(t => t[0] === 'vitality'));
assert.deepStrictEqual(Calc.traits(G, { kind: 'belt', name: 'Eclipse Belt' }).find(t => t[0] === 'lethality'), ['lethality', 5, 14.3]);
// the swaps that help most together: each gives what it says, the EHP stays above what is asked, and no luckier rolls are counted
{
  const you = { race: 'Dragon', achievement: 'Attack Speed +16%', mastery: 100 }, ores = ['Bismuth', 'Galaxite', 'Aidaite', 'Frost Star', 'Vanegos', 'Invertite'], worn = Object.fromEntries(Object.entries(real).map(([k, v]) => [k, { kind: k.replace(/\d/, ''), ...v }])), base = Calc.evaluate(G, worn, you);
  const l = Calc.improve(G, worn, you, { objective: 'dps', allowed: ores, roll: 0.5, min_ehp: base.ehp }); assert(l.length && l.length <= 10);
  let on = worn, o = you, was = base; for (const x of l) { if (x.item) on = { ...on, [x.slot]: x.item }; else o = x.o; const r = Calc.evaluate(G, on, o); near(r.total_dps, x.dps); near(r.ehp, x.ehp); if (x.free) assert(r.ehp > was.ehp * 1.019 && r.total_dps >= was.total_dps * 0.9994, x.text); else near(100 * (r.total_dps / was.total_dps - 1), x.gain); was = r; }
  assert(was.ehp >= base.ehp && !l.some(x => /Enhance|Quality|Level/.test(x.text)));
  const single = Math.max(...(() => { const all = []; Calc.upgrades(G, worn, you, 'dps', ores, 0.5, [], x => { if (x.r.ehp >= base.ehp) all.push(x.r.total_dps); }); return all; })()); assert(was.total_dps >= single * 0.999);
  // the same traits with other rolls, and every weapon
  const [low, mid, high] = [0, 0.5, 1].map(f => Calc.atRolls(G, worn, you, f)); assert(low.total_dps < mid.total_dps && mid.total_dps < high.total_dps);
  const w = Calc.weapons(G, worn, you, 'dps'); assert(w.length === 100 && w.every((x, i) => !i || w[i - 1].value >= x.value)); near(w.find(x => x.name === worn.weapon.name).dps, base.total_dps);
}
// the newer races: 30% with a Draconic weapon, past the caps (a profile in the Discord, 2026-12-31); Dragon's own bonus only with a Colossal Sword (the wiki, 2026-12-25)
{
  const as = (race, name, x) => Calc.evaluate(G, { weapon: { kind: 'weapon', name, ores: [['Aidaite', 40]], ...x } }, { race }), a = as('Frost Wyrm', 'Solaria'), b = as('Frost Wyrm', 'Hell Slayer'), h = as('Human', 'Hell Slayer');
  near(a.lethality - b.lethality, 0.1); near(a.atk_speed - b.atk_speed, 0.1); near(b.lethality - h.lethality, 0.35); near(b.atk_speed - h.atk_speed, 0.2);
  near(as('Frost Wyrm', 'Solaria', { rows: [['atk_speed', 400], ['lethality', 900]] }).atk_speed, 1.8); near(as('Frost Wyrm', 'Solaria', { rows: [['lethality', 900]] }).lethality, 3.3);
  near(as('Dragon', 'Excalibur').lethality - as('Human', 'Excalibur').lethality, 0.25); near(as('Dragon', 'Solaria').lethality - as('Human', 'Solaria').lethality, 0.1); near(as('Dragon', 'Solaria').atk_speed, as('Human', 'Solaria').atk_speed);
}
// a build as people write it in the Discord
{
  const read = t => { const r = Calc.readBuild(G, t); return r.groups.map(g => `${g.slot}|${g.name}|${g.ores.map(o => o.n + ' ' + (o.ore ? o.ore + (o.sure ? '' : '?') : '??' + o.said) + (o.or ? '/' + o.or : '')).join(', ')}${g.percent ? '|%' : ''}`).concat(r.race || []).join('\n'); };
  assert.strictEqual(read('Weapon: DD: 15 Fireattack, 15 Frost star, 5 Bis/Gal Moon Spear: 9 Kits DKG: 4/6 Fireattack (less good)  Tank: Helmet: 12 Takenokoshi, 7 Ewalk (Dreadhorn) Chestplate: 18 Bizzarite, 6 Gal (Jugg) Leggings: 15 Merf, 5 Bismuth'),
    "weapon|Devil's Deed|15 Fireatacckite?, 15 Frost Star, 5 Bismuth/Galaxite\nweapon|Moon Crescent Spear|9 Kitsunite\nweapon|Dark Knight's Gauntlets|4 Fireatacckite?\nhelmet|Dreadhorn's Helmet|12 Takenokoishi?, 7 Ewalkerite\nchestplate|Juggernaut's Chestplate|18 Bizzarite, 6 Galaxite\nleggings||15 Merfarukite, 5 Bismuth");
  assert.strictEqual(read('**Juggernaut Chestplate:** 18 Frost Core and 6 Ewalkerite **Final Stats:** Helmet: 2311.35 Health: 29762 EHP: 122590 Skill Damage: 60% **Golems:** 3 Frost Star and 1 Bismuth +4.15%'), "chestplate|Juggernaut's Chestplate|18 Frost Core, 6 Ewalkerite\ngolem||3 Frost Star, 1 Bismuth");
  assert.strictEqual(read('30% fire 30% fs 30% inv 10% bis'), '||30 Fireatacckite, 30 Frost Star, 30 Invertite, 10 Bismuth|%');
  assert.strictEqual(read('Executioners Great Axe +9\nInvertite x12\nFrost Star x12\nRace: Dragon'), "weapon|Executioner's Greataxe|12 Invertite, 12 Frost Star\nDragon");
  assert.strictEqual(read('EGA: 12 Moonite, 4 Bizmuth'), "weapon|Executioner's Greataxe|12 ??Moonite, 4 Bismuth?");   // (never dropped without a word)
  assert.strictEqual(read('hello 25 people, i got 3 crit runes'), ''); assert.strictEqual(read(''), '');
}
// what to upgrade next: every line is one change that really gives what it says, the biggest gain first
{
  const you = { race: 'Dragon', achievement: 'Attack Speed +16%', mastery: 100 }, ores = ['Bismuth', 'Galaxite', 'Aidaite', 'Ewalkerite'], worn = Object.fromEntries(Object.entries(real).map(([k, v]) => [k, { kind: k.replace(/\d/, ''), ...v }])), base = Calc.evaluate(G, worn, you), up = Calc.upgrades(G, worn, you, 'dps', ores);
  assert(up.length > 5 && up.every((u, i) => u.gain > 0 && (!i || up[i - 1].gain >= u.gain)));
  up.forEach(u => near(100 * (Calc.evaluate(G, u.item ? { ...worn, [u.slot]: u.item } : worn, u.o || you).total_dps / base.total_dps - 1), u.gain));
  const nine = up.find(u => u.slot === 'weapon' && /^Enhance \+8 to \+9, with a rune in the new socket/.test(u.text)); assert(nine && nine.item.enhance === 9 && nine.item.runes.filter(Boolean).map(r => r.name).join() === 'Drain Edge');
  assert(up.every(u => !(u.slot === 'weapon' && /Ewalkerite/.test(u.text)) && !/Forge it with/.test(u.text) || u.item.ores.every(m => ores.includes(m[0]) || worn[u.slot].ores.some(x => x[0] === m[0]))));
  const wrong = { ...worn, earring: { name: 'Eclipse Earring', kind: 'earring', ores: [], rows: [], main: 24.7, stat: 'Gauntlet' } }, right = Calc.upgrades(G, wrong, you, 'dps', []).find(u => u.slot === 'earring' && /^One for a Colossal Sword/.test(u.text)); assert(right.gain > 5 && right.item.stat === 'Colossal Sword');
  const bare = { weapon: { ...worn.weapon, rows: [], runes: [], enhance: 6 } }, list = Calc.upgrades(G, bare, you, 'dps', []); assert(list.some(u => /^A rune in the empty socket/.test(u.text)) && list.some(u => /^Wear an? .*(Ring|Belt|Earring)/.test(u.text)));
  assert(!Calc.upgrades(G, worn, you, 'dps', []).some(u => /empty socket/.test(u.text)));   // (its runes were typed in by hand)
  // another weapon with the same mix, and one you have: that one itself, not mixed up with what you wear
  const spare = { id: 'x', kind: 'weapon', name: worn.weapon.name, ores: worn.weapon.ores, rows: worn.weapon.rows, quality: 100, enhance: 9 }, alts = Calc.upgrades(G, worn, you, 'dps', [], 1, [spare]);
  assert(alts.some(u => u.slot === 'weapon' && /^Forge this in place of/.test(u.text) && u.item.name !== worn.weapon.name)); assert.strictEqual(alts.find(u => /^Wear this one/.test(u.text)).item, spare);
  assert.strictEqual(Calc.evaluate(G, worn, you).total_dps, base.total_dps);   // (nothing you wear was changed)
  // Ward Patch: blocked damage adds up with the ores' to at most 80%, the highest chance counts; nothing for damage or gear score
  const patch = (n, chance) => ({ name: 'Ward Patch', main: [['shield_chance', chance], ['shield', n]], rows: [] }), two = { ...worn, helmet: { ...worn.helmet, runes: [patch(20, 33), patch(18, 20)] } }, w = Calc.evaluate(G, two, you);
  near(w.defence.shield, base.defence.shield + 38); near(w.defence.shield_chance, 70); near(w.gear_score, base.gear_score); near(w.total_dps, base.total_dps);
  const all = Object.fromEntries(Object.entries(worn).map(([k, v]) => [k, Calc.ARMOR.includes(k) ? { ...v, runes: [patch(28, 33), patch(28, 33)] } : v])), a = Calc.evaluate(G, all, you); near(a.defence.shield, 80); near(a.ehp / base.ehp, (1 - 0.7 * base.defence.shield / 100) / (1 - 0.7 * 0.8));
  const lone = Calc.evaluate(G, { helmet: { ...worn.helmet, ores: [['Invertite', 10]], runes: [patch(18, 20), patch(28, 33)] } }, you).defence; near(lone.shield_chance, 33); near(lone.shield, 46);
  const ward = Calc.upgrades(G, worn, you, 'ehp', []).filter(u => /^Ward Patch in all 2/.test(u.text)); assert.strictEqual(ward.length, 1); assert(ward[0].ehp > 50); assert.deepStrictEqual(ward[0].item.rows, worn[ward[0].slot].rows);
  // healing: Life Steal of each normal hit (at most 8% of health a hit) and regeneration; where the Life Steal comes from
  near(base.heal_per_hit, Math.min(base.forged_damage * base.life_steal / 100, base.hp * 0.08)); near(base.heal_ps, base.heal_per_hit * base.attack_rate + base.defence.regen); assert(base.heal_per_hit > 1000 && Math.abs(base.defence.regen - 321.2) < 0.5);   // (321 a second: the health bar in a raid)
  const drain = n => ({ ...worn, weapon: { ...worn.weapon, enhance: 9, rows: [], runes: Array.from({ length: n }, () => ({ name: 'Drain Edge', main: Calc.bestRoll('Drain Edge'), rows: [] })) } }), steal = n => Calc.breakdown(G, drain(n), you).life_steal;
  near(steal(3).total - steal(2).total, 28); near(steal(3).from.find(f => f[0] === 'Runes')[1], 84); assert(Calc.evaluate(G, drain(3), you).heal_ps > Calc.evaluate(G, drain(2), you).heal_ps); near(Calc.CAP.life_steal, 100);
  assert.deepStrictEqual(Calc.bestRoll('Thunder Shard'), [['lightning_dmg', 100], ['lightning_chance', 60], ['lightning_cooldown', 2]]);   // (a short cooldown is the good roll)
  assert(data.runes.every(r => !/\?/.test(r.text) && !/ I+:/.test(r.text)) && Object.keys(Calc.RUNES).every(n => data.runes.some(r => r.name === n)));
}

// the slow searches
part(3, () => {
const best = Calc.optimize(G, items, {}, { slot: 'weapon', count: 22, objective: 'dps', allowed });
console.log('optimizer', Date.now() - t, 'ms', Math.round(best[0].value), JSON.stringify(best[0].ores));
assert.strictEqual(best[0].ores.reduce((s, m) => s + m[1], 0), 22);
for (const a of allowed) for (const b of allowed) if (a < b) {
  const v = Calc.evaluate(G, { weapon: { name: "Devil's Deed", quality: 100, ores: [[a, 7], [b, 15]] } }).total_dps;
  assert(v <= best[0].value * 1.0001, `${a} + ${b} beats the optimizer`);
}
});
part(1, () => {
const made = Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, traits: 'some' }), M = Calc.evaluate(G, made.items, made.o);
console.log('best build', Date.now() - t, 'ms', Math.round(M.total_dps), 'dps', Math.round(M.hp), 'hp', made.items.weapon.name, made.o.race);
for (const s of ['weapon', ...Calc.ARMOR]) { const i = made.items[s]; assert.strictEqual(count(i), Calc.lockCount(G, i.name)); assert(i.ores.length <= 4 && i.enhance === 9); assert.strictEqual(new Set(i.ores.map(x => x[0])).size, i.ores.length); }
assert.deepStrictEqual(Calc.ARMOR.map(s => made.items[s].rows), Calc.ARMOR.map(() => [['vitality', 30], ['shield_chance', 33], ['shield', 84]]));   // (three Ward Patch runes)
assert(made.runes.length === 3 && made.runes.every(l => new Set(l.map(x => x[0])).size === 3));
for (const s in Calc.ACCESSORIES) { const i = made.items[s]; assert(i.name.startsWith('Eclipse')); assert.strictEqual(new Set(i.rows.map(r => r[0])).size, 3); assert(!i.rows.some(r => r[0] === (s === 'belt' ? i.stat : Calc.ACCESSORIES[s]))); }
for (const [k, s] of Object.entries(Calc.breakdown(G, made.items, made.o))) assert(!s.cap || s.total < s.cap * 1.2, `${k} ${s.total} of ${s.cap}`);   // (one start of the search: 9 to 15% too much crit is common there, old rules or new, and no single swap gained over 0.2%)
const mult = s => Calc.multiplier(G, made.items[s].ores); console.log('multipliers', ['weapon', ...Calc.ARMOR].map(s => mult(s).toFixed(1)).join(' / ')); assert(mult('chestplate') > 23 /* (23.9 to 27 by the seed, for builds as good) */ && mult('chestplate') >= mult('leggings') && mult('leggings') >= mult('helmet'));
// ores with the same share are where the multiplier does most: no trade gives the chestplate (then the leggings) a better one for free (the user, 2026-12-25)
for (const [k, q] of [['chestplate', 'leggings'], ['chestplate', 'helmet'], ['leggings', 'helmet']]) made.items[k].ores.forEach((m, i) => made.items[q].ores.forEach((x, j) => {
  const a = made.items[k].ores, z = made.items[q].ores, part = (l, n) => l[n][1] / l.reduce((t, y) => t + y[1], 0), put = (l, n, name) => l.map((y, p) => p === n ? [name, y[1]] : y);
  if (a.some(y => y[0] === x[0]) || z.some(y => y[0] === m[0]) || Math.abs(part(a, i) - part(z, j)) > 0.02 || Calc.multiplier(G, put(a, i, x[0])) <= Calc.multiplier(G, a) + 1e-9) return;
  const r = Calc.evaluate(G, Object.assign({}, made.items, { [k]: Object.assign({}, made.items[k], { ores: put(a, i, x[0]) }), [q]: Object.assign({}, made.items[q], { ores: put(z, j, m[0]) }) }), made.o);
  assert(r.balance < M.balance * 0.9999, `${x[0]} belongs in the ${k}, ${m[0]} in the ${q}`); }));
assert(M.balance > 1.3 * 104367);   // (the best of the Discord's Eclipse builds in this calculator, 2026-12-22)
// a race's own bonus counts on top of the cap
near(Calc.breakdown(G, { weapon: { name: 'Excalibur', ores: [['Aidaite', 45]] } }, { race: 'Kitsune' }).crit_dmg.cap, 165); near(Calc.breakdown(G, { weapon: { name: 'Excalibur', ores: [['Aidaite', 45]] } }, {}).crit_dmg.cap, 150);
// several searches together: the best of each type
for (const g of ['golem1', 'golem2']) { const l = made.items[g].ores.slice().sort((a, b) => a[1] - b[1])[0], o = Object.assign({}, made.items, { [g]: Object.assign({}, made.items[g], { ores: made.items[g].ores.map(x => x === l ? ['Bismuth', 1] : x) }) }); assert(l[1] > 1 || l[0] === 'Bismuth' || Calc.evaluate(G, o, made.o).balance < made.value * 0.991, g + JSON.stringify(made.items[g].ores)); }   // (Bismuth as the small ore when it costs nearly nothing)
const two = Calc.mergeBuilds([made, Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, weapon: 'Dagger' }), null]); assert(two.value >= made.value && new Set([two, ...two.others].map(x => x.type)).size === two.others.length + 1); assert.strictEqual(Calc.mergeBuilds([null]), null);
// the second round starts from what the others found: never worse, and its answer is what the calculator says
const joined = Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, traits: 'some', from: [made], seed: 5 }); assert(joined.value >= made.value * 0.995); near(Calc.evaluate(G, joined.items, joined.o).balance, joined.value);
});
part(2, () => {
const dag = Calc.bestBuild(G, {}, you, { objective: 'dps', allowed: now, weapon: 'Dagger', enhance: 4, races: ['Demon', 'Imp'] }); assert(['Demon', 'Imp'].includes(dag.o.race) && count(dag.items.weapon) === 3 && dag.runes.length === 1 && dag.items.helmet.enhance === 4 && !dag.others.length);
const keep = Calc.bestBuild(G, { ring: { id: 'x', name: 'Eclipse Ring', main: 5, rows: [] } }, Object.assign({ race: 'Orc' }, you), { objective: 'dps', allowed: now, weapon: "Devil's Deed", keep: true });
assert(keep.items.ring.id === 'x' && !keep.items.belt && keep.o.race === 'Orc' && keep.items.weapon.name === "Devil's Deed" && keep.items.golem1);
});
part(2, () => {
assert.strictEqual(Calc.bestBuild(G, {}, you, { objective: 'ehp', allowed: now, weapon: 'Dagger' }).o.achievement, 'Vitality +25%');
});
part(4, () => {
const luck = traits => Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, weapon: 'Dagger', traits }), three = [undefined, 'some', 'limit'].map(luck);
assert.deepStrictEqual(three.map(b => Object.keys(Calc.ACCESSORIES).map(s => b.items[s].rows.length).join('')), ['2222', '3333', '3333']); assert(three[0].value < three[2].value);
console.log('few / some / limit', three.map(b => Math.round(b.value)).join(' / '), JSON.stringify(three[2].items.ring.rows), JSON.stringify(three[0].items.ring.rows));
// a number: that far from the lowest to the highest roll; and how far the worn ones are
const ringOf = rows => ({ ring: { name: 'Eclipse Ring', kind: 'ring', main: 33.3, rows } });
near(Calc.rolls(G, ringOf([['atk_speed', 13.3], ['crit_dmg', 11.4], ['vitality', 15.7]])), 0.5, 0.01); assert.strictEqual(Calc.rolls(G, ringOf([['atk_speed', 13.3]])), null);
const midway = Calc.upgrades(G, ringOf([['atk_speed', 13.3], ['crit_dmg', 11.4]]), {}, 'ehp', [], 0.5).filter(u => u.slot === 'ring').map(u => u.text); assert(midway.some(t => /Vitality 15\.7%/.test(t)) && !midway.some(t => /20%/.test(t)), midway.join());
});
part(3, () => {
const mineB = Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, have: bag }), spent = spend(mineB);
for (const n in spent) assert(spent[n] <= bag[n], `${spent[n]} ${n} of ${bag[n]}`);
assert(!mineB.left.length); console.log('from my ores', JSON.stringify(spent));
const small = Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, have: { Aidaite: 20 } }); assert(small.items.weapon && spend(small).Aidaite <= 20); console.log('few ores', JSON.stringify(spend(small)), 'left', small.left.join());
assert.strictEqual(Calc.bestBuild(G, {}, you, { objective: 'balance', allowed: now, have: { Aidaite: 1 } }), null);
});
part(5, () => {
const nuke = Calc.bestBuild(G, {}, you, { objective: 'nuke', min_ehp: 30000, allowed: now });
// the biggest hit wants full Shogun; a least health is kept to; a weapon type and lower enhancing are kept to
assert.strictEqual(Calc.fullSet(Calc.ARMOR.map(s => nuke.items[s].name)), 'Shogun'); assert(nuke.ehp > 29850);
for (const s in Calc.ACCESSORIES) assert(nuke.items[s].name.startsWith('Eclipse'));
});
part(4, () => {   // the Ranking page: every ore exists, the lists leave out what they say, and each is sorted
const known = G.data.calc.ores.ores.map(x => x.name), first = {};
for (const k of ['end', 'base']) {
  const b = Calc.rankingBuild(k), ores = Object.values(b.items).flatMap(i => (i.ores || []).map(x => x[0])), l = Calc.weapons(G, b.items, Object.assign({ with_skills: true, stars: false }, b.o), 'dps');
  assert(ores.every(n => known.includes(n)), k); assert(l.length === 100 && l[0].dps > 0 && l.every((x, i) => !i || l[i - 1].dps >= x.dps)); first[k] = l[0];
}
assert(first.end.dps > first.base.dps); assert.strictEqual(first.end.name, "Executioner's Greataxe"); assert(first.end.skills.length);
console.log('ranking', Object.values(first).map(x => `${x.name} ${Math.round(x.dps)}`).join(', '));
});
part(4, () => {   // the Ranking page's best builds (tools/make_builds.js): every type in every list, no ore a list leaves out, and playing yourself is never worse than macroing
const lists = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '..', 'app', 'builds.json'), 'utf8')), known = G.data.calc.ores.ores.map(x => x.name), types = [...new Set(G.data.calc.weapons.weapons.map(w => w.type))].sort();
const value = (r, k) => Calc.evaluate(G, r.items, r.o)[k], of = (l, t) => lists[l].find(r => r.type === t);
for (const r of lists.play.concat(lists.nuke)) for (const k of ['total_dps', 'nuke', 'ehp']) {   // dashing on its own: without it and without parries is the same as macroing
  const at = o => Calc.evaluate(G, r.items, Object.assign({}, r.o, o))[k];
  assert.strictEqual(at({ dash: false, blocks: 0 }), at({ macro: true })); assert(at({ dash: false }) <= at({}));
}
const plain = ['balance', 'balance_play', 'gs', 'macro', 'macro_late', 'macro_noinv', 'nuke', 'play', 'play_late', 'play_noinv', 'tank'], goals = { nuke: 'nuke', tank: 'ehp', balance: 'balance', balance_play: 'balance', gs: 'gear_score' };
assert.deepStrictEqual(Object.keys(lists).sort(), plain.flatMap(k => [k, k + '_avg', k + '_high']).sort());
for (const k of plain) for (const t of types) {   // lower accessory rolls: really those rolls, better than the max build with its rolls lowered (but for its rare trait), and never above higher rolls
  const [mid, high, max] = ['_avg', '_high', ''].map(x => of(k + x, t)), key = goals[k] || 'total_dps';
  assert(Math.abs(Calc.rolls(G, mid.items) - 0.5) < 0.02 && Math.abs(Calc.rolls(G, high.items) - 0.75) < 0.02, k + t); assert(value(mid, key) <= value(high, key) * 1.001 && value(high, key) <= value(max, key) * 1.001, `${k} ${t}: ${[mid, high, max].map(r => Math.round(value(r, key)))}`);
  for (const [r, far] of [[mid, 0.5], [high, 0.75]]) if (!JSON.stringify(max.items).includes('reverberation')) assert(value(r, key) >= Calc.evaluate(G, Calc.itemsAt(G, max.items, far), max.o)[key] * 0.995, `${k} ${t} ${far}: the max build does better`);
}
for (const k in lists) {
  const out = /noinv/.test(k) ? ['Invertite'] : /late/.test(k) ? ['Invertite', 'Aidaite', 'Ewalkerite'] : [];
  assert.deepStrictEqual(lists[k].map(r => r.type).sort(), types, k);
  for (const r of lists[k]) { assert.deepStrictEqual(Object.values(r.state.mix), Object.keys(r.state.mix).map(x => r.items[x].ores), 'a new search starts from the same build'); assert.strictEqual(G.game._weapon_index.get(r.items.weapon.name).type, r.type); assert(Object.values(r.items).flatMap(i => i.ores || []).every(x => known.includes(x[0]) && !out.includes(x[0])), k + r.type); }
}
for (const r of lists.macro) {   // "All weapons": each in the build of its type, where that build's own weapon is the best one
  const l = Calc.weapons(G, r.items, r.o, 'dps', r.type); assert(l.length && l.every(w => w.type === r.type)); assert.strictEqual(l[0].name, r.items.weapon.name);
}
assert.strictEqual(lists.macro.reduce((n, r) => n + Calc.weapons(G, r.items, r.o, 'dps', r.type).length, 0), 100);
for (const t of types) {
  for (const x of ['', '_noinv', '_late']) assert(value(of('play' + x, t), 'total_dps') >= value(of('macro' + x, t), 'total_dps') * 0.9999, t + x);
  assert(value(of('balance_play', t), 'balance') >= value(of('balance', t), 'balance') * 0.9999, t); assert(value(of('nuke', t), 'nuke') > value(of('macro', t), 'nuke') && value(of('tank', t), 'ehp') > value(of('balance', t), 'ehp'), t);
}
});
console.log('all good');
