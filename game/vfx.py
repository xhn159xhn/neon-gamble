"""《霓虹赌局》像素视觉特效系统：粒子喷泉、漂浮倍率数字、震屏、赛博网格与 CRT 扫描线。"""

from __future__ import annotations

import math
import random
import pygame

from .constants import (
    BG_DEEP,
    LOGICAL_H,
    LOGICAL_W,
    NEON_CYAN,
    NEON_GOLD,
    NEON_PINK,
    NEON_PURPLE,
    render_pixel_text,
)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "color", "size", "life", "max_life", "gravity", "kind")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        color: tuple[int, int, int],
        size: int = 2,
        life: float = 0.7,
        gravity: float = 180.0,
        kind: str = "spark",
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity
        self.kind = kind


class FloatingText:
    __slots__ = ("x", "y", "vy", "text", "color", "size", "life", "max_life")

    def __init__(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int],
        size: int = 12,
        life: float = 0.95,
    ) -> None:
        self.x = x
        self.y = y
        self.vy = -28.0
        self.text = text
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life


class VFXManager:
    """管理全屏视觉反馈，放大赌博爽感。"""

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.flash_timer = 0.0
        self.flash_color = NEON_GOLD
        self.crt_enabled = True
        self.bg_time = 0.0
        self._scanline_surf = self._build_scanlines()

    def _build_scanlines(self) -> pygame.Surface:
        surf = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
        for y in range(0, LOGICAL_H, 2):
            pygame.draw.line(surf, (0, 0, 0, 34), (0, y), (LOGICAL_W, y))
        # 轻度四角暗角
        pygame.draw.rect(surf, (0, 0, 0, 48), (0, 0, LOGICAL_W, 4))
        pygame.draw.rect(surf, (0, 0, 0, 48), (0, LOGICAL_H - 4, LOGICAL_W, 4))
        return surf

    def add_shake(self, intensity: float = 4.0, duration: float = 0.22) -> None:
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_timer = max(self.shake_timer, duration)

    def add_flash(self, color: tuple[int, int, int] = NEON_GOLD, duration: float = 0.18) -> None:
        self.flash_color = color
        self.flash_timer = max(self.flash_timer, duration)

    def spawn_coins(self, x: float, y: float, count: int = 18) -> None:
        for _ in range(count):
            ang = random.uniform(-math.pi * 0.9, -math.pi * 0.1)
            spd = random.uniform(70, 175)
            self.particles.append(
                Particle(
                    x + random.uniform(-6, 6),
                    y + random.uniform(-4, 4),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.choice([NEON_GOLD, (255, 240, 150), (255, 178, 56)]),
                    size=random.choice([2, 3]),
                    life=random.uniform(0.6, 1.15),
                    gravity=290.0,
                    kind="coin",
                )
            )

    def spawn_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int] = NEON_CYAN,
        count: int = 12,
        speed: float = 110.0,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    color,
                    size=random.choice([1, 2, 2]),
                    life=random.uniform(0.28, 0.65),
                    gravity=70.0,
                    kind="spark",
                )
            )

    def spawn_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int] = NEON_GOLD,
        size: int = 12,
        life: float = 0.95,
    ) -> None:
        self.texts.append(FloatingText(x, y, text, color, size=size, life=life))

    def update(self, dt: float) -> None:
        self.bg_time += dt
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0:
                self.shake_intensity = 0.0
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        alive_p: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.kind == "coin" and p.y > LOGICAL_H - 10:
                p.y = LOGICAL_H - 10
                p.vy *= -0.45
                p.vx *= 0.8
            alive_p.append(p)
        self.particles = alive_p[-420:]

        alive_t: list[FloatingText] = []
        for t in self.texts:
            t.life -= dt
            if t.life <= 0:
                continue
            t.y += t.vy * dt
            t.vy *= 0.94
            alive_t.append(t)
        self.texts = alive_t[-40:]

    def get_shake_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0 or self.shake_intensity <= 0:
            return (0, 0)
        mag = int(self.shake_intensity * (0.4 + 0.6 * min(1.0, self.shake_timer * 4)))
        if mag <= 0:
            return (0, 0)
        return (random.randint(-mag, mag), random.randint(-mag, mag))

    def draw_background(self, surface: pygame.Surface) -> None:
        """绘制赛博霓虹地下赌场动态像素背景。"""
        surface.fill(BG_DEEP)

        # 顶部暗紫光晕条带
        for i in range(6):
            h = 18
            alpha_col = (14 + i * 2, 10 + i * 2, 32 + i * 4)
            pygame.draw.rect(surface, alpha_col, (0, i * h, LOGICAL_W, h))

        # 底部赛博透视网格线
        horizon = 250
        grid_col = (34, 24, 68)
        for i in range(1, 9):
            # 透视加速向下滚
            prog = ((i / 8.0) + (self.bg_time * 0.14)) % 1.0
            y = horizon + int((prog ** 1.9) * (LOGICAL_H - horizon))
            pygame.draw.line(surface, grid_col, (0, y), (LOGICAL_W, y))

        cx = LOGICAL_W // 2
        for k in range(-9, 10):
            x_top = cx + k * 28
            x_bot = cx + k * 82
            pygame.draw.line(surface, (28, 20, 58), (x_top, horizon), (x_bot, LOGICAL_H))

        # 远景霓虹地平线
        pulse = int(120 + 60 * math.sin(self.bg_time * 2.4))
        pygame.draw.line(surface, (pulse, 24, 110), (0, horizon), (LOGICAL_W, horizon))

        # 两侧装饰性霓虹灯柱
        for side_x in (6, LOGICAL_W - 8):
            col = NEON_CYAN if side_x < 100 else NEON_PINK
            pygame.draw.rect(surface, (col[0] // 4, col[1] // 4, col[2] // 4), (side_x, 38, 2, LOGICAL_H - 52))
            scan_y = 40 + int(((self.bg_time * 55 + side_x) % (LOGICAL_H - 68)))
            pygame.draw.rect(surface, col, (side_x, scan_y, 2, 14))

    def draw_foreground(self, surface: pygame.Surface) -> None:
        """绘制粒子、漂浮连击字、屏幕闪光和 CRT 扫描线。"""
        for p in self.particles:
            ix, iy = int(p.x), int(p.y)
            if p.kind == "coin":
                pygame.draw.rect(surface, p.color, (ix, iy, p.size, p.size))
                pygame.draw.rect(surface, (255, 255, 220), (ix, iy, 1, 1))
            else:
                pygame.draw.rect(surface, p.color, (ix, iy, p.size, p.size))

        for t in self.texts:
            render_pixel_text(
                surface,
                t.text,
                (int(t.x), int(t.y)),
                color=t.color,
                size=t.size,
                bold=True,
                align="center",
            )

        if self.flash_timer > 0:
            alpha = int(min(1.0, self.flash_timer / 0.18) * 90)
            ov = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
            ov.fill((*self.flash_color, alpha))
            surface.blit(ov, (0, 0))

        if self.crt_enabled:
            surface.blit(self._scanline_surf, (0, 0))
