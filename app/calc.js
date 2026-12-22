/* The app's calculator: a whole set of gear in, damage and health out, and the optimizer. No page in here, so the page, the
   optimizer's worker and tests/test_engine.js share it. Damage comes from engine.js (the wiki's calculator). */
var Calc = (function (E) {
  'use strict';
  var ARMOR = ['helmet', 'chestplate', 'leggings'];
  var ACCESSORIES = { necklace: 'vitality', earring: 'weapon_damage', ring: 'lethality', belt: 'belt' };
  var SLOTS = ['weapon'].concat(ARMOR, Object.keys(ACCESSORIES), ['golem1', 'golem2']);
  // the stats a rune, accessory or extra line can have: [key, name, how several add up]
  var STATS = [['lethality', 'Lethality'], ['crit_chance', 'Critical Chance'], ['crit_dmg', 'Critical Damage'], ['atk_speed', 'Attack Speed'],
    ['weapon_damage', 'Weapon Damage'], ['vitality', 'Vitality'], ['life_steal', 'Life Steal'], ['reduction', 'Damage Reduction'],
    ['fire_dmg', 'Burn damage'], ['fire_chance', 'Burn chance', 'max'], ['fire_time', 'Burn time (s)', 'max', 1],
    ['poison_dmg', 'Poison damage'], ['poison_chance', 'Poison chance', 'max'], ['poison_time', 'Poison time (s)', 'max', 1],
    ['lightning_dmg', 'Lightning damage'], ['lightning_chance', 'Lightning chance', 'max'], ['lightning_cooldown', 'Lightning cooldown (s)', 'min', 1],
    ['blast_dmg', 'Explosion damage'], ['blast_chance', 'Explosion chance', 'max'],
    ['skill_dmg', 'Skill Damage'], ['skill_cdr', 'Skill cooldown reduction']];
  var ABILITIES = ['blast_dmg', 'blast_chance', 'fire_dmg', 'fire_chance', 'fire_time', 'poison_dmg', 'poison_chance', 'poison_time',
    'lightning_dmg', 'lightning_chance', 'lightning_cooldown'];
  // damage reduction of armor pieces themselves (from the community's armour calculator: the wiki doesn't list it)
  var SET_REDUCTION = { "Dreadhorn's Helmet": 5.3, "Juggernaut's Chestplate": 5, "Juggernaut's Leggings": 5 };
  // what the wiki's calculator doesn't know yet: races newer than it (from their pages: only what always works)
  var RACE_EXTRA = { 'Frost Wyrm': { lethality: 35, atk_speed: 20 }, 'Wendigo': { lethality: 10 }, 'Ice Dwarf': { lethality: 20 },
    'Dragon': { fire_dmg: 45, fire_chance: 75, fire_time: 5 } };
  // effects a hit sets off (not what comes by itself or when you are hit)
  var ON_HIT = ['explosion', 'fire', 'poison', 'smite', 'blackhole', 'lightning', 'smash', 'fox_claws', 'foxfire', 'archangel_smite', 'dark_smite', 'trident_toss', 'frost_slash',
    'glacier_explosion', 'starfall', 'stellar_mark', 'ancient_poison', 'prismatic_shift', 'meteor_shower', 'arcane_missile', 'supernova', 'soul_burn'].map(function (k) { return k + '_dps'; });
  var MASTERY = { 'Attack Speed': 'atk_speed', 'Critical Chance': 'crit_chance', 'Critical Damage': 'crit_dmg', 'Vitality': 'vitality', 'Life Steal': 'life_steal' };
  // each skill: [mastery level it opens at, damage in normal hits, seconds it takes, hits] (damage and hits: a "Skills" sheet by build makers in the game's Discord, 2026-12-22;
  // the rest: theforge.gg)
  var SKILLS = {
    'Trick Spinner': [0, 6, 1.525, 2], 'Mutilate': [40, 10.9, 1.942, 12], 'Roll Dice': [70, 10, 1.392, 2], 'Gap Closer': [0, 7.5, 1.154, 1], 'Leap Strike': [40, 6.5, 0.769, 1],
    'Fourfold Slash': [70, 13.55, 2.215, 5], 'Lightning Flash': [0, 7, 0.485, 2], 'Ishigiri': [40, 9.6, 0.862, 2], 'Rolling Slash': [70, 9.4, 0.831, 1], 'Wavecut': [0, 6, 1.071, 2],
    'Strikedown': [40, 6, 1.714, 3], 'Excalibur': [70, 7.2, 1.714, 1], 'Coresplitter': [0, 4.15, 1.202, 3], 'Earthbreaker': [40, 7, 1.44, 2], 'Unstoppable Force': [70, 6.85, 2.69, 11],
    'Thousand Punch': [0, 12, 0.972, 8], 'Dragon Kick': [40, 6.1, 1.056, 1], 'Falling Axekick': [70, 9.8, 1.528, 1], 'Batter': [0, 4, 1.19, 1], 'Rockshoot': [40, 10, 1.262, 3],
    'Groundbreaker': [70, 10.2, 1.964, 4], 'Rampage': [0, 5.4, 2.115, 5], 'War Cry': [40, 1.9, 1.923, 1], 'Leviathan Throw': [70, 12.4, 1.5, 3], 'Machbreaker': [0, 4.85, 1.923, 8],
    'Lightning Strike': [40, 6, 1.282, 4], 'Angel Split': [70, 9.4, 1.282, 1], 'Mightfall': [0, 4.6, 1.55, 2], 'Windcaller': [40, 6.5, 1.786, 1], 'Giant Slayer': [70, 0, 2.607, 1],
    'Guillotine': [0, 3.35, 1, 1], 'Executioner': [40, 7.89, 1.607, 4], 'Armorbreaker': [70, 7.2, 1.964, 3], 'Push Slash': [0, 5.8, 1.154, 2], 'Shield Charge': [40, 6.09, 1, 1], 'Tauntcry': [70, 0, 2.5, 1]
  };
  // trait caps sheet, Discord guides, 2026-12-16
  var CAP = { reduction: 75, patience: 140, shield_chance: 70, shield: 80, phantom: 25, void_phase: 15, parry: 20, life_steal: 100, neg_vitality: 75, moon: 150 };
  var MAX_ORES = 4, BASE_HP = 100;

  function load(data) {
    var game = E.buildGameData(data.calc);
    var pieces = {};
    data.armor.forEach(function (a) { pieces[a.name] = a; });
    return { data: data, game: game, pieces: pieces };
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
     o: {race, achievement, mastery, skills: {weapon type: [[damage % of a hit, activation time in s], one for each skill: typed in, used instead of SKILLS]}, with_skills (count the skills in SKILLS), hits_taken, damage_taken, hp_missing, allies, night (true unless it's false)} */
  function evaluate(G, items, o) {
    o = o || {};
    var add = {}, golems = [], weapon = items.weapon || {}, wslots = slots(weapon);
    function put(k, v) {
      var how = (STATS.filter(function (s) { return s[0] === k; })[0] || [])[2];
      if (!(v > 0 || v < 0)) { return; }
      add[k] = how === 'max' ? Math.max(add[k] || 0, v) : how === 'min' ? Math.min(add[k] || Infinity, v) : (add[k] || 0) + v;
    }
    SLOTS.forEach(function (s) { ((items[s] || {}).rows || []).forEach(function (r) { put(r[0], +r[1]); }); });
    var type = (G.game._weapon_index.get(weapon.name) || {}).type, mastery = G.data.mastery[type] || { skills: [], bonuses: [] };
    put('lethality', (+o.mastery || 0) * 0.1);   // (level 100's own "+10% damage" is these; the game's profile adds it up with Lethality, 2026-12-22)
    mastery.bonuses.forEach(function (b) { if (b[0] <= (+o.mastery || 0) && MASTERY[b[1]]) { put(MASTERY[b[1]], b[2]); } });
    Object.keys(ACCESSORIES).forEach(function (s) {
      var main = +(items[s] || {}).main || 0;
      (s === 'belt' ? ['crit_chance', 'crit_dmg', 'lethality', 'vitality'] : [ACCESSORIES[s]]).forEach(function (k) { put(k, main); });
    });
    var extra = RACE_EXTRA[o.race] || {};
    Object.keys(extra).forEach(function (k) { put(k, extra[k]); });
    var set = accessorySet(items);
    if (set === 'Eclipse') { put('blast_dmg', 20); }
    var night = o.night !== false;
    if (set === 'Dusk') { put('atk_speed', 10); put('weapon_damage', night ? 20 : 0); }
    ['golem1', 'golem2'].forEach(function (s) {
      var g = items[s];
      if (!g || !slots(g).length) { return; }
      var made = E.golem(slots(g), G.game), st = made.stats, list = E.mergeSlots(slots(g), G.game.select_ore), shares = E.slotShares(list);
      list.forEach(function (x, i) {   // a Golemite has its ores' armor traits as well as their weapon traits
        var ore = G.game._ore_index.get(x.name) || {}, d = (G.data.ores[x.name] || {}).defence || {}, k = strength(shares[i]) * made.scaling;
        put('vitality', (d.vitality || 0) * k); put('skill_dmg', (d.skill_dmg || 0) * k);
        ['lethality', 'crit_chance', 'crit_dmg', 'atk_speed'].forEach(function (s) {
          if (!(ore.stats || {})[s] && (ore.armor_stats || {})[s]) { put(s, ore.armor_stats[s].max * k); }
        });
      });
      st.level = +g.level || 0;
      golems.push(st);
    });
    var hp = health(G, items, o, add, wslots);
    var ab = {};
    ABILITIES.forEach(function (k) { ab[k] = (add[k] || 0) / (/_time$|_cooldown$/.test(k) ? 1 : 100); });
    var w = G.game._weapon_index.get(weapon.name);
    var raceName = String(o.race || '');
    var known = G.data.calc.races.races.filter(function (r) { return r.name.toLowerCase() === raceName.toLowerCase(); })[0];
    var build = {
      slots: wslots, weapon_name: weapon.name || '', quality: weapon.quality == null ? 100 : +weapon.quality, forge_level: +weapon.enhance || 0,
      race: known ? known.name : '', bonus_weapon_type: w ? w.type : '', achievement: o.achievement || '',
      night: night, armor_lethality: (add.lethality || 0) / 100, armor_crit_chance: (add.crit_chance || 0) / 100, armor_crit_dmg: (add.crit_dmg || 0) / 100,
      armor_atk_speed: (add.atk_speed || 0) / 100, weapon_damage: (add.weapon_damage || 0) / 100, abilities: ab, golemites: golems,
      armor_helmet: setName((items.helmet || {}).name || ''), armor_chestplate: setName((items.chestplate || {}).name || ''),
      armor_leggings: setName((items.leggings || {}).name || ''), armor_ores: ARMOR.map(function (s) { return slots(items[s]); }),
      hits_taken: +o.hits_taken || 0, damage_taken: +o.damage_taken || 0, hp_missing: (+o.hp_missing || 0) / 100, allies: +o.allies || 0, max_hp: hp.hp
    }, b = E.calculate(build, G.game);
    // skills: at most two (there are two slots), only when they add damage. While one is being used nothing is swung, but every hit of it can set
    // off effects as a swing does, and those then take that hit's damage: chance x effect x weapon x skill (build makers in the game's Discord, 2026-12-22)
    // shortcut: a skill's damage is split evenly over its hits; no skill upgrades or boosts (War Cry, Giant Slayer, Batter, Armorbreaker), add those when someone needs them
    var plain = b, hit = b.attack_rate ? b.weapon_dps / b.attack_rate : 0, interval = w && w.interval, effects = ON_HIT.reduce(function (t, k) { return t + (b[k] || 0); }, 0);
    var faster = 1 - Math.min(90, Math.max(0, add.skill_cdr || 0)) / 100, sets = [];
    b.skills_used = []; b.skills_dps = b.skills_busy = 0; b.skill_dmg = hp.skill_dmg;
    var usable = mastery.skills.map(function (m, i) {
      var typed = ((o.skills || {})[type] || [])[i], known = SKILLS[m[0]];
      var s = typed && typed[0] > 0 ? [typed[0] / 100, +typed[1] || 0]
        : o.with_skills && known && known[0] <= (+o.mastery || 0) ? [known[1], known[2]] : [0, 0], every = m[2] * faster + s[1];
      return { name: m[0], swings: s[0] / every, busy: s[1] / every, casts: 1 / every, hits: (known ? known[3] : 1) / every };   // (a second)
    }).filter(function (s) { return s.swings > 0; });
    usable.forEach(function (a, i) { sets.push([a]); usable.slice(i + 1).forEach(function (c) { sets.push([a, c]); }); });
    var pick = null;
    sets.forEach(function (list) {
      function sum(k) { return list.reduce(function (t, s) { return t + s[k]; }, 0); }
      var p = { list: list, busy: sum('busy'), hits: sum('hits'), swings: sum('swings') };
      if (p.busy >= 1) { return; }
      // Ewalkerite: so much a second without a skill, all spent on the next one (the time between two casts, on average)
      p.boost = (1 + hp.skill_dmg / 100) * (1 + Math.min(CAP.patience, hp.patience * (1 - p.busy) / sum('casts')) / 100);
      p.dps = hit * p.swings * p.boost;
      p.gain = p.dps - plain.weapon_dps * p.busy + effects * (p.swings / plain.attack_rate - p.busy);   // (about: cooldowns left out)
      if (!pick || p.gain > pick.gain) { pick = p; }
    });
    if (pick && hit) {
      var r, left = plain.attack_rate * (1 - pick.busy), power = (left + pick.swings) / (left + pick.hits);   // (power: what a trigger is worth on average, in swings)
      w.interval = interval * plain.attack_rate / (left + pick.hits);
      try { r = E.calculate(build, G.game); } finally { w.interval = interval; }
      r.total_dps += plain.weapon_dps * (1 - pick.busy) - r.weapon_dps + pick.dps;   // (the weapon itself only hits on a swing)
      r.weapon_dps = plain.weapon_dps * (1 - pick.busy);
      ON_HIT.forEach(function (k) { r.total_dps += r[k] * (power - 1); r[k] *= power; });
      if (r.total_dps > plain.total_dps) {
        r.skills_dps = pick.dps; r.skills_busy = pick.busy; r.skills_used = pick.list.map(function (s) { return s.name; }); r.skill_dmg = 100 * (pick.boost - 1);
        r.attack_rate = plain.attack_rate;   // (between the skills)
        b = r;
      }
    }
    b.hp = hp.hp; b.ehp = hp.ehp; b.defence = hp;
    b.life_steal = hp.life_steal;
    b.heal_per_hit = Math.min(b.forged_damage * hp.life_steal / 100, hp.hp * 0.08);
    // as players worked it out in the Discord (questions-n-discussion 2026-12-14, bug-reports 2026-12-09): √(EHP × DPS), without effects that trigger on hit
    b.gear_score = Math.sqrt(Math.max(0, plain.weapon_dps) * Math.max(0, hp.ehp));
    b.balance = Math.sqrt(Math.max(0, b.total_dps) * Math.max(0, hp.ehp));
    return b;
  }

  function health(G, items, o, add, wslots) {
    var flat = BASE_HP, vit = add.vitality || 0, neg = 0, red = add.reduction || 0, regen = 0, steal = add.life_steal || 0;
    var best = { shield_chance: 0, phantom: 0, void_phase: 0, parry: 0, kindness: 0, sacred: 0, patience: 0 }, shield = 0, skill = add.skill_dmg || 0, galaxite = false, pieces = {};
    var r = race(G, o.race);
    if (r.health > 0) { vit += r.health; } else { neg -= r.health || 0; }   // (what takes health away works on the total, after all Vitality)
    if (o.race === 'Wendigo') { ARMOR.forEach(function (s) { if ((G.pieces[(items[s] || {}).name] || {}).category === 'Light') { vit += 40; } }); }
    steal += r.life_steal || 0;
    ARMOR.forEach(function (s) { slots(items[s]).forEach(function (x) { if (x.name === 'Galaxite') { galaxite = true; } }); });
    function traits(list, field) {
      var shares = E.slotShares(list);
      list.forEach(function (x, i) {
        var d = (G.data.ores[x.name] || {})[field], k = strength(shares[i]);
        if (!d || !k) { return; }
        vit += (d.vitality || 0) * k; neg += (d.neg_vitality || 0) * k; regen += (d.regen || 0) * k; steal += (d.life_steal || 0) * k;
        best.patience = Math.max(best.patience, d.patience || 0);   // (whole from 10% on)
        if (field === 'wdefence') { return; }
        skill += (d.skill_dmg || 0) * k;
        shield += (d.shield || 0) * k;
        best.shield_chance = Math.max(best.shield_chance, (d.shield_chance || 0) * k);
        best.phantom = Math.max(best.phantom, (d.phantom || 0) * k);
        best.void_phase = Math.max(best.void_phase, (galaxite && d.void_phase_galaxite || d.void_phase || 0) * k);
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
    red = Math.min(CAP.reduction, red + best.kindness + best.sacred);
    shield = Math.min(CAP.shield, shield);
    neg = Math.min(CAP.neg_vitality, neg);
    ['shield_chance', 'phantom', 'void_phase', 'parry'].forEach(function (k) { best[k] = Math.min(CAP[k], best[k]); });
    var hp = flat * (1 + vit / 100) * (1 - neg / 100);
    var through = (1 - red / 100) * (1 - best.shield_chance * shield / 1e4) * (1 - best.phantom / 100) * (1 - best.void_phase / 100) * (1 - best.parry / 100);
    return { hp: hp, ehp: hp / through, flat: flat, pieces: pieces, vitality: vit, neg_vitality: neg, reduction: red, regen: regen,
      life_steal: Math.min(CAP.life_steal, steal), shield_chance: best.shield_chance, shield: shield, phantom: best.phantom,
      void_phase: best.void_phase, parry: best.parry, skill_dmg: skill, patience: best.patience };
  }

  function accessorySet(items) {
    var sets = Object.keys(ACCESSORIES).map(function (s) { return String((items[s] || {}).name || '').split(' ')[0]; });
    return sets[0] && sets.every(function (x) { return x === sets[0]; }) ? sets[0] : '';
  }

  /* Where each stat comes from: what goes missing without one source, with the caps lifted. In %. */
  function breakdown(G, items, o) {
    var keep = {}, out = {}, stats = ['lethality', 'moon', 'crit_chance', 'crit_dmg', 'atk_speed', 'vitality'];
    Object.keys(E.CAPS).forEach(function (k) { keep[k] = E.CAPS[k]; E.CAPS[k] = 1e9; });
    function read(i, opt) {
      var r = evaluate(G, i, opt);
      return stats.map(function (s) { return s === 'vitality' ? r.defence.vitality : r[s] * 100; });
    }
    function without(keys, field) {
      var c = Object.assign({}, items);
      keys.forEach(function (k) {
        if (c[k]) { var x = Object.assign({}, c[k]); (field || ['ores', 'rows', 'main', 'name']).forEach(function (f) { delete x[f]; }); c[k] = x; }
      });
      return c;
    }
    try {
      var all = read(items, o);
      var src = [['Weapon ores', without(['weapon'], ['ores']), o], ['Helmet ores', without(['helmet'], ['ores']), o],
        ['Chestplate ores', without(['chestplate'], ['ores']), o], ['Leggings ores', without(['leggings'], ['ores']), o],
        ['Armor set', without(ARMOR, ['name']), o], ['Runes', without(['weapon'].concat(ARMOR), ['rows']), o],
        ['Accessories', without(Object.keys(ACCESSORIES)), o], ['Golemites', without(['golem1', 'golem2']), o],
        ['Mastery', items, Object.assign({}, o, { mastery: 0 })], ['Race', items, Object.assign({}, o, { race: '' })], ['Achievement', items, Object.assign({}, o, { achievement: '' })]];
      stats.forEach(function (s, i) { out[s] = { total: all[i], cap: s === 'vitality' ? null : s === 'moon' ? CAP.moon : keep[s] * 100, from: [] }; });
      src.forEach(function (x) {
        read(x[1], x[2]).forEach(function (v, i) {
          var d = all[i] - v;
          if (Math.abs(d) > 0.005) { out[stats[i]].from.push([x[0], d]); }
        });
      });
    } finally {
      Object.keys(keep).forEach(function (k) { E.CAPS[k] = keep[k]; });
    }
    return out;
  }

  var OBJECTIVES = { dps: 'total_dps', hit: 'forged_damage', hp: 'hp', ehp: 'ehp', balance: 'balance', gs: 'gear_score' };

  /* What the optimizer goes by: the objective, much less when health falls under the least wanted (a slope, so the search finds its way back up). */
  function worth(r, want) {
    var v = r[OBJECTIVES[want.objective]] || 0;
    return want.min_hp > r.hp ? v * Math.pow(r.hp / want.min_hp, 6) : v;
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

  // accessory sub-stats that count for damage or health: the wiki's name and ours
  var SUBS = { DamageBoost: 'lethality', AttackSpeedBoost: 'atk_speed', CriticalChance: 'crit_chance', CriticalDamage: 'crit_dmg', LifeSteal: 'life_steal', HealthBoost: 'vitality' };
  /* The best four accessories of one set: which three sub-stats on each, at the highest upgrade with an average roll. */
  function accessories(G, items, o, want) {
    var sub = G.data.substats, best = null, top = -1, round1 = function (v) { return Math.round(v * 10) / 10; };
    sub.sets.forEach(function (set) {
      var grown = set.scale * (1 + sub.upgradeStep * set.maxUpgrade), now = Object.assign({}, items), v = -1;
      Object.keys(ACCESSORIES).forEach(function (s) {
        var a = G.data.accessories.accessories.filter(function (x) { return x.set === set.set && x.slot.toLowerCase() === s; })[0];
        now[s] = { name: a.name, main: parseFloat(a.max), rows: [] };
      });
      for (var round = 0; round < 4; round++) {
        var before = v;
        Object.keys(ACCESSORIES).forEach(function (s) {
          var pool = sub.pool.filter(function (p) { return SUBS[p.key] && String(p.notOn || '').toLowerCase() !== s; }).map(function (p) {
            var r = p.ranges[set.tier - 1];
            return [SUBS[p.key], round1((r[0] + r[1]) / 2 * grown)];
          });
          pool.forEach(function (a, i) { pool.slice(i + 1).forEach(function (b, j) { pool.slice(i + j + 2).forEach(function (c) {
            var t = Object.assign({}, now), w;
            t[s] = Object.assign({}, now[s], { rows: [a, b, c] });
            w = worth(evaluate(G, t, o), want);
            if (w > v || !now[s].rows.length) { v = w; now = t; }
          }); }); });
        });
        if (v <= before) { break; }
      }
      if (v > top) { top = v; best = now; }
    });
    var out = {};
    Object.keys(ACCESSORIES).forEach(function (s) { out[s] = best[s]; });
    return out;
  }

  /* The ores of the weapon and all armor together: one piece after the other, again and again until nothing gets better.
     want: like optimize, with counts {slot: n} for the pieces to do; owned ores are shared out between them. With accessories: true those are chosen too. */
  function optimizeAll(G, items, o, want, progress) {
    var names = Object.keys(want.counts), now = Object.assign({}, items), ROUNDS = 4, last = 0;
    if (want.have) { names.forEach(function (s) { now[s] = Object.assign({}, now[s], { ores: [] }); }); }   // (what is on now may not be owned)
    for (var round = 0; round < ROUNDS; round++) {
      for (var i = 0; i < names.length; i++) {
        var s = names[i], have = want.have && Object.assign({}, want.have);
        if (have) { names.forEach(function (q) { if (q !== s) { slots(now[q]).forEach(function (x) { have[x.name] = (have[x.name] || 0) - x.amount; }); } }); }
        var r = optimize(G, now, o, { slot: s, count: want.counts[s], objective: want.objective, min_hp: want.min_hp, allowed: want.allowed, have: have,
          from: round && now[s].ores })[0]   // (after the first round: on from what it found);
        if (!r) { return null; }
        now[s] = Object.assign({}, now[s], { ores: r.ores });
        if (progress) { progress((round * names.length + i + 1) / (ROUNDS * names.length)); }
      }
      var acc = want.accessories ? accessories(G, now, o, want) : null;
      if (acc) { Object.assign(now, acc); }
      var v = worth(evaluate(G, now, o), want);
      if (v <= last * 1.0005) { break; }
      last = v;
    }
    var ores = {};
    names.forEach(function (s) { ores[s] = now[s].ores; });
    return { ores: ores, accessories: acc, value: worth(evaluate(G, now, o), want) };
  }

  /* The set whose pieces are all worn (Juggernaut has two), or ''. Each piece gives its part of the set's stats; the set's special effect needs all. */
  function fullSet(names) {
    var sets = names.map(function (n) { return setName(n || ''); });
    return Object.keys(E.ARMOR_SETS).filter(function (k) { return sets.filter(function (s) { return s === k; }).length >= E.ARMOR_SETS[k].pieces; })
      .sort(function (a, b) { return E.ARMOR_SETS[b].pieces - E.ARMOR_SETS[a].pieces; })[0] || '';
  }

  /* What to build from the ores there are: which weapon, which armor and what goes in them. want: {objective, min_hp, allowed, have, usual: {slot: ores},
     accessories}. What is worn already (accessories, runes, Golemites, enhance, quality) is kept. Ores first for a likely build, then the weapon and
     armor that do most with those ores, then the ores again. With too few ores pieces get smaller, and then left out. */
  function bestBuild(G, items, o, want, progress) {
    var weapons = G.data.calc.weapons.weapons, least = G.data.calc.weapons.type_min_ore, now = Object.assign({}, items), steps = 3, done = 0, r = null;
    var names = { weapon: "Devil's Deed", helmet: 'Shogun Helmet', chestplate: 'Shogun Chestplate', leggings: 'Shogun Leggings' };
    var use = ['weapon'].concat(ARMOR), total = 0, need = 0;
    use.forEach(function (s) { now[s] = Object.assign({ quality: 100, enhance: 0, rows: [] }, items[s], { name: names[s] }); need += want.usual[s]; });
    Object.keys(want.have || {}).forEach(function (n) { if (want.allowed.indexOf(n) >= 0) { total += want.have[n]; } });
    var part = want.have ? Math.min(1, total / need) : 1;
    function pickWeapon(most) {   // the strongest one that this many ores can make, to start from
      return weapons.filter(function (w) { return least[w.type] <= most; }).sort(function (a, b) { return b.damage / b.interval - a.damage / a.interval; })[0].name;
    }
    function count(s) { return Math.max(s === 'weapon' ? least[G.game._weapon_index.get(now.weapon.name).type] : 3, Math.floor(want.usual[s] * part)); }
    function ores() {
      while (use.length) {
        var counts = {};
        use.forEach(function (s) { counts[s] = count(s); });
        var got = optimizeAll(G, now, o, Object.assign({}, want, { counts: counts, slot: undefined }), function (p) { if (progress) { progress((done + p) / steps); } });
        if (got) {
          use.forEach(function (s) { now[s] = Object.assign({}, now[s], { ores: got.ores[s] }); });
          if (got.accessories) { Object.assign(now, got.accessories); }
          return got;
        }
        if (use.length === 1 && Math.floor(want.usual.weapon * part) <= 3) { return null; }
        if (part > 0.3 || use.length === 1) { part *= 0.8; } else { delete now[use.pop()]; if (use.length === 1) { part = Math.min(1, total / want.usual.weapon); } }
        now.weapon = Object.assign({}, now.weapon, { name: pickWeapon(Math.max(3, Math.floor(want.usual.weapon * part))) });
      }
      return null;
    }
    for (; done < steps; done++) {
      r = ores();
      if (!r) { return null; }
      if (done === steps - 1) { break; }
      var amount = slots(now.weapon).reduce(function (t, x) { return t + x.amount; }, 0), top = -1, name = now.weapon.name;
      weapons.forEach(function (w) {
        if (least[w.type] > amount) { return; }
        var v = worth(evaluate(G, Object.assign({}, now, { weapon: Object.assign({}, now.weapon, { name: w.name }) }), o), want);
        if (v > top) { top = v; name = w.name; }
      });
      now.weapon = Object.assign({}, now.weapon, { name: name });
      var a = armors(G, now, o, want.objective, want.min_hp)[0];
      ARMOR.forEach(function (s, i) { if (now[s] && a) { now[s] = Object.assign({}, now[s], { name: a.names[i] }); } });
    }
    var out = {};
    use.forEach(function (s) { out[s] = { name: now[s].name, ores: now[s].ores }; });
    return { pieces: out, accessories: r.accessories, value: worth(evaluate(G, now, o), want) };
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
  function armors(G, items, o, objective, min_hp) {
    var some = ARMOR.map(function (s) { return items[s]; }).filter(function (i) { return slots(i).length; })[0], out = [];
    if (!some) { return out; }
    var names = ARMOR.map(function (s) { return Object.keys(G.pieces).filter(function (n) { return pieceSlot(n) === s; }); });
    var wear = ARMOR.map(function (s) { return slots(items[s]).length ? items[s] : { ores: some.ores, quality: some.quality, enhance: some.enhance }; });
    var set = Object.assign({}, items);
    names[0].forEach(function (a) { names[1].forEach(function (b) { names[2].forEach(function (c) {
      [a, b, c].forEach(function (n, i) { set[ARMOR[i]] = Object.assign({}, wear[i], { name: n }); });
      var r = evaluate(G, set, o);
      out.push({ names: [a, b, c], value: worth(r, { objective: objective, min_hp: min_hp }), dps: r.total_dps, hp: r.hp, ehp: r.ehp });
    }); }); });
    return out.sort(function (x, y) { return y.value - x.value || y.ehp - x.ehp; }).slice(0, 10);
  }

  return { load: load, missing: missing, newOres: newOres, bestBuild: bestBuild, fullSet: fullSet, optimizeAll: optimizeAll, armors: armors, races: races, evaluate: evaluate, breakdown: breakdown, optimize: optimize, strength: strength, setName: setName, pieceSlot: pieceSlot,
    accessorySet: accessorySet, SLOTS: SLOTS, ARMOR: ARMOR, ACCESSORIES: ACCESSORIES, STATS: STATS, MAX_ORES: MAX_ORES, CAP: CAP, SKILLS: SKILLS };
})(typeof ForgeEngine !== 'undefined' ? ForgeEngine : require('./engine.js'));
if (typeof module !== 'undefined') { module.exports = Calc; }
