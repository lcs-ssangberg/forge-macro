/* A fight played hit by hit with dice, beside the calculator's averages (calc.js, engine.js: the same stats and the same rules). Runs in the worker.
   Sim.run(G, items, o, secs) gives {dps, low, high (8 of 10 fights lie between them), error (of dps, %), calc, steady, parts: [[effect, calculator, simulated]], ...},
   or null without a weapon. The same question always gives the same answer. */
var Sim = (function (E, Calc) {
  'use strict';
  var STATS = ['lethality', 'crit_chance', 'crit_dmg', 'atk_speed'], SIGIL = Calc.SIGIL, SHARE = Calc.SIGIL_TIME;
  // what is thrown for; everything else (Golemites, auras, what needs being hit...) keeps the calculator's average
  var PLAYED = ['weapon', 'reverberation', 'skills', 'explosion', 'fire', 'poison', 'soul_burn', 'foxfire', 'smite', 'blackhole', 'lightning', 'starfall', 'meteor_shower', 'arcane_missile',
    'supernova', 'smash', 'archangel_smite', 'chain_lash', 'dark_smite', 'frost_slash', 'glacier_explosion', 'stellar_mark', 'fox_claws', 'prismatic_shift'];

  /* The game's data without the bonuses that come and go, which the calculator spreads out evenly */
  function games(G) {
    function make(polar, sigil, stars) {
      var d = JSON.parse(JSON.stringify(G.data.calc));
      d.ores.ores.forEach(function (x) {
        if (x.name === 'Fireatacckite' && sigil) { Object.keys(SIGIL).forEach(function (k) { x.stats[k] = { base: SIGIL[k] * SHARE / 10, max: SIGIL[k] * SHARE, divisor: 100 }; }); }
        if (x.name === 'Frost Star' && !polar) { ['lethality', 'crit_dmg', 'atk_speed'].forEach(function (k) { delete x.stats[k]; }); }
        if (x.armor_stats && !stars) { delete x.armor_stats.constellation; }
      });
      return E.buildGameData(d);
    }
    return { all: make(true, true, true), polar: make(false, true, true), sigil: make(true, false, true), stars: make(true, true, false), none: make(false, false, false) };
  }
  /* The four stats with another cap: 1e9 = all of it, 0 = only what comes on top of the caps (Kitsune) */
  function stats(G, items, o, game, cap) {
    var keep = {}, r;
    STATS.forEach(function (k) { keep[k] = E.CAPS[k]; E.CAPS[k] = cap; });
    try { r = Calc.evaluate(Object.assign({}, G, { game: game, golems: {} }), items, o); } finally { Object.assign(E.CAPS, keep); }
    return STATS.reduce(function (t, k) { t[k] = r[k]; return t; }, {});
  }

  function run(G, items, o, secs) {
    var seed = 7;
    function rnd() { seed = (seed * 48271) % 2147483647; return seed / 2147483647; }
    var b = Calc.evaluate(G, items, Object.assign({}, o, { fight: true }));
    if (!(b.weapon_dps > 0)) { return null; }
    secs = Math.min(600, Math.max(10, +secs || 40));
    var f = b.fight, pl = f.plain, p = pl.parts.procs, U = pl.unforged_damage, tdm = pl.trait_damage_multiplier, stronger = 1 + f.stronger / 100, night = o.night !== false ? 1 + p.moon : 1;
    var S = G.sim || (G.sim = games(G)), bare = Object.assign({}, o, { with_skills: false, skills: null });
    var base = stats(G, items, bare, S.none, 1e9), all = stats(G, items, bare, S.all, 1e9), over = stats(G, items, bare, S.none, 0);
    function part(name) { var x = stats(G, items, bare, S[name], 1e9); return STATS.reduce(function (t, k) { t[k] = all[k] - x[k]; return t; }, {}); }
    var polar = part('polar'), sigil = part('sigil').lethality * 100 / (SIGIL.lethality * SHARE), stars = part('stars').lethality;
    var weight = E.CONSTELLATIONS.reduce(function (t, c) { return t + c[0]; }, 0);
    stars /= E.CONSTELLATIONS.reduce(function (t, c) { return t + c[0] / weight * c[1] * (c[2].lethality || 0) / 100; }, 0);
    var swing = (1 + pl.atk_speed) / pl.attack_rate, blast = f.blast / (1 + Calc.SIGIL_BLAST * SHARE * sigil);
    var skills = f.pick ? f.pick.list : [], together = f.pick && f.pick.together;
    function chance(c) { return c > 0 ? Math.min(1, (Math.floor(c * 100 + 1e-6) + 1) / 101) : 0; }   // (as the engine's gameChance)

    function fight(sum) {
      var t = 0, cool = {}, burning = {}, hits = 0, spirits = [], shift = -1, shiftTill = 0, con = null, conAt = -1, mark = -1, markAt = -99, free = 0, ready = [0, 0], turn = 0, more = 1, moreTill = 0;
      var polarAt = rnd() * 40, starsAt = rnd() * 15;   // (when they change is not known: any moment)
      function add(k, v) { sum[k] = (sum[k] || 0) + v * (t <= moreTill ? more : 1); }
      function now() {   // the four stats at this moment: those three buffs go past the caps
        var m = STATS.reduce(function (r, k) { r[k] = Math.min(E.CAPS[k], base[k] - over[k]) + over[k]; return r; }, {}), phase = Math.floor((t + polarAt) / 10) % 4, c = Math.floor((t + starsAt) / 15);
        if (phase === 0) { m.atk_speed += 4 * polar.atk_speed; } else if (phase === 2) { m.lethality += 4 * polar.lethality; } else if (phase === 3) { m.crit_dmg += 4 * polar.crit_dmg; }
        if (c !== conAt) { conAt = c; var r = rnd() * weight; con = E.CONSTELLATIONS.filter(function (x) { return (r -= x[0]) < 0; })[0] || E.CONSTELLATIONS[0]; }
        // (each lasts the 15 s until the next one)
        if (stars) { Object.keys(con[2]).forEach(function (k) { m[k] += con[1] * con[2][k] / 100 * stars; }); }
        m.blast = 1;
        if (sigil > 1e-9) {   // one of five for 8 of 15 s
          if (t - markAt >= 15) { markAt = t; mark = Math.floor(rnd() * 5); }
          if (t - markAt < 8) { if (mark < 3) { var k = Object.keys(SIGIL)[mark]; m[k] += SIGIL[k] / 100 * sigil; } else if (mark === 3) { m.blast = 1 + Calc.SIGIL_BLAST * sigil; } }
        }
        return m;
      }
      function strike(m, crit) { return pl.parts.forged * (1 + m.lethality) * night * (crit ? pl.parts.crit - pl.crit_dmg + m.crit_dmg : 1); }
      function burn(k, c, dmg, lasts, extra, as) {   // set off again while it burns: nothing
        if (!(dmg > 0) || t < (burning[k] || 0) || rnd() >= c) { return; }
        burning[k] = t + lasts; add(as || k, dmg * Math.max(0, Math.min(lasts + extra, secs - t)));
      }
      function once(k, c, wait, dmg, as) { if (dmg > 0 && t >= (cool[k] || 0) && rnd() < c) { cool[k] = t + wait; add(as || k, dmg); } }
      function effects(m, crit, power) {
        var u = U * power;
        once('explosion', chance(p.explosion_chance), 0, u * p.explosion_dmg * blast * m.blast);
        burn('fire', chance(p.fire_chance), u * p.fire_dmg * tdm * stronger, p.fire_duration, 0.5);
        burn('poison', chance(p.poison_chance), u * p.poison_dmg * tdm * stronger, p.poison_duration, -0.5);
        burn('soul_burn', chance(p.soulburn_chance), u * p.soulburn_dmg * tdm, Math.min(5, Math.max(1, p.soulburn_duration)), 0.5);
        burn('foxfire', p.foxfire_chance, u * p.foxfire_dmg, p.foxfire_duration, 0);
        once('smite', chance(p.smite_chance), 0, u * p.smite_dmg);
        once('blackhole', chance(p.blackhole_chance), 1, u * p.blackhole_dmg * tdm * stronger * f.hole);
        once('lightning', chance(p.lightning_chance), p.lightning_cooldown, u * p.lightning_dmg * tdm * stronger);
        once('starfall', chance(p.starfall_chance), p.starfall_cooldown, u * p.starfall_dmg);
        once('arcane_missile', p.arcane_chance, 0.3, u * p.arcane_dmg * tdm * 3);
        once('supernova', p.supernova_chance, 1, pl.supernova_dps > 0 ? u * p.supernova_dmg * tdm * f.nova : 0);
        once('smash', p.smash_chance, p.smash_cooldown, u * p.smash_dmg);
        once('archangel_smite', 0.33, 10, pl.archangel_smite_dps > 0 ? u * 1.5 : 0);
        once('chain_lash', 0.35, 0, pl.chain_lash_dps > 0 ? u * 0.75 : 0);
        once('dark_smite', chance(0.3), 0, pl.dark_smite_dps > 0 ? u * 0.35 : 0);
        once('frost_slash', chance(p.frost_slash_chance), 8, u * p.frost_slash_dmg);
        if (crit) {
          once('meteor_shower', p.meteor_chance, 10, u * p.meteor_dmg * tdm * (3 + Math.floor(rnd() * 3)));
          once('glacier_explosion', chance(p.glacier_chance), 0, u * p.glacier_dmg);
        }
        if (p.stellar_mark_dmg > 0 && ++hits >= p.stellar_mark_hits) { hits = 0; add('stellar_mark', u * p.stellar_mark_dmg); }
        if (p.fox_claws_dmg > 0) {   // three spirits at most
          spirits = spirits.filter(function (x) { return x > t; });
          if (spirits.length < 3 && rnd() < p.fox_claws_chance) { spirits.push(t + 2.22); add('fox_claws', u * p.fox_claws_dmg); }
        }
        if (pl.prismatic_shift_dps > 0) {   // another rune every 10 s
          if (t >= shiftTill) { shift = Math.floor(rnd() * 4); shiftTill = t + 10; }
          if (shift === 0) { burn('shift0', chance(0.77), u * 0.16 * tdm, 12, -0.5, 'prismatic_shift'); }
          if (shift === 1) { once('shift1', chance(0.42), 0, u * 0.7, 'prismatic_shift'); }
          if (shift === 2) { burn('shift2', chance(0.6), u * 0.26 * tdm, 4, 0.5, 'prismatic_shift'); }
          if (shift === 3) { once('shift3', chance(0.47), 3, u * 0.8 * tdm, 'prismatic_shift'); }
        }
      }
      while (t < secs) {
        // the same order as the calculator's rhythm()
        var k = -1, next = Infinity;
        if (together) { next = turn ? ready[1] : Math.max(ready[0], ready[1] - skills[0].cast); k = turn; }
        else if (skills.length) { k = skills[1] && t < ready[0] && ready[1] < ready[0] ? 1 : 0; next = ready[k]; }
        var m = now(), crit;
        if (t >= next) {
          var s = skills[k], from = t, boost = (1 + f.skill_dmg / 100) * (1 + Math.min(Calc.CAP.patience, f.patience * (t - free)) / 100);
          turn = 1 - turn; ready[k] = t + s.every;
          for (var j = 1; j <= s.hits; j++) {
            t = from + s.cast * j / s.hits; m = now(); crit = rnd() < m.crit_chance;
            var part = strike(m, crit) * s.swings / s.hits * boost;
            add('skills', part); if (rnd() < chance(p.reverberation_chance)) { add('reverberation', part); }
            effects(m, crit, s.swings / s.hits);
          }
          t = from + s.cast; free = from;   // (Ewalkerite charges again from the press)
          if (s.mark) { more = 1 + s.mark[0] / 100; moreTill = t + s.mark[1]; }   // (Armorbreaker, Batter)
          continue;
        }
        var length = swing / (1 + m.atk_speed);
        if (next - t < length) { t = next; continue; }   // (a swing that would not end before the skill is not started: half a swing lost on average, as rhythm())
        t += length; m = now(); crit = rnd() < m.crit_chance;
        var hit = strike(m, crit);
        add('weapon', hit); if (rnd() < chance(p.reverberation_chance)) { add('reverberation', hit); }
        effects(m, crit, 1);
      }
      return t;
    }

    var played = PLAYED.filter(function (k) { return b[k + '_dps'] > 0; }), steady = b.total_dps - played.reduce(function (t, k) { return t + b[k + '_dps']; }, 0);
    var n = Math.max(200, Math.round(60000 / secs)), sum = {}, time = 0, each = [];
    for (var i = 0; i < n; i++) {
      var one = {}, t = fight(one), d = 0;
      Object.keys(one).forEach(function (k) { sum[k] = (sum[k] || 0) + one[k]; d += one[k]; });
      time += t; each.push(d / t + steady);
    }
    var dps = steady + Object.keys(sum).reduce(function (t, k) { return t + sum[k]; }, 0) / time, off = Math.sqrt(each.reduce(function (t, x) { return t + (x - dps) * (x - dps); }, 0) / n);
    each.sort(function (x, y) { return x - y; });
    return { dps: dps, low: each[Math.floor(n * 0.1)], high: each[Math.floor(n * 0.9)], error: 200 * off / Math.sqrt(n) / dps, secs: secs, fights: n, calc: b.total_dps, steady: steady, skills: b.skills_used, timed: sigil > 1e-9 || stars > 1e-9 || polar.lethality > 1e-9,
      parts: played.map(function (k) { return [k, b[k + '_dps'], (sum[k] || 0) / time]; }).sort(function (x, y) { return y[1] - x[1]; }) };
  }
  return { run: run };
})(typeof ForgeEngine !== 'undefined' ? ForgeEngine : require('./engine.js'), typeof Calc !== 'undefined' ? Calc : require('./calc.js'));
if (typeof module !== 'undefined') { module.exports = Sim; }
