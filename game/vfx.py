"""《霓虹赌局》打击感与视觉特效引擎：Trauma² 震屏、Hit-Stop 顿帧、光束/闪电/金币流/CRT。"""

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
    __slots__ = ("x", "y", "vx", "vy", "color", "size", "life", "max_life", "gravity", "kind", "tx", "ty")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        color: tuple[int, int, int],
        size: int = 2,
        life: float = 0.6,
        gravity: float = 160.0,
        kind: str = "spark",
        target: tuple[float, float] | None = None,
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
        self.tx = target[0] if target else 0.0
        self.ty = target[1] if target else 0.0


class BeamEffect:
    """战斗激光、闪电链、连线轨道炮等瞬时高燃光效。"""
    __slots__ = ("x1", "y1", "x2", "y2", "color", "width", "life", "max_life", "kind")

    def __init__(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[int, int, int],
        width: int = 2,
        life: float = 0.16,
        kind: str = "laser",
    ) -> None:
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.color = color
        self.width = width
        self.life = life
        self.max_life = life
        self.kind = kind


class FloatingText:
    __slots__ = ("x", "y", "vy", "text", "color", "size", "life", "max_life")

    def __init__(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int],
        size: int = 11,
        life: float = 0.85,
    ) -> None:
        self.x = x
        self.y = y
        self.vy = -26.0
        self.text = text
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life


class VFXManager:
    """严格遵循 game-feel 规范：Trauma² 非线性衰减震屏 + Hit-Stop 顿帧 + 分级反馈。"""

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.beams: list[BeamEffect] = []
        self.texts: list[FloatingText] = []
        self.trauma = 0.0
        self.trauma_decay = 1.65
        self.max_shake = 8.0
        self.shake_enabled = True
        self._shake_t = 0.0

        # Hit-stop 统一时间缩放控制
        self.hitstop_timer = 0.0
        self.hitstop_scale = 0.08

        self.flash_timer = 0.0
        self.flash_max = 0.18
        self.flash_color = NEON_GOLD
        self.crt_enabled = True
        self.bg_time = 0.0
        self._scanline_surf = self._build_scanlines()

    def _build_scanlines(self) -> pygame.Surface:
        surf = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
        for y in range(0, LOGICAL_H, 2):
            pygame.draw.line(surf, (0, 0, 0, 30), (0, y), (LOGICAL_W, y))
        pygame.draw.rect(surf, (0, 0, 0, 42), (0, 0, LOGICAL_W, 3))
        pygame.draw.rect(surf, (0, 0, 0, 42), (0, LOGICAL_H - 3, LOGICAL_W, 3))
        return surf

    def add_trauma(self, amount: float) -> None:
        if not self.shake_enabled:
            return
        self.trauma = min(1.0, self.trauma + max(0.0, amount))

    def trigger_hitstop(self, duration: float = 0.055, slow_scale: float = 0.06) -> None:
        self.hitstop_timer = max(self.hitstop_timer, duration)
        self.hitstop_scale = min(self.hitstop_scale, slow_scale) if self.hitstop_timer > 0 else slow_scale

    def get_sim_dt(self, real_dt: float) -> float:
        """返回经 Hit-Stop 调节后的模拟时间步长（震屏与 UI 始终使用 real_dt）。"""
        if self.hitstop_timer > 0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - real_dt)
            if self.hitstop_timer == 0:
                self.hitstop_scale = 0.08
            return real_dt * self.hitstop_scale
        return real_dt

    def add_flash(self, color: tuple[int, int, int] = NEON_GOLD, duration: float = 0.16) -> None:
        self.flash_color = color
        self.flash_timer = max(self.flash_timer, duration)
        self.flash_max = max(0.05, duration)

    def spawn_coins(self, x: float, y: float, count: int = 14) -> None:
        for _ in range(count):
            ang = random.uniform(-math.pi * 0.92, -math.pi * 0.08)
            spd = random.uniform(60, 160)
            self.particles.append(
                Particle(
                    x + random.uniform(-5, 5),
                    y + random.uniform(-4, 4),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.choice([NEON_GOLD, (255, 242, 160), (255, 178, 56)]),
                    size=random.choice([2, 3]),
                    life=random.uniform(0.5, 0.95),
                    gravity=270.0,
                    kind="coin",
                )
            )

    def spawn_homing_orb(
        self,
        x: float,
        y: float,
        tx: float,
        ty: float,
        color: tuple[int, int, int],
        count: int = 5,
    ) -> None:
        """生成吞噬进化或金币回收的追踪流光球，强化因果视觉反馈。"""
        for _ in range(count):
            self.particles.append(
                Particle(
                    x + random.uniform(-8, 8),
                    y + random.uniform(-8, 8),
                    random.uniform(-45, 45),
                    random.uniform(-55, 25),
                    color,
                    size=3,
                    life=random.uniform(0.32, 0.48),
                    gravity=0.0,
                    kind="homing",
                    target=(tx, ty),
                )
            )

    def spawn_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int] = NEON_CYAN,
        count: int = 10,
        speed: float = 105.0,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.25, speed)
            self.particles.append(
                Particle(
                    x, y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    color,
                    size=random.choice([1, 2, 2]),
                    life=random.uniform(0.22, 0.52),
                    gravity=65.0,
                    kind="spark",
                )
            )

    def spawn_beam(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[int, int, int],
        width: int = 2,
        life: float = 0.14,
        kind: str = "laser",
    ) -> None:
        self.beams.append(BeamEffect(x1, y1, x2, y2, color, width=width, life=life, kind=kind))

    def spawn_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int] = NEON_GOLD,
        size: int = 11,
        life: float = 0.85,
    ) -> None:
        self.texts.append(FloatingText(x, y, text, color, size=size, life=life))

    def update(self, real_dt: float) -> None:
        self.bg_time += real_dt
        if self.trauma > 0:
            self.trauma = max(0.0, self.trauma - self.trauma_decay * real_dt)
            self._shake_t += real_dt * 36.0
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - real_dt)

        alive_p: list[Particle] = []
        for p in self.particles:
            p.life -= real_dt
            if p.life <= 0:
                continue
            if p.kind == "homing":
                lerp = min(1.0, real_dt * 11.0)
                p.x += (p.tx - p.x) * lerp + p.vx * real_dt * 0.3
                p.y += (p.ty - p.y) * lerp + p.vy * real_dt * 0.3
                p.vx *= 0.88
                p.vy *= 0.88
            else:
                p.vy += p.gravity * real_dt
                p.x += p.vx * real_dt
                p.y += p.vy * real_dt
                if p.kind == "coin" and p.y > LOGICAL_H - 12:
                    p.y = LOGICAL_H - 12
                    p.vy *= -0.45
                    p.vx *= 0.82
            alive_p.append(p)
        self.particles = alive_p[-420:]

        self.beams = [b for b in self.beams if (setattr(b, "life", b.life - real_dt) or True) and b.life > 0][-80:]

        alive_t: list[FloatingText] = []
        for t in self.texts:
            t.life -= real_dt
            if t.life <= 0:
                continue
            t.y += t.vy * real_dt
            t.vy *= 0.93
            alive_t.append(t)
        self.texts = alive_t[-45:]

    def get_shake_offset(self) -> tuple[int, int]:
        if not self.shake_enabled or self.trauma <= 0.001:
            return (0, 0)
        mag = (self.trauma ** 2) * self.max_shake
        ox = int(math.sin(self._shake_t * 1.7) * mag)
        oy = int(math.sin(self._shake_t * 2.3) * mag)
        return (ox, oy)

    def draw_background(self, surface: pygame.Surface) -> None:
        surface.fill(BG_DEEP)
        # 赛博夜空渐变带
        for i in range(5):
            pygame.draw.rect(surface, (12 + i * 2, 9 + i * 2, 28 + i * 4), (0, 28 + i * 18, LOGICAL_W, 18))

        # 底部透视赛博网格
        horizon = 174
        for i in range(1, 8):
            prog = ((i / 7.0) + (self.bg_time * 0.12)) % 1.0
            y = horizon + int((prog ** 1.8) * (LOGICAL_H - horizon))
            pygame.draw.line(surface, (28, 22, 58), (0, y), (LOGICAL_W, y))
        cx = LOGICAL_W // 2
        for k in range(-8, 9):
            pygame.draw.line(surface, (24, 18, 50), (cx + k * 34, horizon), (cx + k * 90, LOGICAL_H))

    def draw_beams_and_particles(self, surface: pygame.Surface) -> None:
        for b in self.beams:
            if b.kind == "lightning":
                # 折线像素闪电链
                pts = [(int(b.x1), int(b.y1))]
                steps = 4
                for s in range(1, steps):
                    frac = s / steps
                    mx = b.x1 + (b.x2 - b.x1) * frac + random.uniform(-6, 6)
                    my = b.y1 + (b.y2 - b.y1) * frac + random.uniform(-6, 6)
                    pts.append((int(mx), int(my)))
                pts.append((int(b.x2), int(b.y2)))
                pygame.draw.lines(surface, b.color, False, pts, max(1, b.width))
                pygame.draw.lines(surface, (255, 255, 255), False, pts, 1)
            elif b.kind == "orbital":
                # 轨道巨炮光柱
                ratio = max(0.15, b.life / b.max_life)
                w = max(2, int(b.width * ratio))
                pygame.draw.line(surface, b.color, (int(b.x1), int(b.y1)), (int(b.x2), int(b.y2)), w)
                pygame.draw.line(surface, (255, 255, 255), (int(b.x1), int(b.y1)), (int(b.x2), int(b.y2)), max(1, w // 3))
            else:
                pygame.draw.line(surface, b.color, (int(b.x1), int(b.y1)), (int(b.x2), int(b.y2)), max(1, b.width))

        for p in self.particles:
            ix, iy = int(p.x), int(p.y)
            pygame.draw.rect(surface, p.color, (ix, iy, p.size, p.size))
            if p.kind in ("coin", "homing"):
                pygame.draw.rect(surface, (255, 255, 240), (ix, iy, 1, 1))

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

    def draw_overlay(self, surface: pygame.Surface) -> None:
        if self.flash_timer > 0:
            alpha = int(min(1.0, self.flash_timer / self.flash_max) * 84)
            ov = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
            ov.fill((*self.flash_color, alpha))
            surface.blit(ov, (0, 0))
        if self.crt_enabled:
            surface.blit(self._scanline_surf, (0, 0))
