"""《霓虹赌局》核心逻辑与渲染冒烟测试。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game.app import NeonGambleApp
from game.data import PokerCard, evaluate_poker_hand
from game.state import GameState


class TestNeonGambleCore(unittest.TestCase):
    def test_poker_hand_evaluation(self) -> None:
        royal = [
            PokerCard(10, "S"),
            PokerCard(11, "S"),
            PokerCard(12, "S"),
            PokerCard(13, "S"),
            PokerCard(14, "S"),
        ]
        hkey, scoring = evaluate_poker_hand(royal)
        self.assertEqual(hkey, "royal_flush")
        self.assertEqual(len(scoring), 5)

        full_house = [
            PokerCard(9, "S"),
            PokerCard(9, "H"),
            PokerCard(9, "D"),
            PokerCard(4, "C"),
            PokerCard(4, "S"),
        ]
        hkey, _ = evaluate_poker_hand(full_house)
        self.assertEqual(hkey, "full_house")

        wheel = [
            PokerCard(14, "S"),
            PokerCard(2, "H"),
            PokerCard(3, "D"),
            PokerCard(4, "C"),
            PokerCard(5, "S"),
        ]
        hkey, _ = evaluate_poker_hand(wheel)
        self.assertEqual(hkey, "straight")

    def test_full_turn_loop_and_shop(self) -> None:
        state = GameState(seed=42)
        state.reset_run()
        self.assertEqual(state.screen, "play")
        self.assertEqual(state.phase, "slot_ready")

        # 阶段 1：老虎机
        events = state.spin_slot()
        self.assertGreater(len(events), 0)
        self.assertGreater(state.slot_chips, 0)
        self.assertEqual(state.phase, "poker")
        self.assertEqual(len(state.hand), 7)

        # 阶段 2：扑克出牌
        state.toggle_select_card(0)
        state.toggle_select_card(1)
        res = state.play_selected_hand()
        self.assertTrue(res["ok"])
        self.assertGreater(state.pending_pot, 0)
        self.assertEqual(state.phase, "roulette_choice")

        # 阶段 3：轮盘（测试庄家克星反杀爆仓扇区）
        state.relics.append("dealer_buster")
        before_pot = state.pending_pot
        outcome = state.apply_roulette_outcome(5)  # 索引 5 是爆仓格
        self.assertFalse(outcome["busted"])
        self.assertGreater(state.pending_pot, before_pot)

        # 直接给高分触发过关进入黑市商店
        state.pending_pot = 5000
        bank_res = state.bank_pending_pot()
        self.assertEqual(bank_res["status"], "shop")
        self.assertEqual(state.screen, "shop")
        self.assertEqual(len(state.shop_offers), 9)

        # 商店购买测试
        state.cash = 200
        ok, _ = state.buy_offer(0)
        self.assertTrue(ok)
        self.assertTrue(state.shop_offers[0].sold)

    def test_headless_render_all_screens(self) -> None:
        app = NeonGambleApp(headless=True)
        # 标题页
        app.render_frame()
        # 主赌桌
        app.state.reset_run()
        app.state.spin_slot()
        app.state.toggle_select_card(0)
        app.state.toggle_select_card(1)
        app.render_frame()
        # 商店页
        app.state.open_shop()
        app.render_frame()
        # 帮助页
        app.show_help = True
        app.render_frame()
        # 胜利页
        app.show_help = False
        app.state.screen = "victory"
        app.render_frame()


if __name__ == "__main__":
    unittest.main()
