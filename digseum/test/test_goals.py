from . import DigseumTestBase


class TestNightmare(DigseumTestBase):
    options = {"goal": "nightmare"}


class TestAstral(DigseumTestBase):
    options = {"goal": "astral_plane", "site_level_checks": 0}


class TestDreamTree(DigseumTestBase):
    options = {"goal": "dream_tree", "site_level_checks": 4}
