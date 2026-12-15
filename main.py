"""《霓虹赌局》入口脚本（支持 --frames / --shot 无头测试参数）。"""

from __future__ import annotations

import argparse
import os

from game.app import NeonGambleApp


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="霓虹赌局：物理滚轴改造 × 吞噬进化赛博战棋")
    ap.add_argument("--frames", type=int, default=0, help="运行指定帧数后退出（0 为正常游戏）")
    ap.add_argument("--shot", type=str, default=None, help="退出前保存最后一帧 PNG 路径")
    args = ap.parse_args(argv)

    headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
    app = NeonGambleApp(headless=headless)
    app.run(max_frames=args.frames, shot_path=args.shot)


if __name__ == "__main__":
    main()
