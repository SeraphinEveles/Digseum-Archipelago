"""Writes UPGRADES.md from the apworld's data tables."""
import re, sys, types
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
pkg = types.ModuleType("digseum"); pkg.__path__ = [str(ROOT / "digseum")]; sys.modules["digseum"] = pkg
from digseum.game_data import SHOP, DREAM, SITES
from digseum.names import ITEMS, FILLER
from digseum.economy import ECONOMY_IDS

LOGIC = {*ECONOMY_IDS, "Eye1", "BrinkOfReality"}
UNITS = ["", "K", "M", "B", "T"]
def gold(n):
    if n >= 1e15: return f"{n:.1e}".replace(".0e", "e").replace("e+", "e")
    i = 0
    while n >= 1000 and i < 4: n /= 1000; i += 1
    return f"{n:g}{UNITS[i]}"
def steps(vals, f=str):
    return f"{f(vals[0])} each" if len(vals) > 1 and len(set(vals)) == 1 else ", ".join(map(f, vals))
plus = lambda v, unit="": steps(v, lambda x: f"+{x}{unit}")
site = {s[0]: s[1] for s in SITES}
SHOP_FX = {"PickaxeStrength": "Pickaxe strength", "PickaxeArea": "Pickaxe area level", "Stamina": "Stamina per dig",
           "Marketing": "Visitors per minute"}
FX = {
 "PopularityMult1": lambda v: f"Visitor multiplier {plus(v)}", "PopularityMult2": lambda v: f"Visitor multiplier {plus(v)}",
 "BasePopularity1": lambda v: f"Visitors per minute {plus(v)}",
 "RelicPopularity1": lambda v: f"Visitors per minute for each relic you own {plus(v)}",
 **{f"RelicStartLevel{i}": (lambda v: f"Relic starting level {plus(v)}") for i in (1, 2, 3)},
 "RelicStartLevel4": lambda v: "Relic levels are kept on prestige",
 "RelicLevel1": lambda v: f"Levels gained per duplicate relic {plus(v)}", "RelicLevel2": lambda v: f"Levels gained per duplicate relic {plus(v)}",
 "KeepRelics": lambda v: "Relics are kept on prestige",
 "RelicValue1": lambda v: "Relic value +10% for every Dream Fragment ever gained",
 "RelicValue2": lambda v: f"Relic value {plus(v, '%')}",
 "RelicAscend1": lambda v: "x100 relic value for every 100 levels a relic has", "RelicAscend2": lambda v: "x10,000 relic value for every 1,000 levels a relic has",
 **{f"RelicsFrom{i}": (lambda v, n=SITES[i-1][1]: f"x{v[0]+1} value for relics from {n}") for i in range(1, 11)},
 "LocationStartLevel1": lambda v: f"Dig site starting level {plus(v)}", "LocationStartLevel2": lambda v: f"Dig site starting level {plus(v)}",
 "LocationStartLevel3": lambda v: "Dig site levels are kept on prestige",
 "LocationGoldMult1": lambda v: f"Relic value per dig site level {plus(v, '%')}",
 "LocationKeepUnlocked": lambda v: "Nothing: dig sites are already permanent", "KeepUpgrades": lambda v: "Nothing: shop upgrades are already permanent",
 "DreamFragChance1": lambda v: f"Dream Fragment chance {plus(v, '%')}",
 **{f"TotalDreamFrags{i}": (lambda v: f"Dream Fragments per dig site {plus(v)}") for i in range(1, 7)},
 "MultiDreamFrag": lambda v: "More than one Dream Fragment can appear in a dig",
 "DreamFragValue1": lambda v: f"Dream Fragment value {plus(v)}", "DreamFragValue2": lambda v: f"Dream Fragment value {plus(v)}",
 "Stamina1": lambda v: f"Stamina per dig {plus(v)}", "Stamina2": lambda v: f"Stamina per dig {plus(v)}",
 "PickStrength1": lambda v: f"Pickaxe strength {plus(v)}", "KeepGold1": lambda v: f"Keep {v[0]}% of your gold on prestige",
 "Eye1": lambda v: "Reveals the hidden dream tree upgrades",
 "Wish": lambda v: "Adds Wish to the shop: 1 Dream Fragment for +1 level on every relic you own",
 "Wish2": lambda v: f"Levels per Wish {plus(v)}", "GhostDigger1": lambda v: f"Extra random tiles dug per swing {plus(v)}",
 "BrinkOfReality": lambda v: "Opens the Brink of Reality",
}
GROUPS = [("Visitors", "PopularityMult1 PopularityMult2 BasePopularity1 RelicPopularity1"),
 ("Relics", "RelicStartLevel1 RelicStartLevel2 RelicStartLevel3 RelicStartLevel4 RelicLevel1 RelicLevel2 KeepRelics RelicValue1 RelicValue2 RelicAscend1 RelicAscend2"),
 ("Relics from one dig site", " ".join(f"RelicsFrom{i}" for i in range(1, 11))),
 ("Dig sites", "LocationStartLevel1 LocationStartLevel2 LocationStartLevel3 LocationGoldMult1 LocationKeepUnlocked"),
 ("Dream Fragments", "DreamFragChance1 MultiDreamFrag DreamFragValue1 DreamFragValue2 " + " ".join(f"TotalDreamFrags{i}" for i in range(1, 7))),
 ("Digging", "Stamina1 Stamina2 PickStrength1 GhostDigger1"),
 ("Special", "Eye1 Wish Wish2 KeepGold1 KeepUpgrades BrinkOfReality")]
dream = {d[0]: d for d in DREAM}
listed = [i for _, g in GROUPS for i in g.split()]
assert sorted(listed) == sorted(dream) and set(FX) == set(dream)

o = ["# Digseum upgrades", "",
 "Every upgrade in the randomizer. Buying a level in game sends that level's check. The effect comes from receiving the item, and is permanent.", "",
 "- **Item** is the name in the item pool. There is one copy per level.",
 "- **Checks** are named `Shop - <upgrade> <level>` and `Dream Tree - <upgrade> <level>`. Dream tree upgrades with one level have no number.",
 "- **Logic** marks items that can be required to reach other checks.",
 "- **\\*** marks dream tree upgrades that stay hidden until you receive Third Eye.", "",
 f"## Shop ({sum(len(s[2]) for s in SHOP)} levels)", "", "Bought with gold. Prices above 1T are lower than in the normal game.", "", "| Upgrade | Item | Levels | Effect per level | Logic |", "|---|---|---|---|---|"]
for i, n, c, v in SHOP: o.append(f"| {n} | {ITEMS['shop:'+i][0]} | {len(c)} | {SHOP_FX[i]} {'+2, then +7 at level 13' if i == 'Stamina' else plus(v)} | {'Yes' if i in LOGIC else ''} |")
o += ["", "### Gold cost per level", "", "| Level | " + " | ".join(s[1] for s in SHOP) + " |", "|---" * (len(SHOP) + 1) + "|"]
for l in range(max(len(s[2]) for s in SHOP)): o.append(f"| {l+1} | " + " | ".join(gold(s[2][l]) if l < len(s[2]) else "" for s in SHOP) + " |")
o += ["", f"## Dream tree ({sum(len(d[2]) for d in DREAM)} levels)", "", "Bought with Dream Fragments (DF) while prestiging."]
for g, ids in GROUPS:
    o += ["", f"### {g}", "", "| Upgrade | Item | Levels | Cost (DF) | Effect | Logic |", "|---|---|---|---|---|---|"]
    for i in ids.split():
        _, n, c, v, hid = dream[i]
        item = "Not in the pool" if i in ("LocationKeepUnlocked", "KeepUpgrades") else ITEMS["dream:" + i][0]
        o.append(f"| {n}{' \\*' if hid else ''} | {item} | {len(c)} | {steps(c)} | {FX[i](v)} | {'Yes' if i in LOGIC else ''} |")
o += ["", "## Dig site prices", "", "| Site | Fund | Each dig |", "|---|---|---|",
 *[f"| {s[1]} | {gold(s[2])} | {gold(s[3])} |" for s in SITES[1:13]], "",
 "## Other items", "", "| Item | Copies | Effect |", "|---|---|---|",
 "| Progressive Dig Site | 12 | Opens the next dig site, from Forest Of Secrets to Astral Plane |",
 "| Gold Pouch | Filler | 5 minutes of your current income (at least 100 gold, times your gold multiplier) |",
 "| Dream Fragment Bundle | Filler | 2 Dream Fragments, times your current Dream Fragment value |",
 "| Relic Polish | Filler | Every relic you own gains 3 times the levels a duplicate gives |", "",
 "## Notes", "",
 "- One-Time and Unchanged are still checks, but have no item because they would do nothing here.",
 "- The Where Am I? item is only in the pool with the Nightmare goal. Its dream tree check exists with the Nightmare and Dream Tree goals.",
 "- Astrology can't be bought until the Astral Plane is open.",
 "- The Astral Plane goal leaves out the checks for Stamina 13, Astrology and Where Am I?.", ""]
(ROOT / "UPGRADES.md").write_text("\n".join(o), encoding="utf-8", newline="\n")
