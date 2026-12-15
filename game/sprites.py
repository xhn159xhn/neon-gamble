"""《霓虹赌局》纯程序化像素点阵精灵图标库与赛博 UI 绘制辅助。"""

from __future__ import annotations

import pygame

from .constants import (
    BG_PANEL,
    BORDER_DIM,
    NEON_BLUE,
    NEON_CYAN,
    NEON_GOLD,
    NEON_LIME,
    NEON_ORANGE,
    NEON_PINK,
    NEON_PURPLE,
    NEON_RED,
    TEXT_WHITE,
    render_pixel_text,
)

# 12x12 像素图标点阵模板（每个字符映射到调色板颜色）
PIXEL_PATTERNS: dict[str, tuple[list[str], dict[str, tuple[int, int, int]]]] = {
    "cherry": (
        [
            "......GG....",
            ".....G..G...",
            "....G....G..",
            "...G.....G..",
            "..RRR...RRR.",
            ".RRWRR.RRWRR",
            ".RRRRR.RRRRR",
            ".RRRRR.RRRRR",
            "..RRR...RRR.",
            "............",
        ],
        {"G": NEON_LIME, "R": NEON_PINK, "W": TEXT_WHITE},
    ),
    "chip": (
        [
            "..CCCCCCCC..",
            ".C..CCCC..C.",
            "C.CCCCCCCC.C",
            "C.CCGGGGCC.C",
            "C.CCGWWGCC.C",
            "C.CCGWWGCC.C",
            "C.CCGGGGCC.C",
            "C.CCCCCCCC.C",
            ".C..CCCC..C.",
            "..CCCCCCCC..",
        ],
        {"C": NEON_CYAN, "G": (20, 45, 75), "W": NEON_GOLD},
    ),
    "diamond": (
        [
            "....CCCC....",
            "...CWWWWC...",
            "..CCWWWWCC..",
            ".CCCBBBBCCC.",
            "CCCCBBBBCCCC",
            ".CCCBBBBCCC.",
            "..CCBBBBCC..",
            "...CCBBCC...",
            "....CCCC....",
            ".....CC.....",
        ],
        {"C": NEON_CYAN, "B": NEON_BLUE, "W": TEXT_WHITE},
    ),
    "seven": (
        [
            ".GGGGGGGGGG.",
            ".GWWWWWWWWG.",
            ".GGGGGGGGGG.",
            ".......GGG..",
            "......GGG...",
            ".....GGG....",
            "....GGG.....",
            "...GGG......",
            "...GGG......",
            "..GGGG......",
        ],
        {"G": NEON_GOLD, "W": TEXT_WHITE},
    ),
    "magnet": (
        [
            ".RR......RR.",
            ".RR......RR.",
            ".WW......WW.",
            ".PP......PP.",
            ".PP......PP.",
            ".PP......PP.",
            ".PPP....PPP.",
            "..PPPPPPPP..",
            "...PPPPPP...",
            "............",
        ],
        {"R": NEON_RED, "W": TEXT_WHITE, "P": NEON_PINK},
    ),
    "battery": (
        [
            "....GGGG....",
            "..GGGGGGGG..",
            "..G......G..",
            "..G.LLLL.G..",
            "..G.LWWL.G..",
            "..G.LLLL.G..",
            "..G.LLLL.G..",
            "..G.LLLL.G..",
            "..G......G..",
            "..GGGGGGGG..",
        ],
        {"G": NEON_CYAN, "L": NEON_LIME, "W": TEXT_WHITE},
    ),
    "cat": (
        [
            ".GG......GG.",
            ".GGG....GGG.",
            ".GGGGGGGGGG.",
            ".GGWWGGWWGG.",
            ".GGKKGGKKGG.",
            ".GGGGPPGGGG.",
            "..GGGGGGGG..",
            "..GGCCCCGG..",
            "...GGGGGG...",
            "............",
        ],
        {"G": NEON_GOLD, "W": TEXT_WHITE, "K": (16, 14, 32), "P": NEON_PINK, "C": NEON_RED},
    ),
    "bomb": (
        [
            ".......YY...",
            "......O.....",
            ".....WW.....",
            "...RRRRRR...",
            "..RRRRRRRR..",
            ".RRRWWWRRRR.",
            ".RRRRRRRRRR.",
            ".RRRRRRRRRR.",
            "..RRRRRRRR..",
            "...RRRRRR...",
        ],
        {"Y": NEON_GOLD, "O": NEON_ORANGE, "W": TEXT_WHITE, "R": NEON_RED},
    ),
    "crown": (
        [
            "............",
            ".G...GG...G.",
            ".GG.GGGG.GG.",
            ".GGGGGGGGGG.",
            ".GPGGCCGGPG.",
            ".GGGGGGGGGG.",
            ".GWWWWWWWWG.",
            ".GGGGGGGGGG.",
            "............",
            "............",
        ],
        {"G": NEON_GOLD, "P": NEON_PINK, "C": NEON_CYAN, "W": TEXT_WHITE},
    ),
    "virus": (
        [
            "..L......L..",
            "...L.LL.L...",
            "..LLLLLLLL..",
            ".LLKLLLLKLL.",
            "LLLLLLLLLLLL",
            ".LLLLKKLLLL.",
            "..LLLLLLLL..",
            "...L.LL.L...",
            "..L......L..",
            "............",
        ],
        {"L": (140, 255, 70), "K": (20, 10, 35)},
    ),
    "dice": (
        [
            ".PPPPPPPPPP.",
            "PWWWWWWWWWWP",
            "PWPPWWWWPPWP",
            "PWPPWWWWPPWP",
            "PWWWWPPWWWWP",
            "PWWWWPPWWWWP",
            "PWPPWWWWPPWP",
            "PWPPWWWWPPWP",
            "PWWWWWWWWWWP",
            ".PPPPPPPPPP.",
        ],
        {"P": NEON_PURPLE, "W": TEXT_WHITE},
    ),
    "void": (
        [
            "...PPPPPP...",
            "..PCCCCCCP..",
            ".PCKKKKKKCP.",
            "PCKKWWWWKKCP",
            "PCKKWKKWKKCP",
            "PCKKWKKWKKCP",
            "PCKKWWWWKKCP",
            ".PCKKKKKKCP.",
            "..PCCCCCCP..",
            "...PPPPPP...",
        ],
        {"P": NEON_PURPLE, "C": NEON_CYAN, "K": (10, 6, 20), "W": NEON_PINK},
    ),
}

_SPRITE_CACHE: dict[tuple[str, int], pygame.Surface] = {}


def get_symbol_sprite(symbol_id: str, pixel_size: int = 2) -> pygame.Surface:
    """将像素模板渲染为指定缩放倍数的 Surface 并缓存。"""
    key = (symbol_id, pixel_size)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    pattern, palette = PIXEL_PATTERNS.get(symbol_id, PIXEL_PATTERNS["chip"])
    rows = len(pattern)
    cols = len(pattern[0])
    surf = pygame.Surface((cols * pixel_size, rows * pixel_size), pygame.SRCALPHA)
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch in palette:
                pygame.draw.rect(
                    surf,
                    palette[ch],
                    (c * pixel_size, r * pixel_size, pixel_size, pixel_size),
                )
    _SPRITE_CACHE[key] = surf
    return surf


def draw_neon_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: tuple[int, int, int] = BORDER_DIM,
    bg_color: tuple[int, int, int] = BG_PANEL,
    glow: bool = False,
) -> None:
    """绘制赛博像素切角面板。"""
    pygame.draw.rect(surface, bg_color, rect)
    if glow:
        glow_col = (border_color[0] // 3, border_color[1] // 3, border_color[2] // 3)
        pygame.draw.rect(surface, glow_col, rect.inflate(2, 2), 1)
    pygame.draw.rect(surface, border_color, rect, 1)
    # 四个角落像素高亮钉
    for cx, cy in (
        (rect.left, rect.top),
        (rect.right - 2, rect.top),
        (rect.left, rect.bottom - 2),
        (rect.right - 2, rect.bottom - 2),
    ):
        pygame.draw.rect(surface, border_color, (cx, cy, 2, 2))


def draw_pixel_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    accent: tuple[int, int, int] = NEON_CYAN,
    hovered: bool = False,
    disabled: bool = False,
    font_size: int = 12,
    sub_label: str = "",
) -> None:
    """绘制带像素高光与悬停荧光反馈的赛博街机按钮。"""
    if disabled:
        bg = (22, 20, 38)
        border = (62, 58, 86)
        txt_col = (100, 98, 130)
    else:
        bg = (min(255, accent[0] // 3), min(255, accent[1] // 3), min(255, accent[2] // 3)) if hovered else (24, 20, 48)
        border = TEXT_WHITE if hovered else accent
        txt_col = TEXT_WHITE if hovered else accent

    pygame.draw.rect(surface, (5, 4, 12), (rect.x + 2, rect.y + 2, rect.w, rect.h))
    pygame.draw.rect(surface, bg, rect)
    pygame.draw.rect(surface, border, rect, 1)
    if not disabled:
        pygame.draw.line(surface, border, (rect.left + 2, rect.top + 1), (rect.right - 3, rect.top + 1))

    if sub_label:
        render_pixel_text(surface, label, (rect.centerx, rect.centery - 5), color=txt_col, size=font_size, bold=True, align="center")
        render_pixel_text(surface, sub_label, (rect.centerx, rect.centery + 7), color=TEXT_WHITE if not disabled else txt_col, size=10, align="center")
    else:
        render_pixel_text(surface, label, rect.center, color=txt_col, size=font_size, bold=True, align="center")


def draw_suit_icon(surface: pygame.Surface, suit: str, cx: int, cy: int, color: tuple[int, int, int]) -> None:
    """在指定中心绘制 7x7 像素扑克花色。"""
    if suit == "S":  # 黑桃
        pts = [(cx, cy - 3), (cx + 3, cy), (cx + 2, cy + 2), (cx - 2, cy + 2), (cx - 3, cy)]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.rect(surface, color, (cx - 1, cy + 2, 3, 2))
    elif suit == "H":  # 红桃
        pygame.draw.rect(surface, color, (cx - 3, cy - 2, 3, 3))
        pygame.draw.rect(surface, color, (cx + 1, cy - 2, 3, 3))
        pygame.draw.polygon(surface, color, [(cx - 3, cy), (cx + 3, cy), (cx, cy + 3)])
    elif suit == "D":  # 方片
        pygame.draw.polygon(surface, color, [(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)])
    else:  # 梅花 C
        pygame.draw.rect(surface, color, (cx - 1, cy - 3, 3, 3))
        pygame.draw.rect(surface, color, (cx - 3, cy - 1, 3, 3))
        pygame.draw.rect(surface, color, (cx + 1, cy - 1, 3, 3))
        pygame.draw.rect(surface, color, (cx - 1, cy + 1, 3, 3))
