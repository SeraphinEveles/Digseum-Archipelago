import heapq
from collections.abc import Callable, Mapping
from typing import Any

from BaseClasses import CollectionState, Item, ItemClassification, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .economy import ECONOMY_IDS, Estimate, estimate
from .game_data import DREAM, SHOP, SITES, TREE_LINKS
from .names import (FILLER, GAME, ITEM_NAME_TO_ID, ITEMS, LOCATION_NAME_TO_ID, LOCATIONS, MILESTONE_STEP, SITE_ITEM)
from .options import DigseumOptions, Goal

PRESTIGE_COST = 1_000_000
ECONOMY_NAMES = tuple(ITEMS[f"{'shop' if any(i == u[0] for u in SHOP) else 'dream'}:{i}"][0] for i in ECONOMY_IDS)
THIRD_EYE = ITEMS["dream:Eye1"][0]
WHERE_AM_I = ITEMS["dream:BrinkOfReality"][0]
PROGRESSION = {*ECONOMY_NAMES, THIRD_EYE, WHERE_AM_I, SITE_ITEM}
# Sites and shop levels are permanent in this randomizer, so these two upgrades would do nothing.
NO_EFFECT = {"LocationKeepUnlocked", "KeepUpgrades"}


def _tree_path_costs(include_hidden: bool) -> dict[str, int]:
    """Cheapest total fragment cost to be able to buy level 1 of each node, excluding the node itself."""
    nodes = {u[0]: u for u in DREAM}
    links: dict[str, list[str]] = {node: [] for node in nodes}
    for a, b in TREE_LINKS:
        links[a].append(b)
        links[b].append(a)
    best: dict[str, int] = {}
    queue = [(0, "PopularityMult1")]
    while queue:
        cost, node = heapq.heappop(queue)
        if node in best or (nodes[node][4] and not include_hidden):
            continue
        best[node] = cost
        for other in links[node]:
            heapq.heappush(queue, (cost + nodes[node][2][0], other))
    return best


OPEN_PATHS = _tree_path_costs(False)
ALL_PATHS = _tree_path_costs(True)


class DigseumItem(Item):
    game = GAME


class DigseumLocation(Location):
    game = GAME


class DigseumWebWorld(WebWorld):
    theme = "dirt"
    tutorials = [Tutorial("Multiworld Setup Guide", "How to set up Digseum for Archipelago.", "English",
                          "setup_en.md", "setup/en", ["SeraphinEveles"])]


class DigseumWorld(World):
    """Digseum is an incremental game about digging up relics, filling a museum with them, and spending
    Dream Fragments on a tree of permanent upgrades."""
    game = GAME
    web = DigseumWebWorld()
    options_dataclass = DigseumOptions
    options: DigseumOptions
    item_name_to_id = ITEM_NAME_TO_ID
    location_name_to_id = LOCATION_NAME_TO_ID
    item_name_groups = {
        "Shop Upgrades": {name for key, (name, _) in ITEMS.items() if key.startswith("shop:")},
        "Dream Upgrades": {name for key, (name, _) in ITEMS.items() if key.startswith("dream:")},
    }
    location_name_groups = {
        group: {name for key, (name, _) in LOCATIONS.items() if key.startswith(prefix)}
        for group, prefix in (("Shop", "shop:"), ("Dream Tree", "dream:"), ("Relics", "relic:"),
                              ("Site Funding", "fund:"), ("Site Levels", "level:"))
    }

    _estimates: dict[tuple[int, ...], Estimate]

    def generate_early(self) -> None:
        self._estimates = {}

    # Logic -----------------------------------------------------------------------------------------------------

    def estimate(self, state: CollectionState) -> Estimate:
        items = state.prog_items[self.player]
        key = tuple(items[name] for name in ECONOMY_NAMES) + (items[SITE_ITEM],)
        result = self._estimates.get(key)
        if result is None:
            limits = (len(self._values(i)) for i in ECONOMY_IDS)
            counts = tuple(min(count, limit) for count, limit in zip(key, limits))
            result = self._estimates[key] = estimate(counts, key[-1])
        return result

    @staticmethod
    def _values(upgrade: str) -> list[int]:
        return next(u[3] for u in (*SHOP, *DREAM) if u[0] == upgrade)

    def _gold_rule(self, cost: float) -> Callable[[CollectionState], bool]:
        return lambda state: self.estimate(state).gold >= cost

    def _site_rule(self, site: int) -> Callable[[CollectionState], bool]:
        return lambda state: site in self.estimate(state).sites

    def _dream_rule(self, upgrade: str, level: int) -> Callable[[CollectionState], bool]:
        own = sum(next(u[2] for u in DREAM if u[0] == upgrade)[:level])
        hidden_cost = ALL_PATHS[upgrade] + own
        open_cost = OPEN_PATHS[upgrade] + own if upgrade in OPEN_PATHS else None

        def rule(state: CollectionState) -> bool:
            if upgrade == "DreamFragValue2" and not state.has(SITE_ITEM, self.player, 12):
                return False
            result = self.estimate(state)
            if result.gold < PRESTIGE_COST:
                return False
            if open_cost is not None and result.fragments >= open_cost:
                return True
            return result.fragments >= hidden_cost and state.has(THIRD_EYE, self.player)

        return rule

    # Generation ------------------------------------------------------------------------------------------------

    def _location_rules(self) -> dict[str, Callable[[CollectionState], bool]]:
        """Every location in this seed, by key, with its access rule."""
        before_astral = self.options.goal == Goal.option_astral_plane
        rules: dict[str, Callable[[CollectionState], bool]] = {}
        for upgrade, _, costs, _ in SHOP:
            for level, cost in enumerate(costs, 1):
                if not (before_astral and cost > SITES[12][2]):
                    rules[f"shop:{upgrade}:{level}"] = self._gold_rule(cost)
        for upgrade, _, costs, _, _ in DREAM:
            if before_astral and upgrade in ("DreamFragValue2", "BrinkOfReality"):
                continue
            for level in range(1, len(costs) + 1):
                rules[f"dream:{upgrade}:{level}"] = self._dream_rule(upgrade, level)
        for index, site in enumerate(SITES[:13]):
            if index:
                rules[f"fund:{site[0]}"] = self._gold_rule(site[2])
            if before_astral and index == 12:
                continue
            for relic in site[8]:
                rules[f"relic:{relic}"] = self._site_rule(index)
            for milestone in range(1, self.options.site_level_checks + 1):
                rules[f"level:{site[0]}:{milestone * MILESTONE_STEP}"] = self._site_rule(index)
        return rules

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        rules = self._location_rules()
        for key, rule in rules.items():
            name, address = LOCATIONS[key]
            location = DigseumLocation(self.player, name, address, menu)
            location.access_rule = rule
            menu.locations.append(location)

        goal = DigseumLocation(self.player, "Goal", None, menu)
        if self.options.goal == Goal.option_nightmare:
            goal.access_rule = lambda state: (state.has(WHERE_AM_I, self.player)
                                              and 13 in self.estimate(state).sites)
        elif self.options.goal == Goal.option_astral_plane:
            goal.access_rule = self._site_rule(12)
        else:
            tree = [rule for key, rule in rules.items() if key.startswith("dream:")]
            goal.access_rule = lambda state: all(rule(state) for rule in tree)
        goal.place_locked_item(DigseumItem("Victory", ItemClassification.progression, None, self.player))
        menu.locations.append(goal)
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def create_item(self, name: str) -> DigseumItem:
        if name in PROGRESSION:
            classification = ItemClassification.progression
        elif name in FILLER:
            classification = ItemClassification.filler
        else:
            classification = ItemClassification.useful
        return DigseumItem(name, classification, self.item_name_to_id[name], self.player)

    def create_items(self) -> None:
        pool = [SITE_ITEM] * 12
        for upgrade, _, costs, _ in SHOP:
            pool += [ITEMS[f"shop:{upgrade}"][0]] * len(costs)
        for upgrade, _, costs, _, _ in DREAM:
            if (upgrade in NO_EFFECT
                    or (upgrade == "BrinkOfReality" and self.options.goal != Goal.option_nightmare)):
                continue
            pool += [ITEMS[f"dream:{upgrade}"][0]] * len(costs)
        items = [self.create_item(name) for name in pool]
        while len(items) < len(self.multiworld.get_unfilled_locations(self.player)):
            items.append(self.create_filler())
        self.multiworld.itempool += items

    def get_filler_item_name(self) -> str:
        return self.random.choices(list(FILLER), list(FILLER.values()))[0]

    def fill_slot_data(self) -> Mapping[str, Any]:
        return {
            "format": 2,  # 2 = balanced late game prices
            **self.options.as_dict("goal", "gold_multiplier", "dream_fragment_multiplier", "site_level_checks"),
        }
