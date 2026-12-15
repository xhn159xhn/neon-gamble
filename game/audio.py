"""《霓虹赌局》程序化 8-bit / Synthwave 电子音效引擎（含微音高变化防听觉疲劳）。"""

from __future__ import annotations

import array
import math
import random
import pygame


class SoundEngine:
    """零外部文件依赖的程序化电子音效器，遵循 audio-design 音高微调变化原则。"""

    def __init__(self) -> None:
        self.enabled = True
        self.muted = False
        self.sounds: dict[str, list[pygame.mixer.Sound]] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._build_all()
        except Exception:
            self.enabled = False

    def _make_wave(
        self,
        notes: list[tuple[float, float, str, float]],
        pitch_scale: float = 1.0,
        sample_rate: int = 22050,
    ) -> pygame.mixer.Sound:
        buf = array.array("h")
        for freq, dur, wave, vol in notes:
            f = freq * pitch_scale
            n_samples = max(1, int(sample_rate * dur))
            for i in range(n_samples):
                t = i / sample_rate
                fade_in = min(1.0, i / max(1, int(sample_rate * 0.004)))
                fade_out = max(0.0, 1.0 - (i / n_samples) ** 1.55)
                env = fade_in * fade_out

                if f <= 0:
                    val = 0.0
                elif wave == "square":
                    val = 1.0 if math.sin(math.tau * f * t) >= 0 else -1.0
                elif wave == "saw":
                    val = 2.0 * ((f * t) % 1.0) - 1.0
                elif wave == "tri":
                    val = 4.0 * abs(((f * t) % 1.0) - 0.5) - 1.0
                elif wave == "noise":
                    x = math.sin(i * 12.9898 + f) * 43758.5453
                    val = (x - math.floor(x)) * 2.0 - 1.0
                else:
                    val = math.sin(math.tau * f * t)

                sample = int(max(-32767, min(32767, val * env * vol * 26000)))
                buf.append(sample)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _reg(self, name: str, notes: list[tuple[float, float, str, float]], variants: list[float] | None = None) -> None:
        scales = variants or [1.0]
        self.sounds[name] = [self._make_wave(notes, pitch_scale=s) for s in scales]

    def _build_all(self) -> None:
        self._reg("click", [(640, 0.03, "square", 0.20), (880, 0.025, "tri", 0.16)], [0.96, 1.0, 1.05])
        self._reg("spin_tick", [(240, 0.018, "square", 0.13)], [0.92, 1.0, 1.08])
        self._reg("reel_stop", [(150, 0.045, "square", 0.30), (90, 0.035, "noise", 0.16)], [0.95, 1.0, 1.06])
        self._reg("nudge", [(520, 0.035, "tri", 0.28), (780, 0.045, "square", 0.24)], [0.97, 1.03])
        self._reg("lock", [(440, 0.03, "square", 0.22), (330, 0.04, "square", 0.20)])
        self._reg("coin", [(1180, 0.03, "tri", 0.20), (1568, 0.05, "tri", 0.22)], [0.95, 1.0, 1.07])
        self._reg("absorb", [(330, 0.04, "tri", 0.22), (494, 0.04, "tri", 0.24), (740, 0.06, "square", 0.22)], [0.96, 1.04])
        self._reg("laser", [(980, 0.025, "saw", 0.16), (420, 0.04, "saw", 0.14)], [0.90, 1.0, 1.12])
        self._reg("slash", [(280, 0.025, "noise", 0.18), (620, 0.03, "saw", 0.14)], [0.92, 1.08])
        self._reg("zap", [(1240, 0.02, "square", 0.16), (780, 0.03, "noise", 0.15)], [0.92, 1.05, 1.14])
        self._reg("orbital", [(180, 0.09, "saw", 0.32), (120, 0.12, "noise", 0.30), (660, 0.16, "saw", 0.26)])
        self._reg("payline", [(523, 0.05, "square", 0.26), (784, 0.06, "square", 0.28), (1046, 0.09, "tri", 0.28)], [0.98, 1.04])
        self._reg(
            "jackpot",
            [(523, 0.055, "square", 0.30), (659, 0.055, "square", 0.30), (784, 0.055, "square", 0.30), (1046, 0.11, "saw", 0.32), (1568, 0.18, "tri", 0.30)],
        )
        self._reg(
            "evolve",
            [(440, 0.06, "tri", 0.28), (554, 0.06, "tri", 0.28), (659, 0.07, "square", 0.28), (880, 0.10, "saw", 0.30), (1318, 0.20, "tri", 0.30)],
        )
        self._reg("hit_base", [(160, 0.09, "saw", 0.30), (110, 0.14, "noise", 0.26)])
        self._reg("buy", [(587, 0.045, "square", 0.22), (880, 0.06, "square", 0.24), (1174, 0.08, "tri", 0.25)])
        self._reg("error", [(210, 0.06, "saw", 0.22), (160, 0.07, "saw", 0.20)])
        self._reg("wave_clear", [(523, 0.06, "tri", 0.26), (659, 0.06, "tri", 0.26), (784, 0.06, "tri", 0.26), (1046, 0.16, "square", 0.26)])

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        variants = self.sounds.get(name)
        if variants:
            random.choice(variants).play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted
