/* From MediaWiki:ForgeCalculator.js on The Forge Official Roblox Wiki (https://forgewiki.org), by its contributors,
   CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/); this file keeps that licence.
   Changed: only the calculation is kept, and the corrections in tools/update_wiki.py (PATCHES) are applied.
   Made by tools/update_wiki.py: do not edit by hand. */
var ForgeEngine = (function () {
  'use strict';
  var NONE_LABEL = 'None';
  var SELECT_ORE = 'Select Ore';
  var FILE_LINK_OPEN = '[[' + 'File:';

  var SHARE_GATE = 0.10;
  var RAMP_TOP = 0.30;
  var RAMP_SPAN = RAMP_TOP - SHARE_GATE;

  var FORGE_MULT = {
    0: 1.0, 1: 1.05, 2: 1.1, 3: 1.15, 4: 1.2,
    5: 1.25, 6: 1.3, 7: 1.35, 8: 1.4, 9: 1.5
  };

  var RACE_LETHALITY = {
    'Archangel': 0.20,
    'Demon': 0.20,
    'Orc': 0.10,
    'Shadow': 0.05,
    'Dragonborn': 0.12,
    'Orc Lord': 0.40,
    'Fallen Angel': 0.20,
    'Frost Wyrm': 0.15,
    'Ice Dwarf': 0.20,
    'Wendigo': 0.10,
    'Dragon': 0.10
  };

  var CLASS_LETHALITY = {
    'Felynx,Gauntlet': 0.20,
    'Felynx,Gauntlets': 0.20,
    'Vampire,Straight Sword': 0.10,
    'Imp,Spear': 0.25,
    'Ice Dwarf,Great Axe': 0.10,
    'Dragon,Colossal Sword': 0.15
  };

  var RACE_ATK_SPEED = {
    'Shadow': 0.10,
    'Demon': 0.20,
    'Archangel': 0.20,
    'Fallen Angel': 0.10
  };

  var CLASS_ATK_SPEED = {
    'Goblin,Dagger': 0.10,
    'Golem,Colossal Sword': 0.15,
    'Golem,Great Axe': 0.15,
    'Felynx,Gauntlet': 0.20,
    'Felynx,Gauntlets': 0.20,
    'Imp,Spear': 0.20,
    'Ice Dwarf,Great Axe': 0.10,
    'Dragon,Colossal Sword': 0.10
  };

  var FROST_WYRM_SCALES = 0.20;
  var FROST_WYRM_DRACONIC_SCALES = 0.30;

  var UNCAPPED_RACE_LETHALITY = { 'Kitsune': 0.20 };
  var ARMOR_SLOTS = ['helmet', 'chestplate', 'leggings'];

  function armorSet(pieces, bonus, types, classes, lethality, slots) {
    return {
      pieces: pieces,
      types: types,
      classes: classes,
      lethality: lethality === false ? 0.0 : bonus,
      atk_speed: bonus,
      slots: slots || ARMOR_SLOTS
    };
  }

  var ARMOR_SETS = {
    'Light': armorSet(3, 0.125, ['Dagger'], [], false),
    'Ninja': armorSet(3, 0.12, [], ['Ninja']),
    'Voidstrider': armorSet(3, 0.10, [], ['Rogue']),
    'Medium': armorSet(3, 0.20, [], ['Gladiator']),
    'Samurai': armorSet(3, 0.10, [], ['Samurai']),
    'Viking': armorSet(3, 0.125, [], ['Viking']),
    'Rootguard': armorSet(3, 0.10, [], ['Graveyard', 'Holy']),
    'Gloomwarden': armorSet(3, 0.10, [], ['Crystallized']),
    'Knight': armorSet(3, 0.075, [], ['Knight']),
    'Dark Knight': armorSet(3, 0.075, [], ['Dark Knight']),
    'Wolf': armorSet(3, 0.075, ['Gauntlet'], []),
    'Raven': armorSet(3, 0.075, [], ['Hellbound']),
    'Vanguard': armorSet(3, 0.075, ['Halberd', 'Spear'], []),
    'Shogun': armorSet(3, 0.06, ['Katana', 'Halberd'], []),
    'Juggernaut': armorSet(2, 0.05, ['Colossal Sword', 'Great Sword'], [], true, ['chestplate', 'leggings']),
    'Dreadhorn': armorSet(3, 0.08, [], ['Sword & Shield']),
    "Goblin's Crown": armorSet(1, 0.05, [], ['Brute'], true, ['helmet'])
  };

  var UNCAPPED_CLASS_LETHALITY = { 'Fairy,Spear': 0.15 };
  var UNCAPPED_RACE_ATK_SPEED = { 'Kitsune': 0.20 };
  var UNCAPPED_CLASS_ATK_SPEED = { 'Fairy,Spear': 0.15 };
  var UNCAPPED_RACE_CRIT_DMG = { 'Kitsune': 0.15 };
  var DRYAD_GROVE_CRIT_CHANCE = 0.15;
  var DRYAD_GROVE_CRIT_DMG = 0.15;
  var DRYAD_VITAL_POWER_STEP_HP = 1000;
  var DRYAD_VITAL_POWER_PER_STEP = 0.05;
  var DRYAD_VITAL_POWER_MAX_STEPS = 10;
  var ORC_LORD_WARBRINGER_PER_TENTH = 0.075;
  var ORC_LORD_LORD_OF_WAR_PER_STACK = 0.075;
  var ORC_LORD_LORD_OF_WAR_MAX_STACKS = 5;

  var RACE_FIRE_DMG = { 'Dragonborn': 0.30, 'Demon': 0.20, 'Dragon': 0.45 };
  var RACE_FIRE_CHANCE = { 'Dragonborn': 0.40, 'Dragon': 0.75 };
  var RACE_FIRE_TIME = { 'Dragonborn': 3, 'Demon': 3, 'Dragon': 5 };

  var RACE_SMITE_DMG = { 'Angel': 0.30 };
  var RACE_SMITE_CHANCE = { 'Angel': 0.50 };

  var RACE_BERSERK = { 'Minotaur': 0.30, 'Fallen Angel': 0.30 };

  var RACE_SMASH_DMG = { 'Orc Lord': 1.0 };
  var RACE_SMASH_COOLDOWN = { 'Orc Lord': 10.0 };
  var RACE_SMASH_CHANCE = { 'Orc Lord': 0.25 };

  var RACE_FOX_CLAWS_DMG = { 'Kitsune': 0.75 };
  var RACE_FOX_CLAWS_CHANCE = { 'Kitsune': 0.25 };
  var FOX_CLAWS_SPIRITS = 3;
  var FOX_CLAWS_SPIRIT_TIME = 2.22;

  var RACE_FOXFIRE_DMG = { 'Kitsune': 0.3 };
  var RACE_FOXFIRE_CHANCE = { 'Kitsune': 0.5 };
  var RACE_FOXFIRE_TIME = { 'Kitsune': 3.0 };

  var ARCHANGEL_SMITE_DMG = 1.5;
  var ARCHANGEL_SMITE_CHANCE = 0.33;
  var ARCHANGEL_SMITE_COOLDOWN = 10.0;
  var DEMON_CURSED_AURA_DMG = 0.1;
  var RACE_DARK_SMITE_DMG = { 'Fallen Angel': 0.35 };
  var RACE_DARK_SMITE_CHANCE = { 'Fallen Angel': 0.3 };
  var TRIDENT_TOSS = { 'Imp,Spear': [1.2, 1.0, 8.0] };
  var REVERBERATION_ORE = 'Echotite';
  var REVERBERATION_CHANCE = { 'Dagger': 0.20, 'Straight Sword': 0.16, 'Gauntlet': 0.12 };
  var REVERBERATION_DEFAULT_CHANCE = 0.08;
  var STARFALL_GALAXITE_MULT = 225 / 125;
  var STARFALL_ORE = 'Frost Star';
  var STARFALL_COOLDOWN = 10;
  var TRAINING_DAY_LETHALITY = 0.15;
  var TRAINING_DAY_ATK_SPEED = 0.15;
  var SKELETON_KING_HP = 7200;
  var STELLAR_MARK_HITS = 5;

  var EXPLOSION_DMG_CAP = 2.5;
  var SMITE_DMG_CAP = 2.5;
  var MOON_CAP = 1.5;
  var FIRE_TIME_RANGE = [1.0, 5.0];
  var POISON_TIME_RANGE = [1.0, 15.0];
  var DEFAULT_LIGHTNING_COOLDOWN = 10.0;
  var BLACKHOLE_CHANCE = 0.3;
  var BLACKHOLE_COOLDOWN = 1.0;
  var GALAXITE_BISMUTH_WAVE = 1.25;
  var PRISMATIC_SHIFT_ORE = 'Bismuth';
  var PRISMATIC_SHIFT_RUNE_COUNT = 4;
  var PRISMATIC_POISON = [0.16, 0.77, 12.0];
  var PRISMATIC_EXPLOSION = [0.70, 0.42];
  var PRISMATIC_FIRE = [0.26, 0.60, 4.0];
  var PRISMATIC_LIGHTNING = [0.80, 0.47, 3.0];
  var FIRE_TICK_OFFSET = 0.5;
  var POISON_TICK_OFFSET = -0.5;
  var METEOR_SHOWER_COOLDOWN = 10.0;
  var METEOR_SHOWER_METEORS = (3 + 5) / 2;
  var ARCANE_MISSILE_COUNT = 3;
  var ARCANE_MISSILE_GAP = 0.3;
  var SUPERNOVA_COOLDOWN = 1.0;
  var SOUL_BURN_TIME_RANGE = [1.0, 5.0];
  var TRICK_OR_TREAT_MIN_ATTACKS = 2;
  var TRICK_OR_TREAT_EFFECTS = 7;
  var TRICK_OR_TREAT_DAMAGE_MULTS = [1.25, 1.5];
  var TRICK_OR_TREAT_BURN = [0.25, 3.0];
  var TRICK_OR_TREAT_POISON = [0.20, 4.0];
  var ARMOR_STACKABLE = ['lethality', 'crit_chance', 'crit_dmg', 'moon', 'fire_dmg', 'class_hellbound', 'class_holy',
    'class_graveyard', 'berserker_dmg', 'radioactive_dmg', 'bad_smell_dmg', 'toxic_veins_dmg', 'thorn_dmg', 'backfire', 'sakura'];
  var ARMOR_LOWEST = ['bad_smell_cooldown', 'berserker_cooldown'];
  var CLASS_TRAITS = { class_hellbound: 'Hellbound', class_holy: 'Holy', class_graveyard: 'Graveyard' };
  var LOW_HP_MISSING = 0.65;
  var BERSERKER_CAP = 2.0;
  var SAKURA_DURATION = 15.0;
  var SAKURA_COOLDOWN = 30.0;
  var CONSTELLATIONS = [
    [20, 5, { lethality: 1.0 }],
    [16, 7, { crit_chance: 0.4 }],
    [16, 7, {}],
    [16, 5, { atk_speed: 0.8 }],
    [16, 6, { crit_dmg: 0.8 }],
    [12, 6, {}],
    [4, 7, { lethality: 0.8, atk_speed: 0.6 }]
  ];
  var HOPES_MAX_ALLIES = 4;
  var BRAVERY_MAX = 0.35;
  var VOID_MARK_MAX_BOOST = 0.30;
  var TOXIC_TICK = 0.95;
  var TOXIC_VEINS_DAMAGE_CAP = 1.25;
  var THORN_COOLDOWN = 0.05;
  var THORN_CAP_OF_MAX_HP = 0.05;
  var THORN_MIN_DAMAGE = 0.1;
  var LUCKY_CYAN_DURATION = 3.0;
  var LUCKY_CYAN_KITSUNITE_DMG = 0.65;
  var GOBLIN_LIFETIME = 30.0;
  var GOBLIN_DAMAGE_SHARE = 0.05;
  var GOBLIN_ATTACK_COOLDOWN = 1.0;
  var HOARFROST_TICK = 1.0;
  var HOARFROST_MAX_CHANCE = 0.5;
  var HOARFROST_MAX_DAMAGE = 1.5;
  var HOARFROST_AURORA_ORE = 'Bismuth';
  var HOARFROST_ORE = 'Frost Core';
  var BACKFIRE_CHANCE = 0.25;
  var COOLDOWN_EPSILON = 1e-9;
  var PROC_ROLL_SIDES = 101;
  var GOLEMITE_MIN_LEVEL = 13;
  var GOLEMITE_MAX_LEVEL = 25;
  var GOLEMITE_BASE_DMG = 0.02;
  var GOLEMITE_DMG_RAMP = 0.04;
  var GOLEMITE_RAMP_LEVELS = 12;
  var GOLEMITE_HITS_PER_SECOND = 0.66666666666666;
  var GOLEMITE_RARITY_ORDER = ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary', 'Mythic', 'Relic', 'Exotic', 'Divine'];
  var GOLEMITE_TRAIT_SCALING = {
    Common: 0.06,
    Uncommon: 0.08,
    Rare: 0.12,
    Epic: 0.15,
    Legendary: 0.18,
    Mythic: 0.23,
    Relic: 0.25,
    Exotic: 0.28,
    Divine: 0.30
  };
  var GOLEMITE_FIELDS = [
    'level', 'fire_dmg', 'fire_chance', 'fire_time', 'poison_dmg', 'poison_chance', 'poison_time',
    'lightning_dmg', 'lightning_chance', 'lightning_cooldown', 'blast_dmg', 'blast_chance',
    'smite_dmg', 'smite_chance', 'blackhole_dmg', 'blackhole_chance', 'resonance_dmg', 'moon',
    'lethality', 'crit_chance', 'crit_dmg', 'atk_speed',
    'starfall_dmg', 'starfall_chance', 'starfall_cooldown', 'ancient_poison_dmg', 'ancient_poison_chance', 'ancient_poison_duration', 'frost_slash_dmg', 'frost_slash_chance', 'glacier_dmg', 'glacier_chance', 'stellar_mark_dmg', 'reverberation_chance'
  ];

  var AVG_POWER_EXCLUDED = ['Ewalkerite', 'Fichilliumorite', 'Bismuth'];

  var CAPS = {
    lethality: 3.0,
    crit_chance: 1.0,
    crit_dmg: 1.5,
    atk_speed: 1.5,
    berserk: 2.0
  };

  var TRAIT_POWER_SLOPE = 4.5;
  var TRAIT_POWER_FLOOR = 0.1;

  var CAP_CLASS = 'fc-is-capped';

  var CORE_STATS = ['lethality', 'crit_chance', 'crit_dmg', 'atk_speed'];

  var RUNE_UNLOCK_LEVELS = [3, 6, 9];
  var RUNE_CELLS_PER_LINE = 3;

  function unlockedRuneCells(runeCells, forgeLevel) {
    return (runeCells || []).map(function (cell, i) {
      var level = RUNE_UNLOCK_LEVELS[Math.floor(i / RUNE_CELLS_PER_LINE)];
      return level !== undefined && forgeLevel >= level ? cell : NONE_LABEL;
    });
  }

  var EXPECTED_COUNTS = {
    ores: 167,
    weapons: 100,
    races: 27,
    runes: 46,
    achievements: 16
  };

  function shareScaling(base, max, share, divisor, rng) {
    if (divisor === undefined) { divisor = 100; }
    var gated = !(rng && rng.gated === false);
    if (gated && share < SHARE_GATE) { return 0.0; }
    var value = base + (max - base) * Math.min((share - SHARE_GATE) / RAMP_SPAN, 1.0);
    value = value / divisor;
    if (rng && typeof rng.ceiling === 'number') { value = Math.min(rng.ceiling, value); }
    if (rng && typeof rng.floor === 'number') { value = Math.max(rng.floor, value); }
    return value;
  }

  function scaleRange(rng, share) {
    return shareScaling(rng.base, rng.max, share, rng.divisor, rng);
  }

  function slotShares(slots) {
    var total = 0;
    for (var i = 0; i < slots.length; i++) { total += slots[i].amount; }
    if (total === 0) { return slots.map(function () { return 0.0; }); }
    return slots.map(function (s) { return s.amount / total; });
  }

  function slotPower(slot, game) {
    if (slot.name === game.select_ore) { return 1.0; }
    var ore = game._ore_index.get(slot.name);
    return (ore && typeof ore.multiplier === 'number') ? ore.multiplier : 1.0;
  }

  function mergeSlots(slots, selectOre) {
    var merged = [];
    var firstIndex = {};
    slots.forEach(function (slot) {
      var real = slot.name && slot.name !== selectOre;
      if (real && Object.prototype.hasOwnProperty.call(firstIndex, slot.name)) {
        var i = firstIndex[slot.name];
        merged[i] = { name: slot.name, amount: merged[i].amount + slot.amount };
        merged.push({ name: selectOre, amount: 0.0 });
        return;
      }
      if (real) { firstIndex[slot.name] = merged.length; }
      merged.push({ name: slot.name, amount: slot.amount });
    });
    return merged;
  }

  function weightedPower(slots, game) {
    var total = 0.0;
    var weighted = 0.0;
    slots.forEach(function (s) {
      total += s.amount;
      weighted += s.amount * slotPower(s, game);
    });
    return total > 0 ? weighted / total : null;
  }

  function avgOrePower(slots, game) {
    var filled = slots.filter(function (s) { return s.name && s.name !== game.select_ore; });
    var kept = filled.filter(function (s) { return AVG_POWER_EXCLUDED.indexOf(s.name) === -1; });
    var neutral = filled.filter(function (s) { return AVG_POWER_EXCLUDED.indexOf(s.name) !== -1; });
    var keptPower = weightedPower(kept, game);
    if (keptPower !== null) { return keptPower; }
    var neutralPower = weightedPower(neutral, game);
    if (neutralPower !== null) { return neutralPower; }
    var pool = kept.length ? kept : neutral;
    if (!pool.length) { return 1.0; }
    var sum = 0.0;
    pool.forEach(function (s) { sum += slotPower(s, game); });
    return sum / pool.length;
  }

  function forgeMultiplier(level) {
    return FORGE_MULT[level] !== undefined ? FORGE_MULT[level] : 1.0;
  }

  function weaponBases(weapon, avgPower, quality, forgeLevel) {
    if (!weapon) { return [0.0, 0.0]; }
    var base = weapon.damage * avgPower * (1 + quality / 100.0);
    return [base, base * forgeMultiplier(forgeLevel)];
  }

  function attackRate(weapon, atkSpeedTotal) {
    var interval = (weapon && typeof weapon.interval === 'number') ? weapon.interval : 1.0;
    return (1 + atkSpeedTotal) / interval;
  }

  function critBlend(ccTotal, cdTotal) {
    var cc = Math.min(ccTotal, 1.0);
    return cc * cdTotal + (1 - cc);
  }

  var STAT_PATTERNS = [
    ['lethality', ['Damage Boost', 'Lethality']],
    ['crit_chance', ['Crit Chance']],
    ['crit_dmg', ['Crit DMG']],
    ['atk_speed', ['Attack Speed', 'Atk Speed']]
  ];

  function extractValue(text) {
    var idx = text.indexOf('+');
    if (idx < 0) { return null; }
    var rest = text.slice(idx + 1);
    if (!rest) { return null; }
    var numStr = rest.slice(0, -1).trim();
    var val = parseFloat(numStr);
    return isNaN(val) ? null : val;
  }

  function parseTrait(text) {
    if (!text) { return null; }
    var stripped = String(text).trim();
    if (!stripped || stripped.toLowerCase() === 'none') { return null; }
    var raw = extractValue(stripped);
    if (raw === null) { return null; }
    var low = stripped.toLowerCase();
    for (var i = 0; i < STAT_PATTERNS.length; i++) {
      var stat = STAT_PATTERNS[i][0];
      var keys = STAT_PATTERNS[i][1];
      for (var j = 0; j < keys.length; j++) {
        if (low.indexOf(keys[j].toLowerCase()) !== -1) {
          return { stat: stat, value: raw / 100.0 };
        }
      }
    }
    return null;
  }


  var TRAIT_STAT_DISPLAY = {
    lethality: { name: 'Lethality', group: 'simple', agg: 'sum' },
    crit_chance: { name: 'Crit Chance', group: 'simple', agg: 'sum' },
    crit_dmg: { name: 'Crit DMG', group: 'simple', agg: 'sum' },
    atk_speed: { name: 'Attack Speed', group: 'simple', agg: 'sum' },
    moon: { name: 'Moonboost', group: 'simple', agg: 'sum' },
    berserk: { name: 'Berserk', group: 'simple', agg: 'sum' },
    phys_dmg: { name: 'Physical DMG', group: 'berserk', agg: 'sum' },
    move_speed: { name: 'Movement Speed', group: 'berserk', agg: 'sum' },
    berserk_duration: { name: 'Berserk Duration', group: 'berserk', agg: 'max' },
    fire_dmg: { name: 'Fire DMG/s', group: 'fire', agg: 'sum' },
    fire_chance: { name: 'Fire Chance', group: 'fire', agg: 'max' },
    fire_duration: { name: 'Fire Duration', group: 'fire', agg: 'max' },
    explosion_dmg: { name: 'Explosion DMG', group: 'explosion', agg: 'sum' },
    explosion_chance: { name: 'Explosion Chance', group: 'explosion', agg: 'max' },
    poison_dmg: { name: 'Poison DMG/s', group: 'poison', agg: 'sum' },
    poison_chance: { name: 'Poison Chance', group: 'poison', agg: 'max' },
    poison_duration: { name: 'Poison Duration', group: 'poison', agg: 'max' },
    smite_dmg: { name: 'Smite DMG', group: 'smite', agg: 'sum' },
    smite_chance: { name: 'Smite Chance', group: 'smite', agg: 'max' },
    lightning_dmg: { name: 'Lightning DMG', group: 'lightning', agg: 'sum' },
    lightning_chance: { name: 'Lightning Chance', group: 'lightning', agg: 'max' },
    lightning_cooldown: { name: 'Lightning Cooldown', group: 'lightning', agg: 'min' },
    blackhole_dmg: { name: 'Black Hole DMG', group: 'blackhole', agg: 'sum' },
    blackhole_chance: { name: 'Black Hole Chance', group: 'blackhole', agg: 'max' },
    blackhole_radius: { name: 'Black Hole Radius', group: 'blackhole', agg: 'sum' }
  };

  var TRAIT_CLAIM_PATTERNS = {
    lethality: /Lethality/i,
    crit_chance: /Crit(?:ical)?\s*Chance/i,
    crit_dmg: /Crit(?:ical)?\s*Dam(?:age)?/i,
    atk_speed: /(?:Attack|Atk)\s*Speed/i,
    moon: /Moonboost/i,
    phys_dmg: /Physical\s*Damage/i,
    move_speed: /Movement\s*Speed.*(?:for\s*[\d.]+\s*s|HP\s*drops|below\s*35%|when\s*HP)/i,
    berserk_duration: /HP\s*drops\s*below|when\s*HP/i,
    fire_dmg: /fire|burn/i,
    fire_chance: /fire|burn/i,
    fire_duration: /fire|burn/i,
    explosion_dmg: /Explosion/i,
    explosion_chance: /Explosion/i,
    smite_dmg: /smite/i,
    smite_chance: /smite/i,
    poison_dmg: /poison/i,
    poison_chance: /poison/i,
    poison_duration: /poison/i,
    lightning_dmg: /chance\s*to\s*deal/i,
    lightning_chance: /chance\s*to\s*deal/i,
    lightning_cooldown: /chance\s*to\s*deal|cooldown/i,
    blackhole_dmg: /Black\s*Hole\s*Damage/i,
    blackhole_chance: /Black\s*Hole\s*Chance/i,
    blackhole_radius: /Black\s*Hole\s*Radius/i
  };

  var TRAIT_GROUP_ORDER = ['simple', 'berserk', 'fire', 'explosion', 'poison', 'smite', 'lightning', 'blackhole'];

  var TRAIT_GROUP_KEYS = {
    simple: ['lethality', 'crit_chance', 'crit_dmg', 'atk_speed', 'moon', 'berserk'],
    berserk: ['phys_dmg', 'move_speed', 'berserk_duration'],
    fire: ['fire_dmg', 'fire_chance', 'fire_duration'],
    explosion: ['explosion_dmg', 'explosion_chance'],
    poison: ['poison_dmg', 'poison_chance', 'poison_duration'],
    smite: ['smite_dmg', 'smite_chance'],
    lightning: ['lightning_dmg', 'lightning_chance', 'lightning_cooldown'],
    blackhole: ['blackhole_dmg', 'blackhole_chance', 'blackhole_radius']
  };

  function isTraitClaimed(sub, ore) {
    if (!ore.stats) return false;
    var keys = Object.keys(ore.stats);
    for (var i = 0; i < keys.length; i++) {
      var pat = TRAIT_CLAIM_PATTERNS[keys[i]];
      if (pat && pat.test(sub)) return true;
    }
    return false;
  }

  function fmtPct(val) {
    var pct = val * 100;
    var sign = pct < -0.005 ? '-' : '+';
    var str = Math.abs(pct).toFixed(1);
    if (str.slice(-2) === '.0') str = str.slice(0, -2);
    return sign + str + '%';
  }

  function fmtDur(val) {
    var str = val.toFixed(1);
    if (str.slice(-2) === '.0') str = str.slice(0, -2);
    return str + 's';
  }

  function aggStat(agg, a, b) {
    if (agg === 'max') return Math.max(a, b);
    if (agg === 'min') return Math.min(a, b);
    return a + b;
  }

  function capNote(capped, key) {
    return capped && capped[key] !== undefined ? ' (capped)' : '';
  }

  function formatTraitGroup(group, merged, capped) {
    var keys = TRAIT_GROUP_KEYS[group];
    if (!keys) return '';
    var vals = {};
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (merged[k] !== undefined && merged[k] !== 0) vals[k] = merged[k];
    }
    if (Object.keys(vals).length === 0) return '';
    var info = TRAIT_STAT_DISPLAY;

    if (group === 'simple') {
      var parts = [];
      for (var j = 0; j < keys.length; j++) {
        var sk = keys[j];
        if (vals[sk] !== undefined) {
          parts.push(fmtPct(vals[sk]) + ' ' + info[sk].name + capNote(capped, sk));
        }
      }
      return parts.join('\n');
    }

    if (group === 'berserk') {
      var pd = vals.phys_dmg || 0;
      var ms = vals.move_speed || 0;
      var bd = vals.berserk_duration !== undefined ? vals.berserk_duration : 0;
      return fmtPct(pd) + ' Physical DMG & ' + fmtPct(ms) + ' Movement Speed for ' + fmtDur(bd) + ' (when HP < 35%)';
    }

    if (group === 'fire') {
      var fd = vals.fire_dmg || 0;
      var fc = vals.fire_chance !== undefined ? vals.fire_chance : 0;
      var fdt = vals.fire_duration !== undefined ? vals.fire_duration : 0;
      return fmtPct(fd) + ' Fire DMG/s for ' + fmtDur(fdt) + ' (' + fmtPct(fc) + ' chance on hit)';
    }

    if (group === 'explosion') {
      var ed = vals.explosion_dmg || 0;
      var ec = vals.explosion_chance !== undefined ? vals.explosion_chance : 0;
      return fmtPct(ed) + ' Explosion DMG' + capNote(capped, 'explosion_dmg') + ' (' + fmtPct(ec) + ' chance)';
    }

    if (group === 'poison') {
      var pd2 = vals.poison_dmg || 0;
      var pc = vals.poison_chance !== undefined ? vals.poison_chance : 0;
      var pdt = vals.poison_duration !== undefined ? vals.poison_duration : 0;
      return fmtPct(pd2) + ' Poison DMG/s for ' + fmtDur(pdt) + ' (' + fmtPct(pc) + ' chance on hit)';
    }

    if (group === 'smite') {
      var sd = vals.smite_dmg || 0;
      var sc = vals.smite_chance !== undefined ? vals.smite_chance : 0;
      return fmtPct(sd) + ' Smite DMG' + capNote(capped, 'smite_dmg') + ' (' + fmtPct(sc) + ' chance on hit)';
    }

    if (group === 'lightning') {
      var ld = vals.lightning_dmg || 0;
      var lc = vals.lightning_chance !== undefined ? vals.lightning_chance : 0;
      var lco = vals.lightning_cooldown !== undefined ? vals.lightning_cooldown : 0;
      return fmtPct(ld) + ' Lightning DMG (' + fmtPct(lc) + ' chance, ' + fmtDur(lco) + ' cooldown)';
    }

    if (group === 'blackhole') {
      var bd2 = vals.blackhole_dmg || 0;
      var bc = vals.blackhole_chance !== undefined ? vals.blackhole_chance : 0;
      var br = vals.blackhole_radius || 0;
      var bhParts = [];
      if (bc) { bhParts.push(fmtPct(bc) + ' chance'); }
      if (br) { bhParts.push(fmtPct(br) + ' radius'); }
      return fmtPct(bd2) + ' Black Hole DMG' + (bhParts.length ? ' (' + bhParts.join(', ') + ')' : '');
    }

    return '';
  }

  var TRAIT_PREFIX_RE = /^(Both|Armor\s*only|Weapons\s*only|\(Armor\s*only\))\s*:\s*/i;
  var PERCENT_CLAUSE_RE = /^([+-]?\d+(?:\.\d+)?)\s*%\s*(.+)$/;

  function splitTraitClauses(text) {
    if (!text) { return []; }
    var cleaned = text.replace(/\n/g, ' | ');
    var subs = cleaned.split(/\s*\|\s*/);
    var out = [];
    for (var i = 0; i < subs.length; i++) {
      var sub = subs[i].replace(TRAIT_PREFIX_RE, '').trim();
      if (sub) { out.push(sub); }
    }
    return out;
  }

  function parsePercentClause(clause) {
    var m = PERCENT_CLAUSE_RE.exec(clause);
    if (!m) { return null; }
    return { value: parseFloat(m[1]), rawLabel: m[2].trim(), label: m[2].trim().toLowerCase() };
  }

  function addTraitValue(merged, key, val) {
    if (!val) { return; }
    var info = TRAIT_STAT_DISPLAY[key];
    merged[key] = merged[key] === undefined ? val : aggStat(info.agg, merged[key], val);
  }

  var NON_WEAPON_TRAIT_RE = /vitality|swiftness|endurance|stamina|movement\s*speed|regen|health|jump|stride|damage\s*reduction|heal/i;

  function collectOreTraits(slots, shares, game, merged) {
    var extras = [];

    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      var share = shares[i];
      if (slot.name === game.select_ore || share < SHARE_GATE) continue;
      var ore = game._ore_index.get(slot.name);
      if (!ore || !ore.is_weapon) continue;

      if (ore.stats) {
        var statKeys = Object.keys(ore.stats);
        for (var j = 0; j < statKeys.length; j++) {
          var sk = statKeys[j];
          var info = TRAIT_STAT_DISPLAY[sk];
          if (!info) continue;
          var val = scaleRange(ore.stats[sk], share);
          merged[sk] = merged[sk] === undefined ? val : aggStat(info.agg, merged[sk], val);
        }
      }

      var subs10 = splitTraitClauses(ore.trait10);
      var subs30 = splitTraitClauses(ore.trait30);
      var subs = share >= 0.3 ? subs30 : subs10;
      if (!subs.length) continue;

      for (var k = 0; k < subs.length; k++) {
        var sub = subs[k];
        if (isTraitClaimed(sub, ore)) continue;

        if (share < 0.3 && subs30[k] !== sub) {
          var parsed10 = parsePercentClause(sub);
          var parsed30 = subs30[k] !== undefined ? parsePercentClause(subs30[k]) : null;
          if (parsed10 && parsed30 && parsed10.label === parsed30.label) {
            var ramped = scaleRange({ base: parsed10.value, max: parsed30.value, divisor: 100 }, share);
            extras.push(fmtPct(ramped) + ' ' + parsed10.rawLabel);
          } else {
            var power = Math.min(
              Math.max((share - SHARE_GATE) * TRAIT_POWER_SLOPE + TRAIT_POWER_FLOOR, TRAIT_POWER_FLOOR),
              1.0
            );
            extras.push('[' + (power * 100).toFixed(1) + '% power] ' + sub);
          }
        } else {
          extras.push(sub);
        }
      }
    }
    return extras.filter(function (line) { return !NON_WEAPON_TRAIT_RE.test(line); });
  }

  var TRAIT_CAPS = {
    lethality: CAPS.lethality,
    crit_chance: CAPS.crit_chance,
    crit_dmg: CAPS.crit_dmg,
    atk_speed: CAPS.atk_speed,
    explosion_dmg: EXPLOSION_DMG_CAP,
    smite_dmg: SMITE_DMG_CAP,
    moon: MOON_CAP
  };

  function cappedTraits(merged, afterCap) {
    var capped = {};
    Object.keys(TRAIT_CAPS).forEach(function (key) {
      if (merged[key] === undefined) { return; }
      var extra = (afterCap && afterCap[key]) || 0;
      if (merged[key] - extra > TRAIT_CAPS[key] + 1e-9) { capped[key] = TRAIT_CAPS[key] + extra; }
    });
    return capped;
  }

  function traitLines(merged, extras, afterCap) {
    var capped = cappedTraits(merged, afterCap);
    var shown = {};
    Object.keys(merged).forEach(function (key) { shown[key] = capped[key] !== undefined ? capped[key] : merged[key]; });
    var parts = [];
    for (var g = 0; g < TRAIT_GROUP_ORDER.length; g++) {
      var fmt = formatTraitGroup(TRAIT_GROUP_ORDER[g], shown, capped);
      if (fmt) { parts = parts.concat(fmt.split('\n')); }
    }
    return parts.concat(extras);
  }

  function weaponTraitLines(slots, game) {
    var clean = mergeSlots((slots || []).map(function (s) {
      return { name: s.name, amount: Math.max(0, Math.floor(Number(s.amount) || 0)) };
    }), game.select_ore);
    var merged = {};
    var extras = collectOreTraits(clean, slotShares(clean), game, merged);
    return traitLines(merged, extras);
  }

  var GOLEMITE_TRAIT_KEYS = {
    lethality: 'lethality', crit_chance: 'crit_chance', crit_dmg: 'crit_dmg', atk_speed: 'atk_speed', moon: 'moon',
    fire_dmg: 'fire_dmg', fire_chance: 'fire_chance', fire_time: 'fire_duration',
    poison_dmg: 'poison_dmg', poison_chance: 'poison_chance', poison_time: 'poison_duration',
    lightning_dmg: 'lightning_dmg', lightning_chance: 'lightning_chance', lightning_cooldown: 'lightning_cooldown',
    blast_dmg: 'explosion_dmg', blast_chance: 'explosion_chance',
    smite_dmg: 'smite_dmg', smite_chance: 'smite_chance',
    blackhole_dmg: 'blackhole_dmg', blackhole_chance: 'blackhole_chance', resonance_dmg: 'blackhole_dmg'
  };

  var ABILITY_TRAIT_KEYS = {
    fire_dmg: 'fire_dmg', fire_chance: 'fire_chance', fire_time: 'fire_duration',
    poison_dmg: 'poison_dmg', poison_chance: 'poison_chance', poison_time: 'poison_duration',
    lightning_dmg: 'lightning_dmg', lightning_chance: 'lightning_chance', lightning_cooldown: 'lightning_cooldown',
    blast_dmg: 'explosion_dmg', blast_chance: 'explosion_chance'
  };

  var GOLEMITE_AFTER_CAP_KEYS = ['smite_dmg', 'moon'];

  function addAfterCap(merged, afterCap, key, val) {
    if (!val) { return; }
    addTraitValue(merged, key, val);
    afterCap[key] = (afterCap[key] || 0) + val;
  }

  function addMappedTraits(merged, source, keyMap, afterCap, afterCapKeys) {
    if (!source) { return; }
    Object.keys(keyMap).forEach(function (field) {
      var key = keyMap[field];
      var val = Number(source[field]) || 0;
      if (afterCap && afterCapKeys && afterCapKeys.indexOf(key) !== -1) {
        addAfterCap(merged, afterCap, key, val);
      } else {
        addTraitValue(merged, key, val);
      }
    });
  }

  function fmtPlainPct(val) {
    return fmtPct(val).replace(/^\+/, '');
  }

  function raceTraits(build, game, merged, afterCap) {
    var race = build.race;
    var cls = race + ',' + build.bonus_weapon_type;
    var extras = [];

    addTraitValue(merged, 'lethality', raceValue(RACE_LETHALITY, race) + raceValue(CLASS_LETHALITY, cls));
    addAfterCap(merged, afterCap, 'lethality', raceValue(UNCAPPED_RACE_LETHALITY, race) + raceValue(UNCAPPED_CLASS_LETHALITY, cls));
    addTraitValue(merged, 'atk_speed', raceValue(RACE_ATK_SPEED, race) + raceValue(CLASS_ATK_SPEED, cls));
    addAfterCap(merged, afterCap, 'atk_speed', raceValue(UNCAPPED_RACE_ATK_SPEED, race) + raceValue(UNCAPPED_CLASS_ATK_SPEED, cls));
    addAfterCap(merged, afterCap, 'crit_dmg', raceValue(UNCAPPED_RACE_CRIT_DMG, race));
    addTraitValue(merged, 'fire_dmg', raceValue(RACE_FIRE_DMG, race));
    addTraitValue(merged, 'fire_chance', raceValue(RACE_FIRE_CHANCE, race));
    addTraitValue(merged, 'fire_duration', raceValue(RACE_FIRE_TIME, race));
    addTraitValue(merged, 'smite_dmg', raceValue(RACE_SMITE_DMG, race));
    addTraitValue(merged, 'smite_chance', raceValue(RACE_SMITE_CHANCE, race));

    if (race === 'Dryad' && build.dryad_in_grove) {
      addAfterCap(merged, afterCap, 'crit_chance', DRYAD_GROVE_CRIT_CHANCE);
      addAfterCap(merged, afterCap, 'crit_dmg', DRYAD_GROVE_CRIT_DMG);
    }
    var tdm = traitDamageMultiplier(build);
    if (tdm > 1) {
      extras.push(fmtPct(tdm - 1) + ' Fire, Poison, Lightning & Black Hole DMG (Vital Power)');
    }
    if (race === 'Orc Lord') {
      var missing = Math.min(1.0, Math.max(0.0, build.orc_lord_hp_missing));
      addAfterCap(merged, afterCap, 'lethality', Math.floor(missing * 10 + 1e-6) * ORC_LORD_WARBRINGER_PER_TENTH);
      var stacks = Math.min(ORC_LORD_LORD_OF_WAR_MAX_STACKS, Math.max(0, Math.floor(build.orc_lord_kill_stacks)));
      addAfterCap(merged, afterCap, 'atk_speed', stacks * ORC_LORD_LORD_OF_WAR_PER_STACK);
      extras.push('Smash: ' + fmtPlainPct(RACE_SMASH_DMG[race]) + ' DMG (' + fmtPlainPct(RACE_SMASH_CHANCE[race])
        + ' chance, ' + fmtDur(RACE_SMASH_COOLDOWN[race]) + ' cooldown)');
    }
    if (RACE_FOX_CLAWS_DMG[race]) {
      extras.push('Fox Claws: ' + fmtPlainPct(RACE_FOX_CLAWS_DMG[race]) + ' DMG (' + fmtPlainPct(RACE_FOX_CLAWS_CHANCE[race])
        + ' chance, up to ' + FOX_CLAWS_SPIRITS + ' spirits)');
    }
    if (RACE_FOXFIRE_DMG[race]) {
      extras.push('Foxfire: ' + fmtPlainPct(RACE_FOXFIRE_DMG[race]) + ' DMG (' + fmtPlainPct(RACE_FOXFIRE_CHANCE[race])
        + ' chance, ' + fmtDur(RACE_FOXFIRE_TIME[race]) + ')');
    }
    if (race === 'Archangel') {
      extras.push('Archangel Smite: ' + fmtPlainPct(ARCHANGEL_SMITE_DMG) + ' DMG (' + fmtPlainPct(ARCHANGEL_SMITE_CHANCE)
        + ' chance, ' + fmtDur(ARCHANGEL_SMITE_COOLDOWN) + ' cooldown)');
    }
    if (race === 'Demon') {
      extras.push('Cursed Aura: ' + fmtPlainPct(DEMON_CURSED_AURA_DMG) + ' weapon DMG/s');
    }
    if (RACE_DARK_SMITE_DMG[race]) {
      extras.push('Dark Smite: ' + fmtPlainPct(RACE_DARK_SMITE_DMG[race]) + ' DMG (' + fmtPlainPct(RACE_DARK_SMITE_CHANCE[race]) + ' chance)');
    }
    var weapon = game._weapon_index ? game._weapon_index.get(build.weapon_name) : null;
    var trident = TRIDENT_TOSS[race + ',' + (weapon && weapon.type ? weapon.type : '')];
    if (trident) {
      extras.push('Trident Toss: ' + fmtPlainPct(trident[0]) + ' DMG (every ' + fmtDur(trident[2]) + ')');
    }
    return extras;
  }

  function activeTraits(build, shares, game) {
    var merged = {};
    var afterCap = {};
    var extras = collectOreTraits(build.slots, shares, game, merged);

    (build.golemites || []).forEach(function (g) {
      addMappedTraits(merged, g, GOLEMITE_TRAIT_KEYS, afterCap, GOLEMITE_AFTER_CAP_KEYS);
    });
    (build.golemites || []).forEach(function (g) { extras = extras.concat(golemiteSpecialLines(g)); });
    addMappedTraits(merged, build.abilities, ABILITY_TRAIT_KEYS);
    (build.rune_cells || []).forEach(function (cell) {
      var rune = parseTrait(cell);
      if (rune) { addTraitValue(merged, rune.stat, rune.value); }
    });
    var ach = parseTrait(build.achievement);
    if (ach) { addTraitValue(merged, ach.stat, ach.value); }
    var armorSetTraits = armorSetBonus(build, game);
    addTraitValue(merged, 'lethality', (build.armor_lethality || 0) + armorSetTraits.lethality);
    addTraitValue(merged, 'atk_speed', armorSetTraits.atk_speed);
    addTraitValue(merged, 'crit_chance', build.armor_crit_chance || 0);
    addTraitValue(merged, 'crit_dmg', build.armor_crit_dmg || 0);
    addTraitValue(merged, 'berserk', Math.min(build.berserk || 0, CAPS.berserk) + raceValue(RACE_BERSERK, build.race));
    extras = extras.concat(raceTraits(build, game, merged, afterCap));

    var parts = traitLines(merged, extras, afterCap);
    return parts.length ? parts.join('\n') : 'No active traits';
  }

  function oreStatSum(slots, shares, game, stat) {
    var total = 0.0;
    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      var share = shares[i];
      if (slot.name === game.select_ore) { continue; }
      var ore = game._ore_index.get(slot.name);
      if (!ore) { continue; }
      var rng = ore.stats[stat];
      if (!rng) { continue; }
      if (rng.gated !== false && share < SHARE_GATE) { continue; }
      total += scaleRange(rng, share);
    }
    return total;
  }

  function runeTotals(runeCells) {
    var totals = { lethality: 0.0, crit_chance: 0.0, crit_dmg: 0.0, atk_speed: 0.0 };
    for (var i = 0; i < runeCells.length; i++) {
      var parsed = parseTrait(runeCells[i]);
      if (parsed) { totals[parsed.stat] += parsed.value; }
    }
    return totals;
  }

  function raceValue(table, race) {
    return table[race] !== undefined ? table[race] : 0.0;
  }

  function oreShare(slots, shares, name) {
    var total = 0.0;
    for (var i = 0; i < slots.length; i++) { if (slots[i].name === name) { total += shares[i]; } }
    return total;
  }

  function roundHalfUp(value, digits) {
    var scale = Math.pow(10, digits);
    return Math.floor(Math.abs(value) * scale + 0.5) / scale * (value >= 0 ? 1 : -1);
  }

  function gameChance(chance, exists) {
    if (!exists) { return 0.0; }
    return Math.min(1.0, (Math.floor(roundHalfUp(chance * 100, 2)) + 1) / PROC_ROLL_SIDES);
  }

  function golemiteValues(build, field) {
    return build.golemites.map(function (g) { return g[field]; });
  }

  function golemiteSum(build, field) {
    return golemiteValues(build, field).reduce(function (a, b) { return a + b; }, 0.0);
  }

  function golemiteDamage(level, unforged) {
    if (level < GOLEMITE_MIN_LEVEL) { return 0.0; }
    var steps = Math.min(GOLEMITE_MAX_LEVEL, level) - GOLEMITE_MIN_LEVEL;
    return unforged * (GOLEMITE_BASE_DMG + steps * (GOLEMITE_DMG_RAMP / GOLEMITE_RAMP_LEVELS));
  }

  function golemiteRarity(slots, game) {
    var rarities = game.ore_rarity || {};
    var main = null, best = -1;
    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      if (!(slot.amount > 0) || slot.name === game.select_ore) { continue; }
      var rank = GOLEMITE_RARITY_ORDER.indexOf(rarities[slot.name]);
      if (!main || slot.amount > main.amount || (slot.amount === main.amount && slotPower(slot, game) > slotPower(main, game))) { main = slot; best = rank; }
    }
    return best < 0 ? null : GOLEMITE_RARITY_ORDER[best];
  }

  function oreAmount(slots, name) {
    var total = 0.0;
    for (var i = 0; i < slots.length; i++) { if (slots[i].name === name) { total += slots[i].amount; } }
    return total;
  }

  function deriveGolemiteStats(rawSlots, game) {
    var slots = mergeSlots((rawSlots || []).map(function (s) {
      return { name: s.name, amount: Math.max(0, Math.floor(Number(s.amount) || 0)) };
    }), game.select_ore);
    var stats = {};
    GOLEMITE_FIELDS.forEach(function (f) { if (f !== 'level') { stats[f] = 0.0; } });
    var rarity = golemiteRarity(slots, game);
    if (!rarity) { return { rarity: null, scaling: 0.0, stats: stats, special: {} }; }
    var k = GOLEMITE_TRAIT_SCALING[rarity];
    var shares = slotShares(slots);
    var hasGalaxite = oreAmount(slots, 'Galaxite') > 0;
    var cooldowns = slotVals(slots, shares, game, 'lightning_cooldown');

    stats.lethality = oreStatSum(slots, shares, game, 'lethality') * k;
    stats.crit_chance = oreStatSum(slots, shares, game, 'crit_chance') * k;
    stats.crit_dmg = oreStatSum(slots, shares, game, 'crit_dmg') * k;
    stats.atk_speed = oreStatSum(slots, shares, game, 'atk_speed') * k;
    stats.fire_dmg = slotSum(slots, shares, game, 'fire_dmg') * k;
    stats.fire_chance = slotMax(slots, shares, game, 'fire_chance') * k;
    stats.fire_time = slotMax(slots, shares, game, 'fire_duration');
    stats.poison_dmg = slotSum(slots, shares, game, 'poison_dmg') * k;
    stats.poison_chance = slotMax(slots, shares, game, 'poison_chance') * k;
    stats.poison_time = slotMax(slots, shares, game, 'poison_duration');
    stats.lightning_dmg = slotSum(slots, shares, game, 'lightning_dmg') * k;
    stats.lightning_chance = slotMax(slots, shares, game, 'lightning_chance') * k;
    stats.lightning_cooldown = cooldowns.length ? Math.min.apply(null, cooldowns) : 0.0;
    stats.blast_dmg = Math.min(EXPLOSION_DMG_CAP, slotSum(slots, shares, game, 'explosion_dmg')) * k;
    stats.blast_chance = slotMax(slots, shares, game, 'explosion_chance') * k;
    stats.smite_dmg = Math.min(SMITE_DMG_CAP, slotSum(slots, shares, game, 'smite_dmg')) * k;
    stats.smite_chance = slotMax(slots, shares, game, 'smite_chance') * k;
    stats.blackhole_dmg = slotSum(slots, shares, game, 'blackhole_dmg') * k;
    stats.blackhole_chance = hasGalaxite ? BLACKHOLE_CHANCE * k : 0.0;
    stats.resonance_dmg = hasGalaxite && oreShare(slots, shares, PRISMATIC_SHIFT_ORE) >= SHARE_GATE ? GALAXITE_BISMUTH_WAVE * k : 0.0;
    stats.moon = Math.min(MOON_CAP, slotSum(slots, shares, game, 'moon')) * k;
    var hasEchotite = slots.some(function (slot, i) { return slot.name === REVERBERATION_ORE && shares[i] >= SHARE_GATE; });
    stats.reverberation_chance = hasEchotite ? REVERBERATION_DEFAULT_CHANCE * shareScaling(0.1, 1, oreShare(slots, shares, REVERBERATION_ORE), 1) * k : 0.0;
    stats.frost_slash_dmg = slotSum(slots, shares, game, 'frost_slash_dmg') * k;
    stats.frost_slash_chance = slotMax(slots, shares, game, 'frost_slash_chance') * k;
    stats.glacier_dmg = slotSum(slots, shares, game, 'glacier_dmg') * k;
    stats.glacier_chance = slotMax(slots, shares, game, 'glacier_chance') * k;
    stats.starfall_dmg = slotSum(slots, shares, game, 'starfall_dmg') * (hasGalaxite ? STARFALL_GALAXITE_MULT : 1.0) * k;
    stats.starfall_chance = slotMax(slots, shares, game, 'starfall_chance') * k;
    stats.starfall_cooldown = stats.starfall_dmg > 0 && hasFrostStarShare(slots, shares) ? STARFALL_COOLDOWN : 0.0;
    stats.stellar_mark_dmg = slotSum(slots, shares, game, 'stellar_mark_dmg') * k;
    stats.ancient_poison_dmg = slotSum(slots, shares, game, 'ancient_poison_dmg') * k;
    stats.ancient_poison_chance = slotMax(slots, shares, game, 'ancient_poison_chance') * k;
    stats.ancient_poison_duration = slotMax(slots, shares, game, 'ancient_poison_duration');
    return { rarity: rarity, scaling: k, stats: stats };
  }

  function golemiteSpecialLines(stats) {
    var sp = stats || {};
    var lines = [];
    function pct(key) { return fmtPlainPct(Number(sp[key]) || 0); }
    if (sp.reverberation_chance > 0) {
      lines.push('Reverberation: ' + pct('reverberation_chance') + ' chance to hit twice');
    }
    if (sp.frost_slash_dmg > 0) {
      lines.push('Frost Slash: ' + pct('frost_slash_dmg') + ' DMG (' + pct('frost_slash_chance') + ' chance)');
    }
    if (sp.glacier_dmg > 0) {
      lines.push('Glacier Explosion: ' + pct('glacier_dmg') + ' DMG (' + pct('glacier_chance') + ' chance on crit)');
    }
    if (sp.starfall_dmg > 0) {
      lines.push('Starfall: ' + pct('starfall_dmg') + ' DMG (' + pct('starfall_chance') + ' chance, '
        + fmtDur(Number(sp.starfall_cooldown) || 0) + ' cooldown)');
    }
    if (sp.stellar_mark_dmg > 0) {
      lines.push('Stellar Mark: ' + pct('stellar_mark_dmg') + ' DMG every ' + STELLAR_MARK_HITS + ' hits');
    }
    if (sp.ancient_poison_dmg > 0) {
      lines.push('Ancient Poison: +' + pct('ancient_poison_dmg') + ' Poison DMG (' + pct('ancient_poison_chance') + ' chance, '
        + fmtDur(Number(sp.ancient_poison_duration) || 0) + ')');
    }
    return lines;
  }

  function hasFrostStarShare(slots, shares) {
    return slots.some(function (slot, i) { return slot.name === STARFALL_ORE && shares[i] >= SHARE_GATE; });
  }

  function traitDamageMultiplier(build) {
    if (build.race !== 'Dryad') { return 1.0; }
    var steps = Math.min(Math.floor(Math.max(0, build.dryad_max_hp) / DRYAD_VITAL_POWER_STEP_HP), DRYAD_VITAL_POWER_MAX_STEPS);
    return 1.0 + steps * DRYAD_VITAL_POWER_PER_STEP;
  }

  function armorSetFraction(count, pieces) {
    return pieces ? Math.min(count, pieces) / pieces : 0.0;
  }

  function armorSetBonus(build, game) {
    var weapon = game._weapon_index ? game._weapon_index.get(build.weapon_name) : null;
    var bonus = { lethality: 0.0, atk_speed: 0.0 };
    if (!weapon) { return bonus; }
    var worn = [build.armor_helmet, build.armor_chestplate, build.armor_leggings];
    var weaponClasses = weapon.classes || [];
    Object.keys(ARMOR_SETS).forEach(function (name) {
      var set = ARMOR_SETS[name];
      var matches = set.types.indexOf(weapon.type) !== -1
        || weaponClasses.some(function (c) { return set.classes.indexOf(c) !== -1; });
      if (!matches) { return; }
      var count = worn.filter(function (w) { return w === name; }).length;
      var fraction = armorSetFraction(count, set.pieces);
      bonus.lethality += set.lethality * fraction;
      bonus.atk_speed += set.atk_speed * fraction;
    });
    return bonus;
  }

  function armorTraits(build, game) {
    var stats = {};
    var ores = {};
    var aurora = false;
    var anyGalaxite = false;
    (build.armor_ores || []).forEach(function (piece) {
      var slots = mergeSlots(piece, game.select_ore);
      var shares = slotShares(slots);
      var names = {};
      slots.forEach(function (slot, i) {
        if (slot.amount > 0) { names[slot.name] = true; if (slot.name === 'Galaxite') { anyGalaxite = true; } }
        if (slot.name === game.select_ore || shares[i] < SHARE_GATE) { return; }
        var ore = game._ore_index.get(slot.name);
        if (!ore) { return; }
        ores[slot.name] = true;
        var armorStats = ore.armor_stats || {};
        Object.keys(armorStats).forEach(function (stat) {
          var value = scaleRange(armorStats[stat], shares[i]);
          if (!Object.prototype.hasOwnProperty.call(stats, stat)) { stats[stat] = value; }
          else if (ARMOR_STACKABLE.indexOf(stat) !== -1) { stats[stat] += value; }
          else if (ARMOR_LOWEST.indexOf(stat) !== -1) { stats[stat] = Math.min(stats[stat], value); }
          else { stats[stat] = Math.max(stats[stat], value); }
        });
      });
      aurora = aurora || (names[HOARFROST_ORE] === true && names[HOARFROST_AURORA_ORE] === true);
    });
    return { stats: stats, ores: ores, aurora: aurora, anyGalaxite: anyGalaxite };
  }

  function armorGet(armor, stat) {
    return armor.stats[stat] || 0.0;
  }

  function combinedTraits(build, shares, game, armor) {
    var stats = {};
    Object.keys(armor.stats).forEach(function (k) { stats[k] = armor.stats[k]; });
    ['bravery_dmg', 'bravery_reflect', 'hopes_atk_speed'].forEach(function (stat) {
      var vals = slotVals(build.slots, shares, game, stat);
      if (vals.length) { stats[stat] = Math.max(stats[stat] || 0.0, maxOf(vals)); }
    });
    return { stats: stats, ores: armor.ores, aurora: armor.aurora, anyGalaxite: armor.anyGalaxite };
  }

  function ticksOver(duration, step) {
    if (duration <= 0) { return 0; }
    return Math.floor(duration / step + 1e-9) + 1;
  }

  function hitPeriod(hitsTaken, chance, cooldown) {
    if (hitsTaken <= 0 || chance <= 0) { return Infinity; }
    return cooldown + 1 / (hitsTaken * chance);
  }

  function armorStatBonus(build, game, armor) {
    var weapon = game._weapon_index.get(build.weapon_name) || null;
    var classes = weapon && weapon.classes ? weapon.classes : [];
    var bonus = { lethality: armorGet(armor, 'lethality'), crit_chance: armorGet(armor, 'crit_chance'),
      crit_dmg: armorGet(armor, 'crit_dmg'), atk_speed: 0.0 };
    Object.keys(CLASS_TRAITS).forEach(function (stat) {
      if (classes.indexOf(CLASS_TRAITS[stat]) !== -1) {
        bonus.lethality += armorGet(armor, stat);
        bonus.atk_speed += armorGet(armor, stat);
      }
    });
    var constellation = armorGet(armor, 'constellation');
    if (constellation) {
      var total = 0;
      CONSTELLATIONS.forEach(function (c) { total += c[0]; });
      CONSTELLATIONS.forEach(function (c) {
        Object.keys(c[2]).forEach(function (stat) {
          var star = c[0] / total * c[1] * constellation * c[2][stat] / 100;
          bonus[stat] += star; (bonus.free = bonus.free || {})[stat] = (bonus.free[stat] || 0) + star;
        });
      });
    }
    bonus.atk_speed += armorGet(armor, 'hopes_atk_speed') * Math.min(HOPES_MAX_ALLIES, Math.max(0, Math.floor(build.allies)));
    bonus.atk_speed += armorGet(armor, 'heavens_ascent');
    if (build.hp_missing >= LOW_HP_MISSING && build.hits_taken > 0) {
      if (armorGet(armor, 'sakura')) {
        bonus.atk_speed += armorGet(armor, 'sakura') * Math.min(1.0, SAKURA_DURATION / hitPeriod(build.hits_taken, 1.0, SAKURA_COOLDOWN));
      }
      if (armorGet(armor, 'berserker_dmg')) {
        var uptime = Math.min(1.0, armorGet(armor, 'berserker_duration') / hitPeriod(build.hits_taken, 1.0, armorGet(armor, 'berserker_cooldown')));
        bonus.lethality += Math.min(armorGet(armor, 'berserker_dmg'), BERSERKER_CAP) * uptime;
      }
    }
    return bonus;
  }

  function statTotals(build, game, oreContribs, armorBonus) {
    armorBonus = armorBonus || {};
    function free(stat) { return (build.free[stat] || 0.0) + ((armorBonus.free || {})[stat] || 0.0); }
    var runes = runeTotals(build.rune_cells);
    var ach = parseTrait(build.achievement);
    var achStat = ach ? ach.stat : null;
    var achValue = ach ? ach.value : 0.0;
    var race = build.race;
    var cls = build.race + ',' + build.bonus_weapon_type;
    var inGrove = race === 'Dryad' && build.dryad_in_grove;
    var setBonus = armorSetBonus(build, game);
    var wyrmScales = 0.0;
    if (race === 'Frost Wyrm') {
      var wyrmWeapon = game._weapon_index.get(build.weapon_name) || null;
      var draconic = !!wyrmWeapon && (wyrmWeapon.classes || []).indexOf('Draconic') !== -1;
      wyrmScales = draconic ? FROST_WYRM_DRACONIC_SCALES : FROST_WYRM_SCALES;
    }

    var lethality = oreContribs.lethality
      + build.armor_lethality
      + (armorBonus.lethality || 0.0)
      + setBonus.lethality
      + (build.training_day ? TRAINING_DAY_LETHALITY : 0.0)
      + golemiteSum(build, 'lethality')
      + runes.lethality
      + build.base_lethality
      + raceValue(RACE_LETHALITY, race)
      + raceValue(CLASS_LETHALITY, cls)
      + (achStat === 'lethality' ? achValue : 0.0);
    var warbringer = 0.0;
    if (race === 'Orc Lord') {
      var missing = Math.min(1.0, Math.max(0.0, build.orc_lord_hp_missing));
      warbringer = Math.floor(missing * 10 + 1e-6) * ORC_LORD_WARBRINGER_PER_TENTH;
    }

    var crit_chance = oreContribs.crit_chance
      + build.armor_crit_chance
      + (armorBonus.crit_chance || 0.0)
      + golemiteSum(build, 'crit_chance')
      + runes.crit_chance
      + (achStat === 'crit_chance' ? achValue : 0.0);

    var crit_dmg = oreContribs.crit_dmg + build.armor_crit_dmg + (armorBonus.crit_dmg || 0.0)
      + golemiteSum(build, 'crit_dmg') + runes.crit_dmg;

    var atk_speed = oreContribs.atk_speed + build.armor_atk_speed
      + golemiteSum(build, 'atk_speed')
      + setBonus.atk_speed
      + (armorBonus.atk_speed || 0.0)
      + (build.training_day ? TRAINING_DAY_ATK_SPEED : 0.0)
      + runes.atk_speed
      + raceValue(RACE_ATK_SPEED, race)
      + raceValue(CLASS_ATK_SPEED, cls)
      + (achStat === 'atk_speed' ? achValue : 0.0);
    var lordOfWar = 0.0;
    if (race === 'Orc Lord') {
      var stacks = Math.min(ORC_LORD_LORD_OF_WAR_MAX_STACKS, Math.max(0, Math.floor(build.orc_lord_kill_stacks)));
      lordOfWar = stacks * ORC_LORD_LORD_OF_WAR_PER_STACK;
    }

    return {
      lethality: Math.min(lethality - free('lethality'), CAPS.lethality) + free('lethality')
        + raceValue(UNCAPPED_RACE_LETHALITY, race)
        + raceValue(UNCAPPED_CLASS_LETHALITY, cls)
        + wyrmScales
        + warbringer + (race === 'Minotaur' && build.hp_missing > 0.5 ? RACE_BERSERK.Minotaur : 0.0),
      crit_chance: Math.min(crit_chance, CAPS.crit_chance) + (inGrove ? DRYAD_GROVE_CRIT_CHANCE : 0.0),
      crit_dmg: Math.min(crit_dmg - free('crit_dmg'), CAPS.crit_dmg) + free('crit_dmg')
        + raceValue(UNCAPPED_RACE_CRIT_DMG, race)
        + (inGrove ? DRYAD_GROVE_CRIT_DMG : 0.0),
      atk_speed: Math.min(atk_speed - free('atk_speed'), CAPS.atk_speed) + free('atk_speed')
        + raceValue(UNCAPPED_RACE_ATK_SPEED, race)
        + raceValue(UNCAPPED_CLASS_ATK_SPEED, cls)
        + wyrmScales
        + lordOfWar
    };
  }

  function calcOreContributions(slots, shares, game) {
    var contribs = {};
    for (var i = 0; i < CORE_STATS.length; i++) {
      contribs[CORE_STATS[i]] = oreStatSum(slots, shares, game, CORE_STATS[i]);
    }
    return contribs;
  }

  function slotVals(slots, shares, game, stat) {
    var vals = [];
    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      var share = shares[i];
      if (slot.name === game.select_ore) { continue; }
      var ore = game._ore_index.get(slot.name);
      if (!ore) { continue; }
      var rng = ore.stats[stat];
      if (!rng) { continue; }
      if (rng.gated !== false && share < SHARE_GATE) { continue; }
      vals.push(scaleRange(rng, share));
    }
    return vals;
  }

  function maxOf(vals) {
    var m = 0.0;
    for (var i = 0; i < vals.length; i++) { if (vals[i] > m) { m = vals[i]; } }
    return m;
  }

  function slotMax(slots, shares, game, stat) {
    return maxOf(slotVals(slots, shares, game, stat));
  }

  function slotSum(slots, shares, game, stat) {
    var vals = slotVals(slots, shares, game, stat);
    var total = 0.0;
    for (var i = 0; i < vals.length; i++) { total += vals[i]; }
    return total;
  }

  function dotDuration(dmg, terms, range) {
    if (dmg <= 0) { return 0.0; }
    return Math.min(range[1], Math.max(range[0], maxOf(terms)));
  }

  function procComponents(build, shares, game, armor) {
    var armorStats = armor ? armor.stats : {};
    var ab = build.abilities;
    var race = build.race;
    var names = build.slots.map(function (s) { return s.name; });
    var golemiteBlackholeSource = golemiteValues(build, 'blackhole_dmg').some(function (v) { return v > 0; });
    var bismuthActive = oreShare(build.slots, shares, PRISMATIC_SHIFT_ORE) >= SHARE_GATE;
    var resonance = 0.0;
    if (oreShare(build.slots, shares, 'Galaxite') >= SHARE_GATE || golemiteBlackholeSource) {
      resonance = golemiteSum(build, 'resonance_dmg') + (bismuthActive ? GALAXITE_BISMUTH_WAVE : 0.0);
    }
    var galaxiteAmount = 0.0;
    build.slots.forEach(function (s) { if (s.name === 'Galaxite') { galaxiteAmount += s.amount; } });

    var fireDmg = slotSum(build.slots, shares, game, 'fire_dmg') + raceValue(RACE_FIRE_DMG, race) + ab.fire_dmg
      + golemiteSum(build, 'fire_dmg') + (armorStats.fire_dmg || 0.0);
    var poisonDmg = slotSum(build.slots, shares, game, 'poison_dmg') + ab.poison_dmg + golemiteSum(build, 'poison_dmg');
    var lightningDmg = Math.min(2.5, slotSum(build.slots, shares, game, 'lightning_dmg') + ab.lightning_dmg
      + golemiteSum(build, 'lightning_dmg'));
    var cooldowns = slotVals(build.slots, shares, game, 'lightning_cooldown');
    if (ab.lightning_cooldown) { cooldowns.push(ab.lightning_cooldown); }
    var golemiteCooldowns = golemiteValues(build, 'lightning_cooldown').filter(function (cd) { return cd; });
    var lightningCooldown = 0.0;
    if (lightningDmg > 0) {
      lightningCooldown = cooldowns.length
        ? Math.min.apply(null, cooldowns.concat(golemiteCooldowns))
        : DEFAULT_LIGHTNING_COOLDOWN;
    }

    var reverberation = 0.0;
    build.slots.forEach(function (s, i) {
      if (s.name === REVERBERATION_ORE && shares[i] >= SHARE_GATE) {
        var chance = Object.prototype.hasOwnProperty.call(REVERBERATION_CHANCE, build.bonus_weapon_type)
          ? REVERBERATION_CHANCE[build.bonus_weapon_type] : REVERBERATION_DEFAULT_CHANCE;
        reverberation = Math.max(reverberation, chance * shareScaling(0.1, 1, shares[i], 1));
      }
    });
    var starfallDmg = maxOf([slotMax(build.slots, shares, game, 'starfall_dmg') * (galaxiteAmount > 0 ? STARFALL_GALAXITE_MULT : 1.0)].concat(golemiteValues(build, 'starfall_dmg')));
    var starfallCooldowns = [];
    build.slots.forEach(function (slot, i) {
      if (slot.name === STARFALL_ORE && shares[i] >= SHARE_GATE) { starfallCooldowns.push(STARFALL_COOLDOWN); }
    });
    golemiteValues(build, 'starfall_cooldown').forEach(function (cd) { if (cd) { starfallCooldowns.push(cd); } });
    var stellarMarkDmg = maxOf([slotMax(build.slots, shares, game, 'stellar_mark_dmg')].concat(golemiteValues(build, 'stellar_mark_dmg')));

    return {
      moon: Math.min(MOON_CAP, slotSum(build.slots, shares, game, 'moon') + (armorStats.moon || 0.0)) + golemiteSum(build, 'moon'),
      explosion_dmg: Math.min(EXPLOSION_DMG_CAP, slotSum(build.slots, shares, game, 'explosion_dmg') + ab.blast_dmg
        + golemiteSum(build, 'blast_dmg')),
      explosion_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'explosion_chance'), ab.blast_chance]
        .concat(golemiteValues(build, 'blast_chance'))),
      fire_dmg: fireDmg,
      fire_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'fire_chance'), ab.fire_chance,
        raceValue(RACE_FIRE_CHANCE, race), armorStats.fire_chance || 0.0].concat(golemiteValues(build, 'fire_chance'))),
      fire_duration: dotDuration(fireDmg,
        slotVals(build.slots, shares, game, 'fire_duration').concat([raceValue(RACE_FIRE_TIME, race), ab.fire_time,
          armorStats.fire_duration || 0.0])
          .concat(golemiteValues(build, 'fire_time')),
        FIRE_TIME_RANGE),
      poison_dmg: poisonDmg,
      poison_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'poison_chance'), ab.poison_chance]
        .concat(golemiteValues(build, 'poison_chance'))),
      poison_duration: dotDuration(poisonDmg,
        slotVals(build.slots, shares, game, 'poison_duration').concat([ab.poison_time])
          .concat(golemiteValues(build, 'poison_time')),
        POISON_TIME_RANGE),
      smite_dmg: Math.min(SMITE_DMG_CAP, slotSum(build.slots, shares, game, 'smite_dmg') + raceValue(RACE_SMITE_DMG, race))
        + golemiteSum(build, 'smite_dmg'),
      smite_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'smite_chance'), raceValue(RACE_SMITE_CHANCE, race)]
        .concat(golemiteValues(build, 'smite_chance'))),
      blackhole_dmg: slotSum(build.slots, shares, game, 'blackhole_dmg') + resonance + golemiteSum(build, 'blackhole_dmg'),
      blackhole_chance: Math.max.apply(null, [galaxiteAmount > 0 ? BLACKHOLE_CHANCE : 0.0]
        .concat(golemiteValues(build, 'blackhole_chance'))),
      lightning_dmg: lightningDmg,
      lightning_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'lightning_chance'), ab.lightning_chance]
        .concat(golemiteValues(build, 'lightning_chance'))),
      lightning_cooldown: lightningCooldown,
      smash_dmg: raceValue(RACE_SMASH_DMG, race),
      smash_cooldown: raceValue(RACE_SMASH_COOLDOWN, race),
      smash_chance: raceValue(RACE_SMASH_CHANCE, race),
      fox_claws_dmg: raceValue(RACE_FOX_CLAWS_DMG, race),
      fox_claws_chance: raceValue(RACE_FOX_CLAWS_CHANCE, race),
      foxfire_dmg: raceValue(RACE_FOXFIRE_DMG, race),
      foxfire_chance: raceValue(RACE_FOXFIRE_CHANCE, race),
      foxfire_duration: raceValue(RACE_FOXFIRE_TIME, race),
      reverberation_chance: Math.max.apply(null, [reverberation, build.reverberation].concat(golemiteValues(build, 'reverberation_chance'))),
      frost_slash_dmg: slotSum(build.slots, shares, game, 'frost_slash_dmg') + golemiteSum(build, 'frost_slash_dmg'),
      frost_slash_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'frost_slash_chance')].concat(golemiteValues(build, 'frost_slash_chance'))),
      glacier_dmg: slotSum(build.slots, shares, game, 'glacier_dmg') + golemiteSum(build, 'glacier_dmg'),
      glacier_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'glacier_chance')].concat(golemiteValues(build, 'glacier_chance'))),
      starfall_dmg: starfallDmg,
      starfall_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'starfall_chance')].concat(golemiteValues(build, 'starfall_chance'))),
      starfall_cooldown: starfallDmg > 0 && starfallCooldowns.length ? Math.min.apply(null, starfallCooldowns) : 0.0,
      stellar_mark_dmg: stellarMarkDmg,
      stellar_mark_hits: stellarMarkDmg > 0 ? STELLAR_MARK_HITS : 0.0,
      ancient_poison_dmg: maxOf([slotMax(build.slots, shares, game, 'ancient_poison_dmg')].concat(golemiteValues(build, 'ancient_poison_dmg'))),
      ancient_poison_chance: Math.max.apply(null, [slotMax(build.slots, shares, game, 'ancient_poison_chance')].concat(golemiteValues(build, 'ancient_poison_chance'))),
      ancient_poison_duration: Math.max.apply(null, [slotMax(build.slots, shares, game, 'ancient_poison_duration')].concat(golemiteValues(build, 'ancient_poison_duration'))),
      meteor_dmg: slotSum(build.slots, shares, game, 'meteor_dmg'),
      meteor_chance: slotMax(build.slots, shares, game, 'meteor_chance'),
      arcane_dmg: slotSum(build.slots, shares, game, 'arcane_dmg'),
      arcane_chance: slotMax(build.slots, shares, game, 'arcane_chance'),
      supernova_dmg: slotSum(build.slots, shares, game, 'supernova_dmg'),
      supernova_chance: slotMax(build.slots, shares, game, 'supernova_chance'),
      soulburn_dmg: slotSum(build.slots, shares, game, 'soulburn_dmg'),
      soulburn_chance: slotMax(build.slots, shares, game, 'soulburn_chance'),
      soulburn_duration: slotMax(build.slots, shares, game, 'soulburn_duration'),
      tot_attacks: slotMax(build.slots, shares, game, 'tot_attacks')
    };
  }

  function dotTickRate(chance, atkRate, duration, tickOffset) {
    var procRate = chance * atkRate;
    if (procRate <= 0 || duration <= 0) { return 0.0; }
    var episode = duration;
    var ticks = Math.max(0.0, episode + tickOffset);
    return Math.min(1.0, ticks / (episode + 1 / procRate));
  }

  function cooldownRate(chance, atkRate, cooldown) {
    if (chance <= 0 || atkRate <= 0) { return 0.0; }
    var hitsToReady = Math.max(1, cooldown * atkRate + 0.5);
    return atkRate / (hitsToReady + 1 / chance - 1);
  }

  function trickOrTreatDps(unforged, base, hit, critMult, critShare, atkRate, attacks, tdm) {
    if (attacks <= 0 || atkRate <= 0 || hit <= 0) { return 0.0; }
    var damageUp = 0.0;
    TRICK_OR_TREAT_DAMAGE_MULTS.forEach(function (mult) { damageUp += (mult - 1) * hit; });
    var crit = base * (1 - critShare) * Math.max(critMult - 1, 0.0);
    var burn = unforged * TRICK_OR_TREAT_BURN[0] * (TRICK_OR_TREAT_BURN[1] + FIRE_TICK_OFFSET) * tdm;
    var poison = unforged * TRICK_OR_TREAT_POISON[0] * (TRICK_OR_TREAT_POISON[1] + POISON_TICK_OFFSET) * tdm;
    var every = Math.max(TRICK_OR_TREAT_MIN_ATTACKS, Math.floor(attacks));
    return atkRate / every * (damageUp + crit + burn + poison) / TRICK_OR_TREAT_EFFECTS;
  }

  function prismaticShiftDps(hit, atkRate, tdm) {
    if (hit <= 0 || atkRate <= 0) { return 0.0; }
    var poison = hit * PRISMATIC_POISON[0] * tdm
      * dotTickRate(gameChance(PRISMATIC_POISON[1], true), atkRate, PRISMATIC_POISON[2], POISON_TICK_OFFSET);
    var explosion = hit * PRISMATIC_EXPLOSION[0] * gameChance(PRISMATIC_EXPLOSION[1], true) * atkRate;
    var fire = hit * PRISMATIC_FIRE[0] * tdm
      * dotTickRate(gameChance(PRISMATIC_FIRE[1], true), atkRate, PRISMATIC_FIRE[2], FIRE_TICK_OFFSET);
    var lightning = hit * PRISMATIC_LIGHTNING[0] * tdm
      * cooldownRate(gameChance(PRISMATIC_LIGHTNING[1], true), atkRate, PRISMATIC_LIGHTNING[2]);
    return (poison + explosion + fire + lightning) / PRISMATIC_SHIFT_RUNE_COUNT;
  }

  function num(v) {
    var n = Number(v);
    return n === n && n !== Infinity && n !== -Infinity ? n : 0;
  }

  function baseCritDmg(v) {
    if (v === null || v === undefined || v === '') { return 1.45; }
    var n = Number(v);
    return n === n && n !== Infinity && n !== -Infinity ? n : 1.45;
  }

  function normalizeBuild(build) {
    var b = build || {};
    var slots = b.slots ? b.slots.slice() : [];
    return {
      slots: slots.map(function (s) {
        return { name: String(s && s.name != null ? s.name : ''), amount: num(s && s.amount) };
      }),
      weapon_name: typeof b.weapon_name === 'string' ? b.weapon_name : '',
      quality: num(b.quality),
      forge_level: num(b.forge_level),
      race: typeof b.race === 'string' ? b.race : '',
      bonus_weapon_type: typeof b.bonus_weapon_type === 'string' ? b.bonus_weapon_type : '',
      rune_cells: b.rune_cells ? b.rune_cells.map(String) : [],
      base_crit_chance: num(b.base_crit_chance),
      base_crit_dmg: baseCritDmg(b.base_crit_dmg),
      armor_crit_chance: num(b.armor_crit_chance),
      night: b.night === true,
      armor_crit_dmg: num(b.armor_crit_dmg),
      armor_lethality: num(b.armor_lethality),
      free: b.free || {},
      reverberation: num(b.reverberation),
      armor_atk_speed: num(b.armor_atk_speed),
      weapon_damage: num(b.weapon_damage),
      armor_helmet: typeof b.armor_helmet === 'string' ? b.armor_helmet : '',
      armor_chestplate: typeof b.armor_chestplate === 'string' ? b.armor_chestplate : '',
      armor_leggings: typeof b.armor_leggings === 'string' ? b.armor_leggings : '',
      base_lethality: num(b.base_lethality),
      abilities: {
        blast_dmg: num(b.abilities && b.abilities.blast_dmg),
        blast_chance: num(b.abilities && b.abilities.blast_chance),
        fire_dmg: num(b.abilities && b.abilities.fire_dmg),
        fire_chance: num(b.abilities && b.abilities.fire_chance),
        fire_time: num(b.abilities && b.abilities.fire_time),
        poison_dmg: num(b.abilities && b.abilities.poison_dmg),
        poison_chance: num(b.abilities && b.abilities.poison_chance),
        poison_time: num(b.abilities && b.abilities.poison_time),
        lightning_dmg: num(b.abilities && b.abilities.lightning_dmg),
        lightning_chance: num(b.abilities && b.abilities.lightning_chance),
        lightning_cooldown: num(b.abilities && b.abilities.lightning_cooldown)
      },
      berserk: num(b.berserk),
      achievement: typeof b.achievement === 'string' ? b.achievement : '',
      training_day: b.training_day === true,
      dryad_in_grove: b.dryad_in_grove === true,
      dryad_max_hp: num(b.dryad_max_hp),
      orc_lord_hp_missing: num(b.orc_lord_hp_missing),
      orc_lord_kill_stacks: num(b.orc_lord_kill_stacks),
      golemites: [0, 1].map(function (i) {
        var src = (b.golemites && b.golemites[i]) || {};
        var g = {};
        GOLEMITE_FIELDS.forEach(function (f) { g[f] = num(src[f]); });
        return g;
      }),
      armor_ores: (b.armor_ores || []).map(function (piece) {
        return (piece || []).map(function (s) {
          return { name: String(s && s.name != null ? s.name : ''), amount: num(s && s.amount) };
        });
      }),
      hits_taken: num(b.hits_taken),
      damage_taken: num(b.damage_taken),
      hp_missing: num(b.hp_missing),
      max_hp: num(b.max_hp),
      allies: num(b.allies)
    };
  }

  function calculate(build, game) {
    build = normalizeBuild(build);
    build.slots = mergeSlots(build.slots, game.select_ore);
    var shares = slotShares(build.slots);
    var avgPower = avgOrePower(build.slots, game);

    var weapon = game._weapon_index.get(build.weapon_name) || null;
    var bases = weaponBases(weapon, avgPower, build.quality, build.forge_level);
    var unforged = bases[0];
    var forged = bases[1] * (1 + build.weapon_damage);
    var interval = (weapon && typeof weapon.interval === 'number') ? weapon.interval : 1.0;

    var oreContribs = calcOreContributions(build.slots, shares, game);
    var armor = combinedTraits(build, shares, game, armorTraits(build, game));
    var totals = statTotals(build, game, oreContribs, armorStatBonus(build, game, armor));
    var atkRate = attackRate(weapon, totals.atk_speed);

    var blend = critBlend(
      build.base_crit_chance + totals.crit_chance,
      build.base_crit_dmg + totals.crit_dmg
    );

    var procs = procComponents(build, shares, game, armor);
    var plainLethality = totals.lethality;
    if (build.night) { totals.lethality = (1 + totals.lethality) * (1 + procs.moon) - 1; }
    var tdm = traitDamageMultiplier(build);
    var race = build.race;

    var hitsTaken = Math.max(0.0, build.hits_taken);
    var bravery = 1 + Math.min(BRAVERY_MAX,
      Math.floor(Math.min(1.0, Math.max(0.0, build.hp_missing)) * 10 + 1e-9) * armorGet(armor, 'bravery_dmg'));
    var voidMult = 1.0;
    if (armorGet(armor, 'void_mark_chance') > 0 && hitsTaken > 0) {
      var voidBoost = armorGet(armor, 'void_mark_boost');
      if (armor.anyGalaxite && armorGet(armor, 'void_mark_galaxite_boost')) { voidBoost = armorGet(armor, 'void_mark_galaxite_boost'); }
      var voidDuration = armorGet(armor, 'void_mark_duration');
      voidMult = 1 + Math.min(voidBoost, VOID_MARK_MAX_BOOST) * voidDuration
        / hitPeriod(hitsTaken, armorGet(armor, 'void_mark_chance'), voidDuration);
    }
    var hit = forged * (1 + totals.lethality) * blend * bravery;
    var weapon_dps = hit * atkRate * voidMult;
    var explosion_dps = unforged * procs.explosion_dmg * gameChance(procs.explosion_chance, procs.explosion_dmg > 0) * atkRate;
    var fireRate = atkRate + (armorGet(armor, 'backfire') > 0 ? BACKFIRE_CHANCE * hitsTaken : 0.0);
    var fire_dps = atkRate && procs.fire_dmg > 0
      ? unforged * procs.fire_dmg * tdm * dotTickRate(gameChance(procs.fire_chance, true), fireRate, procs.fire_duration, FIRE_TICK_OFFSET)
      : 0.0;
    var poison_dps = atkRate && procs.poison_dmg > 0
      ? unforged * procs.poison_dmg * tdm * dotTickRate(gameChance(procs.poison_chance, true), atkRate, procs.poison_duration, POISON_TICK_OFFSET)
      : 0.0;
    var smite_dps = unforged * atkRate * procs.smite_dmg * gameChance(procs.smite_chance, procs.smite_dmg > 0);
    var blackhole_dps = procs.blackhole_dmg > 0 && procs.blackhole_chance > 0
      ? unforged * procs.blackhole_dmg * tdm * cooldownRate(gameChance(procs.blackhole_chance, true), atkRate, BLACKHOLE_COOLDOWN)
      : 0.0;
    var lightning_dps = procs.lightning_dmg > 0
      ? unforged * procs.lightning_dmg * tdm * cooldownRate(gameChance(procs.lightning_chance, true), atkRate, procs.lightning_cooldown)
      : 0.0;
    var smash_dps = unforged * procs.smash_dmg * cooldownRate(procs.smash_chance, atkRate, procs.smash_cooldown);
    var fox_claws_dps = unforged * procs.fox_claws_dmg
      * Math.min(procs.fox_claws_chance * atkRate, FOX_CLAWS_SPIRITS / FOX_CLAWS_SPIRIT_TIME);
    var foxfire_dps = atkRate
      ? unforged * procs.foxfire_dmg * dotTickRate(procs.foxfire_chance, atkRate, procs.foxfire_duration, 0)
      : 0.0;
    var archangel_smite_dps = race === 'Archangel' && atkRate > 0
      ? ARCHANGEL_SMITE_DMG * unforged * cooldownRate(ARCHANGEL_SMITE_CHANCE, atkRate, ARCHANGEL_SMITE_COOLDOWN)
      : 0.0;
    var cursed_aura_dps = race === 'Demon' ? DEMON_CURSED_AURA_DMG * unforged : 0.0;
    var prismatic_shift_dps = oreShare(build.slots, shares, PRISMATIC_SHIFT_ORE) >= SHARE_GATE
      ? prismaticShiftDps(unforged, atkRate, tdm)
      : 0.0;
    var golemite_dps = 0.0;
    build.golemites.forEach(function (g) {
      golemite_dps += golemiteDamage(g.level, unforged) * GOLEMITE_HITS_PER_SECOND;
    });

    var darkSmiteDmg = raceValue(RACE_DARK_SMITE_DMG, race);
    var dark_smite_dps = unforged * atkRate * darkSmiteDmg
      * gameChance(raceValue(RACE_DARK_SMITE_CHANCE, race), darkSmiteDmg > 0);
    var weaponType = weapon && weapon.type ? weapon.type : '';
    var trident = TRIDENT_TOSS[race + ',' + weaponType] || [0.0, 0.0, 0.0];
    var trident_toss_dps = trident[2] ? unforged * trident[0] * trident[1] * Math.min(atkRate, 1 / trident[2]) : 0.0;

    var reverberation_dps = weapon_dps * gameChance(procs.reverberation_chance, procs.reverberation_chance > 0);
    var frost_slash_dps = unforged * procs.frost_slash_dmg
      * cooldownRate(gameChance(procs.frost_slash_chance, procs.frost_slash_dmg > 0), atkRate, 8);
    var critShare = Math.min(build.base_crit_chance + totals.crit_chance, 1.0);
    var glacier_explosion_dps = unforged * procs.glacier_dmg
      * gameChance(procs.glacier_chance, procs.glacier_dmg > 0) * critShare * atkRate;
    var galaxiteAmount = 0.0;
    build.slots.forEach(function (s) { if (s.name === 'Galaxite') { galaxiteAmount += s.amount; } });
    var starfallMult = 1.0;
    var starfall_dps = atkRate && procs.starfall_dmg > 0
      ? unforged * procs.starfall_dmg * starfallMult
        * cooldownRate(gameChance(procs.starfall_chance, true), atkRate, procs.starfall_cooldown)
      : 0.0;
    var stellar_mark_dps = procs.stellar_mark_dmg > 0
      ? unforged * procs.stellar_mark_dmg * atkRate / procs.stellar_mark_hits
      : 0.0;
    var ancient_poison_dps = atkRate && procs.ancient_poison_dmg > 0
      ? poison_dps * procs.ancient_poison_dmg
        * (1 - Math.pow(1 - gameChance(procs.ancient_poison_chance, true), atkRate * procs.ancient_poison_duration))
      : 0.0;

    var critMult = build.base_crit_dmg + totals.crit_dmg;
    var baseHit = forged * (1 + totals.lethality) * bravery;
    var meteor_shower_dps = procs.meteor_dmg > 0 && critShare > 0
      ? unforged * procs.meteor_dmg * tdm * METEOR_SHOWER_METEORS
        * cooldownRate(procs.meteor_chance, atkRate * critShare, METEOR_SHOWER_COOLDOWN)
      : 0.0;
    var arcane_missile_dps = procs.arcane_dmg > 0
      ? unforged * procs.arcane_dmg * tdm * ARCANE_MISSILE_COUNT * cooldownRate(procs.arcane_chance, atkRate, ARCANE_MISSILE_GAP)
      : 0.0;
    var supernova_dps = procs.supernova_dmg > 0 && (oreShare(build.slots, shares, 'Galaxite') >= SHARE_GATE || armor.ores.Galaxite === true)
      ? unforged * procs.supernova_dmg * tdm * cooldownRate(procs.supernova_chance, atkRate, SUPERNOVA_COOLDOWN)
      : 0.0;
    var soul_burn_dps = atkRate && procs.soulburn_dmg > 0
      ? unforged * procs.soulburn_dmg * tdm * dotTickRate(gameChance(procs.soulburn_chance, true), atkRate,
        Math.min(SOUL_BURN_TIME_RANGE[1], Math.max(SOUL_BURN_TIME_RANGE[0], procs.soulburn_duration)), FIRE_TICK_OFFSET)
      : 0.0;
    var trick_or_treat_dps = trickOrTreatDps(unforged, baseHit, hit, critMult, critShare, atkRate, procs.tot_attacks, tdm);

    var weaponDamage = unforged;
    var lowHp = build.hp_missing >= LOW_HP_MISSING;
    var maxHp = Math.max(0.0, build.max_hp);
    var damageTaken = Math.max(0.0, build.damage_taken);
    var radioactive_dps = hitsTaken > 0 ? maxHp * armorGet(armor, 'radioactive_dmg') : 0.0;
    var bad_smell_dps = 0.0;
    var toxic_veins_dps = 0.0;
    if (lowHp) {
      bad_smell_dps = weaponDamage * armorGet(armor, 'bad_smell_dmg') * ticksOver(armorGet(armor, 'bad_smell_duration'), TOXIC_TICK)
        / hitPeriod(hitsTaken, 1.0, armorGet(armor, 'bad_smell_cooldown'));
      toxic_veins_dps = weaponDamage * Math.min(armorGet(armor, 'toxic_veins_dmg'), TOXIC_VEINS_DAMAGE_CAP)
        * ticksOver(armorGet(armor, 'toxic_veins_duration'), TOXIC_TICK) / hitPeriod(hitsTaken, 1.0, armorGet(armor, 'toxic_veins_cooldown'));
    }
    var thorn_dps = 0.0;
    if (hitsTaken > 0 && damageTaken > 0 && armorGet(armor, 'thorn_dmg') > 0) {
      var thornCap = Math.min(maxHp * THORN_CAP_OF_MAX_HP, damageTaken);
      var thornHit = Math.min(Math.max(damageTaken * armorGet(armor, 'thorn_dmg'), Math.min(THORN_MIN_DAMAGE, thornCap)), thornCap);
      thorn_dps = Math.min(hitsTaken, 1 / THORN_COOLDOWN) * thornHit;
    }
    var bravery_reflect_dps = hitsTaken * damageTaken * armorGet(armor, 'bravery_reflect');
    var luckyDmg = armorGet(armor, 'lucky_cyan_dmg');
    if (luckyDmg && armor.ores.Kitsunite) { luckyDmg = Math.max(luckyDmg, LUCKY_CYAN_KITSUNITE_DMG); }
    var lucky_cyan_dps = maxHp * luckyDmg / hitPeriod(hitsTaken, armorGet(armor, 'lucky_cyan_chance'), LUCKY_CYAN_DURATION);
    var goblinUptime = GOBLIN_LIFETIME / hitPeriod(hitsTaken, armorGet(armor, 'goblin_chance'), GOBLIN_LIFETIME);
    var goblin_dps = weaponDamage * GOBLIN_DAMAGE_SHARE / GOBLIN_ATTACK_COOLDOWN * goblinUptime;
    var hoarfrost_dps = 0.0;
    if (armorGet(armor, 'hoarfrost_chance') > 0 && (armor.aurora || 1 - build.hp_missing > armorGet(armor, 'hoarfrost_min_health'))) {
      var frostDmg = armorGet(armor, 'hoarfrost_dmg');
      var frostCooldown = armorGet(armor, 'hoarfrost_cooldown');
      if (armor.aurora) {
        frostDmg = Math.max(frostDmg, armorGet(armor, 'hoarfrost_aurora_dmg'));
        frostCooldown = armorGet(armor, 'hoarfrost_aurora_cooldown');
      }
      var frostTicks = Math.max(1, Math.floor(armorGet(armor, 'hoarfrost_duration') / HOARFROST_TICK + 0.5));
      hoarfrost_dps = weaponDamage * Math.min(frostDmg, HOARFROST_MAX_DAMAGE) * frostTicks
        / hitPeriod(hitsTaken, Math.min(armorGet(armor, 'hoarfrost_chance'), HOARFROST_MAX_CHANCE), frostCooldown);
    }
    var armor_dps = radioactive_dps + bad_smell_dps + toxic_veins_dps + thorn_dps + bravery_reflect_dps
      + lucky_cyan_dps + goblin_dps + hoarfrost_dps;

    var proc_total = explosion_dps + fire_dps + poison_dps + smite_dps + blackhole_dps + lightning_dps
      + smash_dps + fox_claws_dps + foxfire_dps + archangel_smite_dps + cursed_aura_dps + golemite_dps
      + dark_smite_dps + trident_toss_dps + reverberation_dps + frost_slash_dps + glacier_explosion_dps
      + starfall_dps + stellar_mark_dps + ancient_poison_dps + prismatic_shift_dps
      + meteor_shower_dps + arcane_missile_dps + supernova_dps + soul_burn_dps + trick_or_treat_dps + armor_dps;
    var total_dps = weapon_dps + proc_total;

    var berserkLevel = Math.min(build.berserk, CAPS.berserk) + raceValue(RACE_BERSERK, race);
    var berserk = berserkLevel !== 0
      ? forged * (1 + totals.lethality + berserkLevel) * blend * bravery * voidMult * atkRate + proc_total
      : null;

    var moonless = golemite_dps + radioactive_dps + thorn_dps + bravery_reflect_dps + lucky_cyan_dps;
    var moonstone = procs.moon !== 0 ? (total_dps - moonless) * (1 + procs.moon) + moonless : null;

    var min_dps = forged * (1 + totals.lethality) * atkRate;
    var max_dps = forged * (1 + totals.lethality) * (build.base_crit_dmg + totals.crit_dmg) * atkRate
      + forged * procs.explosion_dmg * atkRate
      + forged * procs.fire_dmg
      + forged * procs.poison_dmg
      + procs.smite_dmg * forged
      + procs.blackhole_dmg * forged
      + forged * procs.lightning_dmg * procs.lightning_chance * atkRate
      + procs.smash_dmg * forged
      + (procs.reverberation_chance > 0
        ? forged * (1 + totals.lethality) * (build.base_crit_dmg + totals.crit_dmg) * atkRate : 0.0)
      + forged * procs.frost_slash_dmg * atkRate
      + forged * procs.glacier_dmg * atkRate
      + (procs.starfall_cooldown > 0 ? forged * procs.starfall_dmg * starfallMult / procs.starfall_cooldown : 0.0)
      + (procs.stellar_mark_hits > 0 ? forged * procs.stellar_mark_dmg * atkRate / procs.stellar_mark_hits : 0.0)
      + forged * procs.poison_dmg * procs.ancient_poison_dmg;

    var ttk_25k = total_dps > 0 ? 25000 / total_dps : null;
    var ttk_75k = total_dps > 0 ? 75000 / total_dps : null;
    var ttk_skeleton = total_dps > 0 ? SKELETON_KING_HP / total_dps : null;

    return {
      avg_power: avgPower,
      unforged_damage: unforged,
      forged_damage: forged,
      interval: interval,
      attack_rate: atkRate,
      lethality: plainLethality,
      crit_chance: totals.crit_chance,
      crit_dmg: totals.crit_dmg,
      atk_speed: totals.atk_speed,
      crit_blend: blend,
      moon: procs.moon,
      explosion_dmg: procs.explosion_dmg,
      explosion_chance: procs.explosion_chance,
      fire_dmg: procs.fire_dmg,
      fire_chance: procs.fire_chance,
      fire_duration: procs.fire_duration,
      poison_dmg: procs.poison_dmg,
      poison_chance: procs.poison_chance,
      poison_duration: procs.poison_duration,
      smite_dmg: procs.smite_dmg,
      smite_chance: procs.smite_chance,
      blackhole_dmg: procs.blackhole_dmg,
      blackhole_chance: procs.blackhole_chance,
      lightning_dmg: procs.lightning_dmg,
      lightning_chance: procs.lightning_chance,
      lightning_cooldown: procs.lightning_cooldown,
      weapon_dps: weapon_dps,
      explosion_dps: explosion_dps,
      fire_dps: fire_dps,
      poison_dps: poison_dps,
      smite_dps: smite_dps,
      blackhole_dps: blackhole_dps,
      lightning_dps: lightning_dps,
      total_dps: total_dps,
      berserk_level: berserkLevel,
      berserk: berserk,
      moonstone: moonstone,
      min_dps: min_dps,
      max_dps: max_dps,
      ttk_25k: ttk_25k,
      ttk_75k: ttk_75k,
      ttk_skeleton: ttk_skeleton,
      smash_dmg: procs.smash_dmg,
      smash_chance: procs.smash_chance,
      fox_claws_dmg: procs.fox_claws_dmg,
      fox_claws_chance: procs.fox_claws_chance,
      foxfire_dmg: procs.foxfire_dmg,
      foxfire_chance: procs.foxfire_chance,
      foxfire_duration: procs.foxfire_duration,
      smash_dps: smash_dps,
      fox_claws_dps: fox_claws_dps,
      foxfire_dps: foxfire_dps,
      archangel_smite_dps: archangel_smite_dps,
      cursed_aura_dps: cursed_aura_dps,
      golemite_dps: golemite_dps,
      dark_smite_dps: dark_smite_dps,
      trident_toss_dps: trident_toss_dps,
      reverberation_chance: procs.reverberation_chance,
      reverberation_dps: reverberation_dps,
      frost_slash_dmg: procs.frost_slash_dmg,
      frost_slash_dps: frost_slash_dps,
      glacier_dmg: procs.glacier_dmg,
      glacier_explosion_dps: glacier_explosion_dps,
      starfall_dmg: procs.starfall_dmg,
      starfall_cooldown: procs.starfall_cooldown,
      starfall_dps: starfall_dps,
      stellar_mark_dmg: procs.stellar_mark_dmg,
      stellar_mark_dps: stellar_mark_dps,
      ancient_poison_dmg: procs.ancient_poison_dmg,
      ancient_poison_dps: ancient_poison_dps,
      prismatic_shift_dps: prismatic_shift_dps,
      meteor_shower_dps: meteor_shower_dps,
      arcane_missile_dps: arcane_missile_dps,
      supernova_dps: supernova_dps,
      soul_burn_dps: soul_burn_dps,
      trick_or_treat_dps: trick_or_treat_dps,
      radioactive_dps: radioactive_dps,
      bad_smell_dps: bad_smell_dps,
      toxic_veins_dps: toxic_veins_dps,
      thorn_dps: thorn_dps,
      bravery_reflect_dps: bravery_reflect_dps,
      lucky_cyan_dps: lucky_cyan_dps,
      goblin_dps: goblin_dps,
      hoarfrost_dps: hoarfrost_dps,
      trait_damage_multiplier: tdm,
      parts: { procs: procs, crit: critMult, forged: forged * bravery * voidMult }
    };
  }

  function buildGameData(files) {
    var rawOres = files.ores;
    var rawWeapons = files.weapons;
    var rawRaces = files.races;
    var rawRunes = files.runes;
    var rawAchievements = files.achievements;

    var ores = rawOres.ores.map(function (raw) {
      return {
        name: raw.name,
        multiplier: raw.multiplier,
        equipment: raw.equipment != null ? raw.equipment : null,

        is_weapon: raw.equipment != null && String(raw.equipment).toLowerCase().indexOf('eapon') !== -1,
        trait10: raw.trait10 != null ? raw.trait10 : null,
        trait30: raw.trait30 != null ? raw.trait30 : null,
        comments: raw.comments != null ? raw.comments : null,
        stats: raw.stats || {},
        armor_stats: raw.armor_stats || {}
      };
    });

    var weapons = rawWeapons.weapons.map(function (raw) {
      return {
        name: raw.name,
        type: raw.type,
        classes: raw.classes || [],
        interval: raw.interval,
        damage: raw.damage
      };
    });

    var races = rawRaces.races.map(function (raw) {
      return {
        name: raw.name,
        default_trait: raw.default_trait != null ? raw.default_trait : null,
        available_traits: raw.available_traits || []
      };
    });

    var runes = rawRunes.runes.map(function (raw) {
      return {
        name: raw.name,
        stat: raw.stat != null ? raw.stat : null,
        value: raw.value != null ? raw.value : null
      };
    });

    var achievements = rawAchievements.achievements.map(function (raw) {
      return {
        name: raw.name,
        stat: raw.stat != null ? raw.stat : null,
        value: raw.value != null ? raw.value : null
      };
    });

    var data = {
      ores: ores,
      weapons: weapons,
      races: races,
      runes: runes,
      achievements: achievements,
      weapon_types: rawWeapons.types || [],
      race_bonus_types: rawWeapons.race_bonus_types || [],
      weapon_type_min_ore: rawWeapons.type_min_ore || {},
      not_enough_ore: rawWeapons.not_enough_ore || 'Not enough Ore',
      select_ore: rawOres.select_ore || SELECT_ORE,
      none_label: rawRunes.none || NONE_LABEL,
      ore_rarity: (files.oreRarity && files.oreRarity.rarities) || {},
      constants: {
        selectOreLabel: rawOres.select_ore || SELECT_ORE,
        noneLabel: rawRunes.none || NONE_LABEL
      }
    };

    data._ore_index = new Map(data.ores.map(function (o) { return [o.name, o]; }));
    data._weapon_index = new Map(data.weapons.map(function (w) { return [w.name, w]; }));
    data._race_index = new Map(data.races.map(function (r) { return [r.name, r]; }));

    return data;
  }


  return { calculate: calculate, buildGameData: buildGameData, golem: deriveGolemiteStats, avgOrePower: avgOrePower,
    mergeSlots: mergeSlots, slotShares: slotShares, forgeMultiplier: forgeMultiplier, CAPS: CAPS, ARMOR_SETS: ARMOR_SETS, CONSTELLATIONS: CONSTELLATIONS };
})();
if (typeof module !== 'undefined') { module.exports = ForgeEngine; }
