"""Playable-polish: bosses, wave cadence, enemy tells, kiosk idle."""

from __future__ import annotations

import unittest
from unittest import mock

import pygame

from config import IDLE_QUIT_SECONDS
from core.input import InputState
from games.booth_blaster import (
    BOSS_CALLOUT_DURATION,
    CAMPAIGN_WAVES,
    Enemy,
    EnemyKind,
    BoothBlaster,
    Bolt,
    PILLOW_FLY_Y,
    TitleScene,
    WAVE_CLEAR_FLASH,
    _BOSS_KINDS,
    _PARENT_KINDS,
)


class PlayablePolishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass

    def _ready(self) -> BoothBlaster:
        game = BoothBlaster()
        game._assets_ready = True
        return game

    def test_pillow_does_not_gate_wave_clear(self) -> None:
        game = self._ready()
        game.enemies = [
            Enemy(kind=EnemyKind.PILLOW, x=200.0, y=PILLOW_FLY_Y, hp=1),
        ]
        game.wave.boss_pending = False
        game.wave.boss_active = False
        game.wave.clear_timer = 0.0
        game.won_wave_flash = 0.0
        game.game_over = False
        game.campaign_won = False
        game.wave.index = 1
        game.update(0.016, InputState())
        self.assertTrue(game.wave.boss_pending)
        self.assertGreater(game.won_wave_flash, 0.0)
        self.assertTrue(any(e.kind == EnemyKind.PILLOW for e in game.enemies))

    def test_player_steers_and_can_fire_during_callout(self) -> None:
        game = self._ready()
        game.enemies = [
            Enemy(kind=EnemyKind.PILLOW, x=200.0, y=PILLOW_FLY_Y, hp=1),
        ]
        game.wave.boss_pending = True
        game.won_wave_flash = 0.8
        game.barriers.clear()
        game.bolts.clear()
        x0 = game.player.x
        game.update(0.05, InputState(move_x=1.0, fire_pressed=True, fire_held=True))
        self.assertGreater(game.player.x, x0)
        self.assertTrue(any(b.friendly for b in game.bolts))
        self.assertGreater(game.won_wave_flash, 0.0)
        self.assertLess(game.won_wave_flash, 0.8)

    def test_callout_and_wave_clear_are_a_beat(self) -> None:
        self.assertLessEqual(BOSS_CALLOUT_DURATION, 1.1)
        self.assertGreaterEqual(BOSS_CALLOUT_DURATION, 0.35)
        self.assertLessEqual(WAVE_CLEAR_FLASH, 0.7)
        self.assertGreaterEqual(WAVE_CLEAR_FLASH, 0.25)

    def test_idle_ticks_during_initials(self) -> None:
        game = self._ready()
        game.game_over = True
        game._entering_score = True
        game.victory_timer = 0.0
        game.idle_timer = 0.0
        game.update(0.4, InputState())
        self.assertGreater(game.idle_timer, 0.3)
        self.assertFalse(game.exit_requested)
        self.assertTrue(game._entering_score)

    def test_idle_timeout_during_initials_skips_board(self) -> None:
        game = self._ready()
        game.game_over = True
        game._entering_score = True
        game.victory_timer = 0.0
        game.idle_timer = IDLE_QUIT_SECONDS - 0.02
        game._initials = ["B", "B", "B"]
        with mock.patch("games.booth_blaster.leaderboard.submit") as submit:
            nxt = game.update(0.05, InputState())
        self.assertIsNone(nxt)
        self.assertTrue(game.exit_requested)
        self.assertFalse(game._entering_score)
        submit.assert_not_called()

    def test_mecha_fires_only_after_armor_chips(self) -> None:
        game = self._ready()
        mecha = Enemy(kind=EnemyKind.MECHA, x=300.0, y=240.0, hp=5, armored=True)
        self.assertIsNone(game._shoot_rate_for(mecha))
        mecha.armored = False
        rate = game._shoot_rate_for(mecha)
        self.assertIsNotNone(rate)
        self.assertGreater(rate, 0.0)

    def test_ziptie_shot_is_net(self) -> None:
        game = self._ready()
        spec = game._enemy_bolt_spec(
            Enemy(kind=EnemyKind.ZIPTIE, x=200.0, y=400.0, hp=2)
        )
        self.assertEqual(spec.kind, "net")

    def test_glowstick_bolt_is_faster_than_adult(self) -> None:
        game = self._ready()
        glow = game._enemy_bolt_spec(
            Enemy(kind=EnemyKind.GLOWSTICK, x=200.0, y=300.0, hp=3)
        )
        adult = game._enemy_bolt_spec(
            Enemy(kind=EnemyKind.ADULT, x=200.0, y=300.0, hp=3)
        )
        self.assertGreater(abs(glow.vy), abs(adult.vy))

    def test_box_bolt_is_slower_than_adult(self) -> None:
        game = self._ready()
        box = game._enemy_bolt_spec(Enemy(kind=EnemyKind.BOX, x=200.0, y=500.0, hp=1))
        adult = game._enemy_bolt_spec(
            Enemy(kind=EnemyKind.ADULT, x=200.0, y=300.0, hp=3)
        )
        self.assertLess(abs(box.vy), abs(adult.vy))

    def test_teen_double_tap_followup(self) -> None:
        game = self._ready()
        teen = Enemy(kind=EnemyKind.TEEN, x=400.0, y=360.0, hp=2)
        game.enemies = [teen]
        game.bolts.clear()
        game._emit_enemy_shot(teen)
        self.assertEqual(len(game.bolts), 1)
        self.assertEqual(teen.volley_left, 1)
        teen.volley_timer = 0.0
        game._tick_enemy_volleys(0.2)
        self.assertEqual(len(game.bolts), 2)

    def test_selfie_only_fires_when_aligned(self) -> None:
        game = self._ready()
        game.player.x = 540.0
        aligned = Enemy(kind=EnemyKind.SELFIE, x=540.0, y=220.0, hp=3)
        wide = Enemy(kind=EnemyKind.SELFIE, x=120.0, y=220.0, hp=3)
        self.assertIsNotNone(game._shoot_rate_for(aligned))
        self.assertIsNone(game._shoot_rate_for(wide))

    def test_boss_max_hp_and_hit_flash(self) -> None:
        game = self._ready()
        game.wave.index = 1
        game._spawn_boss()
        boss = game.enemies[0]
        self.assertGreater(boss.max_hp, 1)
        self.assertEqual(boss.hp, boss.max_hp)
        self.assertEqual(boss.hit_flash, 0.0)
        game.bolts = [Bolt(boss.x, boss.y, -10.0, True, kind="paw")]
        game._resolve_collisions()
        self.assertGreater(boss.hit_flash, 0.0)
        self.assertEqual(boss.hp, boss.max_hp - 1)
        ratios = game._boss_hp_ratios()
        self.assertEqual(len(ratios), 1)
        self.assertAlmostEqual(ratios[0], boss.hp / boss.max_hp)

    def test_parents_hp_bar_counts_both(self) -> None:
        game = self._ready()
        game.wave.index = 4
        game._spawn_boss()
        ratios = game._boss_hp_ratios()
        self.assertEqual(len(ratios), 2)
        self.assertTrue(all(abs(r - 1.0) < 1e-6 for r in ratios))

    def test_parents_continue_into_overflow_formations(self) -> None:
        game = self._ready()
        game.wave.index = CAMPAIGN_WAVES
        game.wave.boss_active = True
        game.enemies.clear()
        game.won_wave_flash = 0.0
        game.victory_timer = 0.0
        game.campaign_won = False
        game.update(0.016, InputState())
        self.assertTrue(game.campaign_won)
        self.assertEqual(game.victory_timer, 0.0)
        self.assertFalse(game.game_over)
        self.assertEqual(game.wave.index, CAMPAIGN_WAVES + 1)
        for _ in range(40):
            game.update(0.05, InputState())
            formation = [e for e in game.enemies if not e.is_flyer and e.kind not in _BOSS_KINDS]
            if formation:
                break
        formation = [e for e in game.enemies if not e.is_flyer and e.kind not in _BOSS_KINDS]
        self.assertTrue(formation)
        self.assertFalse(game.wave.boss_active)
        self.assertFalse(any(e.kind in _PARENT_KINDS for e in game.enemies))

    def test_overflow_hud_drops_campaign_denominator(self) -> None:
        game = self._ready()
        game.wave.index = 1
        self.assertIn(f"/{CAMPAIGN_WAVES}", game._wave_hud_text())
        game.wave.index = 5
        label = game._wave_hud_text()
        self.assertIn("WAVE 5", label)
        self.assertNotIn(f"/{CAMPAIGN_WAVES}", label)

    def test_title_prompts_stale_when_pad_profile_changes(self) -> None:
        scene = TitleScene()
        scene._title_static = pygame.Surface((8, 8))
        scene._title_static_skin = scene._skin_index
        scene._title_pad_profile = "snes"
        with mock.patch("games.booth_blaster.primary_pad_profile", return_value="dualshock"):
            self.assertTrue(scene._title_cache_stale())
        with mock.patch("games.booth_blaster.primary_pad_profile", return_value="snes"):
            self.assertFalse(scene._title_cache_stale())


if __name__ == "__main__":
    unittest.main()
