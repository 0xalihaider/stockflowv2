"""Entry point: `uv run stockflow` or `python -m stockflow`."""

import sys


def main() -> int:
    if "--paths" in sys.argv:
        from stockflow.config import AppPaths

        paths = AppPaths.default()
        for name, value in paths.as_dict().items():
            print(f"{name:12} {value}")
        return 0
    from stockflow.app import run

    return run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
