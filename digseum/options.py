from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Range, StartInventoryPool


class Goal(Choice):
    """What finishes your game.

    Nightmare: find the "Where Am I?" item, then dig up the Nightmare at the Brink of Reality (the real ending).
    Each dig there costs 1,000 Dream Fragments.
    Astral Plane: finish one excavation at the Astral Plane. Checks that would come after it are left out.
    Dream Tree: buy every level of every dream tree upgrade."""
    display_name = "Goal"
    option_nightmare = 0
    option_astral_plane = 1
    option_dream_tree = 2
    default = 0


class GoldMultiplier(Range):
    """Multiplies all gold income. 1 is the normal game speed. Logic ignores this, so higher is always easier."""
    display_name = "Gold Multiplier"
    range_start = 1
    range_end = 20
    default = 1


class DreamFragmentMultiplier(Range):
    """Multiplies the value of Dream Fragments you dig up. 1 is the normal game speed.
    Logic ignores this, so higher is always easier."""
    display_name = "Dream Fragment Multiplier"
    range_start = 1
    range_end = 20
    default = 1


class SiteLevelChecks(Range):
    """How many level checks each dig site has, one every 5 levels.
    0 turns them off, 2 means levels 5 and 10, 4 means levels 5, 10, 15 and 20.
    Only levels reached by digging count, not levels given by prestige upgrades alone."""
    display_name = "Dig Site Level Checks"
    range_start = 0
    range_end = 4
    default = 2


@dataclass
class DigseumOptions(PerGameCommonOptions):
    goal: Goal
    gold_multiplier: GoldMultiplier
    dream_fragment_multiplier: DreamFragmentMultiplier
    site_level_checks: SiteLevelChecks
    start_inventory_from_pool: StartInventoryPool
