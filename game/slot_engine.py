"""《霓虹赌局》独立的 3×3 物理环形滚轴老虎机驱动引擎（支持滚轴改装、手拨微调与磁力锁轴）。"""

from __future__ import annotations

from dataclasses import dataclass, field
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
)


@dataclass
class SymbolDef:
    id: str
    name: str
    short: str
    kind: str  # hero, gold, cannon, seven, wild, scrap
    price: int
    color: tuple[int, int, int]
    desc: str


SYMBOL_DEFS: dict[str, SymbolDef] = {
    "blade": SymbolDef("blade", "霓虹刀客", "刀客", "hero", 22, NEON_PINK, "近战高速斩击；被吞噬继承【暴击】词条"),
    "gunner": SymbolDef("gunner", "电磁枪手", "枪手", "hero", 22, NEON_CYAN, "远程精准射杀；被吞噬继承【穿透】词条"),
    "hacker": SymbolDef("hacker", "矩阵黑客", "黑客", "hero", 24, NEON_LIME, "释放连锁电弧；被吞噬继承【连锁】词条"),
    "mech": SymbolDef("mech", "重装机甲", "机甲", "hero", 24, NEON_ORANGE, "爆破导弹轰炸；被吞噬继承【溅射】词条"),
    "drone": SymbolDef("drone", "脉冲无人机", "无人", "hero", 24, NEON_BLUE, "高速齐射打金；被吞噬继承【掠金】词条"),
    "gold": SymbolDef("gold", "霓虹金条", "金条", "gold", 20, NEON_GOLD, "单格 +$7；三连触发超级金币雨 +$65！"),
    "cannon": SymbolDef("cannon", "轨道脉冲炮", "巨炮", "cannon", 28, NEON_RED, "发射单道激光；三连触发全屏轨道巨炮清屏！"),
    "seven": SymbolDef("seven", "黄金 777", "777", "seven", 40, NEON_GOLD, "单格 +$12；三连触发 JACKPOT +$100 与全队狂暴！"),
    "wild": SymbolDef("wild", "量子百搭", "WILD", "wild", 46, NEON_PURPLE, "万用百搭符号，可替代任意符号强行凑成三连线！"),
    "scrap": SymbolDef("scrap", "故障废铁", "废铁", "scrap", 8, (130, 130, 155), "低效干扰槽，建议在滚轴工坊中拆除瘦身"),
}

# 贴片改装定义（可贴在物理滚轴的任意槽位上）
MOD_DEFS: dict[str, dict] = {
    "x2": {"name": "双倍贴片", "tag": "x2", "color": NEON_CYAN, "price": 28, "desc": "该槽位停中时所有收益与经验翻倍"},
    "crit": {"name": "过载贴片", "tag": "暴", "color": NEON_PINK, "price": 30, "desc": "停中额外 +$10 并触发全队超频"},
    "wild": {"name": "百搭覆膜", "tag": "百", "color": NEON_PURPLE, "price": 38, "desc": "令该槽位同时具备万用 WILD 连线属性"},
}

# 8 条标准 3x3 赔付线 (row, col)
PAYLINES: list[tuple[str, list[tuple[int, int]]]] = [
    ("中横", [(1, 0), (1, 1), (1, 2)]),
    ("上横", [(0, 0), (0, 1), (0, 2)]),
    ("下横", [(2, 0), (2, 1), (2, 2)]),
    ("左竖", [(0, 0), (1, 0), (2, 0)]),
    ("中竖", [(0, 1), (1, 1), (2, 1)]),
    ("右竖", [(0, 2), (1, 2), (2, 2)]),
    ("主斜", [(0, 0), (1, 1), (2, 2)]),
    ("副斜", [(2, 0), (1, 1), (0, 2)]),
]


@dataclass
class CoreDef:
    id: str
    name: str
    tag: str
    color: tuple[int, int, int]
    desc: str


# 12 种硬核主板核心芯片（彻底改写老虎机规则与战场联动）
CORE_DEFS: dict[str, CoreDef] = {
    "diag_orbital": CoreDef("diag_orbital", "斜线轨道板", "ORB", NEON_RED, "任意斜线三连额外轰出一道全屏轨道离子炮"),
    "nudge_capacitor": CoreDef("nudge_capacitor", "微调超容", "NDG", NEON_CYAN, "每波微调次数 +2；每次手拨微调全队 4 秒攻速 +45%"),
    "free_hold": CoreDef("free_hold", "零耗磁力锁", "HLD", NEON_BLUE, "锁定滚轴完全免费，不再增加单次拉杆费用"),
    "rebate_printer": CoreDef("rebate_printer", "连线印钞机", "$$$", NEON_GOLD, "每点亮 1 条三连赔付线，直接返还 $14 现金"),
    "wild_pity": CoreDef("wild_pity", "百搭保底核", "WLD", NEON_PURPLE, "每 3 次拉杆自动将中格临时转化为量子百搭 WILD"),
    "absorb_overclock": CoreDef("absorb_overclock", "吞噬过载核", "EAT", NEON_PINK, "英雄每次吞噬额外永久 +4% 暴击率且经验 +35%"),
    "spin_frenzy": CoreDef("spin_frenzy", "拉杆狂暴钟", "FRZ", NEON_ORANGE, "每次拉动老虎机，场上全队立刻获得 3 秒 150% 攻速"),
    "bounty_chip": CoreDef("bounty_chip", "赏金协议", "BNT", NEON_LIME, "击杀敌人掉落金币 +50%，滚雪球经济翻倍"),
    "scrap_alchemy": CoreDef("scrap_alchemy", "废铁炼金术", "ALC", NEON_GOLD, "故障废铁不再无用，停中每格额外产出 +$8 并喂给主力"),
    "multi_line_amp": CoreDef("multi_line_amp", "多线谐振器", "AMP", NEON_PINK, "同一次拉杆点亮 2 条及以上连线时，所有奖励额外翻倍"),
    "shield_battery": CoreDef("shield_battery", "护盾蓄电池", "SHD", NEON_CYAN, "每点亮 1 条连线为基地护盾修复 +6 HP"),
    "hero_crit_bus": CoreDef("hero_crit_bus", "神经暴击总线", "CRT", NEON_RED, "全队暴击伤害从 180% 飙升至 260%，大字暴击爽翻"),
}


@dataclass
class ReelSlot:
    symbol_id: str
    mod: str | None = None  # None, x2, crit, wild

    def is_wild(self) -> bool:
        return self.symbol_id == "wild" or self.mod == "wild"


@dataclass
class PaylineHit:
    line_name: str
    cells: list[tuple[int, int]]
    symbol_id: str
    is_diagonal: bool
    multiplier: int = 1


@dataclass
class SpinResolution:
    grid: list[list[ReelSlot]]
    paylines: list[PaylineHit] = field(default_factory=list)
    gold_gain: int = 0
    hero_spawns: list[tuple[str, int]] = field(default_factory=list)  # (hero_id, weight)
    cannon_shots: int = 0
    orbital_strikes: int = 0
    frenzy_seconds: float = 0.0
    nudge_gain: int = 0
    shield_heal: int = 0
    is_jackpot: bool = False


class PhysicalSlotMachine:
    """3 条真实物理环形滚轴的老虎机驱动器，完全解耦于具体战斗逻辑。"""

    MIN_REEL_LEN = 4
    MAX_REEL_LEN = 10

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.reels: list[list[ReelSlot]] = []
        self.stops: list[int] = [0, 0, 0]
        self.held_cols: list[bool] = [False, False, False]
        self.spin_count = 0
        self.spin_cost_base = 10
        self.spins_this_wave = 0
        self.nudge_charges = 3
        self.temp_center_wild = False
        self.last_paylines: list[PaylineHit] = []
        self.reset_machine()

    def reset_machine(self) -> None:
        """初始化 3 条有差异化排布的初始物理滚轴，开局即可体验三连与微调。"""
        self.reels = [
            [
                ReelSlot("gunner"),
                ReelSlot("blade"),
                ReelSlot("gold"),
                ReelSlot("hacker"),
                ReelSlot("cannon"),
                ReelSlot("scrap"),
                ReelSlot("drone"),
            ],
            [
                ReelSlot("gunner"),
                ReelSlot("gold"),
                ReelSlot("blade"),
                ReelSlot("mech"),
                ReelSlot("wild"),
                ReelSlot("scrap"),
                ReelSlot("hacker"),
            ],
            [
                ReelSlot("gunner"),
                ReelSlot("blade"),
                ReelSlot("gold"),
                ReelSlot("mech"),
                ReelSlot("cannon"),
                ReelSlot("drone"),
                ReelSlot("scrap"),
            ],
        ]
        self.stops = [1, 1, 1]
        self.held_cols = [False, False, False]
        self.spin_count = 0
        self.spins_this_wave = 0
        self.nudge_charges = 3
        self.temp_center_wild = False
        self.last_paylines = []

    def get_visible_grid(self) -> list[list[ReelSlot]]:
        """返回当前 3x3 窗口中的物理槽位（行 0/1/2，列 0/1/2）。"""
        grid: list[list[ReelSlot]] = [[None, None, None] for _ in range(3)]  # type: ignore[list-item]
        for col in range(3):
            strip = self.reels[col]
            n = len(strip)
            mid = self.stops[col] % n
            indices = [(mid - 1) % n, mid, (mid + 1) % n]
            for row, idx in enumerate(indices):
                slot = strip[idx]
                if self.temp_center_wild and row == 1 and col == 1:
                    grid[row][col] = ReelSlot("wild", mod=slot.mod)
                else:
                    grid[row][col] = slot
        return grid

    def get_spin_cost(self, cores: set[str]) -> int:
        hold_count = sum(1 for h in self.held_cols if h)
        hold_fee = 0 if "free_hold" in cores else hold_count * 8
        wave_step = (self.spins_this_wave // 2) * 2
        return self.spin_cost_base + wave_step + hold_fee

    def toggle_hold(self, col: int) -> bool:
        if not (0 <= col < 3):
            return False
        if self.held_cols[col]:
            self.held_cols[col] = False
            return True
        # 最多同时锁定 2 列，保留悬念与操作爽感
        if sum(1 for h in self.held_cols if h) < 2:
            self.held_cols[col] = True
            return True
        return False

    def spin(self, cores: set[str]) -> SpinResolution:
        """转动未锁定的物理滚轴并计算本次所有产出与赔付线。"""
        self.spin_count += 1
        self.spins_this_wave += 1
        self.temp_center_wild = ("wild_pity" in cores) and (self.spin_count % 3 == 0)

        for col in range(3):
            if not self.held_cols[col]:
                n = len(self.reels[col])
                self.stops[col] = (self.stops[col] + self.rng.randint(2, n + 4)) % n

        return self.evaluate_grid(cores, is_nudge=False)

    def nudge(self, col: int, direction: int, cores: set[str]) -> SpinResolution | None:
        """手拨指定物理滚轴向上(-1)或向下(+1)移动一格，并立即重新判定新连线！"""
        if self.nudge_charges <= 0 or not (0 <= col < 3):
            return None
        self.nudge_charges -= 1
        n = len(self.reels[col])
        self.stops[col] = (self.stops[col] + direction) % n
        res = self.evaluate_grid(cores, is_nudge=True)
        if "nudge_capacitor" in cores:
            res.frenzy_seconds += 4.0
        return res

    def evaluate_grid(self, cores: set[str], is_nudge: bool = False) -> SpinResolution:
        grid = self.get_visible_grid()
        res = SpinResolution(grid=grid)

        # 1. 检测 8 条赔付线
        hits: list[PaylineHit] = []
        for line_name, cells in PAYLINES:
            slots = [grid[r][c] for r, c in cells]
            non_wild = [s.symbol_id for s in slots if not s.is_wild()]
            if not non_wild:
                matched_id = "seven"
            elif len(set(non_wild)) == 1 and non_wild[0] != "scrap":
                matched_id = non_wild[0]
            else:
                continue

            mult = 1
            for s in slots:
                if s.mod == "x2":
                    mult *= 2
            hits.append(
                PaylineHit(
                    line_name=line_name,
                    cells=cells,
                    symbol_id=matched_id,
                    is_diagonal=("斜" in line_name),
                    multiplier=mult,
                )
            )

        res.paylines = hits
        self.last_paylines = hits
        line_amp = 2 if ("multi_line_amp" in cores and len(hits) >= 2) else 1

        # 2. 结算单格基础产出（仅在正式拉杆时结算全部 9 格；微调时仅触发新凑出的连线爆发，防止无限刷单格）
        if not is_nudge:
            if "spin_frenzy" in cores:
                res.frenzy_seconds += 3.0
            for r in range(3):
                for c in range(3):
                    slot = grid[r][c]
                    sdef = SYMBOL_DEFS[slot.symbol_id]
                    m = 2 if slot.mod == "x2" else 1
                    if slot.mod == "crit":
                        res.gold_gain += 10
                        res.frenzy_seconds += 3.0

                    if sdef.kind == "hero":
                        # 中行权重更高，鼓励关注中间主轴
                        res.hero_spawns.append((slot.symbol_id, m))
                    elif sdef.kind == "gold":
                        res.gold_gain += 7 * m
                    elif sdef.kind == "cannon":
                        res.cannon_shots += 1 * m
                    elif sdef.kind == "seven":
                        res.gold_gain += 12 * m
                    elif sdef.kind == "wild":
                        res.gold_gain += 5 * m
                    elif sdef.kind == "scrap" and "scrap_alchemy" in cores:
                        res.gold_gain += 8 * m

        # 3. 结算三连赔付线大爆发！
        for hit in hits:
            total_m = hit.multiplier * line_amp
            sdef = SYMBOL_DEFS[hit.symbol_id]
            if "rebate_printer" in cores:
                res.gold_gain += 14
            if "shield_battery" in cores:
                res.shield_heal += 6
            if hit.is_diagonal and "diag_orbital" in cores:
                res.orbital_strikes += 1

            if sdef.kind == "hero":
                res.hero_spawns.append((hit.symbol_id, 3 * total_m))
                res.frenzy_seconds += 2.5
                res.gold_gain += 10 * total_m
            elif sdef.kind == "gold":
                res.gold_gain += 65 * total_m
            elif sdef.kind == "cannon":
                res.orbital_strikes += 1 * total_m
            elif sdef.kind == "seven":
                res.is_jackpot = True
                res.gold_gain += 100 * total_m
                res.nudge_gain += 3
                res.frenzy_seconds += 6.0
                res.orbital_strikes += 1

        if res.nudge_gain > 0:
            self.nudge_charges += res.nudge_gain

        return res

    # ---------------- 滚轴改装台接口 ----------------

    def add_symbol_to_reel(self, col: int, symbol_id: str, mod: str | None = None) -> tuple[bool, str]:
        if not (0 <= col < 3):
            return False, "无效滚轴"
        if len(self.reels[col]) >= self.MAX_REEL_LEN:
            return False, f"第 {col + 1} 轴已满 ({self.MAX_REEL_LEN} 格)"
        self.reels[col].append(ReelSlot(symbol_id, mod=mod))
        return True, f"已向第 {col + 1} 轴装入【{SYMBOL_DEFS[symbol_id].name}】！"

    def remove_slot_from_reel(self, col: int, idx: int) -> tuple[bool, str]:
        if not (0 <= col < 3) or not (0 <= idx < len(self.reels[col])):
            return False, "无效槽位"
        if len(self.reels[col]) <= self.MIN_REEL_LEN:
            return False, f"每条滚轴最少保留 {self.MIN_REEL_LEN} 格"
        removed = self.reels[col].pop(idx)
        self.stops[col] %= len(self.reels[col])
        return True, f"已拆除【{SYMBOL_DEFS[removed.symbol_id].name}】，中奖密度提升！"

    def apply_mod_to_slot(self, col: int, idx: int, mod_id: str) -> tuple[bool, str]:
        if not (0 <= col < 3) or not (0 <= idx < len(self.reels[col])):
            return False, "无效槽位"
        slot = self.reels[col][idx]
        slot.mod = mod_id
        return True, f"已给【{SYMBOL_DEFS[slot.symbol_id].name}】贴上{MOD_DEFS[mod_id]['name']}！"
