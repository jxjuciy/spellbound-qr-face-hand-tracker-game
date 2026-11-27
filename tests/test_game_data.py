import unittest

from game.config import SPELLS, QR_PAYLOADS, STAGES
from game.stages import StageDirector


class SpellboundDataTests(unittest.TestCase):
    def test_all_spells_have_qr_payloads(self):
        self.assertEqual(set(SPELLS), set(value for value in QR_PAYLOADS.values()))

    def test_three_stages_are_configured(self):
        self.assertEqual(len(STAGES), 3)
        self.assertEqual(
            [stage["name"] for stage in STAGES],
            ["The Forgotten Forest", "The Crystal Temple", "The Void Citadel"],
        )

    def test_stage_asset_references_match_asset_bank_names(self):
        available_enemies = {"hellfang_alpha", "crystal_warden", "void_guardian"}
        available_backgrounds = {"forgotten_forest", "crystal_temple", "void_citadel"}
        for stage in STAGES:
            self.assertIn(stage["enemy_asset"].removesuffix(".png"), available_enemies)
            self.assertIn(stage["boss_asset"].removesuffix(".png"), available_enemies)
            self.assertIn(stage["background"].removesuffix(".jpg"), available_backgrounds)

    def test_stage_progression_reaches_victory(self):
        director = StageDirector()
        director.start()

        self.assertEqual(director.stage_index, 0)
        self.assertEqual(director.next_encounter(), "BOSS")
        self.assertTrue(director.is_boss_encounter)

        self.assertEqual(director.next_encounter(), "NEXT_STAGE")
        self.assertEqual(director.stage_index, 1)
        self.assertFalse(director.is_boss_encounter)

        self.assertEqual(director.next_encounter(), "BOSS")
        self.assertEqual(director.next_encounter(), "NEXT_STAGE")
        self.assertEqual(director.stage_index, 2)

        self.assertEqual(director.next_encounter(), "BOSS")
        self.assertEqual(director.next_encounter(), "VICTORY")


if __name__ == "__main__":
    unittest.main()
