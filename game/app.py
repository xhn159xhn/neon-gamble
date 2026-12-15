"""《霓虹赌局》主应用循环、打击感调度、动画状态与屏幕栈事件分发。"""

from __future__ import annotations

import random
import pygame

from .audio import SoundEngine
from .battle_engine import HERO_SLOTS, BattleEvent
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
)
from .renderer import GameRenderer, UILayout
from .slot_engine import SYMBOL_DEFS, ReelSlot, SpinResolution
from .state import GameState
from .vfx import VFXManager


class NeonGambleApp:
    """严格遵循 pygame-core 单循环与 game-feel 分级反馈的完整应用控制器。"""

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

        self.sound = SoundEngine()
        self.vfx = VFXManager()
        self.state = GameState()
        self.layout = UILayout()
        self.renderer = GameRenderer(self.layout)

        self.anim: dict = {
            "time": 0.0,
            "slot_spinning": False,
            "spin_timer": 0.0,
            "slot_stopped_cols": 3,
            "spin_grid": [[ReelSlot("gold") for _ in range(3)] for _ in range(3)],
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

    def start_spin(self) -> None:
        if self.state.screen != "play" or self.state.modal is not None or self.anim["slot_spinning"]:
            return
        if not self.state.can_spin():
            self.sound.play("error")
            self.vfx.spawn_text(540, 256, "金币不足!", NEON_RED, size=10)
            return
        self.sound.play("click")
        self.anim["slot_spinning"] = True
        self.anim["spin_timer"] = 0.0
        self.anim["slot_stopped_cols"] = 0

    def _complete_spin(self) -> None:
        self.anim["slot_spinning"] = False
        ok, res, recruit_logs, b_events = self.state.execute_spin()
        if not ok or res is None:
            return
        self._trigger_spin_juice(res, recruit_logs, b_events)

    def trigger_nudge(self, col: int, direction: int) -> None:
        if self.state.screen != "play" or self.state.modal is not None or self.anim["slot_spinning"]:
            return
        ok, res, recruit_logs, b_events = self.state.execute_nudge(col, direction)
        if not ok or res is None:
            self.sound.play("error")
            return
        self.sound.play("nudge")
        self.vfx.add_trauma(0.18)
        self._trigger_spin_juice(res, recruit_logs, b_events)

    def _trigger_spin_juice(
        self,
        res: SpinResolution,
        recruit_logs: list[dict],
        b_events: list[BattleEvent],
    ) -> None:
        cx, cy = self.layout.slot_panel.center
        if res.is_jackpot:
            self.sound.play("jackpot")
            self.vfx.add_trauma(0.95)
            self.vfx.trigger_hitstop(0.09, 0.05)
            self.vfx.add_flash(NEON_GOLD, 0.22)
            self.vfx.spawn_coins(cx, cy, 42)
            self.vfx.spawn_text(cx, cy - 22, "777 JACKPOT!!", NEON_GOLD, size=17, life=1.15)
        elif res.paylines:
            self.sound.play("payline")
            self.vfx.add_trauma(0.50 if len(res.paylines) == 1 else 0.78)
            self.vfx.trigger_hitstop(0.05, 0.08)
            self.vfx.add_flash(NEON_PINK, 0.14)
            self.vfx.spawn_coins(cx, cy, 24)
            self.vfx.spawn_text(cx, cy - 18, f"{len(res.paylines)} 线连爆!!", NEON_GOLD, size=14, life=1.0)
        elif res.gold_gain > 0:
            self.sound.play("coin")
            self.vfx.spawn_coins(cx, cy, 10)

        # 英雄空降与吞噬进化流光球（连接下半屏老虎机与上半屏战场的因果爽感！）
        for log in recruit_logs:
            hero = log["hero"]
            if log["action"] == "deploy":
                self.vfx.spawn_beam(hero.x, 32, hero.x, hero.y, hero.color, width=5, life=0.22, kind="orbital")
                self.vfx.spawn_burst(hero.x, hero.y, hero.color, count=14)
                self.vfx.spawn_text(hero.x, hero.y - 14, f"{hero.display_name} 空降!", hero.color, size=10)
            else:
                self.sound.play("absorb")
                self.vfx.spawn_homing_orb(cx, cy - 25, hero.x, hero.y, hero.color, count=6)
                if log.get("leveled"):
                    self.vfx.add_trauma(0.32)
                    self.vfx.spawn_text(hero.x, hero.y - 18, f"吞噬升级 Lv.{hero.level}!", NEON_GOLD, size=11)
                else:
                    self.vfx.spawn_text(hero.x, hero.y - 12, "吞噬 +ATK!", hero.color, size=9, life=0.65)

        self._process_battle_events(b_events)

    def _process_battle_events(self, events: list[BattleEvent]) -> None:
        for ev in events:
            d = ev.data
            if ev.kind == "beam":
                self.vfx.spawn_beam(d["x1"], d["y1"], d["x2"], d["y2"], d["color"], width=d.get("width", 2), life=0.11, kind="laser")
                if random.random() < 0.35:
                    self.sound.play("laser")
            elif ev.kind == "lightning":
                self.vfx.spawn_beam(d["x1"], d["y1"], d["x2"], d["y2"], d["color"], width=d.get("width", 2), life=0.14, kind="lightning")
                if random.random() < 0.35:
                    self.sound.play("zap")
            elif ev.kind == "orbital":
                self.sound.play("orbital")
                self.vfx.add_trauma(0.80)
                self.vfx.trigger_hitstop(0.06, 0.08)
                self.vfx.add_flash(d.get("color", NEON_RED), 0.16)
                self.vfx.spawn_beam(44, d["y"], 626, d["y"], d.get("color", NEON_RED), width=16, life=0.28, kind="orbital")
                self.vfx.spawn_text(330, d["y"] - 14, f"轨道离子炮 -{d['dmg']}!", NEON_GOLD, size=13)
            elif ev.kind == "hit_text":
                if d["crit"] or random.random() < 0.45:
                    col = NEON_GOLD if d["crit"] else (240, 240, 255)
                    txt = f"{d['dmg']}!" if d["crit"] else str(d["dmg"])
                    self.vfx.spawn_text(d["x"], d["y"], txt, col, size=11 if d["crit"] else 9, life=0.52)
            elif ev.kind == "gold":
                self.state.gold += d["amount"]
                self.vfx.spawn_homing_orb(d["x"], d["y"], 285, 14, NEON_GOLD, count=2)
            elif ev.kind == "kill":
                self.state.gold += d["bounty"]
                self.vfx.spawn_burst(d["x"], d["y"], NEON_GOLD if d["is_boss"] else NEON_PINK, count=26 if d["is_boss"] else 8)
                self.vfx.spawn_homing_orb(d["x"], d["y"], 285, 14, NEON_GOLD, count=6 if d["is_boss"] else 2)
                if d["is_boss"]:
                    self.sound.play("jackpot")
                    self.vfx.add_trauma(0.95)
                    self.vfx.trigger_hitstop(0.11, 0.05)
                    self.vfx.add_flash(NEON_GOLD, 0.24)
                    self.vfx.spawn_text(d["x"], d["y"] - 12, f"BOSS 击破! +${d['bounty']}", NEON_GOLD, size=14, life=1.2)
            elif ev.kind == "base_hit":
                self.sound.play("hit_base")
                self.vfx.add_trauma(0.55)
                self.vfx.add_flash(NEON_RED, 0.14)
                self.vfx.spawn_text(52, d["y"], f"-{d['dmg']} HP", NEON_RED, size=11)
            elif ev.kind == "wave_clear":
                self.sound.play("wave_clear")
                self.vfx.add_flash(NEON_LIME, 0.18)
                self.state.on_wave_cleared()
            elif ev.kind == "game_over":
                self.sound.play("hit_base")
                self.state.screen = "gameover"
                self.state.modal = None
                self.state.status_banner = "核心护盾被击穿！重新开局调整你的滚轴构筑吧！"

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.state.screen == "title":
            if self.layout.btn_start.collidepoint(pos):
                self.sound.play("wave_clear")
                self.state.reset_run()
            return

        if self.state.screen in ("victory", "gameover"):
            if self.layout.btn_restart.collidepoint(pos):
                self.sound.play("wave_clear")
                self.state.reset_run()
            elif self.state.screen == "victory" and self.layout.btn_endless.collidepoint(pos):
                self.sound.play("jackpot")
                self.state.continue_endless()
            return

        # 模态弹窗优先拦截点击（严格屏幕栈，防止误触底层按钮）
        if self.state.modal == "help":
            self.state.modal = None
            self.sound.play("click")
            return
        if self.state.modal == "evolve":
            for i, rect in enumerate(self.layout.evo_cards):
                if rect.collidepoint(pos):
                    ok, name = self.state.pick_evolution(i)
                    if ok:
                        self.sound.play("evolve")
                        self.vfx.add_trauma(0.65)
                        self.vfx.add_flash(NEON_PINK, 0.20)
                        self.vfx.spawn_coins(320, 120, 32)
                        self.vfx.spawn_text(320, 110, f"进化成功: {name}!", NEON_GOLD, size=14, life=1.1)
                    return
            return
        if self.state.modal == "core_pick":
            for i, rect in enumerate(self.layout.core_pick_cards):
                if i < len(self.state.core_choices) and rect.collidepoint(pos):
                    ok, name = self.state.pick_core(i)
                    if ok:
                        self.sound.play("buy")
                        self.vfx.spawn_burst(rect.centerx, rect.centery, NEON_CYAN, count=22)
                    return
            return
        if self.state.modal == "workshop":
            self._handle_workshop_click(pos)
            return

        # 顶栏控制
        if self.layout.btn_speed.collidepoint(pos):
            self.state.speed_mult = 2 if self.state.speed_mult == 1 else 1
            self.sound.play("click")
            return
        if self.layout.btn_workshop.collidepoint(pos) or self.layout.btn_open_shop.collidepoint(pos):
            self.state.modal = "workshop"
            self.sound.play("click")
            return
        if self.layout.btn_help.collidepoint(pos):
            self.state.modal = "help"
            self.sound.play("click")
            return
        if self.layout.btn_crt.collidepoint(pos):
            self.vfx.crt_enabled = not self.vfx.crt_enabled
            self.sound.play("click")
            return
        if self.layout.btn_mute.collidepoint(pos):
            self.sound.toggle_mute()
            return

        # 上半屏点击英雄设置【主养吞噬焦点】
        for idx, rect in enumerate(self.layout.hero_hit_rects):
            if rect.collidepoint(pos) and any(h.slot_idx == idx for h in self.state.battle.heroes):
                self.state.battle.selected_hero_slot = idx
                self.sound.play("click")
                return

        # 老虎机交互：微调 ↑ / ↓ / 锁轴 HOLD
        for col in range(3):
            if self.layout.nudge_up_rects[col].collidepoint(pos):
                self.trigger_nudge(col, -1)
                return
            if self.layout.nudge_dn_rects[col].collidepoint(pos):
                self.trigger_nudge(col, +1)
                return
            if self.layout.hold_rects[col].collidepoint(pos) and not self.anim["slot_spinning"]:
                if self.state.slot.toggle_hold(col):
                    self.sound.play("lock")
                return

        # 主驱动按钮：拉杆 & 开启波次
        if self.layout.btn_spin.collidepoint(pos):
            self.start_spin()
            return
        if self.layout.btn_wave.collidepoint(pos) and not self.state.battle.wave_active:
            if self.state.start_current_wave():
                self.sound.play("click")
                self.vfx.add_trauma(0.25)
            return

    def _handle_workshop_click(self, pos: tuple[int, int]) -> None:
        if self.layout.ws_close.collidepoint(pos) or self.layout.ws_btn_done.collidepoint(pos):
            self.state.modal = None
            self.sound.play("click")
            return

        for col, tab in enumerate(self.layout.ws_col_tabs):
            if tab.collidepoint(pos):
                self.state.workshop_col = col
                self.state.workshop_slot_idx = min(self.state.workshop_slot_idx, len(self.state.slot.reels[col]) - 1)
                self.sound.play("click")
                return

        slot_rects = self.layout.get_workshop_slot_rects(self.state.slot.reels)
        for col in range(3):
            for idx, srect in enumerate(slot_rects[col]):
                if srect.collidepoint(pos):
                    self.state.workshop_col = col
                    self.state.workshop_slot_idx = idx
                    self.sound.play("click")
                    return

        for i, rect in enumerate(self.layout.ws_offer_rects):
            if rect.collidepoint(pos):
                ok, msg = self.state.workshop_buy_symbol(i)
                self.state.status_banner = msg
                self.sound.play("buy" if ok else "error")
                self.vfx.spawn_text(rect.centerx, rect.y + 8, "装入成功!" if ok else msg, NEON_LIME if ok else NEON_RED, size=9)
                return

        for mid, rect in zip(["x2", "crit", "wild"], self.layout.ws_mod_rects):
            if rect.collidepoint(pos):
                ok, msg = self.state.workshop_apply_mod(mid)
                self.state.status_banner = msg
                self.sound.play("buy" if ok else "error")
                self.vfx.spawn_text(rect.centerx, rect.y + 8, "贴片完成!" if ok else msg, NEON_LIME if ok else NEON_RED, size=9)
                return

        if self.layout.ws_btn_remove.collidepoint(pos):
            ok, msg = self.state.workshop_remove_selected_slot()
            self.state.status_banner = msg
            self.sound.play("buy" if ok else "error")
            return
        if self.layout.ws_btn_nudge.collidepoint(pos):
            ok, msg = self.state.workshop_buy_nudges()
            self.state.status_banner = msg
            self.sound.play("buy" if ok else "error")
            return
        if self.layout.ws_btn_reroll.collidepoint(pos):
            ok, msg = self.state.workshop_reroll()
            self.state.status_banner = msg
            self.sound.play("click" if ok else "error")
            return

    def handle_key(self, key: int) -> None:
        if key == pygame.K_F11:
            self.toggle_fullscreen()
            return
        if key == pygame.K_c:
            self.vfx.crt_enabled = not self.vfx.crt_enabled
            self.sound.play("click")
            return
        if key == pygame.K_m:
            self.sound.toggle_mute()
            return
        if key == pygame.K_h and self.state.screen == "play":
            if self.state.modal == "help":
                self.state.modal = None
            elif self.state.modal is None:
                self.state.modal = "help"
            self.sound.play("click")
            return
        if key == pygame.K_ESCAPE:
            if self.state.modal in ("workshop", "help"):
                self.state.modal = None
                self.sound.play("click")
            return

        if self.state.screen == "title":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.sound.play("wave_clear")
                self.state.reset_run()
            return

        if self.state.screen in ("victory", "gameover"):
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.sound.play("wave_clear")
                self.state.reset_run()
            return

        if key == pygame.K_w:
            if self.state.modal == "workshop":
                self.state.modal = None
            elif self.state.modal is None:
                self.state.modal = "workshop"
            self.sound.play("click")
            return

        if self.state.modal is not None:
            return

        if key == pygame.K_SPACE:
            self.start_spin()
        elif key == pygame.K_RETURN and not self.state.battle.wave_active:
            if self.state.start_current_wave():
                self.sound.play("click")

    def update(self, real_dt: float) -> None:
        self.anim["time"] += real_dt
        self.vfx.update(real_dt)
        sim_dt = self.vfx.get_sim_dt(real_dt)

        # 弹窗打开时暂停战场模拟（避免选进化或改装时被怪偷家！）
        if self.state.screen == "play" and self.state.modal is None:
            if self.anim["slot_spinning"]:
                self.anim["spin_timer"] += real_dt
                t = self.anim["spin_timer"]
                pool = list(SYMBOL_DEFS.keys())
                if int(t * 28) != int((t - real_dt) * 28):
                    self.anim["spin_grid"] = [[ReelSlot(random.choice(pool)) for _ in range(3)] for _ in range(3)]
                    self.sound.play("spin_tick")
                stopped = min(3, int(t / 0.14))
                if stopped > self.anim["slot_stopped_cols"]:
                    self.anim["slot_stopped_cols"] = stopped
                    self.sound.play("reel_stop")
                    self.vfx.add_trauma(0.16)
                if t >= 0.46:
                    self._complete_spin()

            battle_events = self.state.battle.update(sim_dt * self.state.speed_mult, self.state.core_set)
            if battle_events:
                self._process_battle_events(battle_events)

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
        )
        self.vfx.draw_beams_and_particles(self.canvas)
        self.vfx.draw_overlay(self.canvas)

        sx, sy = self.vfx.get_shake_offset()
        w, h = self.window.get_size()
        scaled = pygame.transform.scale(self.canvas, (w, h))
        self.window.fill((0, 0, 0))
        self.window.blit(scaled, (sx * 2, sy * 2))
        return self.window

    def run(self, max_frames: int = 0, shot_path: str | None = None) -> None:
        frames = 0
        while self.running:
            real_dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(self._window_to_logical(event.pos))
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)

            self.update(real_dt)
            frame_surf = self.render_frame()
            if not self.headless:
                pygame.display.flip()

            frames += 1
            if max_frames > 0 and frames >= max_frames:
                if shot_path:
                    pygame.image.save(frame_surf, shot_path)
                self.running = False

        pygame.quit()
