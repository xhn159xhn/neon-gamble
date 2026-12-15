"""《霓虹赌局》独立的赛博像素自动战场引擎：英雄部署、无废卡吞噬、词条继承与二选一分支进化。"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random

from .constants import (
    NEON_BLUE,
    NEON_CYAN,
    NEON_GOLD,
    NEON_LIME,
    NEON_ORANGE,
    NEON_PINK,
    NEON_PURPLE,
    NEON_RED,
    get_wave_info,
)

# 英雄 5 个部署站台坐标（位于上半屏左侧，留出顶部字幕安全区）
HERO_SLOTS: list[tuple[float, float]] = [
    (66.0, 68.0),
    (66.0, 106.0),
    (66.0, 144.0),
    (112.0, 87.0),
    (112.0, 125.0),
]

# 5 种可继承的吞噬词条
TRAIT_DEFS: dict[str, dict] = {
    "crit": {"name": "暴击", "tag": "暴", "color": NEON_PINK, "desc": "每层 +9% 暴击率"},
    "pierce": {"name": "穿透", "tag": "穿", "color": NEON_CYAN, "desc": "每层额外穿透 1 名敌人"},
    "chain": {"name": "连锁", "tag": "电", "color": NEON_LIME, "desc": "攻击触发连锁闪电弹射"},
    "splash": {"name": "溅射", "tag": "爆", "color": NEON_ORANGE, "desc": "命中引发小范围爆炸伤害"},
    "greed": {"name": "掠金", "tag": "金", "color": NEON_GOLD, "desc": "击杀额外爆出金币"},
}

# 5 大基础赛博英雄 + 各自 2 条分支进化路线（Lv.3 进化）
HERO_ARCHETYPES: dict[str, dict] = {
    "blade": {
        "name": "霓虹刀客",
        "atk": 18,
        "rate": 1.45,
        "range": 260,
        "crit": 0.16,
        "color": NEON_PINK,
        "trait": "crit",
        "branches": [
            {
                "id": "crimson_oni",
                "name": "猩红鬼武士",
                "color": NEON_RED,
                "desc": "攻速 +65%，暴击率 +25%，每次暴击为基地护盾回复 +1 HP",
                "atk_mult": 1.45,
                "rate_mult": 1.65,
                "crit_add": 0.25,
                "special": "vamp_slash",
            },
            {
                "id": "thunder_kensei",
                "name": "雷霆剑圣",
                "color": NEON_CYAN,
                "desc": "斩击附带 3 道高伤连锁闪电，对密集敌潮毁灭打击",
                "atk_mult": 1.60,
                "rate_mult": 1.25,
                "crit_add": 0.12,
                "special": "storm_chain",
            },
        ],
    },
    "gunner": {
        "name": "电磁枪手",
        "atk": 15,
        "rate": 1.65,
        "range": 520,
        "crit": 0.12,
        "color": NEON_CYAN,
        "trait": "pierce",
        "branches": [
            {
                "id": "gatling_fury",
                "name": "加特林狂潮",
                "color": NEON_ORANGE,
                "desc": "攻速直接翻倍 (x2.1)，倾泻高频霓虹弹幕洗地",
                "atk_mult": 1.20,
                "rate_mult": 2.10,
                "crit_add": 0.10,
                "special": "twin_shot",
            },
            {
                "id": "quantum_sniper",
                "name": "量子狙击手",
                "color": NEON_GOLD,
                "desc": "攻击力 x2.5，激光穿透全屏直击 Boss，击杀必爆额外金币",
                "atk_mult": 2.50,
                "rate_mult": 0.95,
                "crit_add": 0.30,
                "special": "rail_pierce",
            },
        ],
    },
    "hacker": {
        "name": "矩阵黑客",
        "atk": 14,
        "rate": 1.25,
        "range": 480,
        "crit": 0.10,
        "color": NEON_LIME,
        "trait": "chain",
        "branches": [
            {
                "id": "virus_matrix",
                "name": "病毒母体",
                "color": NEON_LIME,
                "desc": "电弧同时弹射 4 个目标，受击敌人死亡时发生病毒自爆",
                "atk_mult": 1.55,
                "rate_mult": 1.30,
                "crit_add": 0.10,
                "special": "plague_nova",
            },
            {
                "id": "overclock_cmd",
                "name": "超频指挥官",
                "color": NEON_PURPLE,
                "desc": "常驻光环：全队所有英雄攻击力 +30%、攻速 +30%！",
                "atk_mult": 1.35,
                "rate_mult": 1.35,
                "crit_add": 0.15,
                "special": "team_aura",
            },
        ],
    },
    "mech": {
        "name": "重装机甲",
        "atk": 24,
        "rate": 0.95,
        "range": 460,
        "crit": 0.10,
        "color": NEON_ORANGE,
        "trait": "splash",
        "branches": [
            {
                "id": "orbital_artillery",
                "name": "轨道重炮台",
                "color": NEON_RED,
                "desc": "攻击力 x2.1，每次开火发射双发大范围高爆追踪导弹",
                "atk_mult": 2.10,
                "rate_mult": 1.15,
                "crit_add": 0.12,
                "special": "dual_missile",
            },
            {
                "id": "aegis_titan",
                "name": "反伤泰坦",
                "color": NEON_CYAN,
                "desc": "每 4 秒释放全屏震荡波击退敌人，并修复基地护盾 +2 HP",
                "atk_mult": 1.55,
                "rate_mult": 1.25,
                "crit_add": 0.15,
                "special": "shockwave",
            },
        ],
    },
    "drone": {
        "name": "脉冲无人机",
        "atk": 12,
        "rate": 1.95,
        "range": 510,
        "crit": 0.14,
        "color": NEON_BLUE,
        "trait": "greed",
        "branches": [
            {
                "id": "swarm_carrier",
                "name": "蜂群母舰",
                "color": NEON_BLUE,
                "desc": "同时锁定 3 个目标齐射微型激光，清杂效率爆表",
                "atk_mult": 1.30,
                "rate_mult": 1.55,
                "crit_add": 0.14,
                "special": "tri_swarm",
            },
            {
                "id": "vault_reaper",
                "name": "金库收割机",
                "color": NEON_GOLD,
                "desc": "攻击力 x1.8，每次攻击直接掠夺 +$1，击杀掉落双倍金币！",
                "atk_mult": 1.80,
                "rate_mult": 1.25,
                "crit_add": 0.22,
                "special": "gold_siphon",
            },
        ],
    },
}


@dataclass
class HeroUnit:
    slot_idx: int
    hero_id: str
    x: float
    y: float
    level: int = 1
    exp: int = 0
    absorbs: int = 0
    atk: float = 15.0
    rate: float = 1.4
    crit_chance: float = 0.12
    attack_cd: float = 0.0
    shock_cd: float = 3.0
    branch_id: str | None = None
    branch_name: str = ""
    special: str = ""
    color: tuple[int, int, int] = NEON_CYAN
    traits: dict[str, int] = field(default_factory=dict)
    pulse_timer: float = 0.0  # 吞噬或攻击时的弹性缩放动效

    @property
    def display_name(self) -> str:
        return self.branch_name or HERO_ARCHETYPES[self.hero_id]["name"]

    @property
    def exp_to_next(self) -> int:
        return 2 + self.level * 2

    def can_evolve(self) -> bool:
        return self.level >= 3 and self.branch_id is None


@dataclass
class EnemyUnit:
    uid: int
    kind: str  # hound, trooper, shield, beholder, dealer_ai
    x: float
    y: float
    hp: float
    max_hp: float
    speed: float
    damage: int
    bounty: int
    radius: float
    is_boss: bool = False
    hit_flash: float = 0.0
    plague: bool = False
    skill_cd: float = 4.0


@dataclass
class BattleEvent:
    kind: str  # beam, lightning, orbital, hit_text, kill, base_hit, gold, evolve_ready, wave_clear, game_over
    data: dict = field(default_factory=dict)


class BattleEngine:
    """实时赛博像素自动战场引擎，与渲染层彻底解耦，便于单元测试和驱动替换。"""

    MAX_HEROES = 5

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.heroes: list[HeroUnit] = []
        self.enemies: list[EnemyUnit] = []
        self.selected_hero_slot: int = 0
        self.base_hp = 100
        self.base_max_hp = 100
        self.wave_active = False
        self.wave_num = 1
        self.spawn_queue: list[str] = []
        self.spawn_timer = 0.0
        self.frenzy_timer = 0.0
        self.total_kills = 0
        self.next_enemy_uid = 1
        self.pending_evolution_slots: list[int] = []

    def reset(self) -> None:
        self.heroes = []
        self.enemies = []
        self.selected_hero_slot = 0
        self.base_hp = 100
        self.base_max_hp = 100
        self.wave_active = False
        self.wave_num = 1
        self.spawn_queue = []
        self.spawn_timer = 0.0
        self.frenzy_timer = 0.0
        self.total_kills = 0
        self.pending_evolution_slots = []
        # 开局赠送 1 名初始电磁枪手驻守，立刻让战场有画面感
        self.recruit_or_absorb("gunner", weight=1, cores=set())

    def get_selected_hero(self) -> HeroUnit | None:
        for h in self.heroes:
            if h.slot_idx == self.selected_hero_slot:
                return h
        return self.heroes[0] if self.heroes else None

    def recruit_or_absorb(self, hero_id: str, weight: int, cores: set[str]) -> dict:
        """
        核心 Slotbound 式无废卡引擎：
        - 若未满编且场上无该职业，直接空降上阵；
        - 否则化为高能流光被同名主力（或当前选中的主养焦点）吞噬，升级 + 继承词条！
        """
        arch = HERO_ARCHETYPES[hero_id]
        existing_same = next((h for h in self.heroes if h.hero_id == hero_id), None)

        if existing_same is None and len(self.heroes) < self.MAX_HEROES:
            used_slots = {h.slot_idx for h in self.heroes}
            slot_idx = next(i for i in range(self.MAX_HEROES) if i not in used_slots)
            sx, sy = HERO_SLOTS[slot_idx]
            hero = HeroUnit(
                slot_idx=slot_idx,
                hero_id=hero_id,
                x=sx,
                y=sy,
                atk=float(arch["atk"]),
                rate=float(arch["rate"]),
                crit_chance=float(arch["crit"]),
                color=arch["color"],
                traits={arch["trait"]: 1},
                pulse_timer=0.35,
            )
            self.heroes.append(hero)
            self.selected_hero_slot = slot_idx
            # 若权重 > 1（比如三连召唤），多余权重直接转化为本单位经验！
            leveled = False
            if weight > 1:
                leveled = self._feed_hero(hero, hero_id, weight - 1, cores)
            return {"action": "deploy", "hero": hero, "leveled": leveled}

        # 吞噬喂养：优先喂给玩家选中的【主养焦点】，若焦点不存在则喂给同名主力
        target = self.get_selected_hero()
        if target is None:
            target = existing_same
        assert target is not None
        leveled = self._feed_hero(target, hero_id, weight, cores)
        return {"action": "absorb", "hero": target, "source_id": hero_id, "leveled": leveled}

    def _feed_hero(self, hero: HeroUnit, source_id: str, weight: int, cores: set[str]) -> bool:
        """执行吞噬升级、永久属性成长与跨职业词条继承！"""
        exp_gain = weight * 2
        if "absorb_overclock" in cores:
            exp_gain = int(math.ceil(exp_gain * 1.35))
            hero.crit_chance = min(0.90, hero.crit_chance + 0.04)

        hero.exp += exp_gain
        hero.absorbs += weight
        hero.atk += 3.2 * weight
        hero.pulse_timer = 0.35

        # 继承被吞噬单位的词条！
        source_trait = HERO_ARCHETYPES[source_id]["trait"]
        hero.traits[source_trait] = min(6, hero.traits.get(source_trait, 0) + 1)
        if source_trait == "crit":
            hero.crit_chance = min(0.92, hero.crit_chance + 0.06)

        leveled = False
        while hero.exp >= hero.exp_to_next:
            hero.exp -= hero.exp_to_next
            hero.level += 1
            hero.atk = round(hero.atk * 1.24 + 5, 1)
            hero.rate = round(hero.rate * 1.07, 2)
            leveled = True
            if hero.can_evolve() and hero.slot_idx not in self.pending_evolution_slots:
                self.pending_evolution_slots.append(hero.slot_idx)
        return leveled

    def apply_evolution(self, slot_idx: int, branch_index: int) -> HeroUnit | None:
        hero = next((h for h in self.heroes if h.slot_idx == slot_idx), None)
        if hero is None:
            return None
        branches = HERO_ARCHETYPES[hero.hero_id]["branches"]
        branch = branches[branch_index % len(branches)]
        hero.branch_id = branch["id"]
        hero.branch_name = branch["name"]
        hero.special = branch["special"]
        hero.color = branch["color"]
        hero.atk = round(hero.atk * branch["atk_mult"], 1)
        hero.rate = round(hero.rate * branch["rate_mult"], 2)
        hero.crit_chance = min(0.95, hero.crit_chance + branch["crit_add"])
        hero.pulse_timer = 0.5
        if slot_idx in self.pending_evolution_slots:
            self.pending_evolution_slots.remove(slot_idx)
        return hero

    def start_wave(self, wave_num: int) -> None:
        self.wave_num = wave_num
        info = get_wave_info(wave_num)
        self.wave_active = True
        self.enemies = []
        self.spawn_queue = []
        count = info["count"]
        for i in range(count):
            if wave_num >= 3 and i % 4 == 3:
                self.spawn_queue.append("shield")
            elif wave_num >= 2 and i % 2 == 1:
                self.spawn_queue.append("trooper")
            else:
                self.spawn_queue.append("hound")
        if info["boss"]:
            self.spawn_queue.append(info["boss"])
        self.spawn_timer = 0.2

    def _spawn_enemy(self, kind: str) -> None:
        info = get_wave_info(self.wave_num)
        scale = info["hp_scale"]
        y = self.rng.uniform(52.0, 152.0)
        x = 626.0
        uid = self.next_enemy_uid
        self.next_enemy_uid += 1

        if kind == "hound":
            e = EnemyUnit(uid, kind, x, y, 42 * scale, 42 * scale, 42.0, 6, 4, 8.0)
        elif kind == "trooper":
            e = EnemyUnit(uid, kind, x, y, 68 * scale, 68 * scale, 30.0, 8, 5, 9.0)
        elif kind == "shield":
            e = EnemyUnit(uid, kind, x, y, 125 * scale, 125 * scale, 21.0, 12, 8, 10.0)
        elif kind == "beholder":
            e = EnemyUnit(uid, kind, x, 102.0, 560 * scale, 560 * scale, 14.0, 26, 45, 16.0, is_boss=True)
        else:  # dealer_ai
            e = EnemyUnit(uid, kind, x, 102.0, 920 * scale, 920 * scale, 12.0, 35, 80, 18.0, is_boss=True)
        self.enemies.append(e)

    def fire_support_cannon(self, orbital: bool, cores: set[str]) -> list[BattleEvent]:
        """老虎机脉冲炮或三连轨道炮支援攻击战场！"""
        events: list[BattleEvent] = []
        if not self.enemies:
            return events

        wave_scale = get_wave_info(self.wave_num)["hp_scale"]
        if orbital:
            dmg = round(140 * wave_scale, 1)
            events.append(BattleEvent("orbital", {"y": 102, "dmg": int(dmg)}))
            for e in list(self.enemies):
                events.extend(self._damage_enemy(e, dmg, True, cores, extra_gold_mult=1.3))
        else:
            target = min(self.enemies, key=lambda en: en.x)
            dmg = round(42 * wave_scale, 1)
            events.append(BattleEvent("beam", {"x1": 145, "y1": 158, "x2": target.x, "y2": target.y, "color": NEON_RED, "width": 3}))
            events.extend(self._damage_enemy(target, dmg, False, cores))
        return events

    def update(self, dt: float, cores: set[str]) -> list[BattleEvent]:
        events: list[BattleEvent] = []
        if self.frenzy_timer > 0:
            self.frenzy_timer = max(0.0, self.frenzy_timer - dt)

        for h in self.heroes:
            if h.pulse_timer > 0:
                h.pulse_timer = max(0.0, h.pulse_timer - dt)

        if not self.wave_active:
            return events

        # 1. 刷怪队列
        if self.spawn_queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                kind = self.spawn_queue.pop(0)
                self._spawn_enemy(kind)
                self.spawn_timer = max(0.32, 0.92 - self.wave_num * 0.045)

        # 2. 敌人推进与 Boss 技能
        for e in list(self.enemies):
            if e.hit_flash > 0:
                e.hit_flash = max(0.0, e.hit_flash - dt)
            e.x -= e.speed * dt

            if e.is_boss:
                e.skill_cd -= dt
                if e.skill_cd <= 0 and len(self.enemies) < 12:
                    e.skill_cd = 5.5
                    self._spawn_enemy("hound")

            if e.x <= 40.0:
                self.base_hp = max(0, self.base_hp - e.damage)
                events.append(BattleEvent("base_hit", {"x": 40.0, "y": e.y, "dmg": e.damage}))
                if e in self.enemies:
                    self.enemies.remove(e)
                if self.base_hp <= 0:
                    self.wave_active = False
                    events.append(BattleEvent("game_over", {}))
                    return events

        # 3. 英雄自动战斗（受光环、狂暴、分支特效与吞噬词条驱动！）
        has_aura = any(h.special == "team_aura" for h in self.heroes)
        aura_atk = 1.30 if has_aura else 1.0
        aura_rate = 1.30 if has_aura else 1.0
        frenzy_rate = 1.60 if self.frenzy_timer > 0 else 1.0

        for h in self.heroes:
            if h.special == "shockwave" and self.enemies:
                h.shock_cd -= dt
                if h.shock_cd <= 0:
                    h.shock_cd = 4.0
                    self.base_hp = min(self.base_max_hp, self.base_hp + 2)
                    for e in list(self.enemies):
                        e.x = min(615.0, e.x + 28.0)
                        events.extend(self._damage_enemy(e, h.atk * 0.9, False, cores))
                    events.append(BattleEvent("orbital", {"y": h.y, "dmg": int(h.atk * 0.9), "color": NEON_CYAN}))

            h.attack_cd -= dt * aura_rate * frenzy_rate
            if h.attack_cd > 0 or not self.enemies:
                continue

            h.attack_cd = 1.0 / max(0.3, h.rate)
            h.pulse_timer = 0.14
            targets = sorted(self.enemies, key=lambda en: en.x)
            shot_count = 3 if h.special == "tri_swarm" else (2 if h.special in ("twin_shot", "dual_missile") else 1)

            for s_i in range(shot_count):
                if not targets:
                    break
                target = targets[s_i % len(targets)]
                is_crit = self.rng.random() < h.crit_chance
                crit_mult = (2.6 if "hero_crit_bus" in cores else 1.8) if is_crit else 1.0
                dmg = h.atk * aura_atk * crit_mult

                if h.special == "vamp_slash" and is_crit:
                    self.base_hp = min(self.base_max_hp, self.base_hp + 1)
                if h.special == "gold_siphon":
                    events.append(BattleEvent("gold", {"amount": 1, "x": target.x, "y": target.y}))
                if h.special == "plague_nova":
                    target.plague = True

                beam_kind = "lightning" if (h.hero_id == "hacker" or h.special == "storm_chain") else "beam"
                events.append(
                    BattleEvent(
                        beam_kind,
                        {
                            "x1": h.x + 8,
                            "y1": h.y,
                            "x2": target.x,
                            "y2": target.y,
                            "color": h.color,
                            "width": 3 if h.special == "rail_pierce" else 2,
                        },
                    )
                )

                gold_mult = 2.0 if h.special == "gold_siphon" else (1.0 + h.traits.get("greed", 0) * 0.25)
                events.extend(self._damage_enemy(target, dmg, is_crit, cores, extra_gold_mult=gold_mult))

                # 穿透词条 / 量子狙击
                pierce_n = (4 if h.special == "rail_pierce" else 0) + max(0, h.traits.get("pierce", 0) - (1 if h.hero_id == "gunner" else 0))
                if pierce_n > 0:
                    others = [e for e in self.enemies if e is not target and e.x >= target.x][:pierce_n]
                    for oe in others:
                        events.extend(self._damage_enemy(oe, dmg * 0.65, is_crit, cores, extra_gold_mult=gold_mult))

                # 连锁闪电词条 / 雷霆剑圣 / 病毒母体
                chain_n = (3 if h.special in ("storm_chain", "plague_nova") else 0) + h.traits.get("chain", 0)
                if chain_n > 0:
                    near = sorted(
                        [e for e in self.enemies if e is not target],
                        key=lambda en: abs(en.x - target.x) + abs(en.y - target.y),
                    )[:chain_n]
                    prev_x, prev_y = target.x, target.y
                    for ne in near:
                        if h.special == "plague_nova":
                            ne.plague = True
                        events.append(
                            BattleEvent("lightning", {"x1": prev_x, "y1": prev_y, "x2": ne.x, "y2": ne.y, "color": NEON_LIME, "width": 1})
                        )
                        events.extend(self._damage_enemy(ne, dmg * 0.55, False, cores, extra_gold_mult=gold_mult))
                        prev_x, prev_y = ne.x, ne.y

                # 溅射爆炸词条 / 轨道重炮
                splash_lv = h.traits.get("splash", 0) + (2 if h.special == "dual_missile" else 0)
                if splash_lv > 0:
                    radius = 34 + splash_lv * 10
                    for se in list(self.enemies):
                        if se is not target and math.hypot(se.x - target.x, se.y - target.y) <= radius:
                            events.extend(self._damage_enemy(se, dmg * 0.45, False, cores, extra_gold_mult=gold_mult))

        # 4. 判定波次清空
        if self.wave_active and not self.spawn_queue and not self.enemies:
            self.wave_active = False
            events.append(BattleEvent("wave_clear", {"wave": self.wave_num}))

        return events

    def _damage_enemy(
        self,
        enemy: EnemyUnit,
        dmg: float,
        is_crit: bool,
        cores: set[str],
        extra_gold_mult: float = 1.0,
    ) -> list[BattleEvent]:
        events: list[BattleEvent] = []
        if enemy not in self.enemies:
            return events
        enemy.hp -= dmg
        enemy.hit_flash = 0.08
        events.append(BattleEvent("hit_text", {"x": enemy.x, "y": enemy.y - 8, "dmg": int(round(dmg)), "crit": is_crit}))

        if enemy.hp <= 0:
            self.enemies.remove(enemy)
            self.total_kills += 1
            bounty = int(round(enemy.bounty * extra_gold_mult * (1.5 if "bounty_chip" in cores else 1.0)))
            events.append(
                BattleEvent(
                    "kill",
                    {"x": enemy.x, "y": enemy.y, "bounty": bounty, "is_boss": enemy.is_boss, "plague": enemy.plague},
                )
            )
            if enemy.plague:
                for ne in list(self.enemies):
                    if math.hypot(ne.x - enemy.x, ne.y - enemy.y) <= 56:
                        events.extend(self._damage_enemy(ne, enemy.max_hp * 0.25, False, cores))
        return events
