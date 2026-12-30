/* The app's calculator: a whole set of gear in, damage and health out, and the optimizer. No page in here, so the page, the
   optimizer's worker and tests/test_engine.js share it. Damage comes from engine.js (the wiki's calculator). */
var Calc = (function (E) {
  'use strict';
  var ARMOR = ['helmet', 'chestplate', 'leggings'];
  var ACCESSORIES = { necklace: 'vitality', earring: 'weapon_damage', ring: 'lethality', belt: 'belt' };
  var BELT = ['lethality', 'crit_dmg', 'crit_chance', 'vitality'];
  var SLOTS = ['weapon'].concat(ARMOR, Object.keys(ACCESSORIES), ['golem1', 'golem2']);
  // the stats a rune, accessory or extra line can have: [key, name, how several add up]
  var STATS = [['lethality', 'Lethality'], ['crit_chance', 'Critical Chance'], ['crit_dmg', 'Critical Damage'], ['atk_speed', 'Attack Speed'],
    ['weapon_damage', 'Weapon Damage'], ['vitality', 'Vitality'], ['life_steal', 'Life Steal'], ['reduction', 'Damage Reduction'],
    ['fire_dmg', 'Burn damage'], ['fire_chance', 'Burn chance', 'max'], ['fire_time', 'Burn time (s)', 'max', 1],
    ['poison_dmg', 'Poison damage'], ['poison_chance', 'Poison chance', 'max'], ['poison_time', 'Poison time (s)', 'max', 1],
    ['lightning_dmg', 'Lightning damage'], ['lightning_chance', 'Lightning chance', 'max'], ['lightning_cooldown', 'Lightning cooldown (s)', 'min', 1],
    ['blast_dmg', 'Explosion damage'], ['blast_chance', 'Explosion chance', 'max'],
    ['skill_dmg', 'Skill Damage'], ['skill_cdr', 'Skill cooldown reduction'], ['reverberation', 'Reverberation (hits twice)', 'max'], ['shield_chance', 'Block chance', 'max'], ['shield', 'Blocked damage']];
  var ARMOR_SMITH = [5, 10, 15, 20, 25].map(function (n) { return 'Vitality +' + n + '%'; });   // (an achievement the wiki's calculator leaves out)
  var ABILITIES = ['blast_dmg', 'blast_chance', 'fire_dmg', 'fire_chance', 'fire_time', 'poison_dmg', 'poison_chance', 'poison_time',
    'lightning_dmg', 'lightning_chance', 'lightning_cooldown'];
  // damage reduction of armor pieces themselves (from the community's armour calculator: the wiki doesn't list it; its 5.3 for the helmet had mastery's 4 in it: the game's profile, 2026-12-24)
  var SET_REDUCTION = { "Dreadhorn's Helmet": 1.3, "Juggernaut's Chestplate": 5, "Juggernaut's Leggings": 5 };
  // what a race does with heavy attacks and with dashes, in weapon damage a second, each used as soon as it is ready. Macroing has no dashes (the user, 2026-12-24)
  // shortcut: a dash every 3 s for the circles that come by chance (they have 3 s of cooldown themselves) and for full Voidstrider without skills; it can be done every 1.0 s (measured in the game 2026-12-27; Kitsune 0.78, ArchAngel 0.74; Surge takes off up to 75%), but a dash with no skill after it costs more swings than it gives, and no time lost to dashing; make it a field when somebody measures it
  var DASH_EVERY = 3, HEAVY = { 'Krampus': 2.5 / 10, 'Frost Wyrm': (1.75 + 3 * 0.75) / 10 };
  var DASH = { 'Krampus': 2.5 / 10, 'Frost Wyrm': 1.25 / 10, 'Ice Dwarf': 1.1 / 12, 'Demon': 3 * 0.45 * 0.35 / DASH_EVERY, 'ArchAngel': 3 * 0.45 * 0.5 / DASH_EVERY };
  // effects a hit sets off (not what comes by itself or when you are hit, and not Reverberation's echo: that deals damage only)
  var ON_HIT = ['explosion', 'fire', 'poison', 'smite', 'blackhole', 'lightning', 'smash', 'fox_claws', 'foxfire', 'archangel_smite', 'dark_smite', 'trident_toss', 'frost_slash',
    'glacier_explosion', 'starfall', 'stellar_mark', 'ancient_poison', 'prismatic_shift', 'meteor_shower', 'arcane_missile', 'supernova', 'soul_burn', 'chain_lash'].map(function (k) { return k + '_dps'; });
  var MASTERY = { 'Attack Speed': 'atk_speed', 'Critical Chance': 'crit_chance', 'Critical Damage': 'crit_dmg', 'Vitality': 'vitality', 'Life Steal': 'life_steal', 'Shield': 'reduction' };
  // each skill: [mastery level it opens at, damage in normal hits, seconds it takes, hits] (damage and hits: the "Damage Multiplier" column of a "Skills" sheet by build makers in the game's Discord,
  // = its "Total Damage Multiplier" x skill power x 0.8. Not the Total itself: Windcaller seen at 5.2, not 6.5 (a build maker, 2026-12-27), and Roll Dice below has the same 1.45 x 0.8 in it. theforge.gg gives the same for all 34 it lists;
  // the rest: theforge.gg)
  // Mutilate: 9.76 on the DPS dummy (the user, 2026-12-27: 2,199 to 2,212 from hits of 225.87), about 9 of its 12 hits; the user chose the sheet's number
  // Roll Dice: a first hit of 4.64, then 1.74 x (what the die shows + 2), a 6 counting as 7 (54 casts on the DPS dummy, hits of 225.87, 2026-12-28: always 1,048 first, then 1,179 / 1,572 / 1,965 / 2,358 / 2,751 / 3,537)
  // The die tries for a 6, then a 5, and so on; Luck at its most doubles each of those chances (the user, 2026-12-27): 4.67 on average in place of 3.5, if it is a fair die
  // Wavecut (the sheet: 4.8) and Armorbreaker (5.76): tested again by the sheet's maker, 2026-12-30
  var SKILLS = {
    'Trick Spinner': [0, 7.2, 1.525, 2], 'Mutilate': [40, 13.08, 1.942, 12], 'Roll Dice': [70, 14.5, 1.392, 2], 'Gap Closer': [0, 9, 1.154, 1], 'Leap Strike': [40, 5.2, 0.769, 1],
    'Fourfold Slash': [70, 15.72, 2.215, 5], 'Lightning Flash': [0, 8.4, 0.485, 2], 'Ishigiri': [40, 13.44, 0.862, 2], 'Rolling Slash': [70, 9.4, 0.831, 1], 'Wavecut': [0, 2.69, 1.071, 2],
    'Strikedown': [40, 4.8, 1.714, 3], 'Excalibur': [70, 7.2, 1.714, 1], 'Coresplitter': [0, 3.32, 1.202, 3], 'Earthbreaker': [40, 5.6, 1.44, 2], 'Unstoppable Force': [70, 5.48, 2.69, 11],
    'Thousand Punch': [0, 11.04, 0.972, 8], 'Dragon Kick': [40, 6.1, 1.056, 1], 'Falling Axekick': [70, 10.19, 1.528, 1], 'Batter': [0, 3.2, 1.19, 1], 'Rockshoot': [40, 8, 1.262, 3],
    'Groundbreaker': [70, 8.16, 1.964, 4], 'Rampage': [0, 6.48, 2.115, 5], 'War Cry': [40, 1.52, 1.923, 1], 'Leviathan Throw': [70, 9.92, 1.5, 3], 'Machbreaker': [0, 5.82, 1.923, 8],
    'Lightning Strike': [40, 4.8, 1.282, 4], 'Angel Split': [70, 7.52, 1.282, 1], 'Mightfall': [0, 3.68, 1.55, 2], 'Windcaller': [40, 5.2, 1.786, 1], 'Giant Slayer': [70, 0, 2.607, 1],
    'Guillotine': [0, 2.68, 1, 1], 'Executioner': [40, 6.31, 1.607, 4], 'Armorbreaker': [70, 7.1, 1.964, 3], 'Push Slash': [0, 4.64, 1.154, 2], 'Shield Charge': [40, 4.87, 1, 1], 'Tauntcry': [70, 1.52, 2.5, 1]
  };
  var LUCKY_DICE = 4.64 + 1.74 * (14 / 3 + 2 + 1 / 3);   // (a 6 one time in three)
  // enemies hit take so much more damage (%) for so many seconds: all damage, from the end of the cast
  var MARKS = { 'Armorbreaker': [30, 5], 'Batter': [45, 3] };
  // trait caps sheet, Discord guides, 2026-12-16
  var CAP = { reduction: 75, patience: 140, shield_chance: 70, shield: 80, phantom: 25, void_phase: 15, parry: 20, life_steal: 100, neg_vitality: 75, moon: 150 };
  var MAX_ORES = 4, BASE_HP = 100;
  // Fireatacckite's sigil (Forbidden Grimoire): 8 of every 15 s one of five buffs, so each one is there this much of the time, if you stand in it. In %, whole from 30% of the mix
  // shortcut: its +15% max Health is left out, like Aidaite's (Ursa Major): add both when health in a fight matters
  var SIGIL_TIME = 8 / 15 / 5, SIGIL = { lethality: 20, atk_speed: 15, crit_dmg: 15 }, SIGIL_BLAST = 0.5;

  function load(data) {
    var fight = JSON.parse(JSON.stringify(data.calc));
    fight.ores.ores.filter(function (o) { return o.name === 'Fireatacckite'; }).forEach(function (o) {
      Object.keys(SIGIL).forEach(function (k) { o.stats[k] = { base: SIGIL[k] * SIGIL_TIME / 10, max: SIGIL[k] * SIGIL_TIME, divisor: 100 }; });
    });
    var game = E.buildGameData(fight);
    // the same without what only builds up in a fight (sigils, Polar Shift, Constellation, Heaven's Ascent): the game's gear score leaves it out
    var calm = JSON.parse(JSON.stringify(data.calc));
    // for a dummy: Polar Shift (the user, 2026-12-30) and sigils ("Attacking creates a sigil") work on it, Constellation and Heaven's Ascent ("in combat") do not
    var quiet = JSON.parse(JSON.stringify(fight));
    quiet.ores.ores.forEach(function (o) { if (o.armor_stats) { delete o.armor_stats.constellation; delete o.armor_stats.heavens_ascent; } });
    var still = E.buildGameData(quiet);
    calm.weapons.weapons.forEach(function (w) { w.interval = w.listed || w.interval; });   // (the game's gear score leaves the pause after a combo out: 32,673 in the game, 2026-12-24)
    calm.ores.ores.forEach(function (o) {
      if (o.name === 'Frost Star') { ['lethality', 'crit_dmg', 'atk_speed'].forEach(function (k) { delete o.stats[k]; }); }
      if (o.armor_stats) { delete o.armor_stats.constellation; delete o.armor_stats.heavens_ascent; }
    });
    var pieces = {};
    data.armor.forEach(function (a) { pieces[a.name] = a; });
    var G = { data: data, game: game, calm: E.buildGameData(calm), pieces: pieces, golems: {}, achievements: data.calc.achievements.achievements.map(function (a) { return a.name; }).concat(ARMOR_SMITH) };
    G.still = Object.assign({}, G, { game: still, golems: {} });
    return G;
  }
  function slots(item) {
    return ((item && item.ores) || []).filter(function (o) { return o[0] && o[1] > 0; })
      .map(function (o) { return { name: o[0], amount: o[1] }; });
  }
  /* A trait starts at 10% of the mix with a tenth of its strength and is whole at 30%. */
  function strength(share) { return share < 0.1 - 1e-9 ? 0 : Math.min(1, 0.1 + (share - 0.1) * 4.5); }
  function setName(piece) {
    var best = '';
    Object.keys(E.ARMOR_SETS).forEach(function (k) { if (piece.indexOf(k) === 0 && k.length > best.length) { best = k; } });
    return best;
  }
  function pieceSlot(name) { return /(Chestplate|Armor)$/.test(name) ? 'chestplate' : /Leggings$/.test(name) ? 'leggings' : 'helmet'; }
  function race(G, name) {
    return G.data.races.filter(function (r) { return r.name.toLowerCase() === String(name).toLowerCase(); })[0] || {};
  }

  /* items: {slot: {name, ores: [[ore, amount]], quality, enhance, rows: [[stat, value]], main, level}};
     o: {race, achievement, mastery, skills: {weapon type: [[damage % of a hit, activation time in s], one for each skill: typed in, used instead of SKILLS]}, cooldowns: [level of the Cooldown upgrade, 0 to 5, of the first, second and third skill, with every weapon type, as mastery], skill_delay: [seconds from a skill being ready to you pressing it], with_skills (count the skills in SKILLS), hits_taken, damage_taken, hp_missing, allies, blocks (blocks and parries a second), dash (false: you never dash), macro (true: no dashes, blocks or parries), night (true unless it's false)} */
  /* The damage with each constellation in turn, complete the whole fight: [the lowest, the highest]; null when there is none or they are off */
  function starRange(G, items, o) {
    if (o && o.stars === false) { return null; }
    var all = E.CONSTELLATIONS.map(function (c, i) { return evaluate(G, items, Object.assign({}, o, { stars: i })).total_dps; }), low = Math.min.apply(null, all), high = Math.max.apply(null, all);
    return high > low * 1.0001 ? [low, high] : null;
  }
  function evaluate(G, items, o) {
    o = o || {};
    // dummy: nothing that needs a real fight: being hit, moving, traits that work "in combat", the hunt of a Frost Wyrm or Wendigo. What a hit sets off stays (the user, 2026-12-30)
    if (o.dummy && G.still) { return evaluate(G.still, items, Object.assign({}, o, { macro: true, hits_taken: 0, damage_taken: 0, hp_missing: 0, allies: 0 })); }
    if (o.stars === false || typeof o.stars === 'number') {   // constellations off, or only this one; otherwise their average, by how often each comes (the user, 2026-12-28)
      var was = E.CONSTELLATIONS.map(function (c) { return c.slice(); });
      E.CONSTELLATIONS.forEach(function (c, i) { if (o.stars === false) { c[1] = 0; } else { c[0] = i === o.stars ? 1 : 0; } });
      try { return evaluate(G, items, Object.assign({}, o, { stars: true })); } finally { E.CONSTELLATIONS.forEach(function (c, i) { c[0] = was[i][0]; c[1] = was[i][1]; }); }
    }
    if (o.macro) { o = Object.assign({}, o, { blocks: 0, dash: false }); }   // (standing still: no movement, dashes, blocks or parries)
    var add = {}, free = { lethality: 0, crit_dmg: 0, atk_speed: 0 }, FREE = Object.keys(free), golems = [], calmGolems = [], weapon = items.weapon || {}, wslots = slots(weapon);
    function put(k, v) {
      var how = (STATS.filter(function (s) { return s[0] === k; })[0] || [])[2];
      if (!(v > 0 || v < 0)) { return; }
      add[k] = how === 'max' ? Math.max(add[k] || 0, v) : how === 'min' ? Math.min(add[k] || Infinity, v) : (add[k] || 0) + v;
    }
    SLOTS.forEach(function (s) { lines(items[s]).forEach(function (r) { put(r[0], +r[1]); }); });
    var type = (G.game._weapon_index.get(weapon.name) || {}).type, mastery = G.data.mastery[type] || { skills: [], bonuses: [] };
    put('lethality', (+o.mastery || 0) * 0.1);   // (level 100's own "+10% damage" is these; the game's profile adds it up with Lethality, 2026-12-22)
    mastery.bonuses.forEach(function (b) { if (b[0] <= (+o.mastery || 0) && MASTERY[b[1]]) { put(MASTERY[b[1]], b[2]); } });
    Object.keys(ACCESSORIES).forEach(function (s) {
      var main = +(items[s] || {}).main || 0;
      if (s === 'earring' && items[s] && items[s].stat && items[s].stat !== type) { return; }   // ("+24.7% Gauntlet Damage": only for that weapon type; the game, 2026-12-24)
      put(s === 'belt' ? (items[s] || {}).stat || 'lethality' : s === 'earring' ? 'lethality' : ACCESSORIES[s], main);   // (a belt has one of BELT; an earring's "Gauntlet Damage" adds up with Lethality, to the same cap: a build maker saw it in the game, 2026-12-24)
    });
    if (ARMOR_SMITH.indexOf(o.achievement) >= 0) { put('vitality', parseFloat(o.achievement.slice(10))); }
    if (o.race === 'Wendigo' && lightPieces(G, items) === 3) { put('lethality', 10); put('life_steal', 5); }   // (Insatiable Hunger, doubled)
    var set = accessorySet(items);
    // Eclipse: explosions x1.2 from 2 pieces on (the game, 2026-12-24: 615.2 a hit from 1,025.38 with a 50% explosion)
    var blast = Object.keys(ACCESSORIES).filter(function (s) { return /^Eclipse/.test((items[s] || {}).name); }).length >= 2 ? 1.2 : 1, vital = 0;
    var night = o.night !== false;
    if (set === 'Dusk') { put('atk_speed', 10); put('weapon_damage', night ? 20 : 0); }
    ['golem1', 'golem2'].forEach(function (s) {
      var g = items[s];
      if (!g || !slots(g).length) { return; }
      var key = slots(g).map(function (x) { return x.name + x.amount; }).join(), made = G.golems[key] || (G.golems[key] = Object.assign(E.golem(slots(g), G.game), { calm: E.golem(slots(g), G.calm).stats })), st = Object.assign({}, made.stats), list = E.mergeSlots(slots(g), G.game.select_ore), shares = E.slotShares(list);
      list.forEach(function (x, i) {   // a Golemite has its ores' armor traits as well as their weapon traits
        if (x.name === 'Bismuth' && shares[i] >= 0.1 - 1e-9) { vital = Math.max(vital, made.scaling); }   // (the best one counts: burns of +6% with two of them, the game 2026-12-24)
        var ore = G.game._ore_index.get(x.name) || {}, d = (G.data.ores[x.name] || {}).defence || {}, k = strength(shares[i]) * made.scaling;
        put('vitality', (d.vitality || 0) * k); put('skill_dmg', (d.skill_dmg || 0) * k); put('neg_vitality', (d.neg_vitality || 0) * k);
        ['lethality', 'crit_chance', 'crit_dmg', 'atk_speed'].forEach(function (s) {
          if (!(ore.stats || {})[s] && (ore.armor_stats || {})[s]) { put(s, ore.armor_stats[s].max * k); }
        });
        // Graven Might and its like: only with a weapon of that kind (1.8% a Golemite from Invertite: a build maker, 2026-12-25)
        ['Graveyard', 'Holy', 'Hellbound'].forEach(function (c) {
          var s = (ore.armor_stats || {})['class_' + c.toLowerCase()];
          if (s && ((G.game._weapon_index.get(weapon.name) || {}).classes || []).indexOf(c) >= 0) { put('lethality', s.max * k); put('atk_speed', s.max * k); }
        });
      });
      st.level = +g.level || 0;
      golems.push(st); calmGolems.push(made.calm);
      FREE.forEach(function (k) { free[k] += made.stats[k] - made.calm[k]; });
    });
    // Frost Wyrm: +22% weapon damage against slowed enemies (skills too: a build maker in the Discord, 2026-12-24). Frost Star or a Chill Dust rune keeps them slowed
    // shortcut: only a slow that is nearly always on counts, not freezes and stuns; add those when their share of the time is known. Burning or poisoned: +10% (below)
    // Wendigo: +14% below half health, so the second half goes that much faster
    var list = E.mergeSlots(wslots, G.game.select_ore), shares = E.slotShares(list);
    // what goes past the caps: sigils and Polar Shift (the build maker, 2026-12-25), which are what the fight's ores have more than the calm ones. Constellation: in the engine
    FREE.forEach(function (k) { list.forEach(function (x, i) {
      function most(game) { return (((game._ore_index.get(x.name) || {}).stats || {})[k] || { max: 0 }).max; }
      free[k] += (most(G.game) - most(G.calm)) * strength(shares[i]) / 100;
    }); });
    var prey = o.dummy ? 1 : o.race === 'Frost Wyrm' && (list.some(function (x, i) { return x.name === 'Frost Star' && strength(shares[i]); }) || (weapon.runes || []).slice(0, sockets(weapon)).some(function (r) { return r && r.name === 'Chill Dust'; })) ? 1.22 : o.race === 'Wendigo' ? 2 / (1 + 1 / 1.14) : 1;
    var hp = health(G, items, o, add, wslots);
    var ab = {};
    ABILITIES.forEach(function (k) { ab[k] = (add[k] || 0) / (/_time$|_cooldown$/.test(k) ? 1 : 100); });
    var w = G.game._weapon_index.get(weapon.name);
    var raceName = String(o.race || '');
    var known = G.data.calc.races.races.filter(function (r) { return r.name.toLowerCase() === raceName.toLowerCase(); })[0];
    var build = {
      slots: wslots, weapon_name: weapon.name || '', quality: weapon.quality == null ? 100 : +weapon.quality, forge_level: +weapon.enhance || 0,
      race: known ? known.name : '', bonus_weapon_type: w ? w.type : '', achievement: ARMOR_SMITH.indexOf(o.achievement) < 0 && o.achievement || '',
      night: night, armor_lethality: (add.lethality || 0) / 100, armor_crit_chance: (add.crit_chance || 0) / 100, armor_crit_dmg: (add.crit_dmg || 0) / 100,
      free: free, reverberation: (add.reverberation || 0) / 100, armor_atk_speed: (add.atk_speed || 0) / 100, weapon_damage: (1 + (add.weapon_damage || 0) / 100) * prey - 1, abilities: ab, golemites: golems,
      armor_helmet: setName((items.helmet || {}).name || ''), armor_chestplate: setName((items.chestplate || {}).name || ''),
      armor_leggings: setName((items.leggings || {}).name || ''), armor_ores: ARMOR.map(function (s) { return slots(items[s]); }),
      hits_taken: +o.hits_taken || 0, damage_taken: +o.damage_taken || 0, hp_missing: (+o.hp_missing || 0) / 100, orc_lord_hp_missing: (+o.hp_missing || 0) / 100, allies: +o.allies || 0, max_hp: hp.hp
    };
    function run() {
      var r = E.calculate(build, G.game);
      r.chain_lash_dps = o.race === 'Krampus' ? r.unforged_damage * 0.75 * 0.35 * r.attack_rate : 0;   // (Chain Lash: 35% of hits, 75% weapon damage)
      r.total_dps += r.chain_lash_dps;
      if (o.dummy) { r.total_dps -= r.cursed_aura_dps; r.cursed_aura_dps = 0; }
      // Fireatacckite's Super Nova takes the place of Galaxite's Black Hole, and of the Rainbow Wave with it (the user and a build maker's calculator, 2026-12-27)
      if (r.supernova_dps > 0) { r.total_dps -= r.blackhole_dps; r.blackhole_dps = r.parts.procs.blackhole_dmg = 0; }
      return r;
    }
    var b = run();
    if (!o.dummy && o.race === 'Frost Wyrm' && prey === 1 && b.fire_dps + b.poison_dps > 0) { prey = 1.1; build.weapon_damage = (1 + (add.weapon_damage || 0) / 100) * prey - 1; b = run(); }
    // skills: at most two (there are two slots), only when they add damage. While one is being used nothing is swung, but every hit of it can set
    // off effects as a swing does, and those then take that hit's damage: chance x effect x weapon x skill (build makers in the game's Discord, 2026-12-22)
    // shortcut: a skill's damage is split evenly over its hits; no skill upgrades, nor what War Cry and Giant Slayer give you, add those when someone needs them
    var plain = b, hit = b.attack_rate ? b.weapon_dps / b.attack_rate : 0, interval = w && w.interval, effects = ON_HIT.reduce(function (t, k) { return t + (b[k] || 0); }, 0);
    var faster = (1 - Math.min(90, Math.max(0, add.skill_cdr || 0)) / 100) / (o.race === 'Krampus' ? 1 + 0.3 * (+o.hits_taken || 0) : 1), sets = [];
    b.skills_used = []; b.skills_dps = b.skills_busy = 0; b.skill_dmg = hp.skill_dmg;
    function use(m, i, lucky) {
      var typed = ((o.skills || {})[type] || [])[i], known = SKILLS[m[0]];
      var s = typed && typed[0] > 0 ? [typed[0] / 100, +typed[1] || 0]
        : o.with_skills && known && known[0] <= (+o.mastery || 0) ? [known[1], known[2]] : [0, 0], every = Math.max(m[2] * faster * (1 - 0.06 * Math.min(5, Math.max(0, !lucky && +(o.cooldowns || [])[i] || 0))), s[1]) + Math.max(0, +o.skill_delay || 0);   // (an upgrade: -6% a level, the wiki; the cooldown starts when the skill is pressed: the user, 2026-12-24)
      return { of: i, name: m[0] + (lucky ? ' (Luck)' : ''), swings: lucky ? LUCKY_DICE : s[0], cast: s[1], every: every, hits: known ? known[3] : 1, mark: MARKS[m[0]] };   // (each time it is used)
    }
    // a skill has one active upgrade (the game's Mastery page, 2026-12-27): Cooldown, or for Roll Dice Luck, which opens at mastery 100, when that gives more
    // shortcut: Bleed, Execute and the others are not counted; add them when it is known what they do
    var usable = mastery.skills.map(function (m, i) { return use(m, i); }).concat(mastery.skills.filter(function (m, i) { return m[0] === 'Roll Dice' && o.with_skills && +o.mastery >= 100 && !(((o.skills || {})[type] || [])[i] || [])[0]; }).map(function (m) { return use(m, mastery.skills.indexOf(m), true); })).filter(function (s) { return s.swings > 0; }).sort(function (x, y) { return y.swings - x.swings; });
    usable.forEach(function (a, i) { sets.push([a]); usable.slice(i + 1).forEach(function (c) { if (c.of !== a.of) { sets.push([a, c], [a, c, true]); } }); });
    // Full Voidstrider: the first hit within 2 s of a dash deals 30% more (the wiki; E-Walker in the game's Discord, 2026-12-27). With skills: a dash in the pause before each one, for its first hit; more dashes would cost swings
    var full = fullSet(ARMOR.map(function (s) { return (items[s] || {}).name; })), focus = full === 'Shogun' ? 1.5 : full === 'Voidstrider' && o.dash !== false ? 0.3 : 0, charges = focus && (full === 'Shogun' ? (+o.blocks || 0) / 3 : 1 / DASH_EVERY);
    var pick = null, echo = plain.weapon_dps ? plain.reverberation_dps / plain.weapon_dps : 0;   // (Reverberation: every hit of a skill is a hit of its own and can echo, as a swing does: the user, 2026-12-27)
    sets.forEach(function (list) {
      var together = list[2] === true, when = rhythm(list = list.slice(0, 2), together, plain.attack_rate ? Math.round(500 / plain.attack_rate) / 1000 : 0);   // (rounded: rhythm() keeps what it has worked out)
      function sum(f) { return list.reduce(function (t, s, i) { return t + f(s, i) * when.casts[i]; }, 0); }
      var p = { list: list, together: together, casts: when.casts, busy: Math.min(1, sum(function (s) { return s.cast; }) + when.wait), hits: sum(function (s) { return s.hits; }), swings: sum(function (s) { return s.swings; }) };
      if (p.busy - when.wait >= 1 - 1e-9) { return; }
      // Ewalkerite: so much a second, from the moment a skill is pressed (its cast too: the user, 2026-12-24), all spent on the next one
      p.boosts = when.free.map(function (f) { return (1 + hp.skill_dmg / 100) * (1 + Math.min(CAP.patience, hp.patience * f) / 100); });
      var bare = plain.attack_rate * (1 - p.busy);
      p.boost = sum(function (s, i) { return s.swings * p.boosts[i]; }) / p.swings;
      // Armorbreaker, Batter: what falls in the time the enemy takes more damage (swings, each skill, effects, everything else)
      p.marks = when.marked.map(function (x) { return 1 + when.more * x; }); p.swingMark = 1 + when.more * when.idle; p.timeMark = 1 + when.more * when.share; p.more = when.more; p.share = when.share;
      p.effectMark = (bare * p.swingMark + sum(function (s, i) { return s.swings * p.marks[i]; })) / (bare + p.swings);
      p.dps = hit * sum(function (s, i) { return s.swings * p.boosts[i] * p.marks[i]; });
      p.first = hit * sum(function (s, i) { return s.swings / s.hits * p.boosts[i] * p.marks[i]; });   // (the first hit of each)
      p.gain = (full === 'Voidstrider' ? focus * p.first : 0) + p.dps * (1 + echo) + (plain.weapon_dps + plain.reverberation_dps) * ((1 - p.busy) * p.swingMark - 1) + effects * ((bare + p.swings) * p.effectMark / plain.attack_rate - 1);   // (about: cooldowns left out)
      if (!pick || p.gain > pick.gain) { pick = p; }
    });
    if (pick && hit) {
      var r, left = plain.attack_rate * (1 - pick.busy), power = (left + pick.swings) / (left + pick.hits);   // (power: what a trigger is worth on average, in swings)
      w.interval = interval * plain.attack_rate / (left + pick.hits);
      try { r = run(); } finally { w.interval = interval; }
      if (pick.more) { Object.keys(r).forEach(function (k) { if (/_dps$/.test(k) && !/^(total|min|max)_/.test(k) && ON_HIT.indexOf(k) < 0) { r.total_dps += r[k] * (pick.timeMark - 1); r[k] *= pick.timeMark; } }); }
      r.total_dps += pick.dps * (1 + echo);
      ['weapon_dps', 'reverberation_dps'].forEach(function (k) { var own = plain[k] * (1 - pick.busy) * pick.swingMark; r.total_dps += own - r[k]; r[k] = own; });   // (the weapon itself and its echo, between the skills)
      r.reverberation_dps += pick.dps * echo;
      ON_HIT.forEach(function (k) { r.total_dps += r[k] * (power * pick.effectMark - 1); r[k] *= power * pick.effectMark; });
      r.marked = pick.more ? [100 * pick.more, 100 * pick.share] : null;
      if (r.total_dps > plain.total_dps) {
        r.skills_dps = pick.dps; r.skills_busy = pick.busy; r.skills_used = pick.list.map(function (s) { return s.name; }); r.skill_dmg = 100 * (pick.boost - 1);
        r.attack_rate = plain.attack_rate;   // (between the skills)
        b = r;
      }
    }
    list.forEach(function (x, i) { if (x.name === 'Fireatacckite') { blast *= 1 + SIGIL_BLAST * SIGIL_TIME * strength(shares[i]); } });
    if (blast > 1) { b.total_dps += b.explosion_dps * (blast - 1); b.explosion_dps *= blast; }
    // all four Eclipse pieces: Super Nova and Black Hole +60% (the wiki; that it needs all four: the user, 2026-12-27). Not Bismuth's Rainbow Wave, which the engine adds to the Black Hole
    // shortcut: that it multiplies, as the explosion bonus does, is not measured; correct it when somebody has seen it in the game
    var nova = set === 'Eclipse' ? 1.6 : 1, procs = b.parts.procs, wave = golems.reduce(function (t, g) { return t + (g.resonance_dmg || 0); }, 0) + (list.some(function (x, i) { return x.name === 'Bismuth' && strength(shares[i]); }) ? 1.25 : 0);
    var hole = procs.blackhole_dmg > 0 ? 1 + (nova - 1) * Math.max(0, 1 - wave / procs.blackhole_dmg) : 1;
    [['supernova_dps', nova], ['blackhole_dps', hole]].forEach(function (x) { b.total_dps += b[x[0]] * (x[1] - 1); b[x[0]] *= x[1]; });
    if (hp.vital) { vital = 1; }
    // Vital Power (Bismuth in armor, whole from 10% on; a Golemite gives its part): 1% per 500 health, up to 20%. A Dryad's own: 5% per 1,000, up to 50%
    var stronger = vital * Math.min(20, Math.floor(hp.hp / 500)) + (o.race === 'Dryad' ? Math.min(50, 5 * Math.floor(hp.hp / 1000)) : 0);
    if (stronger) {
      ['fire_dps', 'poison_dps', 'blackhole_dps', 'lightning_dps'].forEach(function (k) { var more = b[k] * stronger / 100; b[k] += more; b.total_dps += more; });
    }
    // (a Wendigo howls on a parry, and its dash marks the enemy: +15% for 4 of 12 s)
    var wendigo = o.race === 'Wendigo';
    b.race_moves_dps = o.dummy ? 0 : b.unforged_damage * (b.skills_dps ? pick.timeMark : 1) * ((HEAVY[o.race] || 0) + (o.dash === false ? 0 : DASH[o.race] || 0) + (wendigo ? +o.blocks || 0 : 0)) + (wendigo && o.dash !== false ? b.total_dps * 0.15 * 4 / 12 : 0);
    b.total_dps += b.race_moves_dps;
    b.hp = hp.hp; b.ehp = hp.ehp; b.defence = hp;
    // Full Shogun: after 3 blocks or parries the next hit deals 150% more, a swing or the first hit of a skill, whichever comes first, and only that one hit (the user, 2026-12-27)
    var big = mastery.skills.reduce(function (t, m) { var s = SKILLS[m[0]]; return s && s[0] <= (+o.mastery || 0) ? Math.max(t, s[1] * (1 + focus / s[3])) : t; }, 1 + focus);
    b.nuke = hit * big * (1 + hp.skill_dmg / 100) * (1 + Math.min(CAP.patience, hp.patience ? CAP.patience : 0) / 100) * (wendigo ? 1.14 / prey * (o.dash === false ? 1 : 1.15) : 1);   // (Ewalkerite charged up; a Wendigo's enemy is under half health, and its dash multiplies: E-Walker)
    if (charges) {   // (on average it falls on an average hit: the swings between the skills and every hit of those)
      var rate = b.attack_rate * (1 - b.skills_busy) + (b.skills_dps ? pick.hits : 0);
      b.focus_dps = full === 'Voidstrider' && b.skills_dps ? focus * pick.first : rate ? focus * Math.min(1, charges / rate) * (b.weapon_dps + b.skills_dps) : 0;
      b.total_dps += b.focus_dps;
    }
    b.life_steal = hp.life_steal;
    b.heal_limit = hp.hp * 0.08;
    b.heal_per_hit = Math.min(b.forged_damage * hp.life_steal / 100, b.heal_limit);
    b.forged_damage /= prey;   // (what the weapon itself says)
    b.steal_ps = b.heal_per_hit * b.attack_rate * (1 - b.skills_busy); b.heal_ps = b.steal_ps + hp.regen;   // (a second; what skills heal is not known, so not counted)
    // √(DPS × effective health): the weapon's own hits, and health with only damage reduction. No shields, dodges, parries, effects that trigger on hit
    // or timed ones (theforge.gg/gear-score; players in the Discord 2026-12-14). Kitsune's bonuses come after it, those of the other races are in it (the user,
    // 2026-12-22). It is the same by day and at night (the user, in the game)
    Object.defineProperty(b, 'gear_score', { enumerable: true, get: function () {
      var dps = E.calculate(Object.assign({}, build, { race: build.race === 'Kitsune' ? '' : build.race, night: false, free: {}, golemites: calmGolems, hp_missing: 0, orc_lord_hp_missing: 0, hits_taken: 0, allies: 0,
        weapon_damage: (add.weapon_damage || 0) / 100 - (set === 'Dusk' && night ? 0.2 : 0) }), G.calm).weapon_dps;
      return Math.sqrt(Math.max(0, dps) * Math.max(0, hp.hp / (1 - hp.lasting / 100)));
    } });
    b.balance = Math.sqrt(Math.max(0, b.total_dps) * Math.max(0, hp.ehp));
    if (o.fight) { b.fight = { plain: plain, pick: b.skills_dps ? pick : null, blast: blast, nova: nova, hole: hole, stronger: stronger, skill_dmg: hp.skill_dmg, patience: hp.patience }; }   // (for sim.js)
    return b;
  }

  /* How often a second each skill is used and how long ago another one was pressed then (`free`). The stronger one comes first in the list and goes first when both are
     ready; with `together` it waits until the other can follow right behind it, so that it gets the whole build-up of Ewalkerite. */
  // Before a skill half a swing (with the attack speed in it) is lost: no swing starts that would not end in time, the one under way still lands (measured with a Greataxe on the dummy, 2026-12-28: 3.9 swings per 8.2 s with Mightfall). Not between two skills right behind each other
  var RHYTHMS = {};
  function rhythm(list, together, swing) {
    var key = together + ',' + swing + ',' + list.map(function (s) { return s.every + ',' + s.cast + ',' + (s.mark || ''); }).join();
    if (RHYTHMS[key]) { return RHYTHMS[key]; }
    var ready = [0, 0], n = [0, 0], free = [0, 0], t = 0, from = 0, last = 0, rest = 0, till = 0, idle = 0, lit = 0, wait = 0, casting = [0, 0], mark = list.reduce(function (x, s) { return s.mark || x; }, null);
    function marked(a, z) { return Math.max(0, Math.min(z, till) - a); }   // (seconds of a to z in which the enemy takes more damage)
    for (var i = 0; i < 220; i++) {
      if (i === 20) { from = t; n = [0, 0]; free = [0, 0]; rest = 0; idle = 0; lit = 0; wait = 0; casting = [0, 0]; }   // (settled)
      var k = together ? i % 2 : 0, at = Math.max(t, ready[0]);
      if (together) { at = k ? Math.max(t, ready[1]) : Math.max(at, ready[1] - list[0].cast); }
      else if (list[1] && at > Math.max(t, ready[1])) { k = 1; at = Math.max(t, ready[1]); }
      var stop = Math.max(t, at - swing);
      idle += marked(t, at); lit += marked(t, stop); wait += at - stop; casting[k] += marked(at, at + list[k].cast);
      n[k]++; rest += stop - t; free[k] += at - last; last = at; ready[k] = at + list[k].every; t = at + list[k].cast;
      if (list[k].mark) { till = t + mark[1]; }
    }
    return (RHYTHMS[key] = { casts: list.map(function (s, j) { return n[j] / (t - from); }), free: list.map(function (s, j) { return n[j] ? free[j] / n[j] : 0; }),
      more: mark ? mark[0] / 100 : 0, marked: list.map(function (s, j) { return n[j] && s.cast ? casting[j] / n[j] / s.cast : 0; }), idle: rest ? lit / rest : 0, wait: wait / (t - from), share: (idle + casting[0] + casting[1]) / (t - from) });
  }

  function lightPieces(G, items) { return ARMOR.filter(function (s) { return (G.pieces[(items[s] || {}).name] || {}).category === 'Light'; }).length; }

  function health(G, items, o, add, wslots) {
    var flat = BASE_HP, vit = add.vitality || 0, neg = add.neg_vitality || 0, red = add.reduction || 0, regen = 0, steal = add.life_steal || 0;
    var best = { shield_chance: 0, phantom: 0, void_phase: 0, parry: 0, kindness: 0, sacred: 0, patience: 0 }, vital = false, shield = add.shield || 0, skill = add.skill_dmg || 0, galaxite = false, pieces = {};
    var r = race(G, o.race);
    if (r.health > 0) { vit += r.health; } else { neg -= r.health || 0; }   // (what takes health away works on the total, after all Vitality)
    if (o.race === 'Wendigo') { vit += 40 * lightPieces(G, items); }
    steal += r.life_steal || 0;
    ARMOR.forEach(function (s) { slots(items[s]).forEach(function (x) { if (x.name === 'Galaxite') { galaxite = true; } }); });
    best.shield_chance = add.shield_chance || 0;   // (Shield, ores and Ward Patch runes together: the highest chance counts, the reduction adds up: the user, 2026-12-24)
    function traits(list, field) {
      var shares = E.slotShares(list);
      list.forEach(function (x, i) {
        var d = (G.data.ores[x.name] || {})[field], k = strength(shares[i]);
        if (!d || !k) { return; }
        vit += (d.vitality || 0) * k; neg += (d.neg_vitality || 0) * k; regen += (d.regen || 0) * (x.name === 'Bismuth' ? 1 : k);   // (whole from 10% on: the user, 2026-12-22)
        steal += (d.life_steal || 0) * k;
        best.patience = Math.max(best.patience, d.patience || 0);   // (whole from 10% on)
        if (field === 'wdefence') { return; }
        vital = vital || x.name === 'Bismuth';
        skill += (d.skill_dmg || 0) * k;
        shield += (d.shield || 0) * k;
        best.shield_chance = Math.max(best.shield_chance, (d.shield_chance || 0) * k);
        best.phantom = Math.max(best.phantom, (d.phantom || 0) * k);
        best.void_phase = Math.max(best.void_phase, galaxite && d.void_phase_galaxite || (d.void_phase || 0) * k);   // (a forge preview with 10% Bizzarite, 2026-12-25: 1.2%, with Galaxite 15%)
        best.kindness = Math.max(best.kindness, (d.kindness || 0) * 12);   // (whole from 10% on)
        best.sacred = Math.max(best.sacred, (d.sacred || 0) * k);
        if (x.name === 'Merfarukite') { best.parry = Math.max(best.parry, 20 * k); }
      });
    }
    traits(E.mergeSlots(wslots, G.game.select_ore), 'wdefence');
    ARMOR.forEach(function (s) {
      var it = items[s], a = it && G.pieces[it.name];
      var list = E.mergeSlots(slots(it), G.game.select_ore);
      traits(list, 'defence');
      if (!a) { return; }
      pieces[s] = a.health * (1 + (it.quality == null ? 100 : +it.quality) / 100) * E.avgOrePower(list, G.game) * E.forgeMultiplier(+it.enhance || 0);
      flat += pieces[s];
      red += SET_REDUCTION[it.name] || 0;
    });
    var lasting = Math.min(CAP.reduction, red);   // (Ewalkerite's stacks are gone after a fight, and Aidaite's 8% needs 2 enemies close by)
    red = Math.min(CAP.reduction, red + best.kindness + best.sacred);
    shield = Math.min(CAP.shield, shield);
    neg = Math.min(CAP.neg_vitality, neg);
    ['shield_chance', 'phantom', 'void_phase', 'parry'].forEach(function (k) { best[k] = Math.min(CAP[k], best[k]); });
    var hp = flat * (1 + vit / 100) * (1 - neg / 100);
    var through = (1 - red / 100) * (1 - best.shield_chance * shield / 1e4) * (1 - best.phantom / 100) * (1 - best.void_phase / 100) * (1 - best.parry / 100);
    return { hp: hp, ehp: hp / through, flat: flat, pieces: pieces, vitality: vit, neg_vitality: neg, reduction: red, lasting: lasting,
      regen: hp * 0.01 + regen * (1 + vit / 100),   // (a second: 1% of max health, and the ores' with Vitality; the game, 2026-12-24: 321 a second with 29,941 health and 5.8 from ores)
     
      life_steal: Math.min(CAP.life_steal, steal), shield_chance: best.shield_chance, shield: shield, phantom: best.phantom,
      void_phase: best.void_phase, parry: best.parry, skill_dmg: skill, patience: best.patience, vital: vital };
  }

  function accessorySet(items) {
    var sets = Object.keys(ACCESSORIES).map(function (s) { return String((items[s] || {}).name || '').split(' ')[0]; });
    return sets[0] && sets.every(function (x) { return x === sets[0]; }) ? sets[0] : '';
  }

  /* Where each stat comes from: what goes missing without one source, with the caps lifted. In %. */
  function breakdown(G, items, o) {
    var keep = {}, out = {}, stats = ['lethality', 'moon', 'crit_chance', 'crit_dmg', 'atk_speed', 'vitality', 'life_steal'], most = CAP.life_steal;
    Object.keys(E.CAPS).forEach(function (k) { keep[k] = E.CAPS[k]; E.CAPS[k] = 1e9; });
    CAP.life_steal = 1e9;
    function read(i, opt) {
      var r = evaluate(G, i, opt);
      return stats.map(function (s) { return s === 'vitality' ? r.defence.vitality : s === 'life_steal' ? r.life_steal : r[s] * 100; });
    }
    function without(keys, field) {
      var c = Object.assign({}, items);
      keys.forEach(function (k) {
        if (c[k]) { var x = Object.assign({}, c[k]); (field || ['ores', 'rows', 'main', 'name']).forEach(function (f) { delete x[f]; }); c[k] = x; }
      });
      return c;
    }
    try {
      Object.keys(keep).forEach(function (k) { E.CAPS[k] = 0; });
      var past = read(items, o);   // (what counts on top of the cap: a race's own bonus)
      Object.keys(keep).forEach(function (k) { E.CAPS[k] = 1e9; });
      var all = read(items, o);
      var src = [['Weapon ores', without(['weapon'], ['ores']), o], ['Helmet ores', without(['helmet'], ['ores']), o],
        ['Chestplate ores', without(['chestplate'], ['ores']), o], ['Leggings ores', without(['leggings'], ['ores']), o],
        ['Armor set', without(ARMOR, ['name']), o], ['Runes', without(['weapon'].concat(ARMOR), ['rows', 'runes']), o],
        ['Accessories', without(Object.keys(ACCESSORIES)), o], ['Golemites', without(['golem1', 'golem2']), o],
        ['Mastery', items, Object.assign({}, o, { mastery: 0 })], ['Race', items, Object.assign({}, o, { race: '' })], ['Achievement', items, Object.assign({}, o, { achievement: '' })]];
      stats.forEach(function (s, i) { out[s] = { total: all[i], cap: s === 'vitality' ? null : s === 'moon' ? CAP.moon : s === 'life_steal' ? most : keep[s] * 100 + past[i], from: [] }; });
      src.forEach(function (x) {
        read(x[1], x[2]).forEach(function (v, i) {
          var d = all[i] - v;
          if (Math.abs(d) > 0.005) { out[stats[i]].from.push([x[0], d]); }
        });
      });
    } finally {
      Object.keys(keep).forEach(function (k) { E.CAPS[k] = keep[k]; });
      CAP.life_steal = most;
    }
    return out;
  }

  var OBJECTIVES = { dps: 'total_dps', nuke: 'nuke', hp: 'hp', ehp: 'ehp', balance: 'balance', gs: 'gear_score' };

  /* What the optimizer goes by: the objective, much less when effective health falls under the least wanted (a slope, so the search finds its way back up). */
  function worth(r, want) {
    var v = r[OBJECTIVES[want.objective]] || 0;
    return want.min_ehp > r.ehp ? v * Math.pow(r.ehp / want.min_ehp, 6) : v;
  }

  var NEUTRAL = ['Bismuth', 'Ewalkerite', 'Fichilliumorite'];   // (as in engine.js: AVG_POWER_EXCLUDED)
  // shortcut: ores that don't count in the multiplier get at most a tenth of a mix, as in every build in the Discord (one Aidaite and Bismuth for the rest would
  // count as a pure Aidaite weapon); lift it when someone has seen what more of them does
  function plainEnough(mix) {
    var n = 0, all = 0;
    mix.forEach(function (m) { all += m[1]; if (NEUTRAL.indexOf(m[0]) >= 0) { n += m[1]; } });
    return n <= Math.max(1, all / 10);
  }

  /* The best ore mixes for one slot, the rest of the gear staying as it is.
     want: {from: a mix to start from, slot, count, objective, allowed: [ore names], have: {ore: n} or null}. Hill climbing from several starts: swap an ore, or move some of
     one ore's share to another, as long as that helps. shortcut: it finds a very good mix, not provably the best one, try every mix if that matters */
  function optimize(G, items, o, want, progress) {
    var N = want.count, seen = new Map(), best = new Map();
    var have = function (n) { return want.have ? (want.have[n] || 0) : Infinity; };
    var ores = want.allowed.filter(function (n) { return G.game._ore_index.has(n) && have(n) > 0; });
    var base = Object.assign({}, items);
    function score(mix) {
      if (!plainEnough(mix)) { return 0; }
      var key = mix.slice().sort(function (a, b) { return a[0] < b[0] ? -1 : 1; }).join('|');
      if (seen.has(key)) { return seen.get(key); }
      base[want.slot] = Object.assign({}, items[want.slot], { ores: mix });
      var v = worth(evaluate(G, base, o), want);
      seen.set(key, v);
      var names = mix.map(function (m) { return m[0]; }).sort().join('|');
      if (!best.has(names) || best.get(names).value < v) { best.set(names, { value: v, ores: mix }); }
      return v;
    }
    function fill(order, parts) {   // N ores from the first of the list, in these parts; more kinds when there aren't enough of one
      var mix = [], left = N;
      order.slice(0, MAX_ORES).forEach(function (n, i) {
        var a = Math.min(have(n), left, i < parts.length ? Math.max(1, Math.round(parts[i] * N)) : left);
        if (a > 0) { mix.push([n, a]); left -= a; }
      });
      mix.forEach(function (m) { var a = Math.min(left, have(m[0]) - m[1]); m[1] += a; left -= a; });
      return left > 0 ? null : mix;
    }
    var rank = ores.map(function (n) { return [n, score([[n, N]])]; }).sort(function (a, b) { return b[1] - a[1]; }).map(function (r) { return r[0]; });
    seen.clear(); best.clear();   // (scored as if there were enough of each)
    var starts = want.from ? [want.from] : [];
    (want.from ? [[0.3, 0.3, 0.3, 0.1]] : [[1], [0.7, 0.3], [0.3, 0.3, 0.3, 0.1]]).forEach(function (p) {
      for (var k = 0; k < (want.from ? 1 : 4); k++) { starts.push(fill(rank.slice(k), p)); }
    });
    starts.push(fill(ores.slice().sort(function (a, b) { return have(b) - have(a); }), [1]));
    starts = starts.filter(Boolean);
    var steps = Array.from(new Set([1, 2, Math.round(N * 0.1), Math.round(N * 0.2), Math.round(N * 0.3)])).filter(function (s) { return s > 0; });
    starts.forEach(function (mix, done) {
      var now = score(mix);
      for (var round = 0; round < 60; round++) {
        var next = null, top = now * (1 + 1e-9);
        var tryMix = function (m) { var v = score(m); if (v > top) { top = v; next = m; } };
        mix.forEach(function (m, i) {
          ores.forEach(function (n) {
            if (mix.some(function (x) { return x[0] === n; })) { return; }
            if (have(n) >= m[1]) { tryMix(mix.map(function (x, j) { return j === i ? [n, x[1]] : x; })); }
            if (mix.length < MAX_ORES) {
              steps.forEach(function (k) {
                if (m[1] > k && have(n) >= k) { tryMix(mix.map(function (x, j) { return j === i ? [x[0], x[1] - k] : x; }).concat([[n, k]])); }
              });
            }
          });
          mix.forEach(function (t, j) {
            if (i === j) { return; }
            steps.concat([m[1]]).forEach(function (k) {
              if (k > m[1] || have(t[0]) < t[1] + k) { return; }
              tryMix(mix.map(function (x, q) { return q === i ? [x[0], x[1] - k] : q === j ? [x[0], x[1] + k] : x; }).filter(function (x) { return x[1] > 0; }));
            });
          });
        });
        if (!next) { break; }
        mix = next; now = top;
      }
      if (progress) { progress((done + 1) / starts.length); }
    });
    return Array.from(best.values()).sort(function (a, b) { return b.value - a.value; }).slice(0, 8);
  }

  /* The set whose pieces are all worn (Juggernaut has two), or ''. Each piece gives its part of the set's stats; the set's special effect needs all. */
  function fullSet(names) {
    var sets = names.map(function (n) { return setName(n || ''); });
    return Object.keys(E.ARMOR_SETS).filter(function (k) { return sets.filter(function (s) { return s === k; }).length >= E.ARMOR_SETS[k].pieces; })
      .sort(function (a, b) { return E.ARMOR_SETS[b].pieces - E.ARMOR_SETS[a].pieces; })[0] || '';
  }

  /* The ores to put in a piece. "lock" (wiki) makes sure of the type, and molds then of the item itself; nobody gambles, only on straight swords of 1/1/1/1
     (the user, 2026-12-22). Rounded up to tens, as every guide does, so 30/30/30/10% fits. exact: only what the lock needs. */
  function lockCount(G, name, exact) {
    var w = G.game._weapon_index.get(name), n = (G.pieces[name] || G.data.weapons[name] || {}).lock || 0;
    return w && w.type === 'Straight Sword' ? 4 : n <= 3 || exact ? n : Math.ceil(n / 10) * 10;
  }

  /* How many of each ore go into a piece: [[ore, n]]. Its numbers are the amounts themselves, or with i.ratio only the parts (3/3/3/1) of i.total ores,
     as many as lock the item when that is not set. A Golemite takes 10. Rounded so that they add up. */
  function oreCount(G, i) { return !i.ratio ? i.ores.reduce(function (t, o) { return t + o[1]; }, 0) : i.total || lockCount(G, i.name) || 10; }
  function amounts(G, i) {
    var sum = i.ores.reduce(function (t, o) { return t + o[1]; }, 0), n = oreCount(G, i);
    if (!i.ratio || !sum) { return i.ores; }
    var out = i.ores.map(function (o) { return [o[0], Math.floor(n * o[1] / sum)]; }), left = n - out.reduce(function (t, o) { return t + o[1]; }, 0);
    i.ores.map(function (o, k) { return [k, n * o[1] / sum % 1]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, left).forEach(function (x) { out[x[0]][1]++; });
    return out;
  }
  /* Pieces from before there was a choice: too few ores to be sure of the item were meant as a ratio (nobody gambles, see lockCount). */
  function looksLikeRatio(G, i) { var sum = oreCount(G, { ores: i.ores }); return sum > 0 && sum < lockCount(G, i.name, true); }

  function multiplier(G, ores) { return E.avgOrePower(E.mergeSlots(slots({ ores: ores }), G.game.select_ore), G.game); }

  // the best roll of a rune's lines: three different ones on a weapon rune, Vitality on an armor rune (nothing else there matters: the user, 2026-12-22)
  var RUNE_LINES = [['lethality', 15], ['atk_speed', 18], ['crit_dmg', 15], ['crit_chance', 15]], ARMOR_RUNE = 10;
  /* What each rune itself does at tier 3, the only tier worth wearing (the user, 2026-12-24): [stat, lowest, highest] (theforge.gg and the wiki's page of each rune). Its extra
     traits still roll at tier 1 (theforge.gg; the user's runes). A rune that is not here adds nothing the calculator counts. */
  var RUNES = { 'Drain Edge': [['life_steal', 19, 28]], 'Flame Spark': [['fire_dmg', 18, 35], ['fire_chance', 45, 75], ['fire_time', 3, 5]],
    'Venom Crumb': [['poison_dmg', 13, 20], ['poison_chance', 60, 95], ['poison_time', 10, 14]], 'Blast Chip': [['blast_dmg', 60, 80], ['blast_chance', 35, 50]],
    'Thunder Shard': [['lightning_dmg', 60, 100], ['lightning_chance', 35, 60], ['lightning_cooldown', 2, 4]], 'Ward Patch': [['shield_chance', 20, 33], ['shield', 18, 28]] };
  function bestRoll(name) { return (RUNES[name] || []).map(function (m) { return [m[0], /_cooldown$/.test(m[0]) ? m[1] : m[2]]; }); }
  function sockets(i) { return i && (i.kind === 'weapon' || ARMOR.indexOf(i.kind) >= 0) ? Math.min(3, Math.floor((+i.enhance || 0) / 3)) : 0; }   // one at +3, +6 and +9
  function lines(i) {   // every stat line of a piece: its own, and those of the runes in open sockets
    return i ? (i.runes || []).slice(0, sockets(i)).reduce(function (l, r) { return r ? l.concat(r.main, r.rows) : l; }, i.rows || []) : [];
  }
  function traits(G, i) {   // what can roll on a piece: [stat, lowest, highest]
    if (i.kind === 'weapon') { return RUNE_LINES.map(function (l) { return [l[0], l[0] === 'crit_chance' ? 6 : 5, l[1]]; }); }
    if (!(i.kind in ACCESSORIES)) { return ARMOR.indexOf(i.kind) >= 0 ? [['vitality', 1, ARMOR_RUNE]] : []; }
    var sub = G.data.substats, set = setData(G, i.name), at = i.enhance;   // (at its enhance level; without one: from the lowest at +0 to the highest there is)
    return !set ? [] : sub.pool.concat(rare(sub, set)).filter(function (p) { return SUBS[p.key] && (p.notOn || '').toLowerCase() !== i.kind; }).map(function (p) {
      var r = p.ranges[set.tier - 1];
      if (p.rare) { return [SUBS[p.key], r[0], r[1]]; }
      return [SUBS[p.key], tenth(r[0] * set.scale * grown(G, at || 0)), tenth(r[1] * set.scale * grown(G, at == null ? set.maxUpgrade : at))];
    });
  }
  /* Enhancing an accessory (wiki, 2026-12-25): the main stat has no roll, it and the traits grow 10% of their +0 value a level, and a trait opens at +3, +6 and +9 */
  /* The rare trait that is counted: Eclipse only, 5% of the rolls, 1 to 4%, the same at every level (wiki, 2026-12-25) */
  function rare(sub, set) {
    if (set.set !== 'Eclipse') { return []; }
    var s = sub.rareTraits.filter(function (t) { return t.key === 'Reverberation'; })[0].stats[0], r = s.tiers[0].map(function (v) { return v * sub.chanceScale; });
    return [{ key: s.key, rare: true, ranges: [r, r, r] }];
  }
  function tenth(v) { return Math.round(v * 10 + 1e-6) / 10; }
  function grown(G, n) { return 1 + G.data.substats.upgradeStep * n; }
  function setData(G, name) { return G.data.substats.sets.filter(function (s) { return name.indexOf(s.set) === 0; })[0]; }
  function mainAt(G, name, n) { return tenth(parseFloat(G.data.accessories.accessories.filter(function (a) { return a.name === name; })[0].min) * grown(G, n)); }
  function isTrait(r) { return Object.keys(SUBS).some(function (k) { return SUBS[k] === r[0]; }) && +r[1] > 0; }
  /* The level of an accessory. One from before there was a level: from its main stat, or (never filled in) the highest level its traits fit. */
  function accLevel(G, i) {
    var most = setData(G, i.name).maxUpgrade, rows = (i.rows || []).filter(isTrait), base = mainAt(G, i.name, 0), least = Math.min(most, 3 * rows.length);
    if (+i.enhance > 0) { return Math.min(most, +i.enhance); }
    if (+i.main > base) { return Math.max(least, Math.min(most, Math.round((i.main / base - 1) / G.data.substats.upgradeStep))); }
    for (var n = most; n > least; n--) {
      var can = traits(G, Object.assign({}, i, { enhance: n }));
      if (rows.length && rows.every(function (r) { return can.every(function (t) { return t[0] !== r[0] || r[1] >= t[1]; }); })) { return n; }
    }
    return least;
  }
  /* What changes on an accessory at +n. The traits keep their roll; those that aren't open yet wait in shut. */
  function enhanceTo(G, i, n) {
    var was = grown(G, +i.enhance || accLevel(G, i)), is, open = 0, shut = [];
    n = Math.max(0, Math.min(setData(G, i.name).maxUpgrade, n)); is = grown(G, n);
    var rows = (i.rows || []).concat(i.shut || []).map(function (r) {
      if (!isTrait(r) || r[0] === 'reverberation') { return r; }
      var base = r[2] && tenth(r[2] * was) === +r[1] ? r[2] : r[1] / was;   // (the exact +0 value, so that going up and down doesn't round it away)
      return [r[0], tenth(base * is), base];
    }).filter(function (r) { if (n >= 9 || !isTrait(r) || ++open <= Math.floor(n / 3)) { return true; } shut.push(r); return false; });
    return { enhance: n, main: +i.main === 0 && i.kind === 'earring' && !i.stat ? 0 : mainAt(G, i.name, n), rows: rows, shut: shut };   // (0: an earring someone filled in as one for another weapon)
  }
  // accessory sub-stats that count for damage or health: the wiki's name and ours
  var SUBS = { DamageBoost: 'lethality', AttackSpeedBoost: 'atk_speed', CriticalChance: 'crit_chance', CriticalDamage: 'crit_dmg', LifeSteal: 'life_steal', HealthBoost: 'vitality', ReverberationChance: 'reverberation' };

  // [useful traits on each new accessory, how far each roll is from the lowest to the highest]. A roll lands anywhere between them, and the best of n is n / (n + 1) of the way on average
  var LUCK = { few: [2, 0.5], some: [3, 0.5], many: [3, 0.75], limit: [3, 1] };
  /* How far the useful traits on the worn accessories are from their lowest to their highest roll, 0 to 1 on average; null with fewer than three of them. */
  function rolls(G, items) {
    var l = [];
    Object.keys(ACCESSORIES).forEach(function (s) {
      var i = items[s];
      if (i) { traits(G, Object.assign({}, i, { kind: s, enhance: accLevel(G, Object.assign({}, i, { kind: s })) })).forEach(function (t) { (i.rows || []).forEach(function (r) { if (r[0] === t[0] && +r[1] > 0) { l.push(Math.max(0, Math.min(1, (r[1] - t[1]) / (t[2] - t[1])))); } }); }); }
    });
    return l.length < 3 ? null : l.reduce(function (a, b) { return a + b; }, 0) / l.length;
  }

  /* What to build: weapon, armor, their ores and runes, accessories and Golemites, all at once, because the caps are shared by all of it.
     want: {objective, min_ehp, allowed: [ore names], have: {ore: n} or null, enhance: 0-9, weapon: '' for any, or a type, or a weapon's name,
     traits: how far you reroll the new accessories: a key of LUCK ('few' is the default), or a number from 0 to 1 (three useful traits, this far from the lowest to the highest roll),
     from: the answers of several searches: starts from those and combines their pieces, instead of from nothing,
     keep: true to leave worn accessories and Golemites as they are}. o.race and o.achievement are picked too when they are empty (the race from want.races, a list of names, if there is one).
     Gives {type, items, o, runes: [lines of each weapon rune], left: [armor there were too few ores for], value, dps, hp, ehp, nuke, others: the same for the
     best of each other weapon type}, or null when there are too few ores for any weapon. Simulated annealing (random changes, worse ones allowed less and less), then every single change until none
     helps; the same question always gives the same answer. shortcut: a very good build, not provably the best one */
  function bestBuild(G, items, o, want, progress) {
    var seed = want.seed || 1, enhance = want.enhance == null ? 9 : want.enhance, runes = Math.floor(enhance / 3), sub = G.data.substats, KEYS = Object.keys(ACCESSORIES);
    function rnd(n) { seed = (seed * 48271) % 2147483647; return Math.floor(seed / 2147483647 * n); }
    function any(list) { return list[rnd(list.length)]; }
    var ores = want.allowed.filter(function (n) { return G.game._ore_index.has(n) && (!want.have || want.have[n] > 0); });
    var types = {}, pieces = {};
    G.data.calc.weapons.weapons.forEach(function (w) {
      if (!want.weapon || want.weapon === w.type || want.weapon === w.name) { (types[w.type] = types[w.type] || []).push(w.name); }
    });
    ARMOR.forEach(function (s) { pieces[s] = Object.keys(G.pieces).filter(function (n) { return pieceSlot(n) === s; }); });
    var luck = typeof want.traits === 'number' ? [3, want.traits] : LUCK[want.traits] || LUCK.few, lucky = luck[0];
    var suits = Object.keys(E.ARMOR_SETS).filter(function (k) { return E.ARMOR_SETS[k].pieces === 3; }).map(function (k) {
      return ARMOR.map(function (s) { return pieces[s].filter(function (n) { return setName(n) === k; })[0]; });
    }).filter(function (l) { return l.every(Boolean); }).concat([["Dreadhorn's Helmet", "Juggernaut's Chestplate", "Juggernaut's Leggings"]]);
    function wear(s, names) { ARMOR.forEach(function (k, i) { if (s.mix[k]) { s.names[k] = names[i]; s.mix[k] = resize(s.mix[k], lockCount(G, names[i], want.exact)); } }); }
    var golems = ['golem1', 'golem2'].filter(function (s) { return !(want.keep && slots(items[s]).length); });
    var wears = !(want.keep && KEYS.some(function (s) { return items[s]; })), kept = {};
    KEYS.concat(['golem1', 'golem2']).forEach(function (s) { if (want.keep && items[s]) { kept[s] = items[s]; } });
    // (only Eclipse: Dusk rolls lower, and nobody grinds two sets: the user, 2026-12-22)
    var sets = sub.sets.filter(function (s) { return s.set === 'Eclipse'; }), lines = {}, mains = {}, artifact = {};
    sets.forEach(function (set) {
      lines[set.set] = {};
      sub.pool.forEach(function (p) {
        var r = p.ranges[set.tier - 1];   // at the highest upgrade
        if (SUBS[p.key]) { lines[set.set][SUBS[p.key]] = Math.round((r[0] + luck[1] * (r[1] - r[0])) * set.scale * (1 + sub.upgradeStep * set.maxUpgrade) * 10) / 10; }
      });
      if (want.traits === 'limit') { rare(sub, set).forEach(function (p) { lines[set.set][SUBS[p.key]] = p.ranges[0][1]; }); }   // (too rare to plan with, except for the best there is)
      KEYS.forEach(function (s) {
        artifact[set.set + s] = G.data.accessories.accessories.filter(function (x) { return x.set === set.set && x.slot.toLowerCase() === s; })[0].name;
        mains[set.set + s] = parseFloat(G.data.accessories.accessories.filter(function (x) { return x.set === set.set && x.slot.toLowerCase() === s; })[0].max);
      });
    });
    var races = o.race ? [o.race] : want.races && want.races.length ? want.races : G.data.races.map(function (r) { return r.name; });
    var achievements = o.achievement ? [o.achievement] : ['Damage Boost +20%', 'Attack Speed +20%', 'Crit Chance +35%', 'Vitality +25%'];   // (only one can be worn: the wiki)

    function copy(s) {
      var c = Object.assign({}, s, { mix: {}, names: Object.assign({}, s.names), runes: s.runes.slice(), subs: Object.assign({}, s.subs) });
      Object.keys(s.mix).forEach(function (k) { c.mix[k] = s.mix[k].map(function (m) { return m.slice(); }); });
      return c;
    }
    function gear(s) {
      var it = Object.assign({}, kept), r = {};
      s.runes.forEach(function (out) { RUNE_LINES.forEach(function (l, i) { if (i !== out) { r[l[0]] = (r[l[0]] || 0) + l[1]; } }); });
      Object.keys(s.mix).forEach(function (k) {
        it[k] = k.indexOf('golem') === 0 ? { name: 'Golemite', ores: s.mix[k], rows: [], level: 25 }
          : { name: s.names[k], ores: s.mix[k], quality: 100, enhance: enhance, rows: k === 'weapon' ? Object.keys(r).map(function (n) { return [n, r[n]]; }).concat(bestRoll('Drain Edge').map(function (m) { return [m[0], m[1] * runes]; })) : [['vitality', ARMOR_RUNE * runes]].concat(bestRoll('Ward Patch').map(function (m) { return [m[0], m[0] === 'shield' ? m[1] * runes : runes && m[1]]; })) };   // (Drain Edge in the weapon, Ward Patch in armor)
      });
      if (wears) {
        KEYS.forEach(function (k) {
          it[k] = { name: artifact[s.set + k], enhance: 9, main: mains[s.set + k], rows: s.subs[k].map(function (n) { return [n, lines[s.set][n]]; }) };
        });
        it.belt.stat = s.belt;
      }
      return it;
    }
    function score(s) {   // (gear score knows no night or skills: without them it is twice as fast)
      var r = evaluate(G, gear(s), Object.assign({}, o, { race: s.race, achievement: s.achievement }, want.objective === 'gs' ? { night: false, with_skills: false } : {})), other = want.objective === 'hp' || want.objective === 'ehp' ? r.total_dps : r.ehp;
      return worth(r, want) * Math.pow(Math.max(1, other), 0.02);   // (between equals: the one that also does the rest better)
    }
    function enough(s) {
      if (!want.have) { return true; }
      var used = {};
      return Object.keys(s.mix).every(function (k) { return s.mix[k].every(function (m) { used[m[0]] = (used[m[0]] || 0) + m[1]; return used[m[0]] <= want.have[m[0]]; }); });
    }
    function resize(mix, n) {   // the same shares of another number of ores
      var total = mix.reduce(function (t, m) { return t + m[1]; }, 0), left = n;
      var out = mix.slice(0, n).map(function (m) { var a = Math.min(left, Math.max(1, Math.round(m[1] / total * n))); left -= a; return [m[0], a]; }).filter(function (m) { return m[1] > 0; });
      out[0][1] += left;
      return out;
    }
    function subsFor(k, belt) { return Object.keys(lines.Eclipse).filter(function (n) { return n !== (k === 'belt' ? belt : ACCESSORIES[k]); }); }

    var good = {};   // (the ores that do most in a piece, tried more often than the rest)
    function pick(k) { return good[k] && rnd(4) ? any(good[k]) : any(ores); }
    function learn(s) {
      Object.keys(s.mix).forEach(function (k) {
        var worthIt = {};
        for (var i = 0; i < s.mix[k].length; i++) {
          ores.forEach(function (n) { var c = copy(s); c.mix[k][i][0] = n; if (ok(c)) { worthIt[n] = Math.max(worthIt[n] || 0, score(c)); } });
        }
        good[k] = Object.keys(worthIt).sort(function (a, b) { return worthIt[b] - worthIt[a]; }).slice(0, 20);
      });
    }
    var MOVES = [[45, function (s, k) { any(s.mix[k])[0] = pick(k); }],
      [14, function (s, k) {   // some of one ore's share to another, or to a new one
        var m = s.mix[k], a = any(m), n = 1 + rnd(Math.max(1, Math.min(a[1], Math.round(a[1] / 2)))), b = m.length < MAX_ORES && !rnd(3) ? null : any(m);
        if (b === a) { return; }
        if (!b) { m.push(b = [pick(k), 0]); }
        a[1] -= n; b[1] += n;
        s.mix[k] = m.filter(function (x) { return x[1] > 0; });
      }],
      [10, function (s, k) { var a = any(s.mix[k]), b = any(s.mix[any(Object.keys(s.mix))]), n = a[0]; a[0] = b[0]; b[0] = n; }],
      [4, function (s) {
        var on = ARMOR.filter(function (k) { return s.mix[k]; }), a = any(on), b = any(on), size = function (m) { return m.reduce(function (t, x) { return t + x[1]; }, 0); };
        if (a && a !== b) { var x = resize(s.mix[a], size(s.mix[b])); s.mix[a] = resize(s.mix[b], size(s.mix[a])); s.mix[b] = x; }
      }],
      [5, function (s) { if (runes) { s.runes[rnd(runes)] = rnd(4); } }],
      [12, function (s, k) {   // the shape of nearly every good mix, at once: three ores with their whole traits (30%) and one for the rest
        var n = s.mix[k].reduce(function (t, m) { return t + m[1]; }, 0), part = Math.ceil(n * 0.3), l = [], left = n;
        for (var i = 0; i < 20 && l.length < 4; i++) { var x = i < 3 && s.mix[k][i] && rnd(3) ? s.mix[k][i][0] : pick(k); if (l.indexOf(x) < 0) { l.push(x); } }
        s.mix[k] = l.map(function (x, i) { var a = i === l.length - 1 ? left : Math.min(left, part); left -= a; return [x, a]; }).filter(function (m) { return m[1] > 0; });
      }],
      [1, function (s) { if (s.mix.golem1 && s.mix.golem2) { var a = rnd(2) ? 'golem1' : 'golem2', b = a === 'golem1' ? 'golem2' : 'golem1'; s.mix[a] = s.mix[b].map(function (m) { return m.slice(); }); } }],
      [4, function (s) { s.names.weapon = any(types[s.type]); }],
      [5, function (s) { var k = any(ARMOR); if (s.mix[k]) { s.names[k] = any(pieces[k]); s.mix[k] = resize(s.mix[k], lockCount(G, s.names[k], want.exact)); } }],
      [3, function (s) { wear(s, any(suits)); }],   // (a full set's effect needs all of it at once)
      [2, function (s) { s.race = any(races); }], [2, function (s) { s.achievement = any(achievements); }],
      [wears ? 9 : 0, function (s) {
        var k = any(KEYS), n = any(subsFor(k, s.belt)), l = s.subs[k].slice();
        if (l.indexOf(n) < 0) { l[rnd(lucky)] = n; s.subs[k] = l; }
      }],
      [want.from ? 25 : 0, function (s, k) {   // a piece as another search has it
        var f = any(want.from).state, sizes = f.mix[k] && (k !== 'weapon' || f.type === s.type);
        if (rnd(3) && sizes) { s.mix[k] = f.mix[k].map(function (m) { return m.slice(); }); if (f.names[k]) { s.names[k] = f.names[k]; } }
        else if (wears && rnd(2)) { s.belt = f.belt; s.subs = Object.assign({}, f.subs); } else { s.race = f.race; s.achievement = f.achievement; s.runes = f.runes.slice(); }
      }],
      [wears ? 2 : 0, function (s) { s.belt = any(BELT); }], [wears ? 1 : 0, function (s) { s.set = any(sets).set; }]];
    var weight = MOVES.reduce(function (t, m) { return t + m[0]; }, 0);
    // (Ewalkerite is for armor: it gives the same there, once, and the weapon's place is worth more: the user, 2026-12-22)
    var held = null;   // [what, value]: this part stays as it is for now
    function ok(s) {
      return (!held || s[held[0]] === held[1]) && enough(s) && Object.keys(s.mix).every(function (k) { return plainEnough(s.mix[k]); }) && (!wears || s.subs.belt.indexOf(s.belt) < 0) && Object.keys(s.mix).every(function (k) {
        return s.mix[k].every(function (m, i) { return !(k === 'weapon' && m[0] === 'Ewalkerite') && s.mix[k].every(function (n, j) { return i === j || m[0] !== n[0]; }); });
      });
    }
    function change(s) {
      var c = copy(s), at = rnd(weight), i = 0;
      while (at >= MOVES[i][0]) { at -= MOVES[i++][0]; }
      MOVES[i][1](c, any(Object.keys(c.mix)));
      return ok(c) ? c : null;
    }
    function anneal(s, steps, hot) {
      var now = score(s), best = s, top = now;
      for (var i = 0; i < steps; i++) {
        var c = change(s);
        if (!c) { continue; }
        var v = score(c), t = hot * Math.pow(0.004, i / steps);
        if (v >= now || rnd(1e6) / 1e6 < Math.exp(Math.log(v / now) / t)) { s = c; now = v; if (v > top) { top = v; best = c; } }
      }
      return { s: best, v: top };
    }
    function polish(b) {
      for (var better = true; better;) {
        better = false;
        var tryIt = function (f) { var c = copy(b.s); f(c); if (!ok(c)) { return; } var v = score(c); if (v > b.v * (1 + 1e-9)) { b = { s: c, v: v }; better = true; } };
        Object.keys(b.s.mix).forEach(function (k) {
          for (var i = 0; i < MAX_ORES; i++) {
            ores.forEach(function (n) { tryIt(function (c) { if (c.mix[k][i]) { c.mix[k][i][0] = n; } }); });
            for (var j = 0; j < MAX_ORES; j++) {
              if (i !== j) { tryIt(function (c) { var m = c.mix[k]; if (m[i] && m[j] && m[i][1] > 1) { m[i][1]--; m[j][1]++; } }); }
            }
          }
        });
        types[b.s.type].forEach(function (n) { tryIt(function (c) { c.names.weapon = n; }); });
        ARMOR.forEach(function (k) { if (b.s.mix[k]) { pieces[k].forEach(function (n) { tryIt(function (c) { c.names[k] = n; c.mix[k] = resize(c.mix[k], lockCount(G, n, want.exact)); }); }); } });
        suits.forEach(function (l) { tryIt(function (c) { wear(c, l); }); });
        b.s.runes.forEach(function (x, i) { for (var q = 0; q < 4; q++) { tryIt(function (c) { c.runes[i] = q; }); } });
        races.forEach(function (n) { tryIt(function (c) { c.race = n; }); });
        achievements.forEach(function (n) { tryIt(function (c) { c.achievement = n; }); });
        if (wears) {
          BELT.forEach(function (n) { tryIt(function (c) { c.belt = n; }); });
          KEYS.forEach(function (k) { [0, 1, 2].slice(0, lucky).forEach(function (i) { subsFor(k, b.s.belt).forEach(function (n) { tryIt(function (c) { var l = c.subs[k].slice(); if (l.indexOf(n) < 0) { l[i] = n; c.subs[k] = l; } }); }); }); });
        }
      }
      return b;
    }
    /* Round amounts (tenths of the mix) where that costs next to nothing. */
    function tidy(b) {
      Object.keys(b.s.mix).forEach(function (k) {
        var c = copy(b.s), n = c.mix[k].reduce(function (t, m) { return t + m[1]; }, 0), ten = n / 10, left = n;
        if (ten !== Math.round(ten)) { return; }
        c.mix[k] = c.mix[k].sort(function (x, y) { return y[1] - x[1]; }).map(function (m) { var a = Math.min(left, Math.round(m[1] / ten) * ten); left -= a; return [m[0], a]; }).filter(function (m) { return m[1] > 0; });
        c.mix[k][0][1] += left;
        if (ok(c) && score(c) > b.v * 0.995) { b = { s: c, v: score(c) }; }
      });
      // a Golemite's small ore is Bismuth when that costs next to nothing: it also makes stuns shorter and heals, which no number here shows (the user, 2026-12-25)
      var floor = b.v * 0.99;
      golems.forEach(function (k) {
        var c = copy(b.s), l = c.mix[k] || [], m = l[l.length - 1];
        if (!m || ores.indexOf('Bismuth') < 0) { return; }
        if (m[1] === 1) { m[0] = 'Bismuth'; } else if (l.length === 3 && l[0][1] === 4) { l[0][1] = 3; l.push(['Bismuth', 1]); } else { return; }   // (4 / 3 / 3: more than 30% of an ore adds nothing)
        if (ok(c) && score(c) >= floor) { b = { s: c, v: score(c) }; }
      });
      return order(b);
    }
    /* The best multiplier on the chestplate, then the leggings, then the helmet (the user, 2026-12-25): traits work the same in any piece, so whole mixes can trade places, and ores with the same share. */
    function order(b) {
      var least = b.v * 0.999;
      function has(l, n) { return l.some(function (m) { return m[0] === n; }); }
      function all(l) { return l.reduce(function (t, m) { return t + m[1]; }, 0); }
      function take(k, c) {
        if (multiplier(G, c.mix[k]) <= multiplier(G, b.s.mix[k]) + 1e-9 || !ok(c) || score(c) < least) { return false; }
        b = { s: c, v: score(c) }; return true;
      }
      function better(k, q) {   // one trade that helps k, with a piece that comes after it
        var a = b.s.mix[k], z = b.s.mix[q], whole = copy(b.s);
        if (!a || !z) { return false; }
        whole.mix[k] = resize(z, all(a)); whole.mix[q] = resize(a, all(z));
        return take(k, whole) || a.some(function (m, i) { return z.some(function (x, j) {
          if (has(a, x[0]) || has(z, m[0]) || Math.abs(m[1] / all(a) - x[1] / all(z)) > 0.02) { return false; }
          var c = copy(b.s); c.mix[k][i][0] = x[0]; c.mix[q][j][0] = m[0];
          return take(k, c);
        }); });
      }
      while (better('chestplate', 'leggings') || better('chestplate', 'helmet')) { /* until nothing helps */ }
      while (better('leggings', 'helmet')) { /* the same */ }
      return b;
    }
    /* Something to start from with this weapon type: the ores there are most of (or any), or null when they can't make it. */
    function start(type) {
      var bag = {}, s = { type: type, mix: {}, names: { weapon: types[type][0], helmet: "Dreadhorn's Helmet", chestplate: "Juggernaut's Chestplate", leggings: "Juggernaut's Leggings" },
        runes: [], set: 'Eclipse', belt: 'lethality', subs: {}, race: races[0], achievement: achievements[0] };
      for (var i = 0; i < runes; i++) { s.runes.push(3); }
      KEYS.forEach(function (k) { s.subs[k] = subsFor(k, s.belt).slice(0, lucky); });
      ores.forEach(function (n) { bag[n] = want.have ? want.have[n] : 1e9; });
      ['weapon', 'chestplate', 'leggings', 'helmet'].concat(golems).forEach(function (k) {
        var n = k.indexOf('golem') === 0 ? 10 : lockCount(G, s.names[k], want.exact), left = n, mix = [], most = ores.filter(function (x) { return bag[x] > 0; });
        if (want.have) { most.sort(function (a, b) { return bag[b] - bag[a]; }); } else { most = [any(ores), any(ores), any(ores), any(ores)].filter(function (x, i, l) { return l.indexOf(x) === i && NEUTRAL.indexOf(x) < 0; }); if (!most.length) { most = [ores[0]]; } }
        most.slice(0, MAX_ORES).forEach(function (x, i, l) { var a = Math.min(left, bag[x], i === l.length - 1 ? left : Math.ceil(n * 0.3)); if (a > 0) { mix.push([x, a]); left -= a; } });
        mix.forEach(function (m) { var a = Math.min(left, bag[m[0]] - m[1]); m[1] += a; left -= a; });
        if (left > 0) { return; }
        mix.forEach(function (m) { bag[m[0]] -= m[1]; });
        s.mix[k] = mix;
      });
      return s.mix.weapon ? s : null;
    }

    var list = Object.keys(types).map(start).filter(Boolean), most = Math.max.apply(null, list.map(function (s) { return Object.keys(s.mix).length; }));
    list = list.filter(function (s) { return ARMOR.every(function (k) { return s.mix[k]; }) || Object.keys(s.mix).length === most; });   // (a whole set over a bigger weapon)
    var few = Math.min(3, list.length), total = want.from ? 29 : list.length + 27 + 2 * few, done = 0;   // (one step = about 2,000 tries)
    function step(n) { done += n; if (progress) { progress(done / total); } }
    if (want.have && !want.exact && (!list.length || !list.some(function (s) { return ARMOR.every(function (k) { return s.mix[k]; }); }))) {   // too few for round numbers
      return bestBuild(G, items, o, Object.assign({}, want, { exact: true }), progress);
    }
    if (!list.length) { return null; }
    var shogun = suits.filter(function (l) { return setName(l[0]) === 'Shogun'; })[0], focus = want.objective === 'nuke' || o.blocks > 0 && !o.macro;
    /* This type's weapon with everything else of the best build so far: good armor for one is mostly good for all, and so the types are compared fairly. */
    function carry(best, s) {
      var c = copy(best);
      c.type = s.type; c.names.weapon = s.names.weapon;
      c.mix.weapon = resize(c.mix.weapon, lockCount(G, c.names.weapon, want.exact));
      return ok(c) ? c : s;
    }
    var top = null, by = {};
    function keep(b) { if (!by[b.s.type] || by[b.s.type].v < b.v) { by[b.s.type] = b; } if (!top || b.v > top.v) { top = b; } }
    function ranked() { return Object.keys(by).map(function (k) { return by[k]; }).sort(function (x, y) { return y.v - x.v; }); }
    if (want.from) {
      want.from.forEach(function (r) { [r].concat(r.others).forEach(function (b) { if (ok(b.state)) { keep({ s: b.state, v: score(b.state) }); } }); });
      learn(top.s); step(1);
      ranked().slice(1, 3).forEach(function (b) { keep(polish(anneal(carry(top.s, b.s), 5000, 0.05))); step(2); });   // (the next best weapon types, with what the best one wears)
      // Another achievement or belt only pays with ores that fit it: each gets its own try, held in place while the rest adapts
      achievements.map(function (a) { return ['achievement', a]; }).concat(wears ? BELT.map(function (b) { return ['belt', b]; }) : []).forEach(function (h) {
        if (top.s[h[0]] === h[1]) { return; }
        var c = copy(top.s); c[h[0]] = h[1];
        if (h[0] === 'belt' && c.subs.belt.indexOf(h[1]) >= 0) { c.subs.belt = c.subs.belt.map(function (n) { return n === h[1] ? top.s.belt : n; }); }
        if (!ok(c)) { return; }
        held = h;
        var b = polish(anneal(c, 5000, 0.05));
        held = null; keep(b); step(2);
      });
    } else {
    keep(anneal(list[rnd(list.length)], 8000, 0.15)); step(4);
    learn(top.s);
    list.forEach(function (s) { keep(anneal(carry(top.s, s), 2000, 0.08)); step(1); });
    if (focus && shogun) { var c0 = copy(top.s); wear(c0, shogun); if (ok(c0)) { keep(anneal(c0, 5000, 0.05)); } }
    learn(top.s);
    keep(anneal(top.s, 16000, 0.06)); step(8);
    list.forEach(function (s) { if (s.type !== top.s.type) { keep(anneal(carry(top.s, s), 1200, 0.04)); } }); step(3);
    ranked().slice(0, few).forEach(function (b) { learn(b.s); keep(anneal(b.s, 4000, 0.04)); step(2); });
    ranked().slice(0, few).forEach(function (b) { keep(polish(b)); });
    }
    /* Two ores of a piece at once, from those that do most there: the way out of a trio that no single swap improves. */
    function pairs(b) {
      learn(b.s);
      Object.keys(b.s.mix).forEach(function (k) {
        var l = good[k].slice(0, 12);
        for (var i = 0; i < b.s.mix[k].length; i++) { for (var j = i + 1; j < b.s.mix[k].length; j++) {
          l.forEach(function (x) { l.forEach(function (y) {
            var c = copy(b.s); if (!c.mix[k][j]) { return; }
            c.mix[k][i][0] = x; c.mix[k][j][0] = y;
            if (ok(c)) { var v = score(c); if (v > b.v * (1 + 1e-9)) { b = { s: c, v: v }; } }
          }); });
        } }
      });
      return b;
    }
    for (var q = 0; q < 4; q++) { keep(polish(anneal(top.s, want.from ? 5000 : 2500, want.from && !q ? 0.06 : 0.03))); if (q < 2) { keep(polish(pairs(top))); } step(3); }
    var found = ranked().map(function (b, i) { return i < few ? tidy(b) : b; }).sort(function (x, y) { return y.v - x.v; });
    var out = found.map(function (b) {   // (the best of each type; those after the first few are rough)
      var use = Object.assign({}, o, { race: b.s.race, achievement: b.s.achievement }), it = gear(b.s), r = evaluate(G, it, use);
      return { type: b.s.type, state: b.s, items: it, o: use, value: worth(r, want), dps: r.total_dps, hp: r.hp, ehp: r.ehp, nuke: r.nuke, left: ARMOR.filter(function (k) { return !b.s.mix[k]; }),
        runes: b.s.runes.map(function (off) { return RUNE_LINES.filter(function (l, i) { return i !== off; }); }) };
    });
    out.slice(0, few).forEach(function (b) {   // idle: as runes, true for a trait that could be any other
      var flat = idle(G, b.items, b.o, function (r) { return worth(r, want); }, [].concat.apply([], b.runes));
      b.idle = b.runes.map(function (l) { return flat.splice(0, l.length); });
    });
    return Object.assign(out[0], { others: out.slice(1) });
  }

  /* One answer from several searches with other seeds: the best of each weapon type. */
  function mergeBuilds(list) {
    var best = {};
    list.filter(Boolean).forEach(function (r) { [r].concat(r.others).forEach(function (b) { if (!best[b.type] || best[b.type].value < b.value) { best[b.type] = b; } }); });
    var out = Object.keys(best).map(function (k) { return Object.assign({}, best[k], { others: undefined }); }).sort(function (a, b) { return b.value - a.value; });
    return out.length ? Object.assign(out[0], { others: out.slice(1) }) : null;
  }

  /* Which of these weapon rune traits do nothing (true), because their cap is reached without them: [[stat, %]], all of them worn now. */
  function idle(G, items, o, worthOf, lines) {
    var cut = [], full = worthOf(evaluate(G, items, o));
    return lines.map(function (l) {
      var less = cut.concat([[l[0], -l[1]]]), w = Object.assign({}, items.weapon, { rows: (items.weapon.rows || []).concat(less) });
      if (worthOf(evaluate(G, Object.assign({}, items, { weapon: w }), o)) < full * (1 - 1e-9)) { return false; }
      cut = less; return true;
    });
  }

  /* What to improve first: every single change to what is worn, the best one of each sort, the biggest gain first: [{slot, text, item (the changed piece) or
     o (changed settings), roll: how far a new trait's value is from the lowest to the highest, 0 to 1 (1), gain: % of the objective, dps, ehp, gs: % too}]. allowed: ore names. A swap of ores keeps the amounts.
     own: other pieces you have (with their id and kind): wearing one of those counts as a change too. other: true for a different piece, not a better one of what you wear.
     each: called with every swap instead ({slot, text, item, o, r: the numbers with it}), and nothing else is tried: a swap needs no better luck or level, only another choice. */
  function upgrades(G, items, o, objective, allowed, roll, own, each) {
    if (roll == null) { roll = 1; }
    var field = OBJECTIVES[objective], now = evaluate(G, items, o), best = {}, type = (G.game._weapon_index.get((items.weapon || {}).name) || {}).type;
    function stat(k) { return STATS.filter(function (s) { return s[0] === k; })[0][1]; }
    function tryIt(sort, slot, text, change, use) {
      var i = slot && (change.id ? change : Object.assign({}, items[slot], change)), set = Object.assign({}, items);
      if (i) { set[slot] = i; }
      if (each && ['ores', 'trait', 'belt', 'achievement'].indexOf(sort) < 0) { return; }
      var r = evaluate(G, set, use || o), key = sort + (sort === 'ward' ? '' : slot);   // (blocked damage has one cap for all armor: after one piece the next adds little)
      if (each) { each({ slot: slot, text: text, item: i, o: use, r: r }); return; }
      if (sort === 'roll') { key = 'trait' + slot; }
      if (r[field] > now[field] * 1.001 && (!best[key] || r[field] > best[key].r[field])) { best[key] = { slot: slot, text: text, item: i, o: use, r: r, other: sort === 'piece' || sort === 'own' }; }
    }
    var ores = allowed.filter(function (n) { return G.game._ore_index.has(n); });
    ['weapon'].concat(ARMOR, ['golem1', 'golem2']).forEach(function (s) {
      var i = items[s];
      if (!i || !slots(i).length) { return; }
      i.ores.forEach(function (m, k) { ores.forEach(function (n) {
        if (i.ores.some(function (x) { return x[0] === n; }) || s === 'weapon' && n === 'Ewalkerite') { return; }
        var mix = i.ores.slice(), part = Math.round(100 * m[1] / i.ores.reduce(function (t, x) { return t + x[1]; }, 0)) + '% '; mix[k] = [n, m[1]];
        if (plainEnough(mix)) { tryIt('ores', s, 'Forge it with ' + part + n + ' in place of ' + part + m[0], { ores: mix }); }
      }); });
      // a part of one ore for another: 30% of the mix gives an ore's traits whole, 10% is the least that gives any
      var real = amounts(G, i), sum = real.reduce(function (t, x) { return t + x[1]; }, 0);
      real.forEach(function (m, k) { [0.3, 0.1].forEach(function (share) {
        var n = Math.ceil(share * sum - 1e-9);
        if (n < m[1]) { ores.forEach(function (name) {
          var at = real.findIndex(function (x) { return x[0] === name; }), mix = real.map(function (x) { return x.slice(); });
          if (at === k || at < 0 && real.length >= MAX_ORES || s === 'weapon' && name === 'Ewalkerite') { return; }
          mix[k][1] -= n; if (at < 0) { mix.push([name, n]); } else { mix[at][1] += n; }
          if (plainEnough(mix)) { tryIt('ores', s, 'Forge it with ' + n + (at < 0 ? ' ' : ' more ') + name + ' in place of ' + n + ' of the ' + m[1] + ' ' + m[0], { ores: mix, ratio: false, total: undefined }); }
        }); }
      }); });
      if (s.indexOf('golem') !== 0) {
        (s === 'weapon' ? G.data.calc.weapons.weapons.map(function (w) { return w.name; }) : Object.keys(G.pieces).filter(function (n) { return pieceSlot(n) === s; })).forEach(function (n) {
          var to = s === 'weapon' && G.game._weapon_index.get(n).type;
          if (n !== i.name) { tryIt('piece', s, 'Forge this in place of your ' + i.name + ', with the same mix of ores, runes and +' + (+i.enhance || 0) + (to && to !== type ? ' (a ' + to + ': counted with the same weapon mastery)' : ''), { name: n, ratio: true, total: undefined, made: false }); }
        });
      }
      if (s.indexOf('golem') === 0) { if (+i.level < 25) { tryIt('level', s, 'Level ' + (+i.level || 0) + ' to 25', { level: 25 }); } return; }
      if (i.quality != null && +i.quality < 100) { tryIt('quality', s, 'Quality ' + i.quality + '% to 100%', { quality: 100 }); }
      var rolls = s === 'weapon' ? RUNE_LINES.map(function (l) { return RUNE_LINES.filter(function (x) { return x !== l; }); }) : [[['vitality', ARMOR_RUNE]]], open = sockets(i), typed = (i.rows || []).length > 0, runes = i.runes || [];
      var up = (+i.enhance || 0) < 9 && Object.assign({}, i, { enhance: 9 });
      if (up) { tryIt('enhance', s, 'Enhance +' + (+i.enhance || 0) + ' to +9', { enhance: 9 }); }
      if (s !== 'weapon' && open) {   // (stats typed in by hand stay: they are the traits of the runes that are in there now)
        var ward = [0, 1, 2].map(function (n) { return n < open ? { name: 'Ward Patch', main: bestRoll('Ward Patch'), rows: runes[n] ? runes[n].rows : typed ? [] : [['vitality', ARMOR_RUNE]] } : runes[n] || null; });
        tryIt('ward', s, 'Ward Patch in ' + (open === 1 ? 'its socket' : 'all ' + open + ' open sockets') + ', with the traits your runes have now', { runes: ward });
      }
      rolls.forEach(function (rows) {   // (Drain Edge is always the best weapon rune, for its healing: the user, 2026-12-24)
        var name = s === 'weapon' ? 'Drain Edge' : 'Ward Patch', line = rows.map(function (l) { return stat(l[0]) + ' ' + l[1] + '%'; }).join(', '), fresh = name + ' with ' + line;
        function put(from, to) {
          var l = [0, 1, 2].map(function (n) { return runes[n] || null; });
          for (var n = from; n < to; n++) { var is = l[n] ? l[n].name : name; l[n] = { name: is, main: bestRoll(is), rows: rows }; }
          return l;
        }
        for (var n = 0; n < open; n++) {   // (stats typed in by hand are most likely the runes: nothing to add then)
          if (runes[n]) { tryIt('rune', s, runes[n].name + ' with the best rolls: ' + line, { runes: put(n, n + 1) }); } else if (!typed) { tryIt('rune', s, 'A rune in the empty socket: ' + fresh, { runes: put(n, n + 1) }); }
        }
        if (up && sockets(up) > open) { tryIt('enhance', s, 'Enhance +' + (+i.enhance || 0) + ' to +9, with ' + (sockets(up) - open === 1 ? 'a rune in the new socket' : 'runes in the new sockets') + ': ' + fresh, { enhance: 9, runes: put(open, sockets(up)) }); }
      });
      if (s === 'weapon') { ['rune', 'enhance'].forEach(function (k) {
        var b = best[k + s], fresh = b && (b.item.runes || []).filter(function (r, n) { return r && r !== runes[n]; });
        if (!fresh || !fresh.length) { return; }
        var rows = fresh[0].rows, all = idle(G, Object.assign({}, items, { weapon: b.item }), o, function (r) { return r[field]; }, [].concat.apply([], fresh.map(function (r) { return r.rows; })));
        var free = rows.filter(function (l, n) { return fresh.every(function (r, m) { return all[m * rows.length + n]; }); }), text = function (l) { return stat(l[0]) + ' ' + l[1] + '%'; };
        if (free.length) { b.text = b.text.replace(rows.map(text).join(', '), rows.filter(function (l) { return free.indexOf(l) < 0; }).map(text).concat('any other trait').join(', ') + ' (more ' + free.map(function (l) { return stat(l[0]); }).join(' or ') + ' does nothing for you)'); }
      }); }
    });
    var suit = Object.keys(ACCESSORIES).map(function (s) { return (items[s] || {}).name; }).filter(Boolean)[0], known = G.data.accessories.accessories;
    Object.keys(ACCESSORIES).forEach(function (s) {
      var i = items[s], a = known.filter(function (x) { return i ? x.name === i.name : x.name.toLowerCase() === (suit || 'Eclipse').split(' ')[0].toLowerCase() + ' ' + s; })[0], top = a && setData(G, a.name).maxUpgrade, most = a && mainAt(G, a.name, top);
      if (!a) { return; }
      if (!i) {
        (s === 'belt' ? BELT : [type]).forEach(function (k) { tryIt('new', s, 'Wear a ' + a.name + (s === 'belt' ? ' with ' + stat(k) : s === 'earring' ? ' for a ' + type : '') + ', fully upgraded', { kind: s, name: a.name, ores: [], rows: [], enhance: top, main: most, stat: s === 'belt' || s === 'earring' ? k : undefined }); });
        return;
      }
      i = Object.assign({}, i, { kind: s });
      var level = accLevel(G, i), main = +i.main || 0, wrong = s === 'earring' && type && (i.stat ? i.stat !== type : !main);
      if (wrong) { tryIt('main', s, 'One for a ' + type + ', ' + (main || mainAt(G, a.name, level)) + '%', { stat: type, main: main || mainAt(G, a.name, level) }); }
      if (level < top) { tryIt('enhance', s, 'Enhance +' + level + ' to +' + top + ': main stat ' + most + '%, and its traits grow with it (new ones not counted)', enhanceTo(G, i, top)); }
      if (s === 'belt') { BELT.forEach(function (k) { if (k !== (i.stat || 'lethality') && !(i.rows || []).some(function (r) { return r[0] === k; })) { tryIt('belt', s, 'One with ' + stat(k) + ' as its main stat', { stat: k }); } }); }
      var can = traits(G, Object.assign({}, i, { enhance: level })), rows = i.rows || [], mine = rows.filter(function (r) { return +r[1] > 0 && can.some(function (t) { return t[0] === r[0]; }); }), rest = rows.filter(function (r) { return mine.indexOf(r) < 0 && +r[1] > 0; });
      can.forEach(function (range) {
        var t = [range[0], range[1], Math.round((range[1] + roll * (range[2] - range[1])) * 10) / 10];
        if (s === 'belt' && t[0] === (i.stat || 'lethality')) { return; }
        var had = mine.filter(function (r) { return r[0] === t[0]; })[0];
        (had ? [had] : mine.length < Math.floor(level / 3) ? [null] : mine).forEach(function (r) {
          if (r && r[0] === t[0] && +r[1] >= t[2]) { return; }
          tryIt(r && r === had ? 'roll' : 'trait', s, r ? stat(r[0]) + ' ' + r[1] + '% to ' + (r === had ? '' : stat(t[0]) + ' ') + t[2] + '%' : 'A trait more: ' + stat(t[0]) + ' ' + t[2] + '%', { rows: mine.filter(function (x) { return x !== r; }).concat([[t[0], t[2]]], rest) });
        });
      });
    });
    (own || []).forEach(function (i) { SLOTS.forEach(function (s) {
      if (s.replace(/\d/, '') === i.kind) { tryIt('own', s, 'Wear this one from your gear' + (i.enhance ? ', +' + i.enhance : '') + (items[s] ? ', in place of your ' + items[s].name : ''), i); }
    }); });
    ['Damage Boost +20%', 'Attack Speed +20%', 'Crit Chance +35%', 'Vitality +25%'].forEach(function (n) { if (n !== o.achievement) { tryIt('achievement', '', 'Achievement ' + n + (o.achievement ? ' in place of ' + o.achievement : ''), null, Object.assign({}, o, { achievement: n })); } });
    if ((+o.mastery || 0) < 100) { tryIt('mastery', '', 'Weapon mastery ' + (+o.mastery || 0) + ' to 100', null, Object.assign({}, o, { mastery: 100 })); }
    function more(r, k) { return now[k] > 0 ? 100 * (r[k] / now[k] - 1) : 0; }
    return Object.keys(best).map(function (k) { var b = best[k]; return { slot: b.slot, text: b.text, item: b.item, o: b.o, other: b.other, gain: more(b.r, field), dps: more(b.r, 'total_dps'), ehp: more(b.r, 'ehp'), gs: more(b.r, 'gear_score') }; })
      .sort(function (a, b) { return b.gain - a.gain; });
  }

  /* The few swaps that together help most: [{slot, text, item, o, free: true when it only adds EHP (or damage, for a tank) and costs nothing, gain: % of the objective against
     the one before it (one that only helps with the next can lose), dps, ehp: what the setup has after it}]. want: {objective, allowed, roll, min_ehp}. The same level,
     quality and luck as now. After every swap the best one of each piece stays in the race, also when it costs too much EHP: another can give that back.
     shortcut: within about 0.3% of a search three times as long (four builds, 2026-12-25), not provably the best */
  function improve(G, items, o, want, progress) {
    var field = OBJECTIVES[want.objective], other = want.objective === 'ehp' ? 'total_dps' : 'ehp', start = { items: items, o: o, r: evaluate(G, items, o), path: [] }, least = Math.min(want.min_ehp || 0, start.r.ehp), DEEP = 4, AT_ONCE = 11, done = 0;
    function tries(at, each) { upgrades(G, at.items, at.o, want.objective, want.allowed, want.roll, [], each); }
    function next(at, x) {
      var c = x.item ? Object.assign({}, at.items) : at.items; if (x.item) { c[x.slot] = x.item; }
      return { items: c, o: x.o || at.o, r: x.r, path: at.path.concat({ slot: x.slot, text: x.text, item: x.item, o: x.o, gain: 100 * (x.r[field] / at.r[field] - 1), dps: x.r.total_dps, ehp: x.r.ehp }) };
    }
    function round(from) {
      var race = [from], best = from, top = from.r[field], seen = {};
      for (var d = 0; d < DEEP; d++) {
        var l = [], had = {};
        race.forEach(function (at) {
          tries(at, function (x) { if (x.r[field] > at.r[field] * 0.96) { l.push([x.r[field] * (x.r.ehp < least ? Math.pow(x.r.ehp / least, 1.5) : 1), at, x]); } });
          if (progress) { progress(Math.min(0.99, ++done / (1 + (DEEP - 1) * AT_ONCE))); }
        });
        l.sort(function (a, b) { return b[0] - a[0]; }); race = [];
        for (var n = 0; n < l.length && race.length < AT_ONCE; n++) {
          var x = l[n][2], key = x.r[field].toFixed(3) + ' ' + x.r.ehp.toFixed(1);   // (the same swaps in another order)
          if (had[x.slot] || seen[key]) { continue; }
          had[x.slot] = seen[key] = true;
          var to = next(l[n][1], x), v = x.r[field] * Math.pow(0.997, to.path.length - from.path.length);   // (a swap has to be worth making)
          race.push(to);
          if (x.r.ehp >= least && v > top) { top = v; best = to; }
        }
      }
      return best;
    }
    var at = round(start);
    if (at.path.length === DEEP) { done = 0; at = round(at); }   // (a build with a lot to win)
    for (var k = 0; k < 2; k++) {   // what goes over a cap is worth something elsewhere
      var free = null;
      tries(at, function (x) { if (x.r[field] >= at.r[field] * 0.9995 && x.r[other] > at.r[other] * 1.02 && (!free || x.r[other] > free.r[other])) { free = x; } });
      if (!free) { break; }
      at = next(at, free); Object.assign(at.path[at.path.length - 1], { free: true, gain: 0 });
    }
    return at.path;
  }

  /* The setup with every trait of its accessories this far (0 to 1) from the lowest to the highest roll at its level. */
  function atRolls(G, items, o, far) {
    var set = Object.assign({}, items);
    Object.keys(ACCESSORIES).forEach(function (s) {
      var i = items[s] && Object.assign({}, items[s], { kind: s });
      if (!i) { return; }
      var can = traits(G, Object.assign({}, i, { enhance: accLevel(G, i) }));
      set[s] = Object.assign(i, { rows: (i.rows || []).map(function (r) { var t = can.filter(function (t) { return t[0] === r[0] && +r[1] > 0; })[0]; return t ? [r[0], tenth(t[1] + far * (t[2] - t[1]))] : r; }) });
    });
    return evaluate(G, set, o);
  }

  /* The setup with every weapon, the best first: the same mix of ores, runes and level, and an earring for that type. */
  function weapons(G, items, o, objective) {
    return G.data.calc.weapons.weapons.map(function (w) {
      var set = Object.assign({}, items, { weapon: w.name === items.weapon.name ? items.weapon : Object.assign({}, items.weapon, { name: w.name, ratio: true, total: undefined, made: false }) });
      if (items.earring && items.earring.stat) { set.earring = Object.assign({}, items.earring, { stat: w.type }); }
      var r = evaluate(G, set, o);
      return { name: w.name, type: w.type, value: r[OBJECTIVES[objective]] || 0, dps: r.total_dps, nuke: r.nuke, ehp: r.ehp, skills: r.skills_used };
    }).sort(function (a, b) { return b.value - a.value; });
  }

  /* The lists of the Ranking page: every weapon with the same build. "end" is the build AlohTea ranks with; in the two below it the ores somebody hasn't got
     are swapped for the ones that give the most damage instead (tried one by one on four kinds of weapons, 2026-12-28), so those are our own builds. */
  var RANKING = {
    end: { weapon: 'Fireatacckite 30 Invertite 30 Frost Star 30 Bismuth 10', helmet: 'Invertite 12 Takenokoishi 12 Aidaite 12 Galaxite 4', chestplate: 'Aidaite 18 Fierce Jade 18 Invertite 18 Bizzarite 6',
      leggings: 'Aidaite 15 Invertite 15 Fierce Jade 15 Ewalkerite 5', golem1: 'Aidaite 3 Moon Stone 3 Invertite 3 Bismuth 1' },
    noinv: { weapon: 'Fireatacckite 30 Kitsunite 30 Frost Star 30 Bismuth 10', helmet: 'Vanegos 12 Takenokoishi 12 Aidaite 12 Galaxite 4', chestplate: 'Aidaite 18 Fierce Jade 18 Vooite 18 Bizzarite 6',
      leggings: 'Aidaite 15 Bizzarite 15 Fierce Jade 15 Ewalkerite 5', golem1: 'Aidaite 3 Moon Stone 3 Frost Star 3 Bismuth 1' },
    late: { weapon: 'Fireatacckite 30 Kitsunite 30 Frost Star 30 Bismuth 10', helmet: 'Frost Core 12 Takenokoishi 12 Bizzarite 12 Galaxite 4', chestplate: 'Vooite 18 Fierce Jade 18 Frost Core 18 Bizzarite 6',
      leggings: 'Vooite 15 Frost Core 15 Fierce Jade 15 Bismuth 5', golem1: 'Kitsunite 3 Moon Stone 3 Supermassive Black Hole 3 Bismuth 1' }
  };
  function rankingBuild(name) {   // 'base': the bare weapon
    var plain = { ores: [], rows: [], quality: 100, enhance: 0 };
    if (name === 'base') { return { items: { weapon: Object.assign({ name: 'Reindeer Katana' }, plain) }, o: { mastery: 100, cooldowns: [5, 5, 5], night: false, race: '' } }; }
    var names = { weapon: "Executioner's Greataxe", helmet: "Dreadhorn's Helmet", chestplate: "Juggernaut's Chestplate", leggings: "Juggernaut's Leggings", golem1: 'Golemite' }, list = RANKING[name], items = {};
    Object.keys(list).forEach(function (s) {
      var ores = list[s].match(/\D+ \d+/g).map(function (t) { var m = t.trim().match(/(.*) (\d+)$/); return [m[1], +m[2]]; });
      items[s] = { name: names[s], ores: ores, quality: 100, enhance: 9, ratio: s === 'weapon', rows: ARMOR.indexOf(s) >= 0 ? [['vitality', 30]] : [] };
    });
    items.weapon.rows = [['lethality', 45], ['atk_speed', 54], ['crit_dmg', 45], ['life_steal', 84]];
    items.golem1 = items.golem2 = { name: 'Golemite', ores: items.golem1.ores, level: 25, rows: [] };
    items.necklace = { name: 'Eclipse Necklace', enhance: 9, main: 33.3, rows: [['crit_dmg', 22.8], ['atk_speed', 13.3], ['lethality', 14.3]] };
    items.earring = { name: 'Eclipse Earring', enhance: 9, main: 24.7, rows: [['crit_chance', 38], ['atk_speed', 13.3], ['lethality', 14.3]] };
    items.ring = { name: 'Eclipse Ring', enhance: 9, main: 33.3, rows: [['atk_speed', 13.3], ['reverberation', 4], ['crit_dmg', 22.8]] };
    items.belt = { name: 'Eclipse Belt', enhance: 9, main: 24.7, stat: 'lethality', rows: [['atk_speed', 13.3], ['crit_dmg', 22.8]] };
    return { items: items, o: { mastery: 100, cooldowns: [5, 5, 5], night: true, hits_taken: 0.5, race: 'Frost Wyrm', macro: true, achievement: 'Damage Boost +20%' } };
  }

  /* ---- a build as people write it in the Discord: "Jugg Leggings: 15 Aidaite, 15 Kits, 5 Bis/Gal (…)", "DD: 30% fire 30% fs" */
  var ORE_SHORT = { fs: 'Frost Star', fc: 'Frost Core', fj: 'Fierce Jade' };
  var WEAPON_SHORT = { dd: "Devil's Deed", ega: "Executioner's Greataxe", exga: "Executioner's Greataxe" };
  var SLOT_SHORT = { helmet: 'helmet', helm: 'helmet', chestplate: 'chestplate', chest: 'chestplate', leggings: 'leggings', legs: 'leggings', leg: 'leggings', pants: 'leggings',
    weapon: 'weapon', golem: 'golem', golems: 'golem', golemite: 'golem', golemites: 'golem', final: '', stats: '', accessories: '', accessory: '', runes: '', rune: '', necklace: '', ring: '', belt: '', earring: '' };
  var NOT_ORES = /^(health|hp|ehp|crit|cc|cd|lethality|leth|vitality|vit|damage|dmg|dps|skill|skills|atk|attack|as|speed|armor|def|base|s|sec|secs|seconds|hits?|traits?|ward|drain|aps|physical|life|the|for|and|or|in|k|m)$/;
  function plainName(n) { return String(n).toLowerCase().replace(/[^a-z]/g, ''); }
  function apart(a, b) {   // how many letters differ (Levenshtein)
    var row = Array.from({ length: b.length + 1 }, function (_, j) { return j; });
    for (var i = 1; i <= a.length; i++) { for (var j = 1, left = row[0]++, was; j <= b.length; j++) { was = row[j]; row[j] = Math.min(was + 1, row[j - 1] + 1, left + (a[i - 1] === b[j - 1] ? 0 : 1)); left = was; } }
    return row[b.length];
  }
  /* The name that was meant: [name, sure], or null when none or several fit. short: letters that must be there for the start of a name. */
  function meant(said, names, more, short) {
    var s = plainName(said), fit;
    if (!s) { return null; }
    if (more && more[s]) { return [more[s], true]; }
    fit = names.filter(function (n) { return plainName(n) === s; });
    if (fit.length) { return [fit[0], true]; }
    if (s.length >= short) { fit = names.filter(function (n) { return plainName(n).indexOf(s) === 0; }); if (fit.length === 1) { return [fit[0], true]; } if (fit.length > 1) { return null; } }
    if (s.length < 5) { return null; }
    fit = names.map(function (n) { var x = plainName(n); return [Math.min(apart(s, x), short <= s.length ? apart(s, x.slice(0, s.length)) : 99), n]; }).sort(function (a, b) { return a[0] - b[0]; });
    return fit[0][0] <= Math.min(3, Math.floor(s.length / 4)) && fit[0][0] < fit[1][0] ? [fit[0][1], false] : null;
  }
  /* {groups: [{slot: weapon, helmet, chestplate, leggings, golem or '' (not said), name ('' when not said), percent, ores: [{said, n, ore (null: ask), sure, or: another one it named}]}], race} */
  function readBuild(G, text) {
    var words = String(text).slice(0, 20000).replace(/[’`]/g, "'").replace(/[*_~]/g, ' ').match(/\+\d(?!\d)|\d+(?:[.,]\d+)*|[A-Za-z][A-Za-z']*|[^\s]/g) || [], groups = [], now = null, race = '', open = false;
    var known = G.data.calc.ores.ores.map(function (x) { return x.name; }).filter(function (n) { return G.data.ores[n]; }), fresh = known.filter(function (n) { return !G.data.ores[n].old; });
    var arms = G.data.calc.weapons.weapons.map(function (w) { return w.name; }), armor = G.data.armor.map(function (a) { return a.name; });
    var first = function (n) { return n.replace(/great(axe|sword)/i, 'great $1').split(/[\s-]+/).map(function (w) { return w[0]; }).join('').toUpperCase(); };
    function isWord(i) { return /^[A-Za-z]/.test(words[i] || ''); }
    function phrase(i, n) { for (var k = 0; k < n; k++) { if (!isWord(i + k)) { return ''; } } return words.slice(i, i + n).join(' '); }
    function oreAt(i) {   // [name, sure, words]
      var close = null;   // (a name that is right comes before one that looks like it: "Frost Core and")
      for (var n = 3; n > 0; n--) {
        var p = phrase(i, n), m = p && (n > 1 ? meant(p, known, null, 99) : meant(p, fresh, ORE_SHORT, 3) || meant(p, known, null, 3));
        if (m && !(n === 1 && (NOT_ORES.test(p.toLowerCase()) || SLOT_SHORT[p.toLowerCase()] !== undefined))) { if (m[1]) { return [m[0], true, n]; } close = [m[0], false, n]; }
      }
      return close;
    }
    function headAt(i) {   // {slot, name, words}
      for (var n = 4; n > 0; n--) {
        var p = phrase(i, n), s = plainName(p), l = p.toLowerCase(), m;
        if (!p) { continue; }
        if (n === 1 && SLOT_SHORT[l] !== undefined) { return { slot: SLOT_SHORT[l], name: '', words: 1 }; }
        m = n === 1 && WEAPON_SHORT[s] || arms.filter(function (w) { return plainName(w) === s || plainName(w).replace(/s$/, '') === s.replace(/s$/, ''); })[0];
        if (!m && n > 1) { var part = arms.filter(function (w) { var at = 0; return l.split(' ').every(function (x) { var k = w.toLowerCase().replace(/'/g, '').indexOf(x.replace(/'/g, ''), at); at = k + 1; return x.length > 2 && k >= 0; }); }); if (part.length === 1) { m = part[0]; } }
        if (!m && n === 1 && /^[A-Z]{2,4}$/.test(p)) { var by = arms.filter(function (w) { return first(w) === p; }); if (by.length === 1) { m = by[0]; } }
        if (!m && n > 1) { m = meant(p, arms, null, 99); m = m && m[0]; }
        if (m) { return { slot: 'weapon', name: m, words: n }; }
        if (n > 1 && SLOT_SHORT[words[i + n - 1].toLowerCase()] !== undefined) {   // "Jugg Leggings", "Dreadhorn Helmet"
          var slot = SLOT_SHORT[words[i + n - 1].toLowerCase()], piece = suit(phrase(i, n - 1), slot);
          if (piece) { return { slot: slot, name: piece, words: n }; }
        }
      }
      return null;
    }
    function suit(said, slot) {   // the set's piece for this slot
      var s = plainName(said), l = s.length < 4 ? [] : armor.filter(function (a) { return pieceSlot(a) === slot && plainName(a).indexOf(s) === 0; });
      return l.length === 1 ? l[0] : '';
    }
    for (var i = 0; i < words.length;) {
      if (/^\+\d$/.test(words[i])) { if (now && now.ores.length) { words[i] = words[i][1]; } else { i++; } continue; }   // ("Excalibur +9": its level, not an amount)
      var w = words[i], num = /^\d+$/.test(w) && +w > 0 && +w <= 200 ? +w : 0, k, ore, head;
      if (/^\d/.test(w)) {
        k = i + 1;
        if (words[k] === '/' && /^\d+$/.test(words[k + 1] || '')) { k += 2; }   // ("4/6": the first)
        var percent = words[k] === '%'; if (percent) { k++; }
        if (/^x$/i.test(words[k] || '')) { k++; } if (/^of$/i.test(words[k] || '')) { k++; }
        ore = num && oreAt(k); head = !ore && num && headAt(k);
        if (ore || num && open && isWord(k) && !head && !NOT_ORES.test(words[k].toLowerCase())) {
          if (!now) { groups.push(now = { slot: '', name: '', ores: [] }); }
          now.ores.push(ore ? { said: phrase(k, ore[2]), n: num, ore: ore[0], sure: ore[1] } : { said: words[k], n: num, ore: null, sure: false });
          if (percent) { now.percent = true; }
          k += ore ? ore[2] : 1; open = true;
          if (words[k] === '/' && isWord(k + 1)) { var b = oreAt(k + 1); if (b) { now.ores[now.ores.length - 1].or = b[0]; k += 1 + b[2]; } }
        }
        i = k; continue;
      }
      if (!isWord(i)) { i++; continue; }
      head = headAt(i);
      if (head) {
        if (head.slot && now && !now.ores.length && (now.slot === head.slot || now.slot === 'weapon' && head.slot === 'weapon')) { now.name = head.name || now.name; }   // ("Weapon: DD:")
        else if (head.slot && now && now.ores.length && head.slot === 'weapon' && now.slot === '' && !now.name) { groups.push(now = { slot: 'weapon', name: head.name, ores: [] }); }
        else { now = head.slot ? { slot: head.slot, name: head.name, ores: [] } : null; if (now) { groups.push(now); } }
        open = !!head.slot; i += head.words; continue;
      }
      if (now && now.ores.length && !now.name && ARMOR.indexOf(now.slot) >= 0 && suit(w, now.slot)) { now.name = suit(w, now.slot); i++; continue; }   // ("… (Dreadhorn)")
      ore = now ? oreAt(i) : null;   // ("Aidaite x12")
      if (ore) {
        k = i + ore[2]; if (/^[x:-]$/i.test(words[k] || '')) { k++; }
        if (/^\d+$/.test(words[k] || '') && +words[k] <= 200) { if (!now) { groups.push(now = { slot: '', name: '', ores: [] }); } now.ores.push({ said: phrase(i, ore[2]), n: +words[k], ore: ore[0], sure: ore[1] }); if (words[k + 1] === '%') { now.percent = true; } i = k + 1; open = true; continue; }
      }
      if (!race) { G.data.races.forEach(function (r) { var n = r.name.split(' ').length; if (r.name !== 'Golem' && (/^(Relic|Mythical)$/.test(r.rarity) || /^race$/i.test(words[i - 1] || '') || /^race$/i.test(words[i - 2] || '')) && plainName(phrase(i, n)) === plainName(r.name)) { race = r.name; } }); }
      i++;
    }
    return { groups: groups.filter(function (g) { return g.ores.length; }).map(function (g) { g.ores = g.ores.slice(0, 12); return g; }), race: race };
  }

  /* The setup with every race, by the objective. partial: the wiki's calculator doesn't know it, only its always-on stats count. */
  function races(G, items, o, objective) {
    var known = G.data.calc.races.races.map(function (r) { return r.name.toLowerCase(); });
    return G.data.races.map(function (r) {
      var e = evaluate(G, items, Object.assign({}, o, { race: r.name }));
      return { name: r.name, value: e[OBJECTIVES[objective]] || 0, dps: e.total_dps, hp: e.hp, ehp: e.ehp, partial: known.indexOf(r.name.toLowerCase()) < 0 };
    }).sort(function (a, b) { return b.value - a.value; });
  }

  /* The ores of these items that are still missing, and how the raids so far gave them: [{ore, need, have, rate: share of raids, raids: about how many
     more it takes (null: never dropped, or no amount known yet)}], the ones you wait for longest first. */
  function missing(items, have, raids) {
    var need = {};
    Object.keys(items).forEach(function (s) { slots(items[s]).forEach(function (x) { need[x.name] = (need[x.name] || 0) + x.amount; }); });
    return Object.keys(need).filter(function (n) { return need[n] > (have[n] || 0); }).map(function (n) {
      var times = 0, known = 0, sum = 0;
      raids.forEach(function (r) { r.items.forEach(function (i) { if (i[0] === n) { times++; if (i[1]) { known++; sum += i[1]; } } }); });
      var rate = raids.length ? times / raids.length : 0;
      return { ore: n, need: need[n], have: have[n] || 0, rate: rate, raids: known ? Math.ceil((need[n] - (have[n] || 0)) / (rate * sum / known)) : null };
    }).sort(function (a, b) { return (b.raids === null ? Infinity : b.raids) - (a.raids === null ? Infinity : a.raids) || a.rate - b.rate; });
  }
  /* What the raids and rocks after this time gave, amounts that were read only: {ores: {ore: n}, last: time of the newest}. */
  function newOres(G, lists, after) {
    var out = {}, last = after || '';
    lists.forEach(function (l) { l.forEach(function (r) {
      if (after && r.t <= after) { return; }
      if (r.t > last) { last = r.t; }
      r.items.forEach(function (i) { if (i[1] && G.data.ores[i[0]]) { out[i[0]] = (out[i[0]] || 0) + i[1]; } });
    }); });
    return { ores: out, last: last };
  }

  /* Every helmet + chestplate + leggings, mixed sets too, by what the whole setup then does. Each keeps the ores, quality and enhance of the
     piece you wear there (or of another piece you wear, when that slot is empty). */
  function armors(G, items, o, objective, min_ehp) {
    var some = ARMOR.map(function (s) { return items[s]; }).filter(function (i) { return slots(i).length; })[0], out = [];
    if (!some) { return out; }
    var names = ARMOR.map(function (s) { return Object.keys(G.pieces).filter(function (n) { return pieceSlot(n) === s; }); });
    var wear = ARMOR.map(function (s) { return slots(items[s]).length ? items[s] : { ores: some.ores, quality: some.quality, enhance: some.enhance }; });
    var set = Object.assign({}, items);
    names[0].forEach(function (a) { names[1].forEach(function (b) { names[2].forEach(function (c) {
      [a, b, c].forEach(function (n, i) { set[ARMOR[i]] = Object.assign({}, wear[i], { name: n }); });
      var r = evaluate(G, set, o);
      out.push({ names: [a, b, c], value: worth(r, { objective: objective, min_ehp: min_ehp }), dps: r.total_dps, hp: r.hp, ehp: r.ehp });
    }); }); });
    return out.sort(function (x, y) { return y.value - x.value || y.ehp - x.ehp; }).slice(0, 10);
  }

  return { load: load, bestRoll: bestRoll, traits: traits, accLevel: accLevel, enhanceTo: enhanceTo, mainAt: mainAt, sockets: sockets, RUNES: RUNES, missing: missing, newOres: newOres, bestBuild: bestBuild, LUCK: LUCK, rolls: rolls, upgrades: upgrades, fullSet: fullSet, armors: armors, races: races, improve: improve, atRolls: atRolls, weapons: weapons, rankingBuild: rankingBuild, readBuild: readBuild, evaluate: evaluate, starRange: starRange, breakdown: breakdown, optimize: optimize, strength: strength, setName: setName, pieceSlot: pieceSlot,
    accessorySet: accessorySet, lockCount: lockCount, oreCount: oreCount, amounts: amounts, looksLikeRatio: looksLikeRatio, multiplier: multiplier, mergeBuilds: mergeBuilds, OBJECTIVES: OBJECTIVES, BELT: BELT, SLOTS: SLOTS, ARMOR: ARMOR, ACCESSORIES: ACCESSORIES, STATS: STATS, MAX_ORES: MAX_ORES, CAP: CAP, SKILLS: SKILLS, SIGIL: SIGIL, SIGIL_TIME: SIGIL_TIME, SIGIL_BLAST: SIGIL_BLAST };
})(typeof ForgeEngine !== 'undefined' ? ForgeEngine : require('./engine.js'));
if (typeof module !== 'undefined') { module.exports = Calc; }
