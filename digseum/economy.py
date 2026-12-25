"""Estimates what a player can afford from the items they have received.

Digseum has no hard locks on most purchases: with infinite patience anything can be bought.
Logic therefore asks "is this affordable after a reasonable amount of play?". The formulas mirror the
game's own (Stats.gd / Relic.gd / DigScene.gd); the constants below are the assumed amount of play.
Everything here only ever grows with more items, which Archipelago's logic requires.
The yaml speed multipliers are deliberately ignored, so they always make a seed faster, never harder.
"""
from typing import NamedTuple

from .game_data import DREAM, PICKAXE_AREA, RELICS, SHOP, SITES

SAVING_MINUTES = 5  # minutes of income spent saving for one purchase
DUPLICATES = 10  # copies of each relic found per site (about 20 digs)
SITE_LEVEL = 10  # level reached at each site in those digs
NIGHTMARE_DIGS = 3  # attempts at the Brink of Reality
# Share of a site's tiles that one dig must be able to clear. In simulated digs, 0.65 finds about 70% of the relics,
# while 0.30 only finds about 25%.
MIN_COVERAGE = 0.65
NIGHTMARE_COVERAGE = 0.60  # lower, because logic allows several attempts
DIGS_PER_CYCLE = 8  # fragment hunting digs per site between prestiges
CYCLES = 3  # prestiges spent saving for one dream upgrade

SHOP_VALUES = {u[0]: u[3] for u in SHOP}
DREAM_VALUES = {u[0]: u[3] for u in DREAM}
RELICS_FROM = {SITES[i - 1][0]: f"RelicsFrom{i}" for i in range(1, 11)}

# Every upgrade id that the estimate reads. These must be progression items.
ECONOMY_IDS = (
    "PickaxeStrength", "PickaxeArea", "Stamina", "Marketing",
    "PopularityMult1", "PopularityMult2", "BasePopularity1", "RelicPopularity1",
    "RelicStartLevel1", "RelicStartLevel2", "RelicStartLevel3", "RelicLevel1", "RelicLevel2",
    "RelicValue1", "RelicValue2", "RelicAscend1", *RELICS_FROM.values(),
    "LocationGoldMult1", "DreamFragChance1", "TotalDreamFrags1", "TotalDreamFrags2", "TotalDreamFrags3",
    "TotalDreamFrags4", "TotalDreamFrags5", "TotalDreamFrags6", "MultiDreamFrag", "DreamFragValue1",
    "DreamFragValue2", "Stamina1", "Stamina2", "PickStrength1", "GhostDigger1",
)


class Estimate(NamedTuple):
    gold: float  # largest gold purchase in logic
    fragments: float  # largest fragment purchase in logic
    sites: frozenset[int]  # indices of sites that can be dug productively (13 = Brink of Reality)


def _damage(dirt: int, strength: int) -> float:
    return 1 / max(dirt - strength + 1, 1)


def coverage(site: int, energy: int, strength: int, area: int, ghosts: int) -> float:
    """Share of a site's tiles that a full stamina bar can clear."""
    dirt, stones, tiles = SITES[site][4:7]
    per_swing = (1 + ghosts) * _damage(dirt, strength)
    per_swing += sum(_damage(dirt, strength + reach - 3) for reach in PICKAXE_AREA[area - 1] if reach) * 0.7
    return energy * per_swing / (tiles + min(stones, tiles))


def estimate(counts: tuple[int, ...], site_items: int) -> Estimate:
    """counts lines up with ECONOMY_IDS."""
    owned = dict(zip(ECONOMY_IDS, counts))

    def total(upgrade: str) -> int:
        values = SHOP_VALUES.get(upgrade) or DREAM_VALUES[upgrade]
        return sum(values[:owned[upgrade]])

    energy = 10 + total("Stamina") + total("Stamina1") + total("Stamina2")
    strength = 1 + total("PickaxeStrength") + total("PickStrength1")
    area = 1 + total("PickaxeArea")
    ghosts = total("GhostDigger1")

    base_visitors = 2 + total("Marketing") + total("BasePopularity1")
    visitor_mult = 1 + total("PopularityMult1") + total("PopularityMult2")
    level = (total("RelicStartLevel1") + total("RelicStartLevel2") + total("RelicStartLevel3")
             + DUPLICATES * (1 + total("RelicLevel1") + total("RelicLevel2")) - 1)
    site_boost = 1 + SITE_LEVEL * (30 + total("LocationGoldMult1")) / 100
    value_mult = (1 + total("RelicValue2") / 100) * site_boost

    chance = min((30 + total("DreamFragChance1")) / 100, 1)
    extra_fragments = sum(total(f"TotalDreamFrags{i}") for i in range(1, 7))
    fragment_value = 1 + total("DreamFragValue1") + total("DreamFragValue2")

    sites = set()
    base_value = growth = fragments = 0.0
    relics = 0
    income = 0.0
    for index in range(min(site_items, 12) + 1):
        site_id, _, _, fee, _, _, tiles, site_fragments, relic_ids = SITES[index]
        # Sites come into logic strictly in order. The Mud Pit is free and always open, so it needs no upgrades.
        if index and (fee * 3 > income * SAVING_MINUTES
                      or coverage(index, energy, strength, area, ghosts) < MIN_COVERAGE):
            break
        sites.add(index)
        relics += len(relic_ids)
        site_mult = 1 + (total(RELICS_FROM[site_id]) if site_id in RELICS_FROM else 0)
        for relic_id in relic_ids:
            values = RELICS[relic_id][1]
            base_value += values[6] * site_mult
            growth += (values[6] - values[5]) * site_mult
        if index:
            if site_id == "AstralPlane":  # unlimited fragments, but only so many fit in the ground
                per_dig = tiles * 0.25 * chance if owned["MultiDreamFrag"] else chance
                fragments += DIGS_PER_CYCLE * per_dig * fragment_value
            else:
                available = site_fragments + extra_fragments
                per_dig = available * chance if owned["MultiDreamFrag"] else chance
                fragments += min(available, DIGS_PER_CYCLE * per_dig) * fragment_value
        fragment_boost = 1 + total("RelicValue1") / 100 * fragments * CYCLES
        visitors = (base_visitors + total("RelicPopularity1") * relics) * visitor_mult
        # Wishes and Godlike Relics can raise this enormously, but logic never expects a player to rely on them.
        relic_value = base_value + growth * (level - 6)
        if level >= 99:
            relic_value *= (1 + total("RelicAscend1")) * ((level + 1) // 100)
        income = max(income, relic_value * value_mult * fragment_boost * visitors)
    if (fragments * CYCLES >= SITES[13][3] * NIGHTMARE_DIGS
            and coverage(13, energy, strength, area, ghosts) >= NIGHTMARE_COVERAGE):
        sites.add(13)
    return Estimate(income * SAVING_MINUTES, fragments * CYCLES, frozenset(sites))
