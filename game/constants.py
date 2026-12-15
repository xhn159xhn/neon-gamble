"""《霓虹赌局》常量、配色板、关卡配置与像素字体管理。"""

from __future__ import annotations

import os
import pygame

# 逻辑像素画布分辨率 (16:9)，2x 整数倍放大呈现锐利像素质感
LOGICAL_W = 640
LOGICAL_H = 360
DEFAULT_SCALE = 2
WINDOW_W = LOGICAL_W * DEFAULT_SCALE
WINDOW_H = LOGICAL_H * DEFAULT_SCALE
FPS = 60

GAME_TITLE = "霓虹赌局 // NEON GAMBLE"

# 赛博霓虹地下赌场配色板
BG_DEEP = (8, 7, 20)
BG_PANEL = (16, 14, 36)
BG_PANEL_ALT = (23, 19, 50)
BG_CARD = (26, 22, 54)
BORDER_DIM = (58, 52, 102)

NEON_CYAN = (0, 245, 212)
NEON_PINK = (255, 42, 133)
NEON_GOLD = (255, 209, 102)
NEON_PURPLE = (165, 94, 255)
NEON_LIME = (56, 255, 122)
NEON_RED = (255, 56, 86)
NEON_BLUE = (64, 178, 255)
NEON_ORANGE = (255, 148, 56)

TEXT_WHITE = (242, 246, 255)
TEXT_DIM = (150, 148, 188)
TEXT_DARK = (16, 14, 32)

# 8 关主线盲注目标，通关后进入无尽超频模式
ANTE_TARGETS = [
    {"ante": 1, "name": "霓虹入口", "target": 260, "reward": 28, "boss": None},
    {"ante": 2, "name": "黑市大厅", "target": 620, "reward": 35, "boss": None},
    {"ante": 3, "name": "芯片贵宾厅", "target": 1500, "reward": 42, "boss": None},
    {"ante": 4, "name": "暗网赌场", "target": 3600, "reward": 50, "boss": "首回合弃牌 -1"},
    {"ante": 5, "name": "超频金库", "target": 8500, "reward": 60, "boss": None},
    {"ante": 6, "name": "全息轮盘厅", "target": 20000, "reward": 72, "boss": None},
    {"ante": 7, "name": "赛博千王殿", "target": 48000, "reward": 88, "boss": None},
    {"ante": 8, "name": "终极庄家 AI", "target": 120000, "reward": 120, "boss": "终极盲注：高倍率决战"},
]


def get_ante_info(ante: int) -> dict:
    """获取指定关卡的信息，超过 8 关后自动生成无尽模式目标。"""
    if ante <= len(ANTE_TARGETS):
        return ANTE_TARGETS[ante - 1]
    extra = ante - len(ANTE_TARGETS)
    target = int(120000 * (2.6 ** extra))
    return {
        "ante": ante,
        "name": f"无尽超频 #{extra}",
        "target": target,
        "reward": 100 + extra * 25,
        "boss": "无尽高压局",
    }


_FONT_CACHE: dict[tuple[int, bool], pygame.font.Font] = {}
_FONT_PATH: str | None = None


def _resolve_cjk_font_path() -> str | None:
    """查找系统可用的清晰中文字体路径。"""
    global _FONT_PATH
    if _FONT_PATH is not None:
        return _FONT_PATH if _FONT_PATH else None

    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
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
    """获取缓存字体对象，用于像素画布渲染。"""
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = _resolve_cjk_font_path()
    if path:
        font = pygame.font.Font(path, size)
    else:
        font = pygame.font.SysFont("consolas", size, bold=bold)
    font.set_bold(bold)
    _FONT_CACHE[key] = font
    return font


def render_pixel_text(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    color: tuple[int, int, int] = TEXT_WHITE,
    size: int = 12,
    bold: bool = False,
    shadow: tuple[int, int, int] | None = (6, 4, 14),
    align: str = "topleft",
) -> pygame.Rect:
    """在像素画布上渲染带 1px 阴影的清晰像素风格文字。"""
    # 11px 以下中文关闭伪粗体，避免低像素下笔画粘连
    effective_bold = bold and size >= 12
    font = get_font(size, bold=effective_bold)
    aa = size >= 16
    txt_surf = font.render(text, aa, color)
    rect = txt_surf.get_rect(**{align: pos})
    if shadow is not None:
        sh_surf = font.render(text, aa, shadow)
        surface.blit(sh_surf, (rect.x + 1, rect.y + 1))
    surface.blit(txt_surf, rect)
    return rect


def format_num(value: float | int) -> str:
    """格式化大数字，保留爽游高倍率视觉冲击力。"""
    n = int(round(value))
    if abs(n) >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if abs(n) >= 10_000_000:
        return f"{n / 1_000_000:.1f}M"
    return f"{n:,}"
