"""《霓虹赌局》全局状态机：连接物理滚轴驱动器、赛博战场、滚轴改装工坊、进化与核心三选一。"""

from __future__ import annotations

from dataclasses import dataclass
import random

from .battle_engine import HERO_ARCHETYPES, BattleEngine, BattleEvent
from .constants import get_wave_info
from .slot_engine import (
    CORE_DEFS,
    MOD_DEFS,
    SYMBOL_DEFS,
    PhysicalSlotMachine,
    SpinResolution,
)


@dataclass
class WorkshopOffer:
    symbol_id: str
    price: int
    sold: bool = False


class GameState:
    """整合老虎机驱动与自动战场主线的总状态管理器。"""

    MAX_CORES = 6

    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)
        self.slot = PhysicalSlotMachine(self.rng)
        self.battle = BattleEngine(self.rng)

        self.screen = "title"  # title, play, victory, gameover
        self.modal: str | None = None  # None, workshop, evolve, core_pick, help
        self.wave = 1
        self.endless = False
        self.gold = 75
        self.speed_mult = 1  # 1x or 2x
        self.cores: list[str] = []

        # 滚轴工坊选择状态
        self.workshop_col: int = 1
        self.workshop_slot_idx: int = 0
        self.workshop_offers: list[WorkshopOffer] = []
        self.workshop_reroll_cost = 8

        # 过波主板核心 3 选 1 候选
        self.core_choices: list[str] = []

        self.status_banner = "拉动物理滚轴招募/喂养主力英雄，准备就绪后点击【开启本波战斗】！"
        self.reset_run()
        self.screen = "title"

    @property
    def core_set(self) -> set[str]:
        return set(self.cores)

    def reset_run(self) -> None:
        self.screen = "play"
        self.modal = None
        self.wave = 1
        self.endless = False
        self.gold = 85
        self.speed_mult = 1
        self.cores = []
        self.slot.reset_machine()
        self.battle.reset()
        self.workshop_col = 1
        self.workshop_slot_idx = 0
        self.refresh_workshop_offers()
        self.status_banner = "拉动拉杆招募并吞噬喂养英雄！差一格三连可用 ↑↓ 手动拨轴！"

    def refresh_workshop_offers(self) -> None:
        pool = ["blade", "gunner", "hacker", "mech", "drone", "gold", "cannon", "seven", "wild"]
        picks = self.rng.sample(pool, 4)
        self.workshop_offers = [WorkshopOffer(sid, SYMBOL_DEFS[sid].price) for sid in picks]

    # ---------------- 驱动行为：拉杆 / 微调 / 锁轴 ----------------

    def can_spin(self) -> bool:
        return self.gold >= self.slot.get_spin_cost(self.core_set)

    def execute_spin(self) -> tuple[bool, SpinResolution | None, list[dict], list[BattleEvent]]:
        """消耗金币拉动物理滚轴，并将结果驱动到战场（空降、吞噬、轨道炮、狂暴）！"""
        cost = self.slot.get_spin_cost(self.core_set)
        if self.gold < cost:
            self.status_banner = f"金币不足！本次拉杆需要 ${cost}"
            return False, None, [], []

        self.gold -= cost
        res = self.slot.spin(self.core_set)
        recruit_logs, battle_events = self._apply_slot_resolution(res)
        return True, res, recruit_logs, battle_events

    def execute_nudge(self, col: int, direction: int) -> tuple[bool, SpinResolution | None, list[dict], list[BattleEvent]]:
        """手拨指定滚轴向上(-1)或向下(+1)一格，强行凑出多线大爆发！"""
        res = self.slot.nudge(col, direction, self.core_set)
        if res is None:
            self.status_banner = "微调充能已耗尽！过波自动补充，或前往改装工坊充能。"
            return False, None, [], []
        recruit_logs, battle_events = self._apply_slot_resolution(res)
        if res.paylines:
            self.status_banner = f"神级手拨！成功凑出 {len(res.paylines)} 条连线爆发！"
        else:
            self.status_banner = f"已手拨第 {col + 1} 轴，剩余微调：{self.slot.nudge_charges}"
        return True, res, recruit_logs, battle_events

    def _apply_slot_resolution(self, res: SpinResolution) -> tuple[list[dict], list[BattleEvent]]:
        self.gold += res.gold_gain
        if res.shield_heal > 0:
            self.battle.base_hp = min(self.battle.base_max_hp, self.battle.base_hp + res.shield_heal)
        if res.frenzy_seconds > 0:
            self.battle.frenzy_timer = max(self.battle.frenzy_timer, res.frenzy_seconds)

        recruit_logs: list[dict] = []
        for hero_id, weight in res.hero_spawns:
            log = self.battle.recruit_or_absorb(hero_id, weight, self.core_set)
            recruit_logs.append(log)

        battle_events: list[BattleEvent] = []
        for _ in range(res.cannon_shots):
            battle_events.extend(self.battle.fire_support_cannon(orbital=False, cores=self.core_set))
        for _ in range(res.orbital_strikes):
            battle_events.extend(self.battle.fire_support_cannon(orbital=True, cores=self.core_set))

        # 若有主力英雄达到 Lv.3 进化阈值，弹出二选一分支进化弹窗
        if self.battle.pending_evolution_slots and self.modal is None:
            self.modal = "evolve"

        if res.is_jackpot:
            self.status_banner = "777 JACKPOT!! 轨道巨炮 + $100 + 3 次微调 + 全队狂暴！"
        elif res.paylines:
            names = " / ".join(p.line_name for p in res.paylines[:3])
            self.status_banner = f"连线爆发 [{names}]！+{res.gold_gain} 金币，援军与吞噬能量飙升！"
        else:
            self.status_banner = f"拉杆结算：+${res.gold_gain}，触发 {len(recruit_logs)} 次部署/吞噬！"

        return recruit_logs, battle_events

    # ---------------- 波次流转与主板核心三选一 ----------------

    def start_current_wave(self) -> bool:
        if self.battle.wave_active:
            return False
        self.battle.start_wave(self.wave)
        info = get_wave_info(self.wave)
        self.status_banner = f"第 {self.wave} 波【{info['name']}】来袭！战中可随时继续拉杆支援！"
        return True

    def on_wave_cleared(self) -> None:
        info = get_wave_info(self.wave)
        reward = info["reward"]
        self.gold += reward
        self.slot.spins_this_wave = 0
        self.slot.nudge_charges = min(9, self.slot.nudge_charges + 2 + (2 if "nudge_capacitor" in self.core_set else 0))
        self.refresh_workshop_offers()
        self.workshop_reroll_cost = 8

        if self.wave == 10 and not self.endless:
            self.screen = "victory"
            self.modal = None
            self.status_banner = "恭喜击穿赛博庄家主机 AI！可继续挑战无尽超频模式！"
            return

        self.wave += 1
        # 弹出主板核心三选一（若核心槽未满）
        available = [cid for cid in CORE_DEFS if cid not in self.cores]
        if available and len(self.cores) < self.MAX_CORES:
            self.core_choices = self.rng.sample(available, min(3, len(available)))
            self.modal = "core_pick"
            self.status_banner = f"击破第 {self.wave - 1} 波！获得 +${reward}，免费挑选 1 块主板核心芯片！"
        else:
            self.status_banner = f"击破第 {self.wave - 1} 波！获得 +${reward}，可进入工坊继续改装机台！"

    def pick_core(self, index: int) -> tuple[bool, str]:
        if not (0 <= index < len(self.core_choices)):
            return False, "无效核心"
        cid = self.core_choices[index]
        self.cores.append(cid)
        self.core_choices = []
        self.modal = None
        if cid == "nudge_capacitor":
            self.slot.nudge_charges += 2
        cdef = CORE_DEFS[cid]
        self.status_banner = f"已装配主板核心【{cdef.name}】！可改装滚轴或开启第 {self.wave} 波！"
        return True, cdef.name

    def pick_evolution(self, branch_idx: int) -> tuple[bool, str]:
        if not self.battle.pending_evolution_slots:
            self.modal = None
            return False, ""
        slot_idx = self.battle.pending_evolution_slots[0]
        hero = self.battle.apply_evolution(slot_idx, branch_idx)
        if not self.battle.pending_evolution_slots:
            self.modal = None
        if hero:
            self.status_banner = f"进化完成！【{hero.display_name}】战力暴涨！"
            return True, hero.display_name
        return False, ""

    def continue_endless(self) -> None:
        self.endless = True
        self.screen = "play"
        self.wave = 11
        self.status_banner = "进入无尽超频模式！看看你的改装神机能打到第几波！"

    # ---------------- 滚轴改装工坊操作 ----------------

    def workshop_buy_symbol(self, offer_idx: int) -> tuple[bool, str]:
        if not (0 <= offer_idx < len(self.workshop_offers)):
            return False, "无效商品"
        offer = self.workshop_offers[offer_idx]
        if offer.sold:
            return False, "已售罄"
        if self.gold < offer.price:
            return False, "金币不足！"
        ok, msg = self.slot.add_symbol_to_reel(self.workshop_col, offer.symbol_id)
        if not ok:
            return False, msg
        self.gold -= offer.price
        offer.sold = True
        return True, msg

    def workshop_remove_selected_slot(self) -> tuple[bool, str]:
        cost = 12
        if self.gold < cost:
            return False, f"拆除槽位需要 ${cost}"
        ok, msg = self.slot.remove_slot_from_reel(self.workshop_col, self.workshop_slot_idx)
        if not ok:
            return False, msg
        self.gold -= cost
        self.workshop_slot_idx = min(self.workshop_slot_idx, len(self.slot.reels[self.workshop_col]) - 1)
        return True, msg

    def workshop_apply_mod(self, mod_id: str) -> tuple[bool, str]:
        mdef = MOD_DEFS[mod_id]
        cost = mdef["price"]
        if self.gold < cost:
            return False, f"贴片需要 ${cost}"
        ok, msg = self.slot.apply_mod_to_slot(self.workshop_col, self.workshop_slot_idx, mod_id)
        if not ok:
            return False, msg
        self.gold -= cost
        return True, msg

    def workshop_buy_nudges(self) -> tuple[bool, str]:
        cost = 16
        if self.gold < cost:
            return False, f"补充微调需要 ${cost}"
        self.gold -= cost
        self.slot.nudge_charges = min(9, self.slot.nudge_charges + 3)
        return True, "微调电容已充能 +3 次！"

    def workshop_reroll(self) -> tuple[bool, str]:
        if self.gold < self.workshop_reroll_cost:
            return False, "金币不足！"
        self.gold -= self.workshop_reroll_cost
        self.workshop_reroll_cost += 4
        self.refresh_workshop_offers()
        return True, "改装货架已刷新！"
