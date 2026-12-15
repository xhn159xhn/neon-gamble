"""《霓虹赌局》全界面赛博像素渲染器：自动战场 + 物理滚轴机台 + 改装工坊 + 进化与核心三选一。"""

from __future__ import annotations

import math
import pygame

from .battle_engine import HERO_ARCHETYPES, HERO_SLOTS, TRAIT_DEFS
from .constants import (
    BG_ARENA,
    BG_CARD,
    BG_PANEL,
    BG_PANEL_ALT,
    BORDER_DIM,
    LOGICAL_H,
    LOGICAL_W,
    NEON_BLUE,
    NEON_CYAN,
    NEON_GOLD,
    NEON_LIME,
    NEON_ORANGE,
    NEON_PINK,
    NEON_PURPLE,
    NEON_RED,
    TEXT_DIM,
    TEXT_WHITE,
    format_num,
    get_wave_info,
    render_pixel_text,
    wrap_pixel_text,
)
from .slot_engine import CORE_DEFS, MOD_DEFS, SYMBOL_DEFS
from .sprites import draw_neon_panel, draw_pixel_button, get_sprite
from .state import GameState


class UILayout:
    """所有交互区域统一坐标定义，确保点击判定与视觉呈现严格一致。"""

    def __init__(self) -> None:
        # 顶栏按钮
        self.btn_speed = pygame.Rect(376, 5, 42, 18)
        self.btn_workshop = pygame.Rect(424, 5, 76, 18)
        self.btn_help = pygame.Rect(504, 5, 38, 18)
        self.btn_crt = pygame.Rect(546, 5, 40, 18)
        self.btn_mute = pygame.Rect(590, 5, 40, 18)

        # 标题页
        self.btn_start = pygame.Rect(225, 252, 190, 38)

        # 上半屏战场
        self.arena_rect = pygame.Rect(8, 32, 624, 140)
        self.hero_hit_rects = [
            pygame.Rect(int(x - 16), int(y - 16), 32, 32) for x, y in HERO_SLOTS
        ]

        # 下半屏左：主力英雄养成面板
        self.hero_panel = pygame.Rect(8, 178, 158, 174)

        # 下半屏中：3x3 物理老虎机驾驶舱
        self.slot_panel = pygame.Rect(172, 178, 280, 174)
        self.nudge_up_rects = [pygame.Rect(204 + c * 78, 196, 64, 15) for c in range(3)]
        self.slot_cell_rects: list[list[pygame.Rect]] = [
            [pygame.Rect(204 + c * 78, 214 + r * 35, 64, 32) for c in range(3)]
            for r in range(3)
        ]
        self.nudge_dn_rects = [pygame.Rect(204 + c * 78, 320, 30, 14) for c in range(3)]
        self.hold_rects = [pygame.Rect(236 + c * 78, 320, 32, 14) for c in range(3)]

        # 下半屏右：主板核心 + 驱动按钮
        self.ctrl_panel = pygame.Rect(458, 178, 174, 174)
        self.core_rects = [
            pygame.Rect(466 + (i % 3) * 54, 198 + (i // 3) * 28, 50, 24)
            for i in range(6)
        ]
        self.btn_spin = pygame.Rect(466, 260, 158, 32)
        self.btn_open_shop = pygame.Rect(466, 296, 158, 22)
        self.btn_wave = pygame.Rect(466, 322, 158, 24)

        # 弹窗：滚轴改装工坊
        self.ws_box = pygame.Rect(26, 26, 588, 308)
        self.ws_close = pygame.Rect(558, 34, 46, 20)
        self.ws_col_tabs = [pygame.Rect(40 + c * 88, 62, 82, 20) for c in range(3)]
        self.ws_offer_rects = [pygame.Rect(318 + (i % 2) * 142, 74 + (i // 2) * 58, 136, 52) for i in range(4)]
        self.ws_mod_rects = [pygame.Rect(318 + i * 94, 202, 88, 44) for i in range(3)]
        self.ws_btn_remove = pygame.Rect(318, 256, 92, 28)
        self.ws_btn_nudge = pygame.Rect(416, 256, 96, 28)
        self.ws_btn_reroll = pygame.Rect(518, 256, 84, 28)
        self.ws_btn_done = pygame.Rect(442, 294, 160, 28)

        # 弹窗：英雄二选一分支进化
        self.evo_cards = [pygame.Rect(92, 118, 214, 162), pygame.Rect(334, 118, 214, 162)]

        # 弹窗：主板核心三选一
        self.core_pick_cards = [pygame.Rect(48 + i * 184, 108, 174, 178) for i in range(3)]

        # 结算页按钮
        self.btn_restart = pygame.Rect(172, 268, 138, 34)
        self.btn_endless = pygame.Rect(330, 268, 156, 34)

    def get_workshop_slot_rects(self, reels: list) -> list[list[pygame.Rect]]:
        out: list[list[pygame.Rect]] = []
        for col in range(3):
            col_rects: list[pygame.Rect] = []
            for idx in range(len(reels[col])):
                y = 86 + idx * 24
                col_rects.append(pygame.Rect(40 + col * 88, y, 82, 21))
            out.append(col_rects)
        return out


class GameRenderer:
    """绘制完整的像素赛博战场、物理滚轴老虎机及所有模态弹窗。"""

    def __init__(self, layout: UILayout) -> None:
        self.layout = layout

    def render(
        self,
        surface: pygame.Surface,
        state: GameState,
        mouse_pos: tuple[int, int],
        anim: dict,
        muted: bool,
        crt_on: bool,
    ) -> None:
        if state.screen == "title":
            self._draw_title(surface, mouse_pos, anim)
            return

        if state.screen in ("victory", "gameover"):
            self._draw_end_screen(surface, state, mouse_pos)
            return

        # 主界面：顶栏 + 战场 + 下半屏驾驶舱
        self._draw_topbar(surface, state, mouse_pos, muted, crt_on)
        self._draw_arena(surface, state, mouse_pos, anim)
        self._draw_hero_inspector(surface, state)
        self._draw_slot_cockpit(surface, state, mouse_pos, anim)
        self._draw_control_panel(surface, state, mouse_pos)

        # 顶层弹窗（遵循屏幕栈原则，有弹窗时压暗背景且不画底层 Tooltip）
        if state.modal == "workshop":
            self._draw_workshop_modal(surface, state, mouse_pos)
        elif state.modal == "evolve":
            self._draw_evolve_modal(surface, state, mouse_pos)
        elif state.modal == "core_pick":
            self._draw_core_pick_modal(surface, state, mouse_pos)
        elif state.modal == "help":
            self._draw_help_modal(surface)
        else:
            self._draw_hover_tooltip(surface, state, mouse_pos)

    def _draw_title(self, surface: pygame.Surface, mouse_pos: tuple[int, int], anim: dict) -> None:
        t = anim["time"]
        frame = pygame.Rect(64, 30, 512, 300)
        draw_neon_panel(surface, frame, border_color=NEON_CYAN, bg_color=(13, 11, 30), glow=True)

        bob = int(math.sin(t * 3.0) * 2)
        render_pixel_text(surface, "霓 虹 赌 局", (LOGICAL_W // 2 + 2, 70 + bob), color=NEON_PINK, size=32, bold=True, align="center")
        render_pixel_text(surface, "霓 虹 赌 局", (LOGICAL_W // 2, 68 + bob), color=NEON_CYAN, size=32, bold=True, align="center")
        render_pixel_text(
            surface,
            "CYBER SLOTBOUND // 物理滚轴改造 × 吞噬分支进化 × 赛博自动战棋",
            (LOGICAL_W // 2, 108),
            color=NEON_GOLD,
            size=10,
            align="center",
        )

        # 展示 5 大英雄 + 777
        icons = ["blade", "gunner", "hacker", "mech", "drone", "seven"]
        for i, sid in enumerate(icons):
            bx = 154 + i * 58
            by = 130 + int(math.sin(t * 4.0 + i * 0.7) * 3)
            box = pygame.Rect(bx, by, 34, 34)
            draw_neon_panel(surface, box, border_color=SYMBOL_DEFS[sid].color, bg_color=BG_CARD)
            spr = get_sprite(sid, 2)
            surface.blit(spr, (box.centerx - spr.get_width() // 2, box.centery - spr.get_height() // 2))

        features = [
            ("1. 物理滚轴造神机", "3 条真实环形滚轴，拆废槽、贴 x2 贴片、手拨微调强凑多线连爆", NEON_CYAN),
            ("2. 零废卡吞噬进化", "多余符号全喂主力英雄，跨职业继承穿透/闪电词条，Lv.3 分支进化", NEON_PINK),
            ("3. 实时像素轰炸爽", "拉杆直接空降援军与轨道离子巨炮，战中也能狂拉翻盘横扫双 Boss", NEON_GOLD),
        ]
        for idx, (head, desc, col) in enumerate(features):
            y = 180 + idx * 19
            render_pixel_text(surface, head, (92, y), color=col, size=10, bold=True)
            render_pixel_text(surface, desc, (196, y), color=TEXT_WHITE, size=9)

        draw_pixel_button(
            surface,
            self.layout.btn_start,
            "启动赛博机台 [ENTER]",
            accent=NEON_GOLD,
            hovered=self.layout.btn_start.collidepoint(mouse_pos),
            font_size=13,
        )
        render_pixel_text(
            surface,
            "SPACE 拉杆   ENTER 开战   W 改装滚轴工坊   H 玩法说明   C CRT   M 静音",
            (LOGICAL_W // 2, 306),
            color=TEXT_DIM,
            size=9,
            align="center",
        )

    def _draw_topbar(
        self,
        surface: pygame.Surface,
        state: GameState,
        mouse_pos: tuple[int, int],
        muted: bool,
        crt_on: bool,
    ) -> None:
        pygame.draw.rect(surface, (11, 10, 26), (0, 0, LOGICAL_W, 28))
        pygame.draw.line(surface, NEON_CYAN, (0, 27), (LOGICAL_W, 27))

        info = get_wave_info(state.wave)
        render_pixel_text(surface, f"第 {state.wave}/10 波 · {info['name']}", (10, 7), color=NEON_CYAN, size=10, bold=True)

        # 基地护盾血条
        hp_rect = pygame.Rect(154, 7, 94, 14)
        pygame.draw.rect(surface, (28, 16, 36), hp_rect)
        hp_ratio = state.battle.base_hp / max(1, state.battle.base_max_hp)
        if hp_ratio > 0:
            col = NEON_LIME if hp_ratio > 0.5 else (NEON_ORANGE if hp_ratio > 0.25 else NEON_RED)
            pygame.draw.rect(surface, col, (hp_rect.x, hp_rect.y, max(2, int(hp_rect.w * hp_ratio)), hp_rect.h))
        pygame.draw.rect(surface, BORDER_DIM, hp_rect, 1)
        render_pixel_text(surface, f"护盾 {state.battle.base_hp}/{state.battle.base_max_hp}", hp_rect.center, color=TEXT_WHITE, size=9, align="center")

        # 赛博金币 & 击杀
        render_pixel_text(surface, f"金币:${state.gold}", (258, 7), color=NEON_GOLD, size=11, bold=True)
        render_pixel_text(surface, f"杀敌:{state.battle.total_kills}", (326, 8), color=NEON_PINK, size=9)

        # 控制按钮
        draw_pixel_button(surface, self.layout.btn_speed, f"{state.speed_mult}x速", NEON_ORANGE, self.layout.btn_speed.collidepoint(mouse_pos), active=(state.speed_mult == 2), font_size=9)
        draw_pixel_button(surface, self.layout.btn_workshop, "改装工坊[W]", NEON_GOLD, self.layout.btn_workshop.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.btn_help, "帮助", NEON_CYAN, self.layout.btn_help.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.btn_crt, "CRT" if crt_on else "无镜", NEON_PURPLE, self.layout.btn_crt.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.btn_mute, "静音" if muted else "音效", NEON_LIME, self.layout.btn_mute.collidepoint(mouse_pos), font_size=9)

    def _draw_arena(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int], anim: dict) -> None:
        r = self.layout.arena_rect
        border = NEON_GOLD if state.battle.frenzy_timer > 0 else NEON_CYAN
        draw_neon_panel(surface, r, border_color=border, bg_color=BG_ARENA, glow=(state.battle.frenzy_timer > 0))

        # 地面跑道辅助线
        for lane_y in (62, 102, 142):
            pygame.draw.line(surface, (24, 22, 52), (42, lane_y), (r.right - 8, lane_y))

        # 左侧赛博基地能量护盾墙
        shield_col = NEON_CYAN if state.battle.base_hp > 35 else NEON_RED
        pygame.draw.rect(surface, (16, 40, 58), (16, 40, 20, 124))
        pygame.draw.rect(surface, shield_col, (34, 40, 3, 124))
        render_pixel_text(surface, "核", (26, 86), color=shield_col, size=10, align="center")
        render_pixel_text(surface, "心", (26, 102), color=shield_col, size=10, align="center")
        render_pixel_text(surface, "墙", (26, 118), color=shield_col, size=10, align="center")

        # 顶部战况字幕条
        render_pixel_text(surface, state.status_banner, (46, 36), color=NEON_GOLD if state.battle.frenzy_timer > 0 else TEXT_DIM, size=9)
        if state.battle.frenzy_timer > 0:
            render_pixel_text(surface, f"全队狂暴超频 {state.battle.frenzy_timer:.1f}s!", (r.right - 10, 36), color=NEON_PINK, size=9, align="topright")
        elif state.battle.wave_active:
            rem = len(state.battle.enemies) + len(state.battle.spawn_queue)
            render_pixel_text(surface, f"剩余敌军: {rem}", (r.right - 10, 36), color=NEON_RED, size=9, align="topright")
        else:
            render_pixel_text(surface, "备战整备中 · 点击英雄可设为【吞噬主养焦点】", (r.right - 10, 36), color=NEON_CYAN, size=9, align="topright")

        # 绘制 5 个部署站台
        occupied = {h.slot_idx: h for h in state.battle.heroes}
        for idx, (sx, sy) in enumerate(HERO_SLOTS):
            is_sel = idx == state.battle.selected_hero_slot and idx in occupied
            plat = pygame.Rect(int(sx - 13), int(sy + 7), 26, 6)
            pygame.draw.rect(surface, (24, 24, 54), plat)
            pygame.draw.rect(surface, NEON_GOLD if is_sel else (52, 50, 92), plat, 1)

            if idx in occupied:
                h = occupied[idx]
                if is_sel:
                    pygame.draw.circle(surface, NEON_GOLD, (int(sx), int(sy)), 15, 1)
                if h.branch_id:
                    # 进化神将专属外环光晕
                    rad = 13 + int(math.sin(anim["time"] * 6 + idx) * 1.5)
                    pygame.draw.circle(surface, h.color, (int(sx), int(sy)), rad, 1)

                spr = get_sprite(h.hero_id, 2)
                # 弹性脉冲缩放
                if h.pulse_timer > 0:
                    scale = 1.0 + h.pulse_timer * 0.65
                    spr = pygame.transform.scale(spr, (int(spr.get_width() * scale), int(spr.get_height() * scale)))
                surface.blit(spr, (int(sx - spr.get_width() // 2), int(sy - spr.get_height() // 2 - 2)))

                # 等级徽标与经验条
                lv_txt = f"Lv{h.level}" + ("★" if h.branch_id else "")
                render_pixel_text(surface, lv_txt, (int(sx), int(sy - 17)), color=NEON_GOLD if h.branch_id else TEXT_WHITE, size=8, align="center")
                exp_w = 24
                exp_fill = int(exp_w * min(1.0, h.exp / max(1, h.exp_to_next)))
                pygame.draw.rect(surface, (20, 20, 40), (int(sx - 12), int(sy + 12), exp_w, 3))
                if exp_fill > 0:
                    pygame.draw.rect(surface, NEON_CYAN, (int(sx - 12), int(sy + 12), exp_fill, 3))
            else:
                render_pixel_text(surface, "+", (int(sx), int(sy - 2)), color=(54, 52, 90), size=10, align="center")

        # 绘制像素赛博敌人与 Boss
        sprite_map = {
            "hound": ("enemy_hound", 2),
            "trooper": ("enemy_trooper", 2),
            "shield": ("enemy_shield", 2),
            "beholder": ("boss_beholder", 3),
            "dealer_ai": ("boss_dealer", 3),
        }
        for e in state.battle.enemies:
            sid, px = sprite_map.get(e.kind, ("enemy_hound", 2))
            spr = get_sprite(sid, px, flash_white=(e.hit_flash > 0))
            bob_y = math.sin(anim["time"] * 8 + e.uid) * 1.5
            ex, ey = int(e.x), int(e.y + bob_y)
            surface.blit(spr, (ex - spr.get_width() // 2, ey - spr.get_height() // 2))

            # 敌人血条
            bw = 38 if e.is_boss else 20
            bh = 4 if e.is_boss else 3
            bx = ex - bw // 2
            by = ey - spr.get_height() // 2 - 6
            pygame.draw.rect(surface, (30, 12, 24), (bx, by, bw, bh))
            ratio = max(0.0, e.hp / max(1.0, e.max_hp))
            pygame.draw.rect(surface, NEON_GOLD if e.is_boss else NEON_RED, (bx, by, max(1, int(bw * ratio)), bh))
            if e.plague:
                pygame.draw.rect(surface, NEON_LIME, (bx - 1, by - 1, bw + 2, bh + 2), 1)

    def _draw_hero_inspector(self, surface: pygame.Surface, state: GameState) -> None:
        r = self.layout.hero_panel
        draw_neon_panel(surface, r, border_color=NEON_PINK, bg_color=BG_PANEL)
        render_pixel_text(surface, "主力养成面板 [主养焦点]", (r.centerx, 183), color=NEON_PINK, size=9, align="center")

        hero = state.battle.get_selected_hero()
        if hero is None:
            render_pixel_text(surface, "拉杆召唤首位英雄", r.center, color=TEXT_DIM, size=10, align="center")
            return

        # 头像与职业名
        icon_box = pygame.Rect(16, 198, 34, 34)
        draw_neon_panel(surface, icon_box, border_color=hero.color, bg_color=BG_CARD)
        spr = get_sprite(hero.hero_id, 2)
        surface.blit(spr, (icon_box.centerx - spr.get_width() // 2, icon_box.centery - spr.get_height() // 2))

        render_pixel_text(surface, hero.display_name, (56, 200), color=hero.color, size=11, bold=True)
        stage_txt = f"Lv.{hero.level} · " + ("已进化神将" if hero.branch_id else ("Lv.3可进化" if hero.level < 3 else "可进化!"))
        render_pixel_text(surface, stage_txt, (56, 216), color=NEON_GOLD if hero.branch_id else TEXT_DIM, size=9)

        # 属性数值
        stats = [
            ("攻击力", f"{int(hero.atk)}", NEON_CYAN),
            ("攻速", f"{hero.rate:.2f}/s", NEON_LIME),
            ("暴击率", f"{int(hero.crit_chance * 100)}%", NEON_PINK),
            ("已吞噬", f"{hero.absorbs} 次", NEON_GOLD),
        ]
        for idx, (k, v, col) in enumerate(stats):
            x = 16 + (idx % 2) * 74
            y = 238 + (idx // 2) * 16
            render_pixel_text(surface, k, (x, y), color=TEXT_DIM, size=9)
            render_pixel_text(surface, v, (x + 68, y), color=col, size=9, align="topright")

        pygame.draw.line(surface, BORDER_DIM, (14, 274), (158, 274))
        render_pixel_text(surface, "已继承吞噬词条：", (16, 278), color=TEXT_DIM, size=9)

        tx = 16
        ty = 294
        for tid, lv in hero.traits.items():
            tdef = TRAIT_DEFS[tid]
            pill = pygame.Rect(tx, ty, 44, 16)
            pygame.draw.rect(surface, BG_CARD, pill)
            pygame.draw.rect(surface, tdef["color"], pill, 1)
            render_pixel_text(surface, f"{tdef['name']}{lv}", pill.center, color=tdef["color"], size=9, align="center")
            tx += 48
            if tx > 118:
                tx = 16
                ty += 19

        render_pixel_text(surface, "提示:多余英雄自动喂给焦点", (16, 336), color=TEXT_DIM, size=8)

    def _draw_slot_cockpit(
        self,
        surface: pygame.Surface,
        state: GameState,
        mouse_pos: tuple[int, int],
        anim: dict,
    ) -> None:
        r = self.layout.slot_panel
        spinning = anim.get("slot_spinning", False)
        has_hit = bool(state.slot.last_paylines) and not spinning
        draw_neon_panel(surface, r, border_color=NEON_GOLD if has_hit else NEON_CYAN, bg_color=BG_PANEL, glow=has_hit)

        render_pixel_text(surface, "3×3 物理滚轴机台", (180, 182), color=NEON_CYAN, size=9)
        render_pixel_text(
            surface,
            f"微调充能:{state.slot.nudge_charges}  拉杆费:${state.slot.get_spin_cost(state.core_set)}",
            (444, 182),
            color=NEON_GOLD,
            size=9,
            align="topright",
        )

        # 上拨微调按钮 ↑
        for col in range(3):
            rect = self.layout.nudge_up_rects[col]
            dis = spinning or state.slot.nudge_charges <= 0
            draw_pixel_button(surface, rect, "↑ 微调", NEON_CYAN, rect.collidepoint(mouse_pos), disabled=dis, font_size=9)

        # 3x3 实体符号窗口
        grid = anim.get("spin_grid") if spinning else state.slot.get_visible_grid()
        stop_cols = anim.get("slot_stopped_cols", 3)
        real_grid = state.slot.get_visible_grid()

        for row in range(3):
            for col in range(3):
                rect = self.layout.slot_cell_rects[row][col]
                col_spinning = spinning and (not state.slot.held_cols[col]) and col >= stop_cols
                slot = grid[row][col] if col_spinning else real_grid[row][col]
                sdef = SYMBOL_DEFS[slot.symbol_id]

                is_mid = row == 1
                border = NEON_GOLD if (state.slot.held_cols[col]) else (sdef.color if is_mid else BORDER_DIM)
                bg = BG_PANEL_ALT if is_mid else BG_CARD
                pygame.draw.rect(surface, bg, rect)
                pygame.draw.rect(surface, border, rect, 1)

                spr = get_sprite(slot.symbol_id, 2)
                y_jit = int(math.sin(anim["time"] * 42 + col) * 2) if col_spinning else 0
                surface.blit(spr, (rect.x + 6, rect.centery - spr.get_height() // 2 + y_jit))
                render_pixel_text(surface, sdef.short, (rect.x + 34, rect.centery - 5), color=sdef.color, size=9)

                # 贴片改装徽章
                if slot.mod:
                    mdef = MOD_DEFS[slot.mod]
                    badge = pygame.Rect(rect.right - 16, rect.y + 2, 14, 11)
                    pygame.draw.rect(surface, mdef["color"], badge)
                    render_pixel_text(surface, mdef["tag"], badge.center, color=(12, 10, 24), size=8, shadow=None, align="center")

        # 发光赔付线连线叠加！
        if not spinning and state.slot.last_paylines:
            pulse = 1 + int((math.sin(anim["time"] * 12) + 1) * 1.2)
            for hit in state.slot.last_paylines:
                pts = [self.layout.slot_cell_rects[rr][cc].center for rr, cc in hit.cells]
                col = NEON_GOLD if hit.symbol_id in ("seven", "gold") else NEON_PINK
                pygame.draw.lines(surface, col, False, pts, pulse + 1)
                pygame.draw.lines(surface, TEXT_WHITE, False, pts, 1)

        # 下拨微调 ↓ 与 磁力锁轴 HOLD
        for col in range(3):
            dn_rect = self.layout.nudge_dn_rects[col]
            dis_n = spinning or state.slot.nudge_charges <= 0
            draw_pixel_button(surface, dn_rect, "↓", NEON_CYAN, dn_rect.collidepoint(mouse_pos), disabled=dis_n, font_size=9)

            h_rect = self.layout.hold_rects[col]
            held = state.slot.held_cols[col]
            draw_pixel_button(
                surface,
                h_rect,
                "已锁" if held else "锁轴",
                NEON_GOLD,
                h_rect.collidepoint(mouse_pos),
                disabled=spinning,
                active=held,
                font_size=8,
            )

        # 底部滚轴长度提示
        lens = " / ".join(f"轴{i+1}:{len(state.slot.reels[i])}格" for i in range(3))
        render_pixel_text(surface, lens, (r.centerx, 338), color=TEXT_DIM, size=8, align="center")

    def _draw_control_panel(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        r = self.layout.ctrl_panel
        draw_neon_panel(surface, r, border_color=NEON_PURPLE, bg_color=BG_PANEL)
        render_pixel_text(surface, f"主板核心插件 ({len(state.cores)}/{state.MAX_CORES})", (r.centerx, 183), color=NEON_PURPLE, size=9, align="center")

        for i, rect in enumerate(self.layout.core_rects):
            if i < len(state.cores):
                cdef = CORE_DEFS[state.cores[i]]
                hov = rect.collidepoint(mouse_pos)
                draw_neon_panel(surface, rect, border_color=TEXT_WHITE if hov else cdef.color, bg_color=BG_CARD)
                render_pixel_text(surface, cdef.tag, rect.center, color=cdef.color, size=9, align="center")
            else:
                pygame.draw.rect(surface, (18, 16, 36), rect)
                pygame.draw.rect(surface, (46, 42, 76), rect, 1)
                render_pixel_text(surface, "空", rect.center, color=(62, 58, 92), size=8, align="center")

        # 核心驱动三按钮
        cost = state.slot.get_spin_cost(state.core_set)
        can_spin = state.gold >= cost
        draw_pixel_button(
            surface,
            self.layout.btn_spin,
            f"拉动拉杆 (${cost})",
            NEON_PINK,
            hovered=self.layout.btn_spin.collidepoint(mouse_pos),
            disabled=not can_spin,
            font_size=12,
            sub_label="空格 SPACE · 战中可连拉",
        )
        draw_pixel_button(
            surface,
            self.layout.btn_open_shop,
            "拆机改装滚轴工坊 [W]",
            NEON_CYAN,
            hovered=self.layout.btn_open_shop.collidepoint(mouse_pos),
            font_size=9,
        )

        if state.battle.wave_active:
            draw_pixel_button(
                surface,
                self.layout.btn_wave,
                f"第 {state.wave} 波激战中...",
                NEON_LIME,
                disabled=True,
                font_size=10,
            )
        else:
            draw_pixel_button(
                surface,
                self.layout.btn_wave,
                f"开启第 {state.wave} 波战斗 [ENTER]",
                NEON_GOLD,
                hovered=self.layout.btn_wave.collidepoint(mouse_pos),
                font_size=10,
            )

    # ---------------- 弹窗 1：物理滚轴改装工坊 ----------------

    def _draw_workshop_modal(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        self._draw_dimmer(surface)
        box = self.layout.ws_box
        draw_neon_panel(surface, box, border_color=NEON_GOLD, bg_color=(14, 12, 32), glow=True)
        render_pixel_text(surface, "赛博老虎机 · 物理滚轴改装工坊", (40, 34), color=NEON_GOLD, size=13, bold=True)
        render_pixel_text(surface, f"持有金币: ${state.gold}   微调充能: {state.slot.nudge_charges}", (280, 36), color=NEON_LIME, size=11, bold=True)
        draw_pixel_button(surface, self.layout.ws_close, "关闭", NEON_RED, self.layout.ws_close.collidepoint(mouse_pos), font_size=9)

        # 左半：3 条物理滚轴解剖视图
        slot_rects = self.layout.get_workshop_slot_rects(state.slot.reels)
        for col in range(3):
            tab = self.layout.ws_col_tabs[col]
            sel_col = col == state.workshop_col
            draw_pixel_button(
                surface,
                tab,
                f"第{col + 1}轴 ({len(state.slot.reels[col])}格)",
                NEON_CYAN,
                hovered=tab.collidepoint(mouse_pos),
                active=sel_col,
                font_size=9,
            )
            for idx, (slot, srect) in enumerate(zip(state.slot.reels[col], slot_rects[col])):
                sdef = SYMBOL_DEFS[slot.symbol_id]
                is_sel = sel_col and idx == state.workshop_slot_idx
                border = NEON_GOLD if is_sel else (sdef.color if sel_col else BORDER_DIM)
                bg = BG_PANEL_ALT if is_sel else BG_CARD
                pygame.draw.rect(surface, bg, srect)
                pygame.draw.rect(surface, border, srect, 1)
                spr = get_sprite(slot.symbol_id, 1)
                surface.blit(spr, (srect.x + 4, srect.centery - spr.get_height() // 2))
                render_pixel_text(surface, sdef.name[:4], (srect.x + 20, srect.y + 4), color=sdef.color, size=9)
                if slot.mod:
                    mdef = MOD_DEFS[slot.mod]
                    render_pixel_text(surface, mdef["tag"], (srect.right - 4, srect.y + 4), color=mdef["color"], size=9, align="topright")

        render_pixel_text(surface, "点击左侧选中目标滚轴与槽位，右侧直接安装/拆除/贴片", (40, 314), color=TEXT_DIM, size=9)

        # 右半：符号安装货架 + 贴片 + 服务
        render_pixel_text(surface, f"① 购入符号并装入【第 {state.workshop_col + 1} 轴】", (318, 58), color=NEON_CYAN, size=10)
        for offer, rect in zip(state.workshop_offers, self.layout.ws_offer_rects):
            sdef = SYMBOL_DEFS[offer.symbol_id]
            hov = (not offer.sold) and rect.collidepoint(mouse_pos)
            draw_neon_panel(surface, rect, border_color=(60, 56, 86) if offer.sold else (TEXT_WHITE if hov else sdef.color), bg_color=BG_PANEL_ALT if hov else BG_CARD)
            spr = get_sprite(offer.symbol_id, 2)
            surface.blit(spr, (rect.x + 5, rect.y + 6))
            render_pixel_text(surface, sdef.name, (rect.x + 33, rect.y + 5), color=sdef.color if not offer.sold else TEXT_DIM, size=10)
            ptxt = "已装入" if offer.sold else f"${offer.price}"
            pcol = TEXT_DIM if offer.sold else (NEON_LIME if state.gold >= offer.price else NEON_RED)
            render_pixel_text(surface, ptxt, (rect.right - 5, rect.y + 5), color=pcol, size=10, align="topright")
            lines = wrap_pixel_text(sdef.desc, 126, 8)
            for li, line in enumerate(lines[:2]):
                render_pixel_text(surface, line, (rect.x + 5, rect.y + 27 + li * 11), color=TEXT_DIM, size=8)

        render_pixel_text(surface, f"② 给【第{state.workshop_col + 1}轴 第{state.workshop_slot_idx + 1}格】贴超频贴片", (318, 188), color=NEON_PINK, size=10)
        mod_ids = ["x2", "crit", "wild"]
        for mid, rect in zip(mod_ids, self.layout.ws_mod_rects):
            mdef = MOD_DEFS[mid]
            hov = rect.collidepoint(mouse_pos)
            draw_neon_panel(surface, rect, border_color=TEXT_WHITE if hov else mdef["color"], bg_color=BG_PANEL_ALT if hov else BG_CARD)
            render_pixel_text(surface, mdef["name"], (rect.x + 5, rect.y + 4), color=mdef["color"], size=9)
            render_pixel_text(surface, f"${mdef['price']}", (rect.right - 4, rect.y + 4), color=NEON_LIME if state.gold >= mdef["price"] else NEON_RED, size=9, align="topright")
            lines = wrap_pixel_text(mdef["desc"], 78, 8)
            for li, line in enumerate(lines[:2]):
                render_pixel_text(surface, line, (rect.x + 5, rect.y + 18 + li * 11), color=TEXT_DIM, size=8)

        draw_pixel_button(surface, self.layout.ws_btn_remove, "拆除废槽 $12", NEON_RED, self.layout.ws_btn_remove.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.ws_btn_nudge, "微调+3 ($16)", NEON_CYAN, self.layout.ws_btn_nudge.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.ws_btn_reroll, f"刷新 ${state.workshop_reroll_cost}", NEON_PURPLE, self.layout.ws_btn_reroll.collidepoint(mouse_pos), font_size=9)
        draw_pixel_button(surface, self.layout.ws_btn_done, "完成改装返回战场", NEON_GOLD, self.layout.ws_btn_done.collidepoint(mouse_pos), font_size=10)

    # ---------------- 弹窗 2：英雄二选一分支进化 ----------------

    def _draw_evolve_modal(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        self._draw_dimmer(surface)
        box = pygame.Rect(68, 44, 504, 266)
        draw_neon_panel(surface, box, border_color=NEON_PINK, bg_color=(15, 11, 34), glow=True)

        if not state.battle.pending_evolution_slots:
            return
        slot_idx = state.battle.pending_evolution_slots[0]
        hero = next((h for h in state.battle.heroes if h.slot_idx == slot_idx), None)
        if hero is None:
            return

        render_pixel_text(surface, f"吞噬突破！选择【{hero.display_name}】的终极分支进化", (box.centerx, 62), color=NEON_GOLD, size=14, bold=True, align="center")
        render_pixel_text(surface, "进化后永久改变外观光环、属性倍率并解锁专属战场大招！", (box.centerx, 88), color=TEXT_DIM, size=10, align="center")

        branches = HERO_ARCHETYPES[hero.hero_id]["branches"]
        for i, (br, rect) in enumerate(zip(branches, self.layout.evo_cards)):
            hov = rect.collidepoint(mouse_pos)
            draw_neon_panel(surface, rect, border_color=TEXT_WHITE if hov else br["color"], bg_color=BG_PANEL_ALT if hov else BG_CARD, glow=hov)
            spr = get_sprite(hero.hero_id, 3)
            surface.blit(spr, (rect.centerx - spr.get_width() // 2, rect.y + 14))
            render_pixel_text(surface, br["name"], (rect.centerx, rect.y + 52), color=br["color"], size=13, bold=True, align="center")
            stat_line = f"攻击 x{br['atk_mult']:.2f}  攻速 x{br['rate_mult']:.2f}  暴击 +{int(br['crit_add']*100)}%"
            render_pixel_text(surface, stat_line, (rect.centerx, rect.y + 74), color=NEON_GOLD, size=9, align="center")
            lines = wrap_pixel_text(br["desc"], 192, 10)
            for li, line in enumerate(lines[:3]):
                render_pixel_text(surface, line, (rect.centerx, rect.y + 98 + li * 15), color=TEXT_WHITE, size=10, align="center")
            render_pixel_text(surface, "点击选择此分支进化", (rect.centerx, rect.bottom - 14), color=br["color"], size=9, align="center")

    # ---------------- 弹窗 3：过波主板核心三选一 ----------------

    def _draw_core_pick_modal(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        self._draw_dimmer(surface)
        box = pygame.Rect(30, 40, 580, 276)
        draw_neon_panel(surface, box, border_color=NEON_CYAN, bg_color=(14, 12, 32), glow=True)
        render_pixel_text(surface, f"第 {state.wave - 1} 波击破！免费装配 1 块主板核心芯片", (box.centerx, 58), color=NEON_GOLD, size=14, bold=True, align="center")
        render_pixel_text(surface, "主板核心将彻底改写老虎机概率与战场联动规则", (box.centerx, 82), color=TEXT_DIM, size=10, align="center")

        for i, cid in enumerate(state.core_choices):
            rect = self.layout.core_pick_cards[i]
            cdef = CORE_DEFS[cid]
            hov = rect.collidepoint(mouse_pos)
            draw_neon_panel(surface, rect, border_color=TEXT_WHITE if hov else cdef.color, bg_color=BG_PANEL_ALT if hov else BG_CARD, glow=hov)
            badge = pygame.Rect(rect.centerx - 28, rect.y + 16, 56, 26)
            draw_neon_panel(surface, badge, border_color=cdef.color, bg_color=BG_PANEL)
            render_pixel_text(surface, cdef.tag, badge.center, color=cdef.color, size=12, bold=True, align="center")
            render_pixel_text(surface, cdef.name, (rect.centerx, rect.y + 58), color=TEXT_WHITE, size=12, bold=True, align="center")
            lines = wrap_pixel_text(cdef.desc, 154, 10)
            for li, line in enumerate(lines[:4]):
                render_pixel_text(surface, line, (rect.centerx, rect.y + 86 + li * 16), color=TEXT_DIM, size=10, align="center")
            render_pixel_text(surface, "点击免费装配", (rect.centerx, rect.bottom - 14), color=cdef.color, size=9, align="center")

    def _draw_help_modal(self, surface: pygame.Surface) -> None:
        self._draw_dimmer(surface)
        box = pygame.Rect(58, 34, 524, 292)
        draw_neon_panel(surface, box, border_color=NEON_CYAN, bg_color=(14, 12, 34), glow=True)
        render_pixel_text(surface, "《霓虹赌局》造机与吞噬养成指南", (box.centerx, 50), color=NEON_GOLD, size=14, bold=True, align="center")
        lines = [
            "【一、把老虎机改造成你的作弊神器】",
            "• 下半屏是 3 条独立环形物理滚轴，按 W 打开改装工坊可自由拆废槽、装强符号、贴 x2/百搭贴片。",
            "• 拉杆后若发现差一格就三连，直接点该列 ↑↓ 手动微调拨轴，强行凑出多条赔付线轰炸！",
            "• 点击【锁轴】固定已停好的关键列，下次拉杆精准狙击三连 777 或轨道巨炮！",
            "",
            "【二、零废卡英雄吞噬与分支进化】",
            "• 拉出新职业自动上阵（最多 5 人）；拉出多余英雄全部喂给你点选的【主养焦点】。",
            "• 吞噬不同职业会永久继承词条：刀客=暴击、枪手=穿透、黑客=连锁闪电、机甲=溅射、无人机=掠金！",
            "• 主力英雄升到 Lv.3 时触发二选一分支进化，直接脱胎换骨横扫 10 波敌潮与双 Boss！",
            "",
            "【三、快捷键】SPACE 拉杆  ENTER 开战  W 改装工坊  H 帮助  C CRT  M 静音  F11 全屏",
        ]
        for idx, line in enumerate(lines):
            col = NEON_CYAN if line.startswith("【") else TEXT_WHITE
            render_pixel_text(surface, line, (74, 76 + idx * 19), color=col, size=9)
        render_pixel_text(surface, "按 H 或点击任意处关闭", (box.centerx, 308), color=NEON_GOLD, size=10, align="center")

    def _draw_hover_tooltip(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        title = ""
        desc = ""
        accent = NEON_CYAN
        for i, rect in enumerate(self.layout.core_rects):
            if i < len(state.cores) and rect.collidepoint(mouse_pos):
                cdef = CORE_DEFS[state.cores[i]]
                title = f"主板核心：{cdef.name}"
                desc = cdef.desc
                accent = cdef.color
                break
        if not title:
            grid = state.slot.get_visible_grid()
            for rr in range(3):
                for cc in range(3):
                    if self.layout.slot_cell_rects[rr][cc].collidepoint(mouse_pos):
                        slot = grid[rr][cc]
                        sdef = SYMBOL_DEFS[slot.symbol_id]
                        title = f"{sdef.name}" + (f" [{MOD_DEFS[slot.mod]['name']}]" if slot.mod else "")
                        desc = sdef.desc
                        accent = sdef.color
                        break
        if not title:
            return
        tw, th = 226, 44
        tx = min(LOGICAL_W - tw - 8, max(8, mouse_pos[0] + 10))
        ty = min(LOGICAL_H - th - 8, max(32, mouse_pos[1] - th - 6))
        box = pygame.Rect(tx, ty, tw, th)
        draw_neon_panel(surface, box, border_color=accent, bg_color=(12, 10, 28), glow=True)
        render_pixel_text(surface, title, (box.x + 6, box.y + 4), color=accent, size=10)
        for li, line in enumerate(wrap_pixel_text(desc, tw - 12, 8)[:2]):
            render_pixel_text(surface, line, (box.x + 6, box.y + 18 + li * 11), color=TEXT_WHITE, size=8)

    def _draw_end_screen(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        is_win = state.screen == "victory"
        panel = pygame.Rect(108, 48, 424, 266)
        accent = NEON_GOLD if is_win else NEON_RED
        draw_neon_panel(surface, panel, border_color=accent, bg_color=(14, 12, 32), glow=True)
        title = "赛博机王 // 击破庄家 AI！" if is_win else "核心护盾击穿 // 防线失守"
        render_pixel_text(surface, title, (panel.centerx, 76), color=accent, size=18, bold=True, align="center")
        render_pixel_text(surface, state.status_banner, (panel.centerx, 108), color=TEXT_WHITE, size=10, align="center")

        top_hero = max(state.battle.heroes, key=lambda h: h.atk, default=None)
        stats = [
            f"最终推进波次：第 {state.wave} 波",
            f"累计击杀敌军：{state.battle.total_kills} 名",
            f"拉杆总次数：{state.slot.spin_count} 次   主板核心：{len(state.cores)} 块",
            f"最强王牌英雄：{top_hero.display_name} Lv.{top_hero.level} (攻击 {int(top_hero.atk)})" if top_hero else "王牌英雄：无",
        ]
        for idx, line in enumerate(stats):
            render_pixel_text(surface, line, (panel.centerx, 140 + idx * 24), color=NEON_CYAN, size=11, align="center")

        if is_win:
            draw_pixel_button(surface, self.layout.btn_restart, "重新开局", NEON_CYAN, self.layout.btn_restart.collidepoint(mouse_pos), font_size=11)
            draw_pixel_button(surface, self.layout.btn_endless, "挑战无尽超频 >>>", NEON_GOLD, self.layout.btn_endless.collidepoint(mouse_pos), font_size=11)
        else:
            again = pygame.Rect(panel.centerx - 86, 264, 172, 34)
            self.layout.btn_restart = again
            draw_pixel_button(surface, again, "再来一局 [ENTER]", NEON_PINK, again.collidepoint(mouse_pos), font_size=12)

    def _draw_dimmer(self, surface: pygame.Surface) -> None:
        dim = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
        dim.fill((6, 5, 16, 206))
        surface.blit(dim, (0, 0))
