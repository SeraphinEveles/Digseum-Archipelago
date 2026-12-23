"""Item and location names and IDs, shared by the generator and the in-game mod."""
from .game_data import DREAM, RELICS, SHOP, SITES

GAME = "Digseum"
BASE_ID = 3361470000  # Steam app id, with room below it
MAX_SITE_MILESTONES = 4
MILESTONE_STEP = 5
SITE_ITEM = "Progressive Dig Site"
FILLER = {"Gold Pouch": 50, "Dream Fragment Bundle": 35, "Relic Polish": 15}

# key -> (name, id). Keys are what the mod uses, e.g. "shop:Marketing:3".
LOCATIONS: dict[str, tuple[str, int]] = {}
ITEMS: dict[str, tuple[str, int]] = {}


def _location(key: str, name: str, offset: int) -> None:
    LOCATIONS[key] = (name, BASE_ID + offset)


for i, (upgrade, name, costs, _) in enumerate(SHOP):
    for level in range(1, len(costs) + 1):
        _location(f"shop:{upgrade}:{level}", f"Shop - {name} {level}", i * 50 + level)
for i, (upgrade, name, costs, _, _) in enumerate(DREAM):
    for level in range(1, len(costs) + 1):
        _location(f"dream:{upgrade}:{level}", f"Dream Tree - {name}" + (f" {level}" if len(costs) > 1 else ""),
                  1000 + i * 50 + level)
_RELIC_SITES = {relic: site[1] for site in SITES for relic in site[8]}
for i, (relic, (name, _)) in enumerate(RELICS.items()):
    if relic != "Nightmare":
        _location(f"relic:{relic}", f"{_RELIC_SITES[relic]} - {name} Relic", 5000 + i)
for i, site in enumerate(SITES[:13]):
    if i:
        _location(f"fund:{site[0]}", f"Fund - {site[1]}", 6000 + i)
    for milestone in range(1, MAX_SITE_MILESTONES + 1):
        _location(f"level:{site[0]}:{milestone * MILESTONE_STEP}",
                  f"{site[1]} - Level {milestone * MILESTONE_STEP}", 7000 + i * 50 + milestone)

for i, (upgrade, name, _, _) in enumerate(SHOP):
    ITEMS[f"shop:{upgrade}"] = (f"Progressive {name}", BASE_ID + 1 + i)
for i, (upgrade, name, costs, _, _) in enumerate(DREAM):
    ITEMS[f"dream:{upgrade}"] = (f"Progressive {name}" if len(costs) > 1 else name, BASE_ID + 100 + i)
ITEMS["site"] = (SITE_ITEM, BASE_ID + 50)
for i, name in enumerate(FILLER):
    ITEMS[f"filler:{name}"] = (name, BASE_ID + 60 + i)

ITEM_NAME_TO_ID = {name: id_ for name, id_ in ITEMS.values()}
LOCATION_NAME_TO_ID = {name: id_ for name, id_ in LOCATIONS.values()}
assert len(ITEM_NAME_TO_ID) == len(ITEMS) and len(LOCATION_NAME_TO_ID) == len(LOCATIONS)
assert len(set(LOCATION_NAME_TO_ID.values())) == len(LOCATIONS)
