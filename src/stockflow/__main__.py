"""Entry point: `uv run stockflow` or `python -m stockflow`."""

import sys


def main() -> int:
    # first, before anything creates a log, a folder or a database
    if "--unsent-count" in sys.argv or "--purge-data" in sys.argv:
        from stockflow.services.uninstall import command

        return command(sys.argv)
    if "--paths" in sys.argv:
        from stockflow.config import AppConfig, AppPaths
        from stockflow.services.server_scope import paths_for_server

        base = AppPaths.default()
        paths = paths_for_server(base, AppConfig.load(base).supabase_url)
        for name, value in paths.as_dict().items():
            print(f"{name:12} {value}")
        return 0
    from stockflow.app import run

    return run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
