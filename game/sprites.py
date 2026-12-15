"""《霓虹赌局》纯程序化像素点阵精灵库：英雄职业、赛博敌人、Boss、老虎机符号与 UI 组件。"""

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

# 12x10 像素点阵图案库（英雄 / 符号 / 敌人 共用统一像素语言）
PIXEL_PATTERNS: dict[str, tuple[list[str], dict[str, tuple[int, int, int]]]] = {
    # 五大主力赛博英雄 / 老虎机英雄符号
    "blade": (
        [
            "........CC..",
            ".......CC...",
            "...PP.CC....",
            "..PWWCC.....",
            "..PPPPC.....",
            ".PPPPPPP....",
            "..PP..PP....",
            "..PP..PP....",
            ".CC....CC...",
            "............",
        ],
        {"P": NEON_PINK, "C": NEON_CYAN, "W": TEXT_WHITE},
    ),
    "gunner": (
        [
            "....CCCC....",
            "...CWWWWC...",
            "...CCCCCC...",
            "..CCGGGGGGGG",
            ".CCCGGGGGGYY",
            "..CCCCCC....",
            "..CC..CC....",
            "..CC..CC....",
            ".BB....BB...",
            "............",
        ],
        {"C": NEON_CYAN, "B": NEON_BLUE, "W": TEXT_WHITE, "G": (130, 145, 175), "Y": NEON_GOLD},
    ),
    "hacker": (
        [
            "...LLLLLL...",
            "..LKKKKKKL..",
            "..LKLLLLKL..",
            "..LKKKKKKL..",
            "...PPPPPP...",
            "..PPWWWWPP..",
            ".PPP....PPP.",
            "..PP....PP..",
            "..LL....LL..",
            "............",
        ],
        {"L": NEON_LIME, "P": NEON_PURPLE, "K": (16, 12, 32), "W": NEON_CYAN},
    ),
    "mech": (
        [
            "..OOOOOOOO..",
            ".OOWWWWWWO..",
            ".OOOOOOOOOO.",
            "OOOGGGGGGOOO",
            "OOOGGGGGGOOO",
            ".OOOOOOOOOO.",
            ".OOO....OOO.",
            ".OOO....OOO.",
            "RRRR....RRRR",
            "............",
        ],
        {"O": NEON_ORANGE, "W": NEON_CYAN, "G": (70, 75, 110), "R": NEON_RED},
    ),
    "drone": (
        [
            ".CC......CC.",
            "..CC....CC..",
            "...BBBBBB...",
            "..BWWWWWWB..",
            ".BBWWPPWWBB.",
            "..BBBBBBBB..",
            "...BB..BB...",
            "..GG....GG..",
            "............",
            "............",
        ],
        {"C": NEON_CYAN, "B": NEON_BLUE, "W": TEXT_WHITE, "P": NEON_PINK, "G": NEON_GOLD},
    ),
    # 功能型老虎机符号
    "gold": (
        [
            "....GGGG....",
            "..GGWWWWGG..",
            ".GGWWGGWWGG.",
            ".GGWGGGGWGG.",
            ".GGWGGGGWGG.",
            ".GGWWGGWWGG.",
            "..GGWWWWGG..",
            "....GGGG....",
            "............",
            "............",
        ],
        {"G": NEON_GOLD, "W": (255, 248, 200)},
    ),
    "cannon": (
        [
            ".....RR.....",
            "....RRRR....",
            "..RRWWWW....",
            ".RRRRRRRRRR.",
            "RRWWWWWWWWYY",
            ".RRRRRRRRRR.",
            "..RR....RR..",
            ".OO......OO.",
            "............",
            "............",
        ],
        {"R": NEON_RED, "W": TEXT_WHITE, "Y": NEON_GOLD, "O": NEON_ORANGE},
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
            "..GGGG......",
            "............",
        ],
        {"G": NEON_GOLD, "W": TEXT_WHITE},
    ),
    "wild": (
        [
            "..CC....PP..",
            ".CWWC..PWWP.",
            ".CWWCPPPWWP.",
            "..CWWWWWWP..",
            "...GGGGGG...",
            "..PWWWWWWC..",
            ".PWWPCCCWWC.",
            ".PWWP..CWWC.",
            "..PP....CC..",
            "............",
        ],
        {"C": NEON_CYAN, "P": NEON_PINK, "G": NEON_GOLD, "W": TEXT_WHITE},
    ),
    "scrap": (
        [
            "............",
            "...DD..DD...",
            "..DDDDDDDD..",
            "..DDKDDKDD..",
            "...DDDDDD...",
            "..DD.DD.DD..",
            "...DD..DD...",
            "............",
            "............",
            "............",
        ],
        {"D": (110, 110, 138), "K": (30, 28, 48)},
    ),
    # 敌方赛博单位与 Boss
    "enemy_hound": (
        [
            "............",
            "....RRRR....",
            "..RRRRRRYY..",
            ".RRRRRRRRRR.",
            ".RRKRRRRKRR.",
            "..RRRRRRRR..",
            "..RR....RR..",
            ".RR......RR.",
            "............",
            "............",
        ],
        {"R": NEON_RED, "Y": NEON_GOLD, "K": (20, 12, 32)},
    ),
    "enemy_trooper": (
        [
            "...PPPPPP...",
            "..PRRRRRRP..",
            "..PPWWWWPP..",
            ".PPPPPPPPPP.",
            "GGPPPPPPPP..",
            "..PPPPPPPP..",
            "..PP....PP..",
            ".PP......PP.",
            "............",
            "............",
        ],
        {"P": NEON_PURPLE, "R": NEON_RED, "W": NEON_GOLD, "G": (160, 165, 190)},
    ),
    "enemy_shield": (
        [
            ".CC.OOOOOO..",
            ".CC.OOWWOO..",
            "CCC.OOOOOO..",
            "CCC.OORROO..",
            "CCC.OOOOOO..",
            "CCC.OOOOOO..",
            ".CC.OO..OO..",
            ".CC.OO..OO..",
            "............",
            "............",
        ],
        {"C": NEON_CYAN, "O": NEON_ORANGE, "W": TEXT_WHITE, "R": NEON_RED},
    ),
    "boss_beholder": (
        [
            "..PP....PP..",
            ".PPPPPPPPPP.",
            "PPPWWWWWWPPP",
            "PPWWWRRWWWPP",
            "PPWWRKKRWWPP",
            "PPWWWRRWWWPP",
            "PPPWWWWWWPPP",
            ".PPPPPPPPPP.",
            "..PP.PP.PP..",
            ".PP..PP..PP.",
        ],
        {"P": NEON_PURPLE, "W": TEXT_WHITE, "R": NEON_RED, "K": (16, 8, 28)},
    ),
    "boss_dealer": (
        [
            ".GG.GGGG.GG.",
            ".GGGGGGGGGG.",
            "RRGWWWWWWGRR",
            "RRGWKKKKWGRR",
            "RRGWKRRKWGRR",
            "RRGWWWWWWGRR",
            ".GGGGGGGGGG.",
            ".PPGGGGGGPP.",
            "..PP....PP..",
            ".RR......RR.",
        ],
        {"G": NEON_GOLD, "R": NEON_RED, "W": TEXT_WHITE, "K": (16, 10, 28), "P": NEON_PINK},
    ),
}

_SPRITE_CACHE: dict[tuple[str, int, bool], pygame.Surface] = {}


def get_sprite(sprite_id: str, pixel_size: int = 2, flash_white: bool = False) -> pygame.Surface:
    key = (sprite_id, pixel_size, flash_white)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    pattern, palette = PIXEL_PATTERNS.get(sprite_id, PIXEL_PATTERNS["gold"])
    rows = len(pattern)
    cols = len(pattern[0])
    surf = pygame.Surface((cols * pixel_size, rows * pixel_size), pygame.SRCALPHA)
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch in palette:
                col = TEXT_WHITE if flash_white else palette[ch]
                pygame.draw.rect(surf, col, (c * pixel_size, r * pixel_size, pixel_size, pixel_size))
    _SPRITE_CACHE[key] = surf
    return surf


def draw_neon_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: tuple[int, int, int] = BORDER_DIM,
    bg_color: tuple[int, int, int] = BG_PANEL,
    glow: bool = False,
) -> None:
    pygame.draw.rect(surface, bg_color, rect)
    if glow:
        gcol = (border_color[0] // 3, border_color[1] // 3, border_color[2] // 3)
        pygame.draw.rect(surface, gcol, rect.inflate(2, 2), 1)
    pygame.draw.rect(surface, border_color, rect, 1)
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
    active: bool = False,
    font_size: int = 11,
    sub_label: str = "",
) -> None:
    if disabled:
        bg = (20, 18, 36)
        border = (56, 54, 82)
        txt_col = (94, 92, 126)
    elif active:
        bg = (min(255, accent[0] // 2), min(255, accent[1] // 2), min(255, accent[2] // 2))
        border = TEXT_WHITE
        txt_col = TEXT_WHITE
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
        render_pixel_text(surface, sub_label, (rect.centerx, rect.centery + 6), color=TEXT_WHITE if not disabled else txt_col, size=9, align="center")
    else:
        render_pixel_text(surface, label, rect.center, color=txt_col, size=font_size, bold=True, align="center")
