"""Rebuild the app's game data from the Forge wiki: app/data.json and app/engine.js.

    python tools/update_wiki.py        (run it after a game update, then run node tests/test_engine.js)

The wiki (forgewiki.org) is CC BY-SA 4.0: both files keep that licence and name their source. Where the wiki is behind the
official Discord's guides channel, the Discord wins: those corrections are PATCHES (the calculator) and CAPS (app/caps.json)."""
import difflib
import json
import os
import re
import time
import urllib.parse
import urllib.request

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
WIKI = "https://forgewiki.org/w/api.php?"
JSON_PAGES = ["Ores", "OreRarity", "Weapons", "Races", "Runes", "Achievements"]
MODULES = {"ores": "Ore", "weapons": "Weapon", "armors": "Armor", "runes": "Runes", "races": "Races",
           "accessories": "Accessories", "traits": "Traits", "items": "Items", "essence": "Essence"}

# items that the wiki's list doesn't have: their picture (on the wiki, or in app/ where it has none) and rarity (the colour of their frame in the stash)
MORE_ITEMS = {n: {"image": i + ".png", "rarity": r} for n, i, r in [
    ("Snow Star", "SnowStar", "Exotic"), ("2x Gold Potion", "Goldpotion", "Legendary"), ("Double Mastery Scroll", "DoubleMasteryScroll", "Legendary"),
    ("Gold Raid Shard", "GoldRaidShard", "Legendary"), ("Silver Raid Shard", "SilverRaidShard", "Epic"), ("Mastery Scroll", "MasteryScroll", "Epic"),
    ("Raid Ticket", "RaidTicket", "Epic"), ("Fungi's Potion", "Fungi's_Potions", "Epic"), ("Hollow Lantern", "HollowLantern", "Epic"),
    ("Abyss Ore Chest I", "AbyssOreChestI", "Rare"), ("Abyss Ore Chest II", "AbyssOreChestII", "Epic"), ("Abyss Shard", "AbyssShard", "Rare"),
    ("Golem Snack", "GolemSnack", "Rare"), ("Portal", "PortalTool", "Rare"), ("Luck Totem II", "LuckTotem", "Rare"), ("Miner Totem II", "MinerTotem", "Rare"),
    ("Warrior Totem II", "WarriorTotem", "Rare"), ("XP Potion", "Xp", "Uncommon"), ("Skull", "Skull", "Uncommon"), ("Warrior Skull", "Skull", "Uncommon")]}

# worlds 1-3: only what can be had in World 4 matters now, so the app doesn't offer the rest (the loot page still knows it).
# Ores of these places that the Tower of Hell gives stay, and so do all weapons and armor (set bonuses).
OLD_WORLDS = {"Stonewake", "ForgottenKingdom", "GoblinCave", "FrostspireExpanse", "ThePeak", "ravencave", "halloween"}
STILL_USED = {"Moon Stone"}  # (in the Golemites of the best builds)

# runes at tier 3, the only tier worth wearing (the user, 2026-12-24); the wiki's own table has tier 1 and 2: [what it does, where in the Tower of Hell].
# From theforge.gg, the same as the wiki's page of each rune. The calculator's numbers are RUNES in app/calc.js.
TIER3 = {
    "Miner Shard": ["Two or three of: Luck, Yield, Swift Mining, Mine Power.", "wave 10"],
    "Frost Speck": ["Ice: 35–60% chance on hit to freeze enemies for 3–5 seconds (8–13s cooldown).", "wave 7"],
    "Flame Spark": ["Burn: 45–75% chance on hit to deal 18–35% of weapon damage as fire per second for 3–5 seconds.", "wave 7"],
    "Venom Crumb": ["Poison: 60–95% chance on hit to deal 13–20% of weapon damage as poison per second for 10–14 seconds.", "wave 9"],
    "Chill Dust": ["Snow: 50–95% chance on hit to slow the enemy's attacks and movement by 28–45% for 7–10 seconds.", "wave 8"],
    "Blast Chip": ["Explosion: 35–50% chance on hit to deal 60–80% of weapon damage around the enemy.", "wave 10"],
    "Drain Edge": ["Life Steal: heals 19–28% of the damage of each hit, at most 8% of your max health a hit.", "wave 9"],
    "Thunder Shard": ["Lightning: 35–60% chance on hit to chain to 3–5 enemies within 18–25 studs for 60–100% of weapon damage (2–4s cooldown).", "wave 10"],
    "Briar Notch": ["Thorn: reflects 20–35% of physical damage taken, at most 5% of your max health (0.05s cooldown).", "wave 7"],
    "Rage Mark": ["Berserker: 35–60% more physical damage and movement speed for 10–18 seconds when your health is below 35% (18–30s cooldown).", "wave 8"],
    "Ward Patch": ["Shield: 20–33% chance to take 18–28% less damage from a hit.", "wave 8"],
    "Rot Stitch": ["Toxic Veins: 20–40% poison damage around you for 10–20 seconds when your health is below 35% (20–30s cooldown).", "wave 9"],
}

# (old, new): each must be in the wiki's script exactly once
PATCHES = [
    # a cooldown takes its time plus half a swing on average; the wiki rounds up to whole swings, so a little more attack speed could cost a third
    # of an ability's damage (and the optimizer then avoided attack speed)
    ("Math.max(1, Math.ceil(cooldown * atkRate - COOLDOWN_EPSILON))", "Math.max(1, cooldown * atkRate + 0.5)"),
    # Ore Synergies (Discord guides, 2026-12-16): one Galaxite in any armor piece is enough for Bizzarite's Void Mark
    ("        if (slot.amount > 0) { names[slot.name] = true; }",
     "        if (slot.amount > 0) { names[slot.name] = true; if (slot.name === 'Galaxite') { anyGalaxite = true; } }"),
    ("    var aurora = false;\n", "    var aurora = false;\n    var anyGalaxite = false;\n"),
    ("    return { stats: stats, ores: ores, aurora: aurora };", "    return { stats: stats, ores: ores, aurora: aurora, anyGalaxite: anyGalaxite };"),
    ("    return { stats: stats, ores: armor.ores, aurora: armor.aurora };",
     "    return { stats: stats, ores: armor.ores, aurora: armor.aurora, anyGalaxite: armor.anyGalaxite };"),
    ("if (armor.ores.Galaxite && armorGet(armor, 'void_mark_galaxite_boost'))", "if (armor.anyGalaxite && armorGet(armor, 'void_mark_galaxite_boost'))"),
    # ... and Fireatacckite's Supernova needs 10% Galaxite in the weapon or armor
    ("procs.supernova_dmg > 0 && (galaxiteAmount > 0 || armor.ores.Galaxite === true)",
     "procs.supernova_dmg > 0 && (oreShare(build.slots, shares, 'Galaxite') >= SHARE_GATE || armor.ores.Galaxite === true)"),
    # ... and Bismuth's Resonance needs 10% Galaxite in the weapon (or a golem's)
    ("if (names.indexOf('Galaxite') !== -1 || golemiteBlackholeSource)",
     "if (oreShare(build.slots, shares, 'Galaxite') >= SHARE_GATE || golemiteBlackholeSource)"),
    # typed-in stats the wiki's calculator has no box for: attack speed and weapon damage (accessories, mastery)
    ("      armor_lethality: num(b.armor_lethality),\n",
     "      armor_lethality: num(b.armor_lethality),\n      armor_atk_speed: num(b.armor_atk_speed),\n      weapon_damage: num(b.weapon_damage),\n"),
    ("    var atk_speed = oreContribs.atk_speed\n", "    var atk_speed = oreContribs.atk_speed + build.armor_atk_speed\n"),
    # Ewalkerite doesn't count in the average multiplier (armor numbers of two builds in the Discord's forge-legends, 2026-12-15 and 12-21)
    ("  var AVG_POWER_EXCLUDED = ['Fichilliumorite', 'Bismuth'];", "  var AVG_POWER_EXCLUDED = ['Ewalkerite', 'Fichilliumorite', 'Bismuth'];"),
    # Moon Knight multiplies on top of Lethality at night (the user, 2026-12-22); the wiki only shows it as a separate number
    ("      armor_crit_chance: num(b.armor_crit_chance),\n", "      armor_crit_chance: num(b.armor_crit_chance),\n      night: b.night === true,\n"),
    ("    var procs = procComponents(build, shares, game, armor);\n",
     "    var procs = procComponents(build, shares, game, armor);\n    var plainLethality = totals.lethality;\n"
     "    if (build.night) { totals.lethality = (1 + totals.lethality) * (1 + procs.moon) - 1; }\n"),
    ("      lethality: totals.lethality,\n      crit_chance: totals.crit_chance,\n", "      lethality: plainLethality,\n      crit_chance: totals.crit_chance,\n"),
    ("    var forged = bases[1];\n", "    var forged = bases[1] * (1 + build.weapon_damage);\n"),
    # a list of traits as text that the app doesn't show: half the time of a calculation, and the optimizer does tens of thousands
    ("      active_traits: activeTraits(build, shares, game),\n", ""),
    # what the simulated fight (app/sim.js) needs
    ("      trait_damage_multiplier: tdm\n", "      trait_damage_multiplier: tdm,\n      parts: { procs: procs, crit: critMult, forged: forged * bravery * voidMult }\n"),
    # Constellation, sigils and Polar Shift go past the caps (the build maker, 2026-12-25); free = the last two, from calc.js
    ("          bonus[stat] += c[0] / total * c[1] * constellation * c[2][stat] / 100;",
     "          var star = c[0] / total * c[1] * constellation * c[2][stat] / 100;\n          bonus[stat] += star; (bonus.free = bonus.free || {})[stat] = (bonus.free[stat] || 0) + star;"),
    ("      armor_lethality: num(b.armor_lethality),\n",
     "      armor_lethality: num(b.armor_lethality),\n      free: b.free || {},\n"),
    ("    armorBonus = armorBonus || {};\n",
     "    armorBonus = armorBonus || {};\n    function free(stat) { return (build.free[stat] || 0.0) + ((armorBonus.free || {})[stat] || 0.0); }\n"),
    ("      lethality: Math.min(lethality, CAPS.lethality)\n",
     "      lethality: Math.min(lethality - free('lethality'), CAPS.lethality) + free('lethality')\n"),
    ("      crit_dmg: Math.min(crit_dmg, CAPS.crit_dmg)\n",
     "      crit_dmg: Math.min(crit_dmg - free('crit_dmg'), CAPS.crit_dmg) + free('crit_dmg')\n"),
    ("      atk_speed: Math.min(atk_speed, CAPS.atk_speed)\n",
     "      atk_speed: Math.min(atk_speed - free('atk_speed'), CAPS.atk_speed) + free('atk_speed')\n"),
    # an accessory's Reverberation, from calc.js (a build maker's ring, 2026-12-24)
    ("      free: b.free || {},\n",
     "      free: b.free || {},\n      reverberation: num(b.reverberation),\n"),
    ("Math.max.apply(null, [reverberation].concat(",
     "Math.max.apply(null, [reverberation, build.reverberation].concat("),
    # a Golemite's rarity is that of its main ore: the most of it, of equals the highest multiplier (the user and the game's own text, 2026-12-25), not the rarest one in it
    ("    var rarities = game.ore_rarity || {};\n    var best = -1;",
     "    var rarities = game.ore_rarity || {};\n    var main = null, best = -1;"),
    ("      if (rank > best) { best = rank; }",
     "      if (!main || slot.amount > main.amount || (slot.amount === main.amount && slotPower(slot, game) > slotPower(main, game))) { main = slot; best = rank; }"),
    # Echotite's echo is a full second swing (the user, 2026-12-24), but its chance grows from 10% to 30% of the mix like other traits (the user, 2026-12-25)
    ("    stats.reverberation_chance = hasEchotite ? REVERBERATION_DEFAULT_CHANCE * k : 0.0;",
     "    stats.reverberation_chance = hasEchotite ? REVERBERATION_DEFAULT_CHANCE * shareScaling(0.1, 1, oreShare(slots, shares, REVERBERATION_ORE), 1) * k : 0.0;"),
    ("        reverberation = Math.max(reverberation, chance);",
     "        reverberation = Math.max(reverberation, chance * shareScaling(0.1, 1, shares[i], 1));"),
    # every effect that deals damage takes the weapon's damage before enhancing, without Lethality, crit or weapon damage bonuses: a build maker in
    # the game's Discord (2026-12-22), and meteors in the game (Excalibur +8, 1,670 (2,338): about 8 thousand = 500% of 1,670)
    ("var explosion_dps = hit * ", "var explosion_dps = unforged * "),
    ("? hit * procs.fire_dmg", "? unforged * procs.fire_dmg"),
    ("? hit * procs.poison_dmg", "? unforged * procs.poison_dmg"),
    ("? hit * procs.lightning_dmg", "? unforged * procs.lightning_dmg"),
    # (Foxfire that is set off again while it is active does nothing: a build maker in the Discord, 2026-12-24)
    ("? unforged * (1 + totals.lethality) * procs.foxfire_dmg * (1 - Math.exp(-procs.foxfire_chance * atkRate * procs.foxfire_duration))",
     "? unforged * procs.foxfire_dmg * dotTickRate(procs.foxfire_chance, atkRate, procs.foxfire_duration, 0)"),
    ("prismaticShiftDps(hit, atkRate, tdm)\n      :", "prismaticShiftDps(unforged, atkRate, tdm)\n      :"),
    ("? baseHit * critMult * procs.meteor_dmg", "? unforged * procs.meteor_dmg"),
    ("? hit * procs.arcane_dmg", "? unforged * procs.arcane_dmg"),
    ("? hit * procs.supernova_dmg", "? unforged * procs.supernova_dmg"),
    ("? hit * procs.soulburn_dmg", "? unforged * procs.soulburn_dmg"),
    # a burn that is set off again while it burns does nothing: no longer time (the user, in the game, 2026-12-24)
    ("    var refreshGain = procRate * duration / 2;\n    if (refreshGain >= 1) { return 1.0; }\n    var episode = duration / (1 - refreshGain);\n",
     "    var episode = duration;\n"),
    ("function trickOrTreatDps(base, hit,", "function trickOrTreatDps(unforged, base, hit,"),
    ("trickOrTreatDps(baseHit, hit,", "trickOrTreatDps(unforged, baseHit, hit,"),
    ("hit * TRICK_OR_TREAT_BURN[0]", "unforged * TRICK_OR_TREAT_BURN[0]"),
    ("hit * TRICK_OR_TREAT_POISON[0]", "unforged * TRICK_OR_TREAT_POISON[0]"),
    ("var weaponDamage = forged * (1 + totals.lethality);", "var weaponDamage = unforged;"),
    # Lightning's damage caps at 250%, and of Ancient Poison, Starfall and Stellar Mark the highest counts, so a Golemite's doesn't add to the
    # weapon's (trait caps sheet, Discord guides, 2026-12-16)
    ("    var lightningDmg = slotSum(build.slots, shares, game, 'lightning_dmg') + ab.lightning_dmg\n      + golemiteSum(build, 'lightning_dmg');",
     "    var lightningDmg = Math.min(2.5, slotSum(build.slots, shares, game, 'lightning_dmg') + ab.lightning_dmg\n      + golemiteSum(build, 'lightning_dmg'));"),
    ("slotSum(build.slots, shares, game, 'starfall_dmg') + golemiteSum(build, 'starfall_dmg')",
     "maxOf([slotMax(build.slots, shares, game, 'starfall_dmg') * (galaxiteAmount > 0 ? STARFALL_GALAXITE_MULT : 1.0)].concat(golemiteValues(build, 'starfall_dmg')))"),
    # ... and Galaxite in the weapon only makes the weapon's own Starfall stronger (a Golemite's has its own Galaxite in it already)
    ("    var starfallMult = galaxiteAmount > 0 ? STARFALL_GALAXITE_MULT : 1.0;\n", "    var starfallMult = 1.0;\n"),
    # Frost Slash has an 8 s cooldown (a build maker in the Discord, 2026-12-27; the game's text gives 8 s only for its slow)
    ("      * gameChance(procs.frost_slash_chance, procs.frost_slash_dmg > 0) * atkRate;\n",
     "      * cooldownRate(gameChance(procs.frost_slash_chance, procs.frost_slash_dmg > 0), atkRate, 8);\n"),
    # Frost Wyrm's +20% (30% with a Draconic weapon) counts towards the caps: the wiki puts it on top, a build maker's calculator in the Discord lets only
    # Kitsune past them (2026-12-25)
    ("      + raceValue(RACE_LETHALITY, race)\n", "      + raceValue(RACE_LETHALITY, race) + wyrmScales\n"),
    ("      + raceValue(RACE_ATK_SPEED, race)\n", "      + raceValue(RACE_ATK_SPEED, race) + wyrmScales\n"),
    ("        + wyrmScales\n        + warbringer", "        + warbringer"),
    ("        + wyrmScales\n        + lordOfWar", "        + lordOfWar"),
    # Minotaur's Bull's Fury (under half health) counts; the wiki only shows it as a separate number
    ("        + warbringer,\n", "        + warbringer + (race === 'Minotaur' && build.hp_missing > 0.5 ? RACE_BERSERK.Minotaur : 0.0),\n"),
    ("slotSum(build.slots, shares, game, 'stellar_mark_dmg') + golemiteSum(build, 'stellar_mark_dmg')",
     "maxOf([slotMax(build.slots, shares, game, 'stellar_mark_dmg')].concat(golemiteValues(build, 'stellar_mark_dmg')))"),
    ("slotSum(build.slots, shares, game, 'ancient_poison_dmg') + golemiteSum(build, 'ancient_poison_dmg')",
     "maxOf([slotMax(build.slots, shares, game, 'ancient_poison_dmg')].concat(golemiteValues(build, 'ancient_poison_dmg')))"),
]


def get(titles):
    q = urllib.parse.urlencode(dict(action="query", prop="revisions", rvprop="content", rvslots="main", redirects=1,
                                    format="json", formatversion=2, titles="|".join(titles)))
    req = urllib.request.Request(WIKI + q, headers={"User-Agent": "forge-app-data/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        pages = json.load(r)["query"]["pages"]
    time.sleep(1)  # (be gentle with a volunteer wiki)
    return {p["title"]: p["revisions"][0]["slots"]["main"]["content"] for p in pages if not p.get("missing")}


LUA = re.compile(r"""\s+|--\[\[.*?\]\]|--[^\n]*|(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<num>-?\d+\.?\d*)|(?P<word>[A-Za-z_]\w*)|(?P<sym>[{}\[\]=,;])""", re.S)


def lua_table(text):
    """The table a data module returns, as dicts and lists (strings, numbers, true/false/nil and tables only)."""
    toks, i = [], text.index("return") + 6
    while i < len(text):
        m = LUA.match(text, i)
        if not m:
            raise ValueError(f"can't read the Lua at: {text[i:i + 60]!r}")
        i = m.end()
        if m.lastgroup:
            toks.append((m.lastgroup, m[0]))
    pos = 0

    def value():
        nonlocal pos
        kind, t = toks[pos]
        pos += 1
        if kind == "str":
            return re.sub(r"\\(.)", lambda m: "\n" if m[1] == "n" else m[1], t[1:-1])
        if kind == "num":
            return float(t) if "." in t else int(t)
        if kind == "word":
            return {"true": True, "false": False, "nil": None}[t]
        if t != "{":
            raise ValueError(f"unexpected {t!r}")
        named, listed = {}, []
        while toks[pos][1] != "}":
            if toks[pos][1] == "[" or (toks[pos][0] == "word" and toks[pos + 1][1] == "="):
                if toks[pos][1] == "[":
                    pos += 1
                    key = value()
                    pos += 1  # ]
                else:
                    key = toks[pos][1]
                    pos += 1
                pos += 1  # =
                named[key] = value()
            else:
                listed.append(value())
            if toks[pos][1] in ",;":
                pos += 1
        pos += 1
        if named and listed:
            named["_list"] = listed
        return named or listed
    return value()


def plain(s):
    """Wiki text -> plain text."""
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", str(s))
    s = re.sub(r"<br ?/?>", "\n", s)
    return re.sub(r"'''|<[^>]*>", "", s).strip()


def page_traits(text):
    """The trait lists of an ore's page: {"weapon": [...], "armor": [...]}, each "Name: what it does" (at 30% of the mix)."""
    out = {"weapon": [], "armor": []}
    for m in re.finditer(r"\|\s*(weapon|armou?r|both)_?traits?\s*=\s*\{\{\s*list\s*\|(.*?)\}\}", text, re.I | re.S):
        items = [plain(x) for x in re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"\2", m[2]).split("|")]
        items = [x for x in items if x]
        kind = m[1].lower()
        for k in out:
            if kind == "both" or kind[0] == k[0]:
                out[k] += items
    return out


def defence(traits):
    """The parts of an ore's armor traits that decide health and damage taken, in % at 30% of the piece."""
    pats = {"vitality": r"^Vitality: .*?([\d.]+)%", "neg_vitality": r"^Negative Vitality: .*?([\d.]+)%",
            "life_steal": r"^Life Steal: .*?([\d.]+)%",
            "sacred": r"^Sacred Protection: .*?by ([\d.]+)%", "skill_dmg": r"^Sacred Mastery: .*?by ([\d.]+)%",
            "patience": r"^Patience & Integrity: .*?\+([\d.]+)%", "kindness": r"^Kindness & Perseverance: .*?\+([\d.]+)%",
            "phantom": r"^Phantom Step: ([\d.]+)%",
            "void_phase": r"^Void Phase: .*?([\d.]+)%", "regen": r"^Flat Regen: .*?([\d.]+)",
            "shield_chance": r"^Shield: \+?([\d.]+)%", "shield": r"^Shield: .*? by ([\d.]+)%"}
    out = {}
    for t in traits:
        for k, p in pats.items():
            m = re.search(p, t)
            if m:
                out[k] = float(m[1])
        m = re.search(r"^Void Phase: .*?Galaxite.*?([\d.]+)%", t)
        if m:
            out["void_phase_galaxite"] = float(m[1])
    return out


def build_engine(js):
    """The pure part of the wiki's calculator script (no page, no wiki): calculate(build, game) and what it needs."""
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise SystemExit(f"PATCHES: found {js.count(old)} times in the wiki's script (it changed: check the rule): {old!r}")
        js = js.replace(old, new)
    a, b = js.index("  var NONE_LABEL"), js.index("  var DATA_TITLES")
    c, d = js.index("  function buildGameData"), js.index("  function validateData")
    body = js[a:b] + js[c:d].replace("    validateData(data);\n", "")
    return ("/* From MediaWiki:ForgeCalculator.js on The Forge Official Roblox Wiki (https://forgewiki.org), by its contributors,\n"
            "   CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/); this file keeps that licence.\n"
            "   Changed: only the calculation is kept, and the corrections in tools/update_wiki.py (PATCHES) are applied.\n"
            "   Made by tools/update_wiki.py: do not edit by hand. */\n"
            "var ForgeEngine = (function () {\n  'use strict';\n" + body +
            "\n  return { calculate: calculate, buildGameData: buildGameData, golem: deriveGolemiteStats, avgOrePower: avgOrePower,\n"
            "    mergeSlots: mergeSlots, slotShares: slotShares, forgeMultiplier: forgeMultiplier, CAPS: CAPS, ARMOR_SETS: ARMOR_SETS, CONSTELLATIONS: CONSTELLATIONS };\n})();\n"
            "if (typeof module !== 'undefined') { module.exports = ForgeEngine; }\n")


def mastery(text):
    """{weapon type: {skills: [[name, description, cooldown s, upgrades]], bonuses: [[level, stat, %]]}} from the Weapon Mastery page."""
    out = {}
    for m in re.finditer(r"\{\{Weapon Skills\|type=([^\n|]+)(.*?)\n\}\}", text, re.S):
        f = dict(re.findall(r"\|(\w+)=([^\n]*)", m[2]))
        out[m[1].strip()] = {"skills": [[f[f"skill{i}"], plain(f.get(f"desc{i}", "")), float(f[f"cd{i}"].strip("s ")), f.get(f"up{i}", "")] for i in "123"],
                             "bonuses": [[int(i) * 10, f[f"bonus{i}"], float(f[f"bonus{i}_val"].strip("+% "))] for i in ("3", "6", "9", "10")]}
    return out


def forging(names):
    """{item: {min, lock, molds}}: the ores an item needs at least, the ores that make sure of its type, the molds that then make sure of the item itself."""
    out = {}
    for i in range(0, len(names), 50):
        for n, text in get(names[i:i + 50]).items():
            f = {k: re.search(rf"\|\s*{field}\s*=[ \t=]*(\d+)", text) for k, field in (("min", "min_ores"), ("lock", "lock_forge"), ("molds", "molds"))}
            out[n] = {k: int(m[1]) for k, m in f.items() if m}
    return out


# Seconds a whole combo takes at 0% attack speed: type -> (hits in it, {seconds: weapons}). Measured in the game for every weapon (credit: lolo0510p, 2026-12-30);
# the wiki's number leaves out the pause after the last hit. Checked with boss bars recorded in raids: Excalibur's 3 hits took 1.80 s, this gives 1.72, the wiki 1.64
COMBOS = {
    'Straight Sword':(5,{2.90:'Candy Cane,Hook Blade',3.22:'Rapier,Rosethorn Rapier',3.49:'Chokuto',3.81:'Chaos,Dragon Blade,Falchion,Hachiwari,Hell Slayer,Solaria,Thornspine',3.99:'Crystalized Broadsword,Gladius',4.20:'Classic Sword,Cutlass'}),
    'Spear':(4,{2.61:'Knight Spear',2.83:'Angelic Spear,Bo Staff,Sodegarami',3.10:'Demonic Spear,Krampus Spear,Moon Crescent Spear,Naginata,Shakujo,Spear,Trident',3.25:'Compass Spear'}),
    'Mace':(3,{3.45:'Tetsubo',3.61:'Grave Maker,Hammerhead Mace,Mace,Spiked Mace,Winged Mace',4.00:'Kanabo'}),
    'Colossal Sword':(3,{4.03:'Colossal Terrorblade',4.41:"Coffin Lid,Colossal Gemblade,Comically Large Spoon,Devil's Deed,Dragon Slayer,Excalibur,Great Sword,Kinmon Kamagatana,Sharktooth Odachi",4.88:'Hammer,Otsuchi',5.46:'Skull Crusher'}),
    'Dagger':(6,{2.61:"Shark's Fangs",2.79:'Kunai,Tanto',2.89:'Curved Dagger,Jingle Dagger',3.26:'Cultist Dagger,Dagger,Damascus Dagger,Falchion Knife,Gladius Dagger',3.41:'Jitte',3.57:'Hook'}),
    'Axe':(4,{3.75:'Axe,Battleaxe,Curved Handle Axe,Duskwing Cleaver,Ornate Short Axe,Spade Armed Axe'}),
    'Sword & Shield':(4,{3.00:"Knight's Bulwark,Rosethorn"}),
    'Great Axe':(3,{4.17:'Sun Great Axe',4.54:'Wyvern Axe',4.75:'Reaper Scythe,Scythe',4.98:'Anchored Straight Blade,Greater Battle Axe',5.23:"Batwing Reaver,Double Battle Axe,Executioner's Greataxe"}),
    'Katana':(5,{3.13:'Reindeer Katana,Washi-maru',3.40:'Kurokiba-gatana',3.71:'Juto Katana,Straight Edge Katana,Uchigatana',3.89:'Tachi'}),
    'Great Sword':(4,{4.62:"Anchored Greatsword,Jack's Crest,The Carver",5.05:'Crusader Sword',5.30:'Zweihander',5.58:"Dark Knight's Greatsword,Long Sword"}),
    'Gauntlet':(4,{2.32:"Dark Knight's Gauntlets,Savage Claws",2.49:'Ironhand',2.82:'Boxing Gloves',3.27:'Relevator'}),
    'Halberd':(3,{3.31:"Fangtian,Halberd,Royal Guardian's Glaive,Spiked Halberd"}),
}


def real_intervals(weapons):
    """The average seconds a hit, with the whole combo in it, in place of the wiki's (`listed`: the game's own gear score still goes by that one). A weapon that is not in COMBOS keeps the wiki's and is named."""
    seconds = {(kind, n): combo / hits for kind, (hits, groups) in COMBOS.items() for combo, names in groups.items() for n in names.split(",")}
    for w in weapons:
        if (w["type"], w["name"]) in seconds:
            w["listed"], w["interval"] = w["interval"], round(seconds[w["type"], w["name"]], 4)
        else:
            print("no measured combo, the wiki's attack speed is used (a bit too fast):", w["name"])


def main():
    pages = get([f"Data:{n}.json" for n in JSON_PAGES] + [f"Module:{n}/Data" for n in MODULES.values()]
                + ["Module:TowerOfHell/Rewards", "Module:Accessories/SubStats/Data", "MediaWiki:ForgeCalculator.js", "Weapon Mastery"])
    calc = {n[0].lower() + n[1:]: json.loads(pages[f"Data:{n}.json"]) for n in JSON_PAGES}
    real_intervals(calc["weapons"]["weapons"])
    # (the wiki's calculator says 30%, its page of the ore and the ore's text at 10% and 30% of the mix say 50%)
    next(o for o in calc["ores"]["ores"] if o["name"] == "Frost Star")["stats"]["glacier_chance"] = {"base": 50.0, "max": 50.0, "divisor": 100}
    # (the wiki says 60% from 10% of the mix on; a build maker in the Discord tested that the chance grows with the share, 2026-12-27)
    next(o for o in calc["ores"]["ores"] if o["name"] == "Fireatacckite")["stats"]["supernova_chance"] = {"base": 6.0, "max": 60.0, "divisor": 100}
    mods = {k: lua_table(pages[f"Module:{n}/Data"]) for k, n in MODULES.items()}
    names = [o["name"] for o in calc["ores"]["ores"]]
    # (some are spelled differently in the wiki's two lists: Blue Crystal / Blue Crystal Ore, Aurelia-no-Ki / Aurelia-No-Ki)
    by_name = {o["name"].lower().removesuffix(" ore"): o for o in mods["ores"]["ores"]}
    info = {n: by_name[n.lower().removesuffix(" ore")] for n in names if n.lower().removesuffix(" ore") in by_name}
    text = {}
    for i in range(0, len(names), 50):
        text.update(get(names[i:i + 50]))
    kind = {o["name"]: o.get("equipment") for o in calc["ores"]["ores"]}
    drops = {n for part in re.findall(r"\bores = \{(.*?)\n\t\t\}", pages["Module:TowerOfHell/Rewards"], re.S) for n in re.findall(r"name = '([^']+)'", part)}
    ores, missing = {}, []
    for n in names:
        o = info.get(n, {})
        t = page_traits(text.get(n, ""))
        if n not in text:
            missing.append(n)
        # Yin and Yang: their pages have the traits in the wrong list (the calculator's data knows which piece they are for)
        if kind[n] == "Weapons" and not t["weapon"] or kind[n] == "Armor" and not t["armor"]:
            if t["weapon"] or t["armor"]:
                print(f"{n}: the page has its traits under the other kind of piece, swapped to {kind[n]}")
            t["weapon"], t["armor"] = t["armor"], t["weapon"]
        ores[n] = {"old": o.get("category") in OLD_WORLDS and n not in drops and n not in STILL_USED,
                   "image": o.get("image", ""), "rarity": o.get("rarity") or calc["oreRarity"]["rarities"].get(n, ""),
                   "chance": o.get("chance", ""), "price": o.get("price", ""), "desc": plain(o.get("desc", "")),
                   "where": plain(o.get("rocks", "")), "weapon": t["weapon"], "armor": t["armor"], "defence": defence(t["armor"]), "wdefence": defence(t["weapon"])}
    armor = [{"name": a["name"],  "image": a["image"], "category": a["category"], "chance": a["chance"], "price": a["price"],
              "health": float(a["health"].strip("+%"))} for a in mods["armors"]["armors"]]
    made = forging([a["name"] for a in armor] + [w["name"] for w in mods["weapons"]["weapons"]])
    for a in armor:
        a.update(made.get(a["name"], {}))
    by_name = {w["name"]: w for w in mods["weapons"]["weapons"]}
    weapons = {}
    for w in calc["weapons"]["weapons"]:  # (a few are spelled differently in the wiki's two lists: Falchion / Falchion Sword)
        n = w["name"]
        near = ([n] if n in by_name else [x for x, o in by_name.items() if x.startswith(n) and o["type"][:5] == w["type"][:5]] or difflib.get_close_matches(n, by_name, 1, 0.8))
        weapons[n] = {k: by_name[near[0]].get(k, "") for k in ("image", "range", "price", "chance")} if near else {"image": ""}
        weapons[n].update(made.get(near[0], {}) if near else {})
    for w in calc["weapons"]["weapons"]:  # (items without a page: the type is the same for all of a type, the molds are not known)
        if "lock" not in weapons[w["name"]]:
            weapons[w["name"]]["lock"] = next(weapons[x["name"]]["lock"] for x in calc["weapons"]["weapons"] if x["type"] == w["type"] and "lock" in weapons[x["name"]])
            print("no forging numbers on the wiki page of", w["name"])
    races = [{"name": r["title"], "image": r["image"], "rarity": r["rarity"], "chance": r["chance"], "traits": [plain(t) for t in r["traits"]],
              "life_steal": sum(float(x) for t in r["traits"] for x in re.findall(r"\+([\d.]+)% Life ?steal", plain(t), re.I)),
              "health": sum(float(x) for t in r["traits"] for x in re.findall(r"([+-][\d.]+)% (?:Max )?Health\b(?! regen)", plain(t), re.I))}
             for r in mods["races"]]
    runes = [{"name": r["name"], "image": r.get("image", ""), "rarity": r.get("rarity", ""), "kind": r.get("category", "").title(),
              "text": TIER3[r["name"]][0], "from": f"Tower of Hell, tier 5 and up, {TIER3[r['name']][1]}"} for r in mods["runes"]["runes"]]
    items = {}
    groups = mods["items"]
    for group in (list(groups.values()) if isinstance(groups, dict) else [groups]) + [mods["essence"]["essence"]]:
        for x in group if isinstance(group, list) else []:
            if isinstance(x, dict) and x.get("name"):
                items[x["name"]] = {"image": x.get("image") or x.get("img") or "", "rarity": (x.get("rarity") or "").title()}
    data = {"source": "The Forge Official Roblox Wiki, https://forgewiki.org, CC BY-SA 4.0", "updated": time.strftime("%Y-%m-%d"),
            "calc": calc, "ores": ores, "armor": armor, "weapons": weapons, "runes": runes, "items": {**MORE_ITEMS, **items},
            "mastery": mastery(pages["Weapon Mastery"]), "races": races, "accessories": mods["accessories"], "substats": lua_table(pages["Module:Accessories/SubStats/Data"])}
    engine = build_engine(pages["MediaWiki:ForgeCalculator.js"])
    with open(os.path.join(APP, "data.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(APP, "engine.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write(engine)
    print(f"{len(ores)} ores, {len(armor)} armor pieces, {len(calc['weapons']['weapons'])} weapons, {len(runes)} runes, {len(items)} items")
    if missing:
        print("no wiki page for:", ", ".join(missing))


if __name__ == "__main__":
    main()
