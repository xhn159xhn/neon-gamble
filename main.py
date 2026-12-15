"""《霓虹赌局》入口脚本。"""

from game.app import NeonGambleApp


def main() -> None:
    app = NeonGambleApp()
    app.run()


if __name__ == "__main__":
    main()
