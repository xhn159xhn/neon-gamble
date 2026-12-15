"""《霓虹赌局》全界面赛博像素渲染器与布局命中检测。"""

from __future__ import annotations

import math
import pygame

from .constants import (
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
    TEXT_DARK,
    TEXT_DIM,
    TEXT_WHITE,
    format_num,
    render_pixel_text,
)
from .data import RELIC_DEFS, ROULETTE_SECTORS, SYMBOL_DEFS
from .sprites import draw_neon_panel, draw_pixel_button, draw_suit_icon, get_symbol_sprite
from .state import GameState


class UILayout:
    """集中管理所有交互区域 Rect，渲染与点击共用同一套坐标。"""

    def __init__(self) -> None:
        # 顶栏按钮
        self.btn_help = pygame.Rect(508, 7, 36, 20)
        self.btn_crt = pygame.Rect(548, 7, 38, 20)
        self.btn_mute = pygame.Rect(590, 7, 38, 20)

        # 标题页按钮
        self.btn_start = pygame.Rect(230, 250, 180, 38)

        # 左侧面板
        self.relic_panel = pygame.Rect(12, 40, 130, 150)
        self.stats_panel = pygame.Rect(12, 196, 130, 152)
        self.relic_rects = [
            pygame.Rect(18 + (i % 2) * 60, 62 + (i // 2) * 41, 56, 37)
            for i in range(6)
        ]

        # 中央老虎机
        self.slot_panel = pygame.Rect(148, 40, 304, 150)
        self.slot_cell_rects: list[list[pygame.Rect]] = []
        for r in range(3):
            row_rects = []
            for c in range(5):
                row_rects.append(pygame.Rect(156 + c * 58, 62 + r * 41, 54, 37))
            self.slot_cell_rects.append(row_rects)

        # 中央扑克区
        self.poker_panel = pygame.Rect(148, 196, 304, 152)
        self.btn_sort_rank = pygame.Rect(156, 318, 48, 22)
        self.btn_sort_suit = pygame.Rect(208, 318, 48, 22)
        self.btn_discard = pygame.Rect(264, 318, 82, 22)
        self.btn_play_or_spin = pygame.Rect(352, 316, 92, 26)

        # 右侧霓虹轮盘区
        self.roulette_panel = pygame.Rect(458, 40, 170, 308)
        self.wheel_center = (543, 136)
        self.wheel_radius = 60
        self.btn_bank = pygame.Rect(468, 272, 150, 30)
        self.btn_gamble = pygame.Rect(468, 308, 150, 32)

        # 商店布局 (3x3 商品卡)
        self.shop_offer_rects = [
            pygame.Rect(22 + (i % 3) * 202, 86 + (i // 3) * 72, 194, 66)
            for i in range(9)
        ]
        self.btn_reroll = pygame.Rect(140, 310, 160, 34)
        self.btn_next_ante = pygame.Rect(340, 310, 180, 34)

        # 结算页按钮
        self.btn_restart = pygame.Rect(180, 268, 130, 34)
        self.btn_endless = pygame.Rect(330, 268, 150, 34)

    def get_card_rects(self, hand_len: int, selected: list[int]) -> list[pygame.Rect]:
        rects: list[pygame.Rect] = []
        if hand_len <= 0:
            return rects
        card_w, card_h = 38, 56
        gap = 3
        total_w = hand_len * card_w + (hand_len - 1) * gap
        start_x = self.poker_panel.centerx - total_w // 2
        base_y = 248
        for i in range(hand_len):
            y = base_y - (10 if i in selected else 0)
            rects.append(pygame.Rect(start_x + i * (card_w + gap), y, card_w, card_h))
        return rects


class GameRenderer:
    """负责将 GameState、动画状态和 VFX 渲染到 640x360 像素画布。"""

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
        show_help: bool,
    ) -> None:
        if state.screen == "title":
            self._draw_title(surface, mouse_pos, anim)
        elif state.screen == "play":
            self._draw_topbar(surface, state, mouse_pos, muted, crt_on)
            self._draw_relics_and_stats(surface, state, mouse_pos)
            self._draw_slot_machine(surface, state, anim)
            self._draw_poker_zone(surface, state, mouse_pos)
            self._draw_roulette_zone(surface, state, mouse_pos, anim)
            self._draw_hover_tooltip(surface, state, mouse_pos)
        elif state.screen == "shop":
            self._draw_shop(surface, state, mouse_pos)
        elif state.screen in ("victory", "gameover"):
            self._draw_end_screen(surface, state, mouse_pos)

        if show_help:
            self._draw_help_overlay(surface)

    def _draw_title(self, surface: pygame.Surface, mouse_pos: tuple[int, int], anim: dict) -> None:
        t = anim["time"]
        # 霓虹装饰框
        frame = pygame.Rect(74, 34, 492, 292)
        draw_neon_panel(surface, frame, border_color=NEON_PINK, bg_color=(14, 11, 32), glow=True)

        # 标题霓虹脉冲
        pulse_y = int(math.sin(t * 3.0) * 2)
        render_pixel_text(surface, "霓 虹 赌 局", (LOGICAL_W // 2 + 2, 74 + pulse_y), color=NEON_PINK, size=34, bold=True, align="center")
        render_pixel_text(surface, "霓 虹 赌 局", (LOGICAL_W // 2, 72 + pulse_y), color=NEON_CYAN, size=34, bold=True, align="center")
        render_pixel_text(
            surface,
            "CYBERPUNK PIXEL ROGUELIKE CASINO // 老虎机 × 扑克 × 霓虹轮盘",
            (LOGICAL_W // 2, 112),
            color=NEON_GOLD,
            size=11,
            align="center",
        )

        # 展示 6 个像素图标排成霓虹灯带
        showcase = ["cherry", "chip", "diamond", "seven", "magnet", "crown"]
        for i, sid in enumerate(showcase):
            bx = 166 + i * 56
            by = 136 + int(math.sin(t * 4.0 + i * 0.8) * 3)
            box = pygame.Rect(bx, by, 34, 34)
            draw_neon_panel(surface, box, border_color=SYMBOL_DEFS[sid].color, bg_color=BG_CARD)
            spr = get_symbol_sprite(sid, 2)
            surface.blit(spr, (box.centerx - spr.get_width() // 2, box.centery - spr.get_height() // 2))

        # 三步爽点介绍
        steps = [
            ("1. 赛博老虎机", "3×5 符号连锁爆底分，成长钻石 / 磁铁 / 777 JACKPOT", NEON_CYAN),
            ("2. 霓虹扑克牌", "打出牌型乘算超高倍率，金卡红卡蓝卡强力构筑", NEON_PINK),
            ("3. 高危大轮盘", "彩池直接入账或 ALL IN 连赌 x2 / x3 / x5 心跳翻倍", NEON_GOLD),
        ]
        for idx, (head, desc, col) in enumerate(steps):
            y = 186 + idx * 18
            render_pixel_text(surface, head, (124, y), color=col, size=11, bold=True)
            render_pixel_text(surface, desc, (212, y), color=TEXT_WHITE, size=10)

        draw_pixel_button(
            surface,
            self.layout.btn_start,
            "开始豪赌 [ENTER]",
            accent=NEON_GOLD,
            hovered=self.layout.btn_start.collidepoint(mouse_pos),
            font_size=14,
        )
        render_pixel_text(
            surface,
            "快捷键：SPACE 拉杆/豪赌   ENTER 出牌/入账   H 帮助   C 扫描线   M 静音",
            (LOGICAL_W // 2, 306),
            color=TEXT_DIM,
            size=10,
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
        bar = pygame.Rect(0, 0, LOGICAL_W, 34)
        pygame.draw.rect(surface, (12, 10, 28), bar)
        pygame.draw.line(surface, NEON_CYAN, (0, 33), (LOGICAL_W, 33))

        # 关卡名
        render_pixel_text(surface, f"第 {state.ante} 关 · {state.get_ante_name()}", (12, 5), color=NEON_CYAN, size=11, bold=True)

        # 目标进度条
        target = state.get_ante_target()
        ratio = min(1.0, state.score / max(1, target))
        p_rect = pygame.Rect(12, 20, 210, 10)
        pygame.draw.rect(surface, (26, 22, 52), p_rect)
        if ratio > 0:
            fill_w = max(2, int(p_rect.w * ratio))
            col = NEON_LIME if ratio >= 1.0 else NEON_PINK
            pygame.draw.rect(surface, col, (p_rect.x, p_rect.y, fill_w, p_rect.h))
        pygame.draw.rect(surface, BORDER_DIM, p_rect, 1)
        render_pixel_text(
            surface,
            f"{format_num(state.score)} / {format_num(target)}",
            p_rect.center,
            color=TEXT_WHITE,
            size=9,
            bold=True,
            align="center",
        )

        # 关键数据徽章
        render_pixel_text(surface, f"回合:{state.turns_left}", (238, 10), color=NEON_GOLD, size=12, bold=True)
        render_pixel_text(surface, f"现金:${state.cash}", (312, 10), color=NEON_LIME, size=12, bold=True)
        render_pixel_text(surface, f"永倍:+{state.permanent_mult:.1f}x", (404, 10), color=NEON_PURPLE, size=11, bold=True)

        # 右侧控制按钮
        draw_pixel_button(surface, self.layout.btn_help, "帮助", NEON_CYAN, self.layout.btn_help.collidepoint(mouse_pos), font_size=10)
        draw_pixel_button(
            surface,
            self.layout.btn_crt,
            "CRT" if crt_on else "无镜",
            NEON_PURPLE,
            self.layout.btn_crt.collidepoint(mouse_pos),
            font_size=10,
        )
        draw_pixel_button(
            surface,
            self.layout.btn_mute,
            "静音" if muted else "音效",
            NEON_GOLD,
            self.layout.btn_mute.collidepoint(mouse_pos),
            font_size=10,
        )

    def _draw_relics_and_stats(
        self,
        surface: pygame.Surface,
        state: GameState,
        mouse_pos: tuple[int, int],
    ) -> None:
        # 遗物芯片面板
        draw_neon_panel(surface, self.layout.relic_panel, border_color=NEON_PURPLE, bg_color=BG_PANEL)
        render_pixel_text(
            surface,
            f"义体遗物 ({len(state.relics)}/{state.MAX_RELICS})",
            (self.layout.relic_panel.centerx, 45),
            color=NEON_PURPLE,
            size=10,
            bold=True,
            align="center",
        )

        for i, rect in enumerate(self.layout.relic_rects):
            if i < len(state.relics):
                rdef = RELIC_DEFS[state.relics[i]]
                hov = rect.collidepoint(mouse_pos)
                draw_neon_panel(surface, rect, border_color=TEXT_WHITE if hov else rdef.color, bg_color=BG_CARD)
                render_pixel_text(surface, rdef.tag, (rect.centerx, rect.y + 5), color=rdef.color, size=10, bold=True, align="midtop")
                render_pixel_text(surface, rdef.name[:4], (rect.centerx, rect.bottom - 13), color=TEXT_WHITE, size=9, align="midtop")
            else:
                pygame.draw.rect(surface, (18, 16, 36), rect)
                pygame.draw.rect(surface, (44, 40, 74), rect, 1)
                render_pixel_text(surface, "空槽", rect.center, color=(64, 60, 96), size=9, align="center")

        # 本回合数值仪表盘
        draw_neon_panel(surface, self.layout.stats_panel, border_color=NEON_CYAN, bg_color=BG_PANEL)
        render_pixel_text(
            surface,
            "本回合数值引擎",
            (self.layout.stats_panel.centerx, 201),
            color=NEON_CYAN,
            size=10,
            bold=True,
            align="center",
        )

        # 底分与倍率
        render_pixel_text(surface, "老虎机底分", (20, 218), color=TEXT_DIM, size=9)
        render_pixel_text(surface, f"{format_num(state.slot_chips)}", (134, 217), color=NEON_CYAN, size=11, bold=True, align="topright")

        render_pixel_text(surface, "当前附加倍", (20, 234), color=TEXT_DIM, size=9)
        total_add_mult = 1.0 + state.permanent_mult + state.slot_mult
        render_pixel_text(surface, f"{total_add_mult:.1f}x", (134, 233), color=NEON_PINK, size=11, bold=True, align="topright")

        if state.slot_xmult > 1.0:
            render_pixel_text(surface, "独立乘算", (20, 250), color=TEXT_DIM, size=9)
            render_pixel_text(surface, f"x{state.slot_xmult:.2f}", (134, 249), color=NEON_GOLD, size=11, bold=True, align="topright")

        pygame.draw.line(surface, BORDER_DIM, (18, 266), (136, 266))

        # 结算明细或操作指引
        if state.last_breakdown:
            for idx, item in enumerate(state.last_breakdown[:4]):
                y = 272 + idx * 17
                render_pixel_text(surface, item.label[:6], (18, y), color=TEXT_DIM, size=9)
                render_pixel_text(surface, item.value_text, (135, y), color=item.color, size=9, bold=True, align="topright")
        else:
            tips = [
                "① 拉杆赚老虎机底分",
                "② 出扑克牌乘算倍率",
                "③ 轮盘翻倍或稳健入账",
                "④ 过关进黑市买遗物",
            ]
            for idx, tip in enumerate(tips):
                render_pixel_text(surface, tip, (18, 274 + idx * 16), color=TEXT_DIM, size=9)

    def _draw_slot_machine(self, surface: pygame.Surface, state: GameState, anim: dict) -> None:
        active_border = NEON_CYAN if state.phase in ("slot_ready", "slot_spinning") else BORDER_DIM
        draw_neon_panel(surface, self.layout.slot_panel, border_color=active_border, bg_color=BG_PANEL, glow=(state.phase == "slot_ready"))

        render_pixel_text(surface, "赛博老虎机 [3×5]", (156, 45), color=NEON_CYAN, size=10, bold=True)
        render_pixel_text(
            surface,
            f"符号池:{len(state.symbol_pool)}  底分:+{format_num(state.slot_chips)}",
            (444, 45),
            color=NEON_GOLD,
            size=10,
            bold=True,
            align="topright",
        )

        spinning = state.phase == "slot_spinning"
        stop_cols = anim.get("slot_stopped_cols", 5)
        highlight_cell = anim.get("highlight_cell")
        display_grid = anim.get("spin_grid", state.grid) if spinning else state.grid

        for r in range(3):
            for c in range(5):
                rect = self.layout.slot_cell_rects[r][c]
                sym_id = display_grid[r][c] if (spinning and c >= stop_cols) else state.grid[r][c]
                sdef = SYMBOL_DEFS[sym_id]

                is_hl = highlight_cell == (r, c)
                border = NEON_GOLD if is_hl else (sdef.color if not spinning else NEON_CYAN)
                bg = (48, 38, 80) if is_hl else BG_CARD
                pygame.draw.rect(surface, bg, rect)
                pygame.draw.rect(surface, border, rect, 1)

                spr = get_symbol_sprite(sym_id, 2)
                y_off = int(math.sin(anim["time"] * 35 + c) * 2) if (spinning and c >= stop_cols) else 0
                surface.blit(spr, (rect.centerx - spr.get_width() // 2, rect.y + 3 + y_off))
                short_name = "777" if sym_id == "seven" else sdef.name[-2:]
                render_pixel_text(
                    surface,
                    short_name,
                    (rect.centerx, rect.bottom - 11),
                    color=sdef.color,
                    size=9,
                    align="midtop",
                )

    def _draw_poker_zone(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        is_poker = state.phase == "poker"
        draw_neon_panel(surface, self.layout.poker_panel, border_color=NEON_PINK if is_poker else BORDER_DIM, bg_color=BG_PANEL, glow=is_poker)

        # 顶部实时牌型预览栏
        if is_poker:
            hname, hchips, hmult, est = state.preview_selected_hand()
            if state.selected_indices:
                render_pixel_text(
                    surface,
                    f"牌型:{hname} (+{hchips} / +{hmult:.1f}x)",
                    (156, 202),
                    color=NEON_PINK,
                    size=10,
                    bold=True,
                )
                render_pixel_text(
                    surface,
                    f"预估:{format_num(est)}",
                    (444, 202),
                    color=NEON_GOLD,
                    size=11,
                    bold=True,
                    align="topright",
                )
            else:
                render_pixel_text(surface, "点击下方手牌 (1~5 张) 组建高倍率牌型", (156, 202), color=TEXT_WHITE, size=10)
        else:
            render_pixel_text(surface, state.status_banner[:28], (156, 202), color=NEON_GOLD, size=10)

        # 绘制 7 张像素扑克牌
        card_rects = self.layout.get_card_rects(len(state.hand), state.selected_indices)
        for idx, (card, rect) in enumerate(zip(state.hand, card_rects)):
            selected = idx in state.selected_indices
            hovered = is_poker and rect.collidepoint(mouse_pos)
            self._draw_poker_card(surface, card, rect, selected=selected, hovered=hovered, dimmed=not is_poker)

        # 底部操作按钮
        draw_pixel_button(
            surface,
            self.layout.btn_sort_rank,
            "点数",
            NEON_BLUE,
            hovered=self.layout.btn_sort_rank.collidepoint(mouse_pos),
            disabled=not is_poker,
            font_size=10,
        )
        draw_pixel_button(
            surface,
            self.layout.btn_sort_suit,
            "花色",
            NEON_BLUE,
            hovered=self.layout.btn_sort_suit.collidepoint(mouse_pos),
            disabled=not is_poker,
            font_size=10,
        )
        draw_pixel_button(
            surface,
            self.layout.btn_discard,
            f"换牌 ({state.discards_left})",
            NEON_ORANGE,
            hovered=self.layout.btn_discard.collidepoint(mouse_pos),
            disabled=(not is_poker or state.discards_left <= 0 or not state.selected_indices),
            font_size=10,
        )

        # 主动作按钮：阶段 1 为拉杆，阶段 2 为出牌
        if state.phase == "slot_ready":
            draw_pixel_button(
                surface,
                self.layout.btn_play_or_spin,
                "拉动拉杆!",
                NEON_CYAN,
                hovered=self.layout.btn_play_or_spin.collidepoint(mouse_pos),
                font_size=11,
            )
        elif state.phase == "poker":
            draw_pixel_button(
                surface,
                self.layout.btn_play_or_spin,
                "打出牌型!",
                NEON_PINK,
                hovered=self.layout.btn_play_or_spin.collidepoint(mouse_pos),
                disabled=not state.selected_indices,
                font_size=11,
            )
        else:
            draw_pixel_button(
                surface,
                self.layout.btn_play_or_spin,
                "轮盘抉择中",
                BORDER_DIM,
                disabled=True,
                font_size=10,
            )

    def _draw_poker_card(
        self,
        surface: pygame.Surface,
        card,
        rect: pygame.Rect,
        selected: bool,
        hovered: bool,
        dimmed: bool,
    ) -> None:
        # 材质底色与边框
        if card.edition == "gold":
            bg = (52, 42, 18)
            border = NEON_GOLD
        elif card.edition == "overload":
            bg = (56, 18, 34)
            border = NEON_RED
        elif card.edition == "holo":
            bg = (18, 38, 64)
            border = NEON_CYAN
        else:
            bg = (232, 236, 248) if not dimmed else (120, 122, 145)
            border = NEON_CYAN if selected else (TEXT_WHITE if hovered else (88, 92, 130))

        if selected:
            pygame.draw.rect(surface, NEON_GOLD, rect.inflate(2, 2), 1)
        pygame.draw.rect(surface, bg, rect)
        pygame.draw.rect(surface, border, rect, 1)

        suit_col = (230, 42, 86) if card.suit in ("H", "D") else ((24, 24, 42) if card.edition == "normal" else TEXT_WHITE)
        if card.edition != "normal" and card.suit in ("H", "D"):
            suit_col = NEON_PINK

        render_pixel_text(surface, card.rank_label, (rect.x + 4, rect.y + 3), color=suit_col, size=11, bold=True, shadow=None)
        draw_suit_icon(surface, card.suit, rect.centerx, rect.centery + 2, suit_col)

        if card.edition != "normal":
            tag = {"gold": "金", "overload": "x1.5", "holo": "全息"}[card.edition]
            render_pixel_text(surface, tag, (rect.centerx, rect.bottom - 12), color=border, size=9, bold=True, align="midtop")

    def _draw_roulette_zone(
        self,
        surface: pygame.Surface,
        state: GameState,
        mouse_pos: tuple[int, int],
        anim: dict,
    ) -> None:
        active = state.phase in ("roulette_choice", "roulette_spinning")
        draw_neon_panel(surface, self.layout.roulette_panel, border_color=NEON_GOLD if active else BORDER_DIM, bg_color=BG_PANEL, glow=active)
        render_pixel_text(
            surface,
            "高危霓虹轮盘",
            (self.layout.roulette_panel.centerx, 45),
            color=NEON_GOLD,
            size=10,
            bold=True,
            align="center",
        )

        # 绘制 8 扇区赛博轮盘
        cx, cy = self.layout.wheel_center
        r = self.layout.wheel_radius
        wheel_angle = anim.get("wheel_angle", 0.0)
        n = len(ROULETTE_SECTORS)
        step = math.tau / n

        # 外霓虹环
        pygame.draw.circle(surface, (10, 8, 22), (cx, cy), r + 4)
        pygame.draw.circle(surface, NEON_GOLD if active else BORDER_DIM, (cx, cy), r + 3, 2)

        has_buster = state.has_relic("dealer_buster")
        for i, sec in enumerate(ROULETTE_SECTORS):
            a0 = wheel_angle + i * step - math.pi / 2
            a1 = a0 + step
            col = NEON_GOLD if (sec["id"] == "bust" and has_buster) else sec["color"]
            fill = (col[0] // 2, col[1] // 2, col[2] // 2)
            pts = [(cx, cy)]
            for k in range(7):
                ang = a0 + (a1 - a0) * (k / 6.0)
                pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
            pygame.draw.polygon(surface, fill, pts)
            pygame.draw.polygon(surface, col, pts, 1)

            mid = (a0 + a1) / 2.0
            tx = int(cx + math.cos(mid) * (r * 0.66))
            ty = int(cy + math.sin(mid) * (r * 0.66))
            lbl = "x2.5" if (sec["id"] == "bust" and has_buster) else sec["label"]
            render_pixel_text(surface, lbl, (tx, ty), color=TEXT_WHITE, size=9, bold=True, align="center")

        # 轮盘中心轴 & 顶部指针
        pygame.draw.circle(surface, BG_PANEL, (cx, cy), 12)
        pygame.draw.circle(surface, NEON_CYAN, (cx, cy), 12, 1)
        render_pixel_text(surface, "赌", (cx, cy), color=NEON_GOLD, size=10, bold=True, align="center")
        pygame.draw.polygon(surface, NEON_GOLD, [(cx - 6, cy - r - 8), (cx + 6, cy - r - 8), (cx, cy - r + 2)])

        # 当前彩池展示框
        pot_rect = pygame.Rect(468, 206, 150, 56)
        draw_neon_panel(surface, pot_rect, border_color=NEON_GOLD if state.pending_pot > 0 else BORDER_DIM, bg_color=BG_PANEL_ALT)
        render_pixel_text(surface, "当前彩池 (待入账)", (pot_rect.centerx, 212), color=TEXT_DIM, size=9, align="midtop")
        render_pixel_text(
            surface,
            format_num(state.pending_pot),
            (pot_rect.centerx, 227),
            color=NEON_GOLD if state.pending_pot > 0 else TEXT_DIM,
            size=16,
            bold=True,
            align="midtop",
        )
        if state.roulette_last_result:
            render_pixel_text(surface, state.roulette_last_result[:18], (pot_rect.centerx, 248), color=NEON_LIME, size=9, align="midtop")
        elif state.roulette_streak > 0:
            render_pixel_text(surface, f"连赌连胜 x{state.roulette_streak}!", (pot_rect.centerx, 248), color=NEON_PINK, size=9, align="midtop")

        # 两个轮盘决策按钮
        can_choose = state.phase == "roulette_choice"
        draw_pixel_button(
            surface,
            self.layout.btn_bank,
            "直接入账 [ENTER]",
            NEON_LIME,
            hovered=self.layout.btn_bank.collidepoint(mouse_pos),
            disabled=not can_choose,
            font_size=11,
        )
        gamble_lbl = f"继续连赌! (第{state.roulette_streak + 1}次)" if state.roulette_streak > 0 else "压上轮盘豪赌!"
        draw_pixel_button(
            surface,
            self.layout.btn_gamble,
            gamble_lbl,
            NEON_PINK,
            hovered=self.layout.btn_gamble.collidepoint(mouse_pos),
            disabled=(not can_choose or state.pending_pot <= 0),
            font_size=11,
        )

    def _draw_hover_tooltip(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        title = ""
        desc = ""
        accent = NEON_CYAN

        for i, rect in enumerate(self.layout.relic_rects):
            if i < len(state.relics) and rect.collidepoint(mouse_pos):
                rdef = RELIC_DEFS[state.relics[i]]
                title = f"遗物：{rdef.name}"
                desc = rdef.desc
                accent = rdef.color
                break

        if not title:
            for r in range(3):
                for c in range(5):
                    if self.layout.slot_cell_rects[r][c].collidepoint(mouse_pos):
                        sdef = SYMBOL_DEFS[state.grid[r][c]]
                        title = f"符号：{sdef.name} (基础 +{sdef.base_chips})"
                        desc = sdef.desc
                        accent = sdef.color
                        break

        if not title:
            return

        tw, th = 220, 44
        tx = min(LOGICAL_W - tw - 8, max(8, mouse_pos[0] + 10))
        ty = min(LOGICAL_H - th - 8, max(38, mouse_pos[1] + 10))
        box = pygame.Rect(tx, ty, tw, th)
        draw_neon_panel(surface, box, border_color=accent, bg_color=(12, 10, 28), glow=True)
        render_pixel_text(surface, title, (box.x + 6, box.y + 5), color=accent, size=10, bold=True)
        # 简单折行
        line1 = desc[:22]
        line2 = desc[22:44]
        render_pixel_text(surface, line1, (box.x + 6, box.y + 19), color=TEXT_WHITE, size=9)
        if line2:
            render_pixel_text(surface, line2, (box.x + 6, box.y + 30), color=TEXT_WHITE, size=9)

    def _draw_shop(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        # 顶栏
        pygame.draw.rect(surface, (12, 10, 28), (0, 0, LOGICAL_W, 44))
        pygame.draw.line(surface, NEON_GOLD, (0, 43), (LOGICAL_W, 43))
        render_pixel_text(surface, f"黑市义体商店  //  已通关第 {state.ante} 关", (16, 8), color=NEON_GOLD, size=14, bold=True)
        render_pixel_text(surface, state.status_banner, (16, 27), color=TEXT_DIM, size=10)
        render_pixel_text(surface, f"持有现金: ${state.cash}", (LOGICAL_W - 16, 12), color=NEON_LIME, size=15, bold=True, align="topright")

        # 已装备遗物状态条
        render_pixel_text(
            surface,
            f"已装备遗物 ({len(state.relics)}/{state.MAX_RELICS}): "
            + (" / ".join(RELIC_DEFS[r].name for r in state.relics) if state.relics else "暂无"),
            (22, 54),
            color=NEON_PURPLE,
            size=10,
        )
        render_pixel_text(
            surface,
            f"老虎机符号池:{len(state.symbol_pool)}   永久倍率:+{state.permanent_mult:.1f}x",
            (LOGICAL_W - 22, 54),
            color=NEON_CYAN,
            size=10,
            align="topright",
        )

        # 3x3 商品卡片
        kind_labels = {
            "relic": "遗物芯片",
            "symbol": "老虎机符号",
            "card_upgrade": "牌组改造",
            "hand_upgrade": "牌型升级",
            "purge_virus": "盘面净化",
            "perm_mult": "永久强化",
        }
        for i, (offer, rect) in enumerate(zip(state.shop_offers, self.layout.shop_offer_rects)):
            hov = (not offer.sold) and rect.collidepoint(mouse_pos)
            can_buy = (not offer.sold) and state.cash >= offer.price
            border = (64, 60, 88) if offer.sold else (TEXT_WHITE if hov else offer.color)
            bg = (18, 16, 30) if offer.sold else (BG_PANEL_ALT if hov else BG_PANEL)
            draw_neon_panel(surface, rect, border_color=border, bg_color=bg, glow=hov)

            # 类型标签与价格
            ktxt = kind_labels.get(offer.kind, "黑市货")
            render_pixel_text(surface, ktxt, (rect.x + 6, rect.y + 5), color=offer.color if not offer.sold else TEXT_DIM, size=9)
            price_txt = "已售罄" if offer.sold else f"${offer.price}"
            price_col = TEXT_DIM if offer.sold else (NEON_LIME if can_buy else NEON_RED)
            render_pixel_text(surface, price_txt, (rect.right - 6, rect.y + 5), color=price_col, size=11, bold=True, align="topright")

            render_pixel_text(surface, offer.title, (rect.x + 6, rect.y + 18), color=TEXT_WHITE if not offer.sold else TEXT_DIM, size=11, bold=True)
            lines = self._wrap_text(offer.desc, 182, 9)
            for li, line in enumerate(lines[:2]):
                render_pixel_text(surface, line, (rect.x + 6, rect.y + 34 + li * 13), color=TEXT_DIM, size=9)

        draw_pixel_button(
            surface,
            self.layout.btn_reroll,
            f"刷新货架 (${state.reroll_cost})",
            NEON_CYAN,
            hovered=self.layout.btn_reroll.collidepoint(mouse_pos),
            disabled=state.cash < state.reroll_cost,
            font_size=12,
        )
        draw_pixel_button(
            surface,
            self.layout.btn_next_ante,
            f"进入第 {state.ante + 1} 关 >>>",
            NEON_GOLD,
            hovered=self.layout.btn_next_ante.collidepoint(mouse_pos),
            font_size=12,
        )

    def _draw_end_screen(self, surface: pygame.Surface, state: GameState, mouse_pos: tuple[int, int]) -> None:
        is_win = state.screen == "victory"
        panel = pygame.Rect(110, 54, 420, 260)
        accent = NEON_GOLD if is_win else NEON_RED
        draw_neon_panel(surface, panel, border_color=accent, bg_color=(14, 12, 32), glow=True)

        title = "终极千王 // 通关成功！" if is_win else "筹码耗尽 // 赌局终结"
        render_pixel_text(surface, title, (panel.centerx, 82), color=accent, size=20, bold=True, align="center")
        render_pixel_text(surface, state.status_banner, (panel.centerx, 114), color=TEXT_WHITE, size=10, align="center")

        stats = [
            f"抵达关卡：第 {state.ante} 关 ({state.get_ante_name()})",
            f"本局累计总筹码：{format_num(state.total_earned)}",
            f"单回合最高爆发：{format_num(state.best_single_turn)}",
            f"装备遗物数量：{len(state.relics)} / {state.MAX_RELICS}",
        ]
        for idx, line in enumerate(stats):
            render_pixel_text(surface, line, (panel.centerx, 146 + idx * 24), color=NEON_CYAN, size=12, align="center")

        if is_win:
            draw_pixel_button(
                surface,
                self.layout.btn_restart,
                "重新开局",
                NEON_CYAN,
                hovered=self.layout.btn_restart.collidepoint(mouse_pos),
                font_size=12,
            )
            draw_pixel_button(
                surface,
                self.layout.btn_endless,
                "挑战无尽超频 >>>",
                NEON_GOLD,
                hovered=self.layout.btn_endless.collidepoint(mouse_pos),
                font_size=12,
            )
        else:
            again_rect = pygame.Rect(panel.centerx - 85, 264, 170, 36)
            self.layout.btn_restart = again_rect
            draw_pixel_button(
                surface,
                again_rect,
                "再来一局 [ENTER]",
                NEON_PINK,
                hovered=again_rect.collidepoint(mouse_pos),
                font_size=13,
            )

    def _draw_help_overlay(self, surface: pygame.Surface) -> None:
        dim = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
        dim.fill((6, 5, 16, 210))
        surface.blit(dim, (0, 0))

        box = pygame.Rect(68, 36, 504, 288)
        draw_neon_panel(surface, box, border_color=NEON_CYAN, bg_color=(16, 14, 38), glow=True)
        render_pixel_text(surface, "《霓虹赌局》玩法与构筑指南", (box.centerx, 52), color=NEON_GOLD, size=15, bold=True, align="center")

        lines = [
            "【核心三段式爽感循环】",
            "1. 老虎机阶段：点击拉杆(或按 SPACE)，3×5 盘面触发符号联动，积累本回合筹码底分。",
            "2. 扑克牌阶段：选择 1~5 张手牌打出牌型(或换牌)，牌型倍率直接乘算老虎机底分！",
            "3. 霓虹轮盘阶段：可直接稳健入账，或压上全部彩池转轮盘，冲刺 x2 / x3 / x5 连赌翻倍！",
            "",
            "【卡牌材质与流派构筑】",
            "• 霓虹金卡：计分时额外 +35 筹码并送 $8 黑市现金。",
            "• 过载红卡：计分时提供 x1.5 独立乘算倍率，多张连乘指数爆炸！",
            "• 全息蓝卡：重新触发一次点数并直接 +2.0 倍率。",
            "• 鼠标悬停在遗物芯片或老虎机格子上，可随时查看详细联动说明。",
            "",
            "【快捷键】SPACE 拉杆/转轮盘   ENTER 出牌/入账   H 开关帮助   C 开关CRT   M 静音   F11 全屏",
        ]
        for idx, line in enumerate(lines):
            col = NEON_CYAN if line.startswith("【") else TEXT_WHITE
            render_pixel_text(surface, line, (86, 80 + idx * 18), color=col, size=10)

        render_pixel_text(surface, "按 H 或点击任意处关闭指南", (box.centerx, 306), color=NEON_GOLD, size=10, align="center")

    def _wrap_text(self, text: str, max_width: int, size: int) -> list[str]:
        from .constants import get_font

        font = get_font(size, bold=False)
        lines: list[str] = []
        cur = ""
        for ch in text:
            if font.size(cur + ch)[0] <= max_width:
                cur += ch
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        return lines
