"""《霓虹赌局 2.0》核心测试：物理滚轴、微调锁轴、滚轴改装、吞噬进化、自动战斗与全界面渲染。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game.app import NeonGambleApp
from game.slot_engine import ReelSlot
from game.state import GameState


class TestCyberSlotbound(unittest.TestCase):
    def test_physical_reels_nudge_hold_and_paylines(self) -> None:
        state = GameState(seed=7)
        state.reset_run()
        # 手动把三条滚轴的中行布成三连 777 验证物理窗口与 JACKPOT 结算
        for col in range(3):
            state.slot.reels[col] = [ReelSlot("gold"), ReelSlot("seven", mod="x2"), ReelSlot("gunner"), ReelSlot("blade")]
            state.slot.stops[col] = 1

        res = state.slot.evaluate_grid(set(), is_nudge=False)
        self.assertTrue(res.is_jackpot)
        self.assertGreaterEqual(len(res.paylines), 1)
        self.assertGreaterEqual(res.gold_gain, 100)

        # 验证手拨微调确实物理移动 1 格
        before_stop = state.slot.stops[1]
        nudge_res = state.slot.nudge(1, +1, set())
        self.assertIsNotNone(nudge_res)
        self.assertEqual(state.slot.stops[1], (before_stop + 1) % 4)

        # 验证锁轴生效
        self.assertTrue(state.slot.toggle_hold(0))
        locked_stop = state.slot.stops[0]
        state.slot.spin(set())
        self.assertEqual(state.slot.stops[0], locked_stop)

    def test_workshop_modify_reels(self) -> None:
        state = GameState(seed=11)
        state.reset_run()
        state.gold = 300
        init_len = len(state.slot.reels[1])
        ok, _ = state.workshop_buy_symbol(0)
        self.assertTrue(ok)
        self.assertEqual(len(state.slot.reels[1]), init_len + 1)

        ok_mod, _ = state.workshop_apply_mod("x2")
        self.assertTrue(ok_mod)
        self.assertEqual(state.slot.reels[1][0].mod, "x2")

        ok_rm, _ = state.workshop_remove_selected_slot()
        self.assertTrue(ok_rm)
        self.assertEqual(len(state.slot.reels[1]), init_len)

    def test_absorb_trait_inheritance_and_branch_evolution(self) -> None:
        state = GameState(seed=99)
        state.reset_run()
        # 开局自带 1 名枪手，将其吞噬大量黑客与刀客触发跨职业词条继承和 Lv.3 进化
        gunner = state.battle.heroes[0]
        for _ in range(5):
            state.battle.recruit_or_absorb("hacker", weight=1, cores=set())
        # 把焦点切回枪手并喂养刀客（满编后或重复时喂养焦点）
        state.battle.selected_hero_slot = gunner.slot_idx
        for _ in range(6):
            state.battle.recruit_or_absorb("gunner", weight=2, cores=set())
        self.assertGreaterEqual(gunner.level, 3)
        self.assertIn(gunner.slot_idx, state.battle.pending_evolution_slots)

        ok, evo_name = state.pick_evolution(1)  # 量子狙击手
        self.assertTrue(ok)
        self.assertEqual(evo_name, "量子狙击手")
        self.assertEqual(gunner.special, "rail_pierce")

    def test_battle_simulation_and_all_screens_render(self) -> None:
        app = NeonGambleApp(headless=True)
        app.render_frame()  # title

        app.state.reset_run()
        app.state.execute_spin()
        app.state.start_current_wave()
        for _ in range(90):
            app.update(1 / 60)
        app.render_frame()  # live battle

        app.state.modal = "workshop"
        app.render_frame()  # workshop

        app.state.on_wave_cleared()
        app.render_frame()  # core pick


if __name__ == "__main__":
    unittest.main()
