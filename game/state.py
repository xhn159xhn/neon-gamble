"""《霓虹赌局》核心状态机：老虎机联动、扑克构筑、霓虹轮盘连赌与黑市商店。"""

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
    get_ante_info,
)
from .data import (
    HAND_TYPES,
    RELIC_DEFS,
    ROULETTE_SECTORS,
    SYMBOL_DEFS,
    PokerCard,
    ShopOffer,
    create_standard_deck,
    evaluate_poker_hand,
)


@dataclass
class SlotEvent:
    row: int
    col: int
    text: str
    color: tuple[int, int, int]
    chips: int = 0
    mult: float = 0.0
    is_jackpot: bool = False


@dataclass
class BreakdownItem:
    label: str
    value_text: str
    color: tuple[int, int, int]


class GameState:
    """完整的 Roguelike 赌局核心状态与规则引擎（与渲染层解耦，便于单元测试）。"""

    MAX_RELICS = 6
    GRID_ROWS = 3
    GRID_COLS = 5
    HAND_SIZE = 7

    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)
        self.screen = "title"  # title, play, shop, victory, gameover
        self.phase = "slot_ready"  # slot_ready, slot_spinning, poker, roulette_choice, roulette_spinning
        self.ante = 1
        self.endless_mode = False
        self.score = 0
        self.cash = 20
        self.total_earned = 0
        self.best_single_turn = 0

        # 永久构筑成长项
        self.permanent_mult = 0.0
        self.diamond_bonus = 0
        self.hand_levels: dict[str, int] = {k: 1 for k in HAND_TYPES}
        self.relics: list[str] = []
        self.symbol_pool: list[str] = []
        self.deck: list[PokerCard] = []

        # 当前关卡状态
        self.turns_left = 4
        self.discards_left = 2

        # 老虎机 3x5 盘面
        self.grid: list[list[str]] = [["chip"] * self.GRID_COLS for _ in range(self.GRID_ROWS)]
        self.slot_chips = 0
        self.slot_mult = 0.0
        self.slot_xmult = 1.0
        self.slot_events: list[SlotEvent] = []
        self.slot_sevens_count = 0

        # 扑克手牌状态
        self.draw_pile: list[PokerCard] = []
        self.hand: list[PokerCard] = []
        self.selected_indices: list[int] = []
        self.last_hand_name = ""
        self.last_breakdown: list[BreakdownItem] = []

        # 当前待入账/轮盘豪赌彩池
        self.pending_pot = 0
        self.roulette_streak = 0
        self.roulette_target_idx = 0
        self.roulette_last_result = ""

        # 黑市商店
        self.shop_offers: list[ShopOffer] = []
        self.reroll_cost = 10
        self.last_clear_cash = 0
        self.status_banner = "拉动霓虹拉杆，开启本回合豪赌！"

        self.reset_run()
        self.screen = "title"

    def has_relic(self, relic_id: str) -> bool:
        return relic_id in self.relics

    def reset_run(self) -> None:
        self.screen = "play"
        self.ante = 1
        self.endless_mode = False
        self.score = 0
        self.cash = 22
        self.total_earned = 0
        self.best_single_turn = 0
        self.permanent_mult = 0.0
        self.diamond_bonus = 0
        self.hand_levels = {k: 1 for k in HAND_TYPES}
        self.relics = []
        self.symbol_pool = [
            "cherry", "cherry", "cherry",
            "chip", "chip", "chip",
            "diamond", "diamond",
            "magnet", "battery", "dice", "cat",
            "seven", "bomb",
            "virus", "virus",
        ]
        self.deck = create_standard_deck()
        self.start_ante(1)

    def get_ante_target(self) -> int:
        return get_ante_info(self.ante)["target"]

    def get_ante_name(self) -> str:
        return get_ante_info(self.ante)["name"]

    def start_ante(self, ante: int) -> None:
        self.ante = ante
        self.score = 0
        self.turns_left = 4 + (1 if self.has_relic("extra_lever") else 0)
        self.draw_pile = list(self.deck)
        self.rng.shuffle(self.draw_pile)
        self.hand = []
        self.selected_indices = []
        self.begin_turn()

    def begin_turn(self) -> None:
        self.phase = "slot_ready"
        self.slot_chips = 0
        self.slot_mult = 0.0
        self.slot_xmult = 1.0
        self.slot_events = []
        self.slot_sevens_count = 0
        self.pending_pot = 0
        self.roulette_streak = 0
        self.roulette_last_result = ""
        self.last_breakdown = []
        boss_penalty = 1 if (self.ante == 4 and self.turns_left == (4 + (1 if self.has_relic("extra_lever") else 0))) else 0
        self.discards_left = max(1, 2 + (1 if self.has_relic("golden_hand") else 0) - boss_penalty)
        self.selected_indices = []
        self.status_banner = "阶段 1：点击【拉动拉杆】或按 SPACE 触发老虎机联动！"

    # ---------------- 阶段 A：赛博老虎机 ----------------

    def spin_slot(self) -> list[SlotEvent]:
        """抽取 3x5 老虎机符号并结算全部联动，返回逐格特效事件列表。"""
        pool = list(self.symbol_pool) if self.symbol_pool else ["cherry"]
        self.grid = [
            [self.rng.choice(pool) for _ in range(self.GRID_COLS)]
            for _ in range(self.GRID_ROWS)
        ]

        events: list[SlotEvent] = []
        total_chips = 0
        total_mult = 0.0
        xmult = 1.0
        sevens = 0
        unique_syms = set()
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                unique_syms.add(self.grid[r][c])
                if self.grid[r][c] == "seven":
                    sevens += 1

        self.slot_sevens_count = sevens
        destroyed_viruses: set[tuple[int, int]] = set()
        row_battery_bonus = [0, 0, 0]
        for r in range(self.GRID_ROWS):
            bats = sum(1 for c in range(self.GRID_COLS) if self.grid[r][c] == "battery")
            if bats > 0:
                mult_factor = 2 if self.has_relic("magnet_resonance") else 1
                row_battery_bonus[r] = bats * 12 * mult_factor

        for r in range(self.GRID_ROWS):
            row_chips_count = sum(1 for c in range(self.GRID_COLS) if self.grid[r][c] == "chip")
            for c in range(self.GRID_COLS):
                sym_id = self.grid[r][c]
                sdef = SYMBOL_DEFS[sym_id]
                cell_chips = sdef.base_chips
                cell_mult = 0.0
                label = f"+{cell_chips}"
                col = sdef.color

                if sym_id == "cherry":
                    adj = self._count_adjacent(r, c, "cherry")
                    if adj > 0:
                        cell_chips += adj * 8
                        label = f"+{cell_chips} 连樱"
                elif sym_id == "chip":
                    if row_chips_count > 1:
                        cell_chips += (row_chips_count - 1) * 10
                        label = f"+{cell_chips} 阵列"
                elif sym_id == "diamond":
                    cell_chips += self.diamond_bonus
                    self.diamond_bonus += 3
                    label = f"+{cell_chips} 成长"
                elif sym_id == "magnet":
                    absorbed = 0
                    for nr, nc in self._neighbors4(r, c):
                        absorbed += SYMBOL_DEFS[self.grid[nr][nc]].base_chips
                    factor = 3.0 if self.has_relic("magnet_resonance") else 1.5
                    cell_chips += int(absorbed * factor)
                    label = f"+{cell_chips} 磁吸"
                elif sym_id == "battery":
                    label = f"+{cell_chips} 充能"
                elif sym_id == "cat":
                    bonus = (self.cash // 20) * 10
                    cell_chips += bonus
                    label = f"+{cell_chips} 招财"
                elif sym_id == "bomb":
                    cleared = 0
                    for nr, nc in self._neighbors4(r, c):
                        if self.grid[nr][nc] == "virus" and (nr, nc) not in destroyed_viruses:
                            destroyed_viruses.add((nr, nc))
                            cleared += 1
                    if cleared > 0:
                        self.permanent_mult += cleared * 0.5
                        cell_mult += cleared * 1.0
                        # 同时从符号池移除 1 个病毒，实现卡池精炼
                        for _ in range(cleared):
                            if "virus" in self.symbol_pool:
                                self.symbol_pool.remove("virus")
                        label = f"爆破x{cleared} +倍率!"
                elif sym_id == "crown":
                    cell_mult += 1.2
                    self.cash += 4
                    label = f"+{cell_chips} +$4"
                elif sym_id == "virus":
                    if self.has_relic("virus_hacker"):
                        cell_chips = 38
                        cell_mult += 1.2
                        label = "+38 黑客!"
                        col = NEON_LIME
                elif sym_id == "dice":
                    roll = self.rng.randint(1, 6)
                    cell_mult += roll * 0.5
                    label = f"骰{roll} +{roll * 0.5:.1f}x"
                elif sym_id == "void":
                    bonus = len(unique_syms) * 8
                    cell_chips += bonus
                    label = f"+{cell_chips} 奇点"

                # 行电池充能加成
                if row_battery_bonus[r] > 0 and sym_id != "virus":
                    cell_chips += row_battery_bonus[r]

                total_chips += cell_chips
                total_mult += cell_mult
                events.append(SlotEvent(r, c, label, col, chips=cell_chips, mult=cell_mult))

        # 777 JACKPOT 检查
        if sevens >= 3:
            total_chips += 220
            total_mult += 2.5
            events.append(
                SlotEvent(1, 2, "777 JACKPOT! +220 / +2.5x", NEON_GOLD, chips=220, mult=2.5, is_jackpot=True)
            )

        if self.has_relic("seven_fever") and sevens > 0:
            xmult *= (1.4 ** sevens)

        if self.has_relic("slot_overdrive"):
            total_chips *= 2

        self.slot_chips = total_chips
        self.slot_mult = round(total_mult, 2)
        self.slot_xmult = round(xmult, 2)
        self.slot_events = events

        # 抽好扑克手牌，准备进入阶段 B
        self._refill_hand()
        self.phase = "poker"
        self.status_banner = "阶段 2：选 1~5 张扑克牌打出牌型，乘算老虎机底分！"
        return events

    def _neighbors4(self, r: int, c: int) -> list[tuple[int, int]]:
        out = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.GRID_ROWS and 0 <= nc < self.GRID_COLS:
                out.append((nr, nc))
        return out

    def _count_adjacent(self, r: int, c: int, target_id: str) -> int:
        return sum(1 for nr, nc in self._neighbors4(r, c) if self.grid[nr][nc] == target_id)

    # ---------------- 阶段 B：霓虹扑克 ----------------

    def _draw_one_card(self) -> PokerCard:
        if not self.draw_pile:
            self.draw_pile = list(self.deck)
            self.rng.shuffle(self.draw_pile)
        return self.draw_pile.pop()

    def _refill_hand(self) -> None:
        while len(self.hand) < self.HAND_SIZE:
            self.hand.append(self._draw_one_card())
        self.sort_hand_by_rank()

    def sort_hand_by_rank(self) -> None:
        selected_uids = {self.hand[i].uid for i in self.selected_indices if 0 <= i < len(self.hand)}
        self.hand.sort(key=lambda c: (-c.rank, c.suit))
        self.selected_indices = [i for i, c in enumerate(self.hand) if c.uid in selected_uids]

    def sort_hand_by_suit(self) -> None:
        selected_uids = {self.hand[i].uid for i in self.selected_indices if 0 <= i < len(self.hand)}
        order = {"S": 0, "H": 1, "D": 2, "C": 3}
        self.hand.sort(key=lambda c: (order[c.suit], -c.rank))
        self.selected_indices = [i for i, c in enumerate(self.hand) if c.uid in selected_uids]

    def toggle_select_card(self, idx: int) -> bool:
        if self.phase != "poker" or not (0 <= idx < len(self.hand)):
            return False
        if idx in self.selected_indices:
            self.selected_indices.remove(idx)
            return True
        if len(self.selected_indices) < 5:
            self.selected_indices.append(idx)
            return True
        return False

    def get_hand_type_stats(self, hand_key: str) -> tuple[str, int, float]:
        info = HAND_TYPES[hand_key]
        lvl = self.hand_levels.get(hand_key, 1)
        chips = info["chips"] + (lvl - 1) * info["up_chips"]
        mult = round(info["mult"] + (lvl - 1) * info["up_mult"], 2)
        return info["name"], chips, mult

    def preview_selected_hand(self) -> tuple[str, int, float, int]:
        """实时预览当前选中手牌的牌型名、牌型筹码、牌型倍率、预估总分。"""
        if not self.selected_indices:
            return "未选牌", 0, 0.0, 0
        cards = [self.hand[i] for i in self.selected_indices if 0 <= i < len(self.hand)]
        hkey, scoring = evaluate_poker_hand(cards)
        hname, hchips, hmult = self.get_hand_type_stats(hkey)

        est_chips = self.slot_chips + hchips
        est_mult = 1.0 + self.permanent_mult + self.slot_mult + hmult
        est_xmult = self.slot_xmult

        for c in scoring:
            est_chips += c.chip_value
            if c.edition == "gold":
                est_chips += 35
                if self.has_relic("golden_hand"):
                    est_xmult *= 1.25
            elif c.edition == "overload":
                est_xmult *= 1.5
                if self.has_relic("holo_prism"):
                    est_mult += 3.0
            elif c.edition == "holo":
                est_chips += c.chip_value
                est_mult += 2.0
                if self.has_relic("holo_prism"):
                    est_mult += 3.0

        if self.has_relic("overclock_gpu"):
            est_xmult *= 1.45
        if self.has_relic("flush_mania") and hkey in ("flush", "straight_flush", "royal_flush"):
            est_xmult *= 2.4
        if self.has_relic("greed_algo"):
            est_mult += (self.cash // 25) * 2.0
        if self.has_relic("straight_engine") and hkey in ("straight", "full_house", "straight_flush", "royal_flush"):
            est_chips += 180
            est_mult += 4.0
        if self.has_relic("pair_amplifier") and hkey in ("pair", "two_pair", "three_kind", "four_kind"):
            est_mult += 3.5

        return hname, hchips, hmult, int(round(est_chips * est_mult * est_xmult))

    def discard_selected(self) -> bool:
        if self.phase != "poker" or self.discards_left <= 0 or not self.selected_indices:
            return False
        self.discards_left -= 1
        for idx in sorted(self.selected_indices, reverse=True):
            self.hand.pop(idx)
        self.selected_indices = []
        self._refill_hand()
        self.status_banner = f"已换牌！剩余弃牌次数：{self.discards_left}"
        return True

    def play_selected_hand(self) -> dict:
        """结算选中的扑克手牌，合并老虎机底分和所有遗物倍率，生成待入账彩池。"""
        if self.phase != "poker" or not self.selected_indices:
            return {"ok": False}

        cards = [self.hand[i] for i in self.selected_indices]
        hkey, scoring = evaluate_poker_hand(cards)
        hname, hchips, hmult = self.get_hand_type_stats(hkey)
        self.last_hand_name = hname

        total_chips = self.slot_chips + hchips
        total_mult = 1.0 + self.permanent_mult + self.slot_mult + hmult
        total_xmult = self.slot_xmult
        cash_gain = 0

        breakdown: list[BreakdownItem] = [
            BreakdownItem("老虎机底分", f"+{self.slot_chips} 筹码", NEON_CYAN),
            BreakdownItem(f"牌型 {hname}", f"+{hchips} / +{hmult:.1f}x", NEON_PINK),
        ]
        if self.slot_mult > 0 or self.permanent_mult > 0:
            breakdown.append(
                BreakdownItem("联动与永久倍率", f"+{self.slot_mult + self.permanent_mult:.1f}x", NEON_GOLD)
            )

        card_chips = 0
        for c in scoring:
            card_chips += c.chip_value
            if c.edition == "gold":
                card_chips += 35
                cash_gain += 8
                if self.has_relic("golden_hand"):
                    total_xmult *= 1.25
            elif c.edition == "overload":
                total_xmult *= 1.5
                if self.has_relic("holo_prism"):
                    total_mult += 3.0
            elif c.edition == "holo":
                card_chips += c.chip_value
                total_mult += 2.0
                if self.has_relic("holo_prism"):
                    total_mult += 3.0

        total_chips += card_chips
        breakdown.append(BreakdownItem("计分牌点数", f"+{card_chips} 筹码", NEON_BLUE))

        # 遗物结算
        if self.has_relic("greed_algo"):
            bonus = (self.cash // 25) * 2.0
            if bonus > 0:
                total_mult += bonus
                breakdown.append(BreakdownItem("贪婪算法", f"+{bonus:.1f}x", NEON_GOLD))
        if self.has_relic("straight_engine") and hkey in ("straight", "full_house", "straight_flush", "royal_flush"):
            total_chips += 180
            total_mult += 4.0
            breakdown.append(BreakdownItem("顺子引擎", "+180 / +4.0x", NEON_CYAN))
        if self.has_relic("pair_amplifier") and hkey in ("pair", "two_pair", "three_kind", "four_kind"):
            total_mult += 3.5
            breakdown.append(BreakdownItem("对子增幅器", "+3.5x", NEON_PINK))
        if self.has_relic("flush_mania") and hkey in ("flush", "straight_flush", "royal_flush"):
            total_xmult *= 2.4
            breakdown.append(BreakdownItem("同花狂热", "x2.40!", NEON_PINK))
        if self.has_relic("overclock_gpu"):
            total_xmult *= 1.45
            breakdown.append(BreakdownItem("超频显卡", "x1.45!", NEON_CYAN))

        crit_triggered = False
        if self.has_relic("crit_chip") and self.rng.random() < 0.30:
            total_xmult *= 2.8
            crit_triggered = True
            breakdown.append(BreakdownItem("神经暴击!", "x2.80!!", NEON_RED))

        final_pot = max(1, int(round(total_chips * total_mult * total_xmult)))
        self.pending_pot = final_pot
        self.cash += cash_gain
        self.last_breakdown = breakdown

        # 移除打出的牌并补充手牌
        for idx in sorted(self.selected_indices, reverse=True):
            self.hand.pop(idx)
        self.selected_indices = []
        self._refill_hand()

        # 进入阶段 C：霓虹轮盘翻倍抉择
        self.phase = "roulette_choice"
        self.status_banner = f"牌型【{hname}】产出 {final_pot:,} 筹码！选择直接入账，或压上霓虹轮盘豪赌！"
        return {
            "ok": True,
            "hand_name": hname,
            "pot": final_pot,
            "cash_gain": cash_gain,
            "crit": crit_triggered,
            "chips": total_chips,
            "mult": round(total_mult * total_xmult, 2),
        }

    # ---------------- 阶段 C：高危霓虹轮盘 ----------------

    def roll_roulette_outcome(self) -> dict:
        """抽取本次轮盘落点并计算结果（由 UI 播放转盘动画后调用 apply_roulette_outcome）。"""
        idx = self.rng.randrange(len(ROULETTE_SECTORS))
        self.roulette_target_idx = idx
        sector = ROULETTE_SECTORS[idx]
        return {"index": idx, "sector": sector}

    def apply_roulette_outcome(self, idx: int) -> dict:
        """根据轮盘扇区结算彩池变化。"""
        sector = ROULETTE_SECTORS[idx]
        sid = sector["id"]
        mult = sector["mult"]
        cash = sector["cash"]
        title = sector["title"]
        busted = False

        if sid == "bust":
            if self.has_relic("dealer_buster"):
                mult = 2.5
                title = "庄家克星反杀 x2.5!"
            else:
                busted = True
                self.pending_pot = 0
                self.roulette_last_result = "爆仓归零！彩池清空..."

        if not busted:
            self.pending_pot = max(1, int(round(self.pending_pot * mult)))
            if cash > 0:
                self.cash += cash
            self.roulette_streak += 1
            if self.has_relic("gambler_soul"):
                self.permanent_mult = round(self.permanent_mult + 1.2, 2)
            self.roulette_last_result = f"{title}！彩池飙升至 {self.pending_pot:,}"

        return {
            "busted": busted,
            "title": title,
            "mult": mult,
            "cash": cash,
            "pot": self.pending_pot,
        }

    def bank_pending_pot(self) -> dict:
        """将彩池筹码正式计入总分，并判定过关、胜利或失败。"""
        gained = self.pending_pot
        self.score += gained
        self.total_earned += gained
        if gained > self.best_single_turn:
            self.best_single_turn = gained
        self.pending_pot = 0
        self.turns_left -= 1

        target = self.get_ante_target()
        if self.score >= target:
            return self._handle_ante_cleared()

        if self.turns_left <= 0:
            self.screen = "gameover"
            self.status_banner = "回合耗尽，未达盲注目标。按下重新开始再来一局！"
            return {"status": "gameover", "gained": gained}

        self.begin_turn()
        return {"status": "next_turn", "gained": gained}

    def _handle_ante_cleared(self) -> dict:
        info = get_ante_info(self.ante)
        base_reward = info["reward"]
        turn_bonus = self.turns_left * 8
        interest = 0
        if self.has_relic("neon_interest"):
            interest = min(60, int(self.cash * 0.30))
        total_cash = base_reward + turn_bonus + interest
        self.cash += total_cash
        self.last_clear_cash = total_cash

        if self.ante == 8 and not self.endless_mode:
            self.screen = "victory"
            self.status_banner = "恭喜击穿终极庄家 AI！可继续挑战无尽超频模式！"
            return {"status": "victory", "cash": total_cash}

        self.open_shop()
        return {"status": "shop", "cash": total_cash}

    # ---------------- 黑市商店系统 ----------------

    def open_shop(self) -> None:
        self.screen = "shop"
        self.reroll_cost = 10
        self.generate_shop_offers()
        self.status_banner = f"第 {self.ante} 关通关！获得 +${self.last_clear_cash}，欢迎来到黑市义体商店"

    def generate_shop_offers(self) -> None:
        offers: list[ShopOffer] = []

        # 3 个未拥有的遗物芯片
        available_relics = [r for r in RELIC_DEFS.values() if r.id not in self.relics]
        self.rng.shuffle(available_relics)
        for r in available_relics[:3]:
            offers.append(
                ShopOffer(
                    kind="relic",
                    item_id=r.id,
                    title=r.name,
                    desc=r.desc,
                    price=r.price,
                    color=r.color,
                    extra={"tag": r.tag},
                )
            )

        # 3 个老虎机符号
        buyable_syms = [s for s in SYMBOL_DEFS.values() if s.id != "virus"]
        for s in self.rng.sample(buyable_syms, 3):
            offers.append(
                ShopOffer(
                    kind="symbol",
                    item_id=s.id,
                    title=f"符号:{s.name}",
                    desc=s.desc,
                    price=s.price,
                    color=s.color,
                )
            )

        # 1 个扑克牌面霓虹改造券
        edition_choice = self.rng.choice([
            ("overload", "过载红卡改造", "随机将牌组 2 张牌升级为过载红卡 (x1.5)", 26, NEON_RED),
            ("gold", "霓虹金卡镀膜", "随机将牌组 2 张牌升级为霓虹金卡 (+35筹码/+$8)", 22, NEON_GOLD),
            ("holo", "全息蓝卡投影", "随机将牌组 2 张牌升级为全息蓝卡 (重触发/+2x)", 24, NEON_BLUE),
        ])
        offers.append(
            ShopOffer(
                kind="card_upgrade",
                item_id=edition_choice[0],
                title=edition_choice[1],
                desc=edition_choice[2],
                price=edition_choice[3],
                color=edition_choice[4],
            )
        )

        # 1 个随机牌型升级芯片
        hkey = self.rng.choice(["pair", "two_pair", "three_kind", "straight", "flush", "full_house"])
        hinfo = HAND_TYPES[hkey]
        offers.append(
            ShopOffer(
                kind="hand_upgrade",
                item_id=hkey,
                title=f"升级:{hinfo['name']}",
                desc=f"{hinfo['name']}永久 +{hinfo['up_chips']} 筹码, +{hinfo['up_mult']:.1f}x 倍率",
                price=20,
                color=NEON_PINK,
            )
        )

        # 1 个销毁垃圾符号服务
        if "virus" in self.symbol_pool:
            offers.append(
                ShopOffer(
                    kind="purge_virus",
                    item_id="virus",
                    title="杀毒清理协议",
                    desc="从老虎机符号池永久移除 1 个故障病毒",
                    price=12,
                    color=NEON_LIME,
                )
            )
        else:
            offers.append(
                ShopOffer(
                    kind="perm_mult",
                    item_id="boost",
                    title="神经增幅针",
                    desc="永久增加 +1.5 全局基础倍率",
                    price=28,
                    color=NEON_PURPLE,
                )
            )

        self.shop_offers = offers

    def buy_offer(self, index: int) -> tuple[bool, str]:
        if not (0 <= index < len(self.shop_offers)):
            return False, "无效商品"
        offer = self.shop_offers[index]
        if offer.sold:
            return False, "已售罄"
        if self.cash < offer.price:
            return False, "现金不足！"
        if offer.kind == "relic" and len(self.relics) >= self.MAX_RELICS:
            return False, f"遗物槽已满 (最多 {self.MAX_RELICS} 个)"

        self.cash -= offer.price
        offer.sold = True

        if offer.kind == "relic":
            self.relics.append(offer.item_id)
            return True, f"已装备遗物【{offer.title}】！"
        if offer.kind == "symbol":
            self.symbol_pool.append(offer.item_id)
            return True, f"已向老虎机加入【{SYMBOL_DEFS[offer.item_id].name}】！"
        if offer.kind == "card_upgrade":
            candidates = [c for c in self.deck if c.edition == "normal"] or list(self.deck)
            chosen = self.rng.sample(candidates, min(2, len(candidates)))
            for c in chosen:
                c.edition = offer.item_id
            return True, f"已改造 {len(chosen)} 张扑克牌为{chosen[0].edition_name}！"
        if offer.kind == "hand_upgrade":
            self.hand_levels[offer.item_id] = self.hand_levels.get(offer.item_id, 1) + 1
            return True, f"牌型【{HAND_TYPES[offer.item_id]['name']}】升至 Lv.{self.hand_levels[offer.item_id]}！"
        if offer.kind == "purge_virus":
            if "virus" in self.symbol_pool:
                self.symbol_pool.remove("virus")
            return True, "成功清除 1 个故障病毒！"
        if offer.kind == "perm_mult":
            self.permanent_mult = round(self.permanent_mult + 1.5, 2)
            return True, "全局基础倍率永久 +1.5！"

        return True, "购买成功"

    def reroll_shop(self) -> tuple[bool, str]:
        if self.cash < self.reroll_cost:
            return False, "现金不足，无法刷新！"
        self.cash -= self.reroll_cost
        self.reroll_cost += 4
        self.generate_shop_offers()
        return True, "黑市货架已刷新！"

    def leave_shop_next_ante(self) -> None:
        self.screen = "play"
        self.start_ante(self.ante + 1)

    def continue_endless(self) -> None:
        self.endless_mode = True
        self.open_shop()
