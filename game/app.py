"""《霓虹赌局》主应用循环、动画节拍器与输入事件控制。"""

from __future__ import annotations

import math
import random
import pygame

from .audio import SoundEngine
from .constants import (
    FPS,
    GAME_TITLE,
    LOGICAL_H,
    LOGICAL_W,
    NEON_CYAN,
    NEON_GOLD,
    NEON_LIME,
    NEON_PINK,
    NEON_RED,
    WINDOW_H,
    WINDOW_W,
    format_num,
)
from .data import ROULETTE_SECTORS, SYMBOL_DEFS
from .renderer import GameRenderer, UILayout
from .state import GameState
from .vfx import VFXManager


class NeonGambleApp:
    """整合状态机、像素渲染、粒子特效与音效的主程序。"""

    def __init__(self, headless: bool = False) -> None:
        pygame.init()
        self.headless = headless
        self.fullscreen = False
        if headless:
            self.window = pygame.Surface((WINDOW_W, WINDOW_H))
        else:
            self.window = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)
            pygame.display.set_caption(GAME_TITLE)

        self.canvas = pygame.Surface((LOGICAL_W, LOGICAL_H))
        self.clock = pygame.time.Clock()
        self.running = True
        self.show_help = False

        self.sound = SoundEngine()
        self.vfx = VFXManager()
        self.state = GameState()
        self.layout = UILayout()
        self.renderer = GameRenderer(self.layout)

        # 动画状态字典
        self.anim: dict = {
            "time": 0.0,
            "spin_timer": 0.0,
            "slot_stopped_cols": 5,
            "spin_grid": [["chip"] * 5 for _ in range(3)],
            "event_queue": [],
            "event_timer": 0.0,
            "event_combo": 0,
            "highlight_cell": None,
            "wheel_angle": 0.0,
            "wheel_spinning": False,
            "wheel_timer": 0.0,
            "wheel_duration": 1.6,
            "wheel_start_angle": 0.0,
            "wheel_end_angle": 0.0,
            "wheel_last_sector": 0,
            "wheel_target_idx": 0,
        }

    def _window_to_logical(self, pos: tuple[int, int]) -> tuple[int, int]:
        w, h = self.window.get_size()
        if w <= 0 or h <= 0:
            return (0, 0)
        return (int(pos[0] * LOGICAL_W / w), int(pos[1] * LOGICAL_H / h))

    def toggle_fullscreen(self) -> None:
        if self.headless:
            return
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)

    def start_slot_spin(self) -> None:
        if self.state.screen != "play" or self.state.phase != "slot_ready":
            return
        self.sound.play("click")
        self.state.phase = "slot_spinning"
        self.anim["spin_timer"] = 0.0
        self.anim["slot_stopped_cols"] = 0
        self.anim["highlight_cell"] = None
        self.state.status_banner = "赛博滚轴高速旋转中..."

    def _finish_slot_spin(self) -> None:
        events = self.state.spin_slot()
        # 挑选最有亮点的事件做逐格闪光播放，保持节奏爽快不拖沓
        interesting = [ev for ev in events if ev.is_jackpot or ev.chips >= 20 or ev.mult > 0]
        if len(interesting) < 5:
            interesting = events[:8]
        self.anim["event_queue"] = interesting[:10]
        self.anim["event_timer"] = 0.02
        self.anim["event_combo"] = 0

        if self.state.slot_sevens_count >= 3:
            self.sound.play("jackpot")
            self.vfx.add_shake(7.0, 0.35)
            self.vfx.add_flash(NEON_GOLD, 0.22)
            self.vfx.spawn_coins(300, 115, 42)
            self.vfx.spawn_text(300, 100, "777 JACKPOT!!", NEON_GOLD, size=18, life=1.2)
        else:
            self.vfx.spawn_coins(300, 120, 14)

    def trigger_play_hand(self) -> None:
        if self.state.screen != "play" or self.state.phase != "poker":
            return
        res = self.state.play_selected_hand()
        if not res.get("ok"):
            return

        pot = res["pot"]
        if res.get("crit") or pot >= 2000:
            self.sound.play("jackpot")
            self.vfx.add_shake(6.0, 0.30)
            self.vfx.add_flash(NEON_PINK if res.get("crit") else NEON_GOLD, 0.20)
            self.vfx.spawn_coins(300, 230, 36)
        else:
            self.sound.play("score_hit")
            self.vfx.add_shake(3.0, 0.16)
            self.vfx.spawn_coins(300, 240, 18)

        lbl = f"{res['hand_name']}! +{format_num(pot)}"
        if res.get("crit"):
            lbl = f"神经暴击! +{format_num(pot)}"
        self.vfx.spawn_text(300, 224, lbl, NEON_GOLD, size=15, life=1.1)

        if res.get("cash_gain", 0) > 0:
            self.vfx.spawn_text(360, 206, f"+${res['cash_gain']}", NEON_LIME, size=12)

    def start_roulette_spin(self) -> None:
        if self.state.screen != "play" or self.state.phase != "roulette_choice" or self.state.pending_pot <= 0:
            return
        self.sound.play("click")
        outcome = self.state.roll_roulette_outcome()
        target_idx = outcome["index"]
        self.state.phase = "roulette_spinning"

        n = len(ROULETTE_SECTORS)
        step = math.tau / n
        # 指针在正上方(-pi/2)，扇区 i 的中心在 wheel_angle + (i + 0.5)*step - pi/2
        # 因此当 wheel_angle ≡ -(target_idx + 0.5)*step (mod 2pi) 时指针正好指向扇区 target_idx 中心
        cur = self.anim["wheel_angle"]
        desired_mod = (-(target_idx + 0.5) * step) % math.tau
        jitter = random.uniform(-step * 0.28, step * 0.28)
        extra_spins = random.randint(4, 6) * math.tau
        delta = ((desired_mod - (cur % math.tau)) % math.tau) + extra_spins + jitter

        self.anim["wheel_spinning"] = True
        self.anim["wheel_timer"] = 0.0
        self.anim["wheel_duration"] = 1.65
        self.anim["wheel_start_angle"] = cur
        self.anim["wheel_end_angle"] = cur + delta
        self.anim["wheel_target_idx"] = target_idx
        self.anim["wheel_last_sector"] = int((cur / step)) % n
        self.state.status_banner = "霓虹轮盘飞转中！祈祷别停在红格..."

    def _finish_roulette_spin(self) -> None:
        self.anim["wheel_spinning"] = False
        idx = self.anim["wheel_target_idx"]
        res = self.state.apply_roulette_outcome(idx)
        cx, cy = self.layout.wheel_center

        if res["busted"]:
            self.sound.play("bust")
            self.vfx.add_shake(8.0, 0.35)
            self.vfx.add_flash(NEON_RED, 0.25)
            self.vfx.spawn_burst(cx, cy, NEON_RED, count=28, speed=150)
            self.vfx.spawn_text(cx, cy, "爆仓归零!", NEON_RED, size=15, life=1.1)
            # 爆仓后自动结束本回合（入账 0）
            self.state.bank_pending_pot()
        else:
            if res["mult"] >= 3.0:
                self.sound.play("jackpot")
                self.vfx.add_shake(7.0, 0.30)
                self.vfx.add_flash(NEON_GOLD, 0.22)
                self.vfx.spawn_coins(cx, cy, 40)
            else:
                self.sound.play("score_hit")
                self.vfx.add_shake(3.0, 0.15)
                self.vfx.spawn_coins(cx, cy, 18)
            self.vfx.spawn_text(cx, cy - 10, f"{res['title']}!", NEON_GOLD, size=14, life=1.1)
            self.state.phase = "roulette_choice"
            self.state.status_banner = "豪赌成功！点击直接入账，或继续连赌冲击极限！"

    def trigger_bank_pot(self) -> None:
        if self.state.screen != "play" or self.state.phase != "roulette_choice":
            return
        gained = self.state.pending_pot
        res = self.state.bank_pending_pot()
        self.vfx.spawn_coins(140, 24, 22)
        if gained > 0:
            self.vfx.spawn_text(140, 44, f"+{format_num(gained)} 入账!", NEON_LIME, size=13)
        if res["status"] in ("shop", "victory"):
            self.sound.play("win")
            self.vfx.add_flash(NEON_LIME, 0.22)
        elif res["status"] == "gameover":
            self.sound.play("bust")
        else:
            self.sound.play("buy")

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.show_help:
            self.show_help = False
            self.sound.play("click")
            return

        if self.state.screen == "title":
            if self.layout.btn_start.collidepoint(pos):
                self.sound.play("win")
                self.state.reset_run()
            return

        if self.state.screen == "play":
            if self.layout.btn_help.collidepoint(pos):
                self.show_help = not self.show_help
                self.sound.play("click")
                return
            if self.layout.btn_crt.collidepoint(pos):
                self.vfx.crt_enabled = not self.vfx.crt_enabled
                self.sound.play("click")
                return
            if self.layout.btn_mute.collidepoint(pos):
                self.sound.toggle_mute()
                return

            if self.state.phase == "slot_ready":
                if self.layout.btn_play_or_spin.collidepoint(pos) or self.layout.slot_panel.collidepoint(pos):
                    self.start_slot_spin()
                    return

            if self.state.phase == "poker":
                card_rects = self.layout.get_card_rects(len(self.state.hand), self.state.selected_indices)
                for idx, rect in enumerate(card_rects):
                    if rect.collidepoint(pos):
                        if self.state.toggle_select_card(idx):
                            self.sound.play("card_select")
                        return
                if self.layout.btn_sort_rank.collidepoint(pos):
                    self.state.sort_hand_by_rank()
                    self.sound.play("click")
                    return
                if self.layout.btn_sort_suit.collidepoint(pos):
                    self.state.sort_hand_by_suit()
                    self.sound.play("click")
                    return
                if self.layout.btn_discard.collidepoint(pos):
                    if self.state.discard_selected():
                        self.sound.play("discard")
                    return
                if self.layout.btn_play_or_spin.collidepoint(pos):
                    self.trigger_play_hand()
                    return

            if self.state.phase == "roulette_choice":
                if self.layout.btn_bank.collidepoint(pos):
                    self.trigger_bank_pot()
                    return
                if self.layout.btn_gamble.collidepoint(pos):
                    self.start_roulette_spin()
                    return
            return

        if self.state.screen == "shop":
            for i, rect in enumerate(self.layout.shop_offer_rects):
                if rect.collidepoint(pos):
                    ok, msg = self.state.buy_offer(i)
                    self.state.status_banner = msg
                    if ok:
                        self.sound.play("buy")
                        self.vfx.spawn_burst(rect.centerx, rect.centery, NEON_GOLD, count=18)
                        self.vfx.spawn_text(rect.centerx, rect.y + 10, "购入成功!", NEON_LIME, size=11)
                    else:
                        self.sound.play("discard")
                        self.vfx.spawn_text(rect.centerx, rect.y + 10, msg, NEON_RED, size=10)
                    return

            if self.layout.btn_reroll.collidepoint(pos):
                ok, msg = self.state.reroll_shop()
                self.state.status_banner = msg
                self.sound.play("click" if ok else "discard")
                return

            if self.layout.btn_next_ante.collidepoint(pos):
                self.sound.play("win")
                self.state.leave_shop_next_ante()
                return
            return

        if self.state.screen in ("victory", "gameover"):
            if self.layout.btn_restart.collidepoint(pos):
                self.sound.play("win")
                self.state.reset_run()
                return
            if self.state.screen == "victory" and self.layout.btn_endless.collidepoint(pos):
                self.sound.play("jackpot")
                self.state.continue_endless()
                return

    def handle_key(self, key: int) -> None:
        if key == pygame.K_F11:
            self.toggle_fullscreen()
            return
        if key == pygame.K_h:
            self.show_help = not self.show_help
            self.sound.play("click")
            return
        if key == pygame.K_c:
            self.vfx.crt_enabled = not self.vfx.crt_enabled
            self.sound.play("click")
            return
        if key == pygame.K_m:
            self.sound.toggle_mute()
            return
        if key == pygame.K_ESCAPE:
            if self.show_help:
                self.show_help = False
            return

        if self.show_help:
            return

        if self.state.screen == "title":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.sound.play("win")
                self.state.reset_run()
        elif self.state.screen == "play":
            if key == pygame.K_SPACE:
                if self.state.phase == "slot_ready":
                    self.start_slot_spin()
                elif self.state.phase == "roulette_choice":
                    self.start_roulette_spin()
            elif key == pygame.K_RETURN:
                if self.state.phase == "poker":
                    self.trigger_play_hand()
                elif self.state.phase == "roulette_choice":
                    self.trigger_bank_pot()
            elif self.state.phase == "poker" and pygame.K_1 <= key <= pygame.K_7:
                idx = key - pygame.K_1
                if self.state.toggle_select_card(idx):
                    self.sound.play("card_select")
        elif self.state.screen in ("victory", "gameover"):
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.sound.play("win")
                self.state.reset_run()

    def update(self, dt: float) -> None:
        self.anim["time"] += dt
        self.vfx.update(dt)

        # 老虎机逐列停止动画
        if self.state.phase == "slot_spinning":
            self.anim["spin_timer"] += dt
            t = self.anim["spin_timer"]
            pool = list(SYMBOL_DEFS.keys())
            if int(t * 28) != int((t - dt) * 28):
                self.anim["spin_grid"] = [[random.choice(pool) for _ in range(5)] for _ in range(3)]
                self.sound.play("spin_tick")

            new_stopped = min(5, int(t / 0.14))
            if new_stopped > self.anim["slot_stopped_cols"]:
                self.anim["slot_stopped_cols"] = new_stopped
                self.sound.play("reel_stop")
                self.vfx.add_shake(1.8, 0.06)

            if t >= 0.78:
                self._finish_slot_spin()

        # 老虎机逐格连击飘字动画
        if self.anim["event_queue"]:
            self.anim["event_timer"] -= dt
            if self.anim["event_timer"] <= 0:
                ev = self.anim["event_queue"].pop(0)
                rect = self.layout.slot_cell_rects[ev.row][ev.col]
                self.anim["highlight_cell"] = (ev.row, ev.col)
                self.vfx.spawn_text(rect.centerx, rect.y + 4, ev.text, ev.color, size=10, life=0.75)
                self.vfx.spawn_burst(rect.centerx, rect.centery, ev.color, count=6, speed=65)
                self.sound.play_combo(self.anim["event_combo"])
                self.anim["event_combo"] += 1
                self.anim["event_timer"] = 0.095
        else:
            self.anim["highlight_cell"] = None

        # 霓虹轮盘减速旋转动画
        if self.anim["wheel_spinning"]:
            self.anim["wheel_timer"] += dt
            prog = min(1.0, self.anim["wheel_timer"] / self.anim["wheel_duration"])
            # 三次方缓出曲线，模拟真实轮盘阻尼减速
            eased = 1.0 - (1.0 - prog) ** 3
            cur_ang = self.anim["wheel_start_angle"] + (self.anim["wheel_end_angle"] - self.anim["wheel_start_angle"]) * eased
            self.anim["wheel_angle"] = cur_ang

            sec_idx = int((cur_ang / (math.tau / len(ROULETTE_SECTORS)))) % len(ROULETTE_SECTORS)
            if sec_idx != self.anim["wheel_last_sector"]:
                self.anim["wheel_last_sector"] = sec_idx
                self.sound.play("wheel_tick")

            if prog >= 1.0:
                self._finish_roulette_spin()

    def render_frame(self, mouse_pos: tuple[int, int] | None = None) -> pygame.Surface:
        if mouse_pos is None:
            mouse_pos = self._window_to_logical(pygame.mouse.get_pos()) if not self.headless else (0, 0)

        self.vfx.draw_background(self.canvas)
        self.renderer.render(
            self.canvas,
            self.state,
            mouse_pos,
            self.anim,
            muted=self.sound.muted,
            crt_on=self.vfx.crt_enabled,
            show_help=self.show_help,
        )
        self.vfx.draw_foreground(self.canvas)

        sx, sy = self.vfx.get_shake_offset()
        w, h = self.window.get_size()
        scaled = pygame.transform.scale(self.canvas, (w, h))
        self.window.fill((0, 0, 0))
        self.window.blit(scaled, (sx * 2, sy * 2))
        return self.window

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(self._window_to_logical(event.pos))
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)

            self.update(dt)
            self.render_frame()
            pygame.display.flip()

        pygame.quit()
