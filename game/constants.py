"""《霓虹赌局》常量、配色板、波次配置与带缓存的像素文字渲染器。"""

from __future__ import annotations

import os
from collections import OrderedDict
import pygame

# 逻辑画布 640x360 (16:9)，2x 整数倍放大保证像素绝对锐利
LOGICAL_W = 640
LOGICAL_H = 360
DEFAULT_SCALE = 2
WINDOW_W = LOGICAL_W * DEFAULT_SCALE
WINDOW_H = LOGICAL_H * DEFAULT_SCALE
FPS = 60

GAME_TITLE = "霓虹赌局 // CYBER SLOTBOUND"

# 赛博霓虹配色板
BG_DEEP = (8, 7, 18)
BG_ARENA = (12, 11, 28)
BG_PANEL = (16, 15, 36)
BG_PANEL_ALT = (24, 21, 52)
BG_CARD = (28, 24, 58)
BORDER_DIM = (58, 54, 102)

NEON_CYAN = (0, 245, 212)
NEON_PINK = (255, 42, 133)
NEON_GOLD = (255, 209, 102)
NEON_PURPLE = (170, 102, 255)
NEON_LIME = (56, 255, 122)
NEON_RED = (255, 56, 86)
NEON_BLUE = (64, 178, 255)
NEON_ORANGE = (255, 148, 56)

TEXT_WHITE = (244, 247, 255)
TEXT_DIM = (154, 152, 192)
TEXT_DARK = (16, 14, 30)

# 10 波主线防线 + 第 5 / 10 波大型 Boss，之后进入无尽超频模式
WAVE_CONFIGS = [
    {"wave": 1, "name": "霓虹街头", "count": 7, "hp_scale": 1.0, "reward": 35, "boss": None},
    {"wave": 2, "name": "暗网巡逻队", "count": 10, "hp_scale": 1.35, "reward": 42, "boss": None},
    {"wave": 3, "name": "芯片走私线", "count": 13, "hp_scale": 1.75, "reward": 50, "boss": None},
    {"wave": 4, "name": "义体安保网", "count": 16, "hp_scale": 2.3, "reward": 58, "boss": None},
    {"wave": 5, "name": "BOSS: 监视母体", "count": 12, "hp_scale": 3.0, "reward": 85, "boss": "beholder"},
    {"wave": 6, "name": "高压金库层", "count": 18, "hp_scale": 3.8, "reward": 72, "boss": None},
    {"wave": 7, "name": "黑冰防火墙", "count": 20, "hp_scale": 4.9, "reward": 82, "boss": None},
    {"wave": 8, "name": "超频猎杀群", "count": 23, "hp_scale": 6.4, "reward": 92, "boss": None},
    {"wave": 9, "name": "庄家禁卫军", "count": 26, "hp_scale": 8.2, "reward": 108, "boss": None},
    {"wave": 10, "name": "终极BOSS: 庄家AI", "count": 16, "hp_scale": 10.5, "reward": 160, "boss": "dealer_ai"},
]


def get_wave_info(wave: int) -> dict:
    if wave <= len(WAVE_CONFIGS):
        return WAVE_CONFIGS[wave - 1]
    extra = wave - len(WAVE_CONFIGS)
    return {
        "wave": wave,
        "name": f"无尽超频 #{extra}",
        "count": 22 + extra * 3,
        "hp_scale": round(10.5 * (1.42 ** extra), 2),
        "reward": 120 + extra * 20,
        "boss": "dealer_ai" if extra % 3 == 0 else None,
    }


_FONT_CACHE: dict[tuple[int, bool], pygame.font.Font] = {}
_TEXT_CACHE: OrderedDict[tuple[str, int, bool, tuple[int, int, int], tuple[int, int, int] | None], pygame.Surface] = OrderedDict()
_TEXT_CACHE_MAX = 600
_FONT_PATH: str | None = None


def _resolve_cjk_font_path() -> str | None:
    global _FONT_PATH
    if _FONT_PATH is not None:
        return _FONT_PATH if _FONT_PATH else None
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            _FONT_PATH = path
            return path
    matched = pygame.font.match_font("microsoftyahei,simhei,pingfangsc,notosanscjk")
    _FONT_PATH = matched or ""
    return matched


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    effective_bold = bold and size >= 12
    key = (size, effective_bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = _resolve_cjk_font_path()
    if path:
        font = pygame.font.Font(path, size)
    else:
        font = pygame.font.SysFont("consolas", size, bold=effective_bold)
    font.set_bold(effective_bold)
    _FONT_CACHE[key] = font
    return font


def render_pixel_text(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    color: tuple[int, int, int] = TEXT_WHITE,
    size: int = 11,
    bold: bool = False,
    shadow: tuple[int, int, int] | None = (6, 4, 14),
    align: str = "topleft",
) -> pygame.Rect:
    """带 LRU 缓存的像素风文字渲染，遵循 pygame-core 性能规范。"""
    key = (text, size, bold, color, shadow)
    cached = _TEXT_CACHE.get(key)
    if cached is None:
        font = get_font(size, bold=bold)
        aa = size >= 16
        fg = font.render(text, aa, color)
        if shadow is not None:
            sh = font.render(text, aa, shadow)
            cached = pygame.Surface((fg.get_width() + 1, fg.get_height() + 1), pygame.SRCALPHA)
            cached.blit(sh, (1, 1))
            cached.blit(fg, (0, 0))
        else:
            cached = fg
        _TEXT_CACHE[key] = cached
        if len(_TEXT_CACHE) > _TEXT_CACHE_MAX:
            _TEXT_CACHE.popitem(last=False)
    else:
        _TEXT_CACHE.move_to_end(key)

    rect = cached.get_rect(**{align: pos})
    surface.blit(cached, rect)
    return rect


def wrap_pixel_text(text: str, max_width: int, size: int = 9) -> list[str]:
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


def format_num(value: float | int) -> str:
    n = int(round(value))
    if abs(n) >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if abs(n) >= 10_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:,}"
