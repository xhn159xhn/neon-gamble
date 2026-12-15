"""《霓虹赌局》程序化 8-bit / Synthwave 电子音效合成引擎。"""

from __future__ import annotations

import array
import math
import pygame


class SoundEngine:
    """零外部文件依赖的程序化复古电子音效器。"""

    def __init__(self) -> None:
        self.enabled = True
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._build_all()
        except Exception:
            self.enabled = False

    def _make_wave(
        self,
        notes: list[tuple[float, float, str, float]],
        sample_rate: int = 22050,
    ) -> pygame.mixer.Sound:
        """根据音符序列 (频率Hz, 时长秒, 波形, 音量) 生成 Sound。"""
        buf = array.array("h")
        for freq, dur, wave, vol in notes:
            n_samples = max(1, int(sample_rate * dur))
            for i in range(n_samples):
                t = i / sample_rate
                env = 1.0
                fade_in = min(1.0, i / max(1, int(sample_rate * 0.005)))
                fade_out = max(0.0, 1.0 - (i / n_samples) ** 1.6)
                env = fade_in * fade_out

                if freq <= 0:
                    val = 0.0
                elif wave == "square":
                    val = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
                elif wave == "saw":
                    phase = (freq * t) % 1.0
                    val = 2.0 * phase - 1.0
                elif wave == "tri":
                    phase = (freq * t) % 1.0
                    val = 4.0 * abs(phase - 0.5) - 1.0
                elif wave == "noise":
                    # 伪随机确定性噪声用于街机撞击和爆仓
                    x = math.sin(i * 12.9898 + freq) * 43758.5453
                    val = (x - math.floor(x)) * 2.0 - 1.0
                else:
                    val = math.sin(2 * math.pi * freq * t)

                sample = int(max(-32767, min(32767, val * env * vol * 28000)))
                buf.append(sample)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_all(self) -> None:
        self.sounds["click"] = self._make_wave([(660, 0.035, "square", 0.22), (880, 0.03, "square", 0.16)])
        self.sounds["card_select"] = self._make_wave([(520, 0.03, "tri", 0.25), (740, 0.04, "tri", 0.2)])
        self.sounds["spin_tick"] = self._make_wave([(220, 0.02, "square", 0.14)])
        self.sounds["reel_stop"] = self._make_wave([(150, 0.045, "square", 0.30), (95, 0.04, "noise", 0.18)])
        self.sounds["wheel_tick"] = self._make_wave([(920, 0.018, "tri", 0.22)])
        self.sounds["buy"] = self._make_wave(
            [(587, 0.05, "square", 0.22), (880, 0.06, "square", 0.24), (1174, 0.09, "tri", 0.25)]
        )
        self.sounds["discard"] = self._make_wave([(340, 0.04, "saw", 0.20), (240, 0.05, "saw", 0.16)])
        self.sounds["score_hit"] = self._make_wave(
            [(440, 0.05, "square", 0.25), (659, 0.06, "square", 0.26), (880, 0.09, "tri", 0.28)]
        )
        self.sounds["jackpot"] = self._make_wave(
            [
                (523, 0.06, "square", 0.28),
                (659, 0.06, "square", 0.28),
                (784, 0.06, "square", 0.28),
                (1046, 0.12, "saw", 0.32),
                (1318, 0.16, "tri", 0.30),
            ]
        )
        self.sounds["bust"] = self._make_wave(
            [(220, 0.10, "saw", 0.32), (165, 0.12, "saw", 0.30), (110, 0.22, "noise", 0.28)]
        )
        self.sounds["win"] = self._make_wave(
            [
                (523, 0.07, "tri", 0.28),
                (659, 0.07, "tri", 0.28),
                (784, 0.07, "tri", 0.28),
                (1046, 0.09, "square", 0.26),
                (1568, 0.22, "tri", 0.30),
            ]
        )
        # 递增连击音阶
        base_scale = [392, 440, 494, 523, 587, 659, 740, 784, 880, 988, 1046, 1175]
        for idx, freq in enumerate(base_scale):
            self.sounds[f"combo_{idx}"] = self._make_wave([(freq, 0.055, "square", 0.20)])

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()

    def play_combo(self, step: int) -> None:
        idx = max(0, min(11, step))
        self.play(f"combo_{idx}")

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted
