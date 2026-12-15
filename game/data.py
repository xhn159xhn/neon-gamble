"""《霓虹赌局》核心数据定义：老虎机符号、扑克牌型评估、霓虹轮盘与遗物芯片。"""

from __future__ import annotations

from collections import Counter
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
    base_chips: int
    rarity: str  # common, rare, epic
    price: int
    color: tuple[int, int, int]
    desc: str


SYMBOL_DEFS: dict[str, SymbolDef] = {
    "cherry": SymbolDef(
        "cherry", "霓虹樱桃", 10, "common", 12, NEON_PINK,
        "基础 +10 筹码；每个相邻樱桃额外 +8 筹码",
    ),
    "chip": SymbolDef(
        "chip", "电子芯片", 14, "common", 16, NEON_CYAN,
        "基础 +14 筹码；同行每多 1 个芯片，额外 +10 筹码",
    ),
    "diamond": SymbolDef(
        "diamond", "赛博钻石", 24, "rare", 26, NEON_BLUE,
        "基础 +24 筹码；每次出现永久使钻石基础筹码 +3",
    ),
    "seven": SymbolDef(
        "seven", "黄金 777", 40, "epic", 38, NEON_GOLD,
        "基础 +40；凑齐 3 个触发 JACKPOT (+220/+2.5x)",
    ),
    "magnet": SymbolDef(
        "magnet", "霓虹磁铁", 12, "rare", 24, NEON_PINK,
        "吸收上下左右相邻格子的基础价值并 1.5 倍爆发",
    ),
    "battery": SymbolDef(
        "battery", "数据电池", 15, "rare", 22, NEON_LIME,
        "给同行所有符号充能，同行每个符号额外 +12 筹码",
    ),
    "cat": SymbolDef(
        "cat", "招财赛博猫", 18, "rare", 25, NEON_GOLD,
        "每持有 $20 现金，额外产出 +10 筹码",
    ),
    "bomb": SymbolDef(
        "bomb", "过载炸弹", 45, "rare", 24, NEON_RED,
        "清除相邻的故障病毒，每清除 1 个永久 +0.5 全局倍率",
    ),
    "crown": SymbolDef(
        "crown", "黑桃王冠", 28, "epic", 34, NEON_GOLD,
        "基础 +28 筹码，且直接提供 +1.2 倍率与 +$4 现金",
    ),
    "virus": SymbolDef(
        "virus", "故障病毒", 2, "common", 8, NEON_LIME,
        "干扰块仅 +2 筹码；可用炸弹清除，或配病毒黑客芯片变废为宝",
    ),
    "dice": SymbolDef(
        "dice", "量子骰子", 16, "rare", 24, NEON_PURPLE,
        "随机掷出 1~6 点，直接增加对应数值的倍率 (+0.5~+3.0)",
    ),
    "void": SymbolDef(
        "void", "黑洞奇点", 30, "epic", 40, NEON_PURPLE,
        "基础 +30 筹码，且每有 1 种不同符号在盘面就额外 +8 筹码",
    ),
}


@dataclass
class PokerCard:
    rank: int  # 2..14 (11=J, 12=Q, 13=K, 14=A)
    suit: str  # S, H, D, C
    edition: str = "normal"  # normal, gold, overload, holo
    uid: int = 0

    @property
    def rank_label(self) -> str:
        mapping = {11: "J", 12: "Q", 13: "K", 14: "A"}
        return mapping.get(self.rank, str(self.rank))

    @property
    def chip_value(self) -> int:
        if self.rank == 14:
            return 14
        if self.rank >= 11:
            return 12
        return self.rank

    @property
    def edition_name(self) -> str:
        return {
            "normal": "标准",
            "gold": "霓虹金卡",
            "overload": "过载红卡",
            "holo": "全息蓝卡",
        }.get(self.edition, "标准")


HAND_TYPES: dict[str, dict] = {
    "high_card": {"name": "高牌", "chips": 15, "mult": 1.5, "up_chips": 15, "up_mult": 0.6},
    "pair": {"name": "对子", "chips": 30, "mult": 2.2, "up_chips": 20, "up_mult": 0.8},
    "two_pair": {"name": "两对", "chips": 50, "mult": 3.0, "up_chips": 25, "up_mult": 1.0},
    "three_kind": {"name": "三条", "chips": 75, "mult": 4.0, "up_chips": 30, "up_mult": 1.2},
    "straight": {"name": "顺子", "chips": 100, "mult": 5.0, "up_chips": 40, "up_mult": 1.6},
    "flush": {"name": "同花", "chips": 110, "mult": 5.5, "up_chips": 40, "up_mult": 1.6},
    "full_house": {"name": "葫芦", "chips": 145, "mult": 7.0, "up_chips": 50, "up_mult": 2.0},
    "four_kind": {"name": "四条", "chips": 190, "mult": 9.0, "up_chips": 65, "up_mult": 2.5},
    "straight_flush": {"name": "同花顺", "chips": 260, "mult": 12.0, "up_chips": 80, "up_mult": 3.5},
    "royal_flush": {"name": "皇家同花顺", "chips": 360, "mult": 16.0, "up_chips": 100, "up_mult": 4.5},
}


def evaluate_poker_hand(cards: list[PokerCard]) -> tuple[str, list[PokerCard]]:
    """评估 1~5 张扑克牌的牌型与参与计分的关键牌列表。"""
    if not cards:
        return "high_card", []

    ranks = sorted([c.rank for c in cards])
    counts = Counter(ranks)
    by_count = sorted(counts.items(), key=lambda kv: (-kv[1], -kv[0]))

    is_flush = len(cards) == 5 and len({c.suit for c in cards}) == 1
    unique_ranks = sorted(set(ranks))
    is_straight = False
    if len(cards) == 5 and len(unique_ranks) == 5:
        if unique_ranks[-1] - unique_ranks[0] == 4:
            is_straight = True
        elif unique_ranks == [2, 3, 4, 5, 14]:
            is_straight = True

    if is_flush and is_straight:
        if set(ranks) == {10, 11, 12, 13, 14}:
            return "royal_flush", list(cards)
        return "straight_flush", list(cards)

    if by_count[0][1] == 4:
        target = by_count[0][0]
        return "four_kind", [c for c in cards if c.rank == target]

    if by_count[0][1] == 3 and len(by_count) > 1 and by_count[1][1] == 2:
        return "full_house", list(cards)

    if is_flush:
        return "flush", list(cards)

    if is_straight:
        return "straight", list(cards)

    if by_count[0][1] == 3:
        target = by_count[0][0]
        return "three_kind", [c for c in cards if c.rank == target]

    if by_count[0][1] == 2 and len(by_count) > 1 and by_count[1][1] == 2:
        targets = {by_count[0][0], by_count[1][0]}
        return "two_pair", [c for c in cards if c.rank in targets]

    if by_count[0][1] == 2:
        target = by_count[0][0]
        return "pair", [c for c in cards if c.rank == target]

    highest = max(cards, key=lambda c: c.rank)
    return "high_card", [highest]


def create_standard_deck() -> list[PokerCard]:
    """生成 52 张初始扑克牌组，并赠送 2 张初始特效牌增强开局爽感。"""
    deck: list[PokerCard] = []
    uid = 1
    for suit in ("S", "H", "D", "C"):
        for rank in range(2, 15):
            deck.append(PokerCard(rank=rank, suit=suit, edition="normal", uid=uid))
            uid += 1
    # 开局随机赋予 2 张金卡与 1 张过载红卡
    picks = random.sample(deck, 3)
    picks[0].edition = "gold"
    picks[1].edition = "gold"
    picks[2].edition = "overload"
    return deck


# 赛博轮盘 8 个扇区
ROULETTE_SECTORS = [
    {"id": "x2_a", "label": "x2.0", "title": "霓虹翻倍", "mult": 2.0, "cash": 0, "color": NEON_CYAN},
    {"id": "half", "label": "x0.5", "title": "信号衰减", "mult": 0.5, "cash": 0, "color": NEON_ORANGE},
    {"id": "x3", "label": "x3.0", "title": "赛博狂喜", "mult": 3.0, "cash": 0, "color": NEON_PURPLE},
    {"id": "bonus", "label": "+$30", "title": "黑市红利", "mult": 1.2, "cash": 30, "color": NEON_LIME},
    {"id": "x2_b", "label": "x2.0", "title": "霓虹翻倍", "mult": 2.0, "cash": 0, "color": NEON_BLUE},
    {"id": "bust", "label": "爆仓", "title": "归零警报", "mult": 0.0, "cash": 0, "color": NEON_RED},
    {"id": "x5", "label": "x5.0", "title": "超级头奖", "mult": 5.0, "cash": 0, "color": NEON_GOLD},
    {"id": "x2_c", "label": "x2.0", "title": "霓虹翻倍", "mult": 2.0, "cash": 0, "color": NEON_PINK},
]


@dataclass
class RelicDef:
    id: str
    name: str
    price: int
    rarity: str
    color: tuple[int, int, int]
    tag: str  # 简短图标代号
    desc: str


RELIC_DEFS: dict[str, RelicDef] = {
    "overclock_gpu": RelicDef(
        "overclock_gpu", "超频显卡", 42, "rare", NEON_CYAN, "GPU",
        "所有回合最终得分直接 x1.45 独立乘算",
    ),
    "flush_mania": RelicDef(
        "flush_mania", "同花狂热", 38, "rare", NEON_PINK, "FLU",
        "打出同花或同花顺时，额外获得 x2.4 独立倍率",
    ),
    "magnet_resonance": RelicDef(
        "magnet_resonance", "磁力共振", 36, "rare", NEON_BLUE, "MAG",
        "老虎机中的磁铁与电池效果双倍触发",
    ),
    "dealer_buster": RelicDef(
        "dealer_buster", "庄家克星", 48, "epic", NEON_GOLD, "ACE",
        "霓虹轮盘的「爆仓」扇区变为 x2.5 反杀大奖！",
    ),
    "greed_algo": RelicDef(
        "greed_algo", "贪婪算法", 34, "common", NEON_GOLD, "$$$",
        "每持有 $25 现金，扑克结算时额外 +2.0 倍率",
    ),
    "golden_hand": RelicDef(
        "golden_hand", "黄金左手", 32, "common", NEON_ORANGE, "GLD",
        "每回合弃牌次数 +1，且每张打出的霓虹金卡额外 x1.25",
    ),
    "virus_hacker": RelicDef(
        "virus_hacker", "病毒黑客", 35, "rare", NEON_LIME, "HCK",
        "老虎机中每个故障病毒反转为 +38 筹码与 +1.2 倍率",
    ),
    "crit_chip": RelicDef(
        "crit_chip", "暴击芯片", 44, "epic", NEON_RED, "CRT",
        "每次扑克结算有 30% 概率触发神经暴击，最终得分 x2.8",
    ),
    "gambler_soul": RelicDef(
        "gambler_soul", "连赌之魂", 40, "rare", NEON_PURPLE, "ALL",
        "轮盘只要未爆仓，每次成功加注永久 +1.2 全局倍率",
    ),
    "seven_fever": RelicDef(
        "seven_fever", "777 狂潮", 45, "epic", NEON_GOLD, "777",
        "盘面每出现 1 个黄金 777，本回合独立倍率额外 x1.4",
    ),
    "straight_engine": RelicDef(
        "straight_engine", "顺子引擎", 34, "rare", NEON_CYAN, "STR",
        "打出顺子或葫芦时，额外 +180 筹码与 +4.0 倍率",
    ),
    "extra_lever": RelicDef(
        "extra_lever", "额外拉杆", 46, "epic", NEON_LIME, "+1T",
        "每关行动回合数 +1，容错与上限大幅提升",
    ),
    "pair_amplifier": RelicDef(
        "pair_amplifier", "对子增幅器", 26, "common", NEON_PINK, "2X2",
        "打出对子、两对、三条或四条时，额外 +3.5 倍率",
    ),
    "neon_interest": RelicDef(
        "neon_interest", "霓虹高利贷", 30, "common", NEON_LIME, "INT",
        "每次过关结算现金时，额外获得 30% 复利利息 (最高 +$60)",
    ),
    "holo_prism": RelicDef(
        "holo_prism", "全息棱镜", 40, "rare", NEON_BLUE, "HLO",
        "每张打出的全息蓝卡或过载红卡额外提供 +3.0 倍率",
    ),
    "slot_overdrive": RelicDef(
        "slot_overdrive", "滚轴超频", 36, "rare", NEON_ORANGE, "SLT",
        "老虎机阶段产出的全部筹码底分翻倍 (x2.0)",
    ),
}


@dataclass
class ShopOffer:
    kind: str  # relic, symbol, card_upgrade, hand_upgrade, purge_virus
    item_id: str
    title: str
    desc: str
    price: int
    color: tuple[int, int, int]
    sold: bool = False
    extra: dict = field(default_factory=dict)
