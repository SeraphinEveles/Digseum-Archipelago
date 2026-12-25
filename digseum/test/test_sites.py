from . import DigseumTestBase


class TestSiteLogic(DigseumTestBase):
    """Dig sites come into logic in order, and only with enough digging power."""

    def sites(self) -> list[int]:
        return sorted(self.world.estimate(self.multiworld.state).sites)

    def collect_all_but_digging(self) -> None:
        digging = {"Progressive Pickaxe Strength", "Progressive Pickaxe Area", "Progressive Stamina", "Resilience",
                   "Progressive Unyielding", "Progressive Spirit Pickaxe", "Progressive Ghost Digger"}
        self.collect_all_but(digging)

    def test_no_site_is_skipped(self) -> None:
        self.collect_all_but_digging()
        for item in self.get_items_by_name(("Progressive Pickaxe Strength", "Progressive Pickaxe Area",
                                            "Progressive Stamina", "Progressive Ghost Digger")):
            self.collect(item)
            sites = [site for site in self.sites() if site < 13]
            self.assertEqual(sites, list(range(len(sites))))

    def test_weak_pickaxe_is_not_enough_for_the_pyramids(self) -> None:
        self.collect_all_but_digging()
        self.collect(self.get_items_by_name("Progressive Pickaxe Area")[:4])
        self.collect(self.get_items_by_name("Progressive Pickaxe Strength")[:1])
        self.collect(self.get_items_by_name("Progressive Ghost Digger")[:1])
        self.collect(self.get_items_by_name("Progressive Stamina")[:4])
        self.assertFalse(self.can_reach_location("Lost Pyramids - Pharaoh Mask Relic"))
