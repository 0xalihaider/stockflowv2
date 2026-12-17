"""Development helper: sign in to the development Supabase project and upload the local queue once.

    uv run --env-file .env python tools/dev_sync.py

Temporary until the app has its own sign-in screen. Reads STOCKFLOW_STAGING_* and STOCKFLOW_HOME (see env.example).
"""

import os
import sys

from stockflow.config import AppConfig, AppPaths
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.infrastructure.db.migrations import migrate
from stockflow.infrastructure.supabase_gateway import SupabaseGateway
from stockflow.sync.engine import SyncEngine
from stockflow.sync.outbox import counts
from stockflow.sync.worker import APPLIERS

NAMES = [f"STOCKFLOW_STAGING_{n}" for n in ("URL", "KEY", "EMAIL", "PASSWORD")]


def main() -> int:
    missing = [n for n in NAMES if not os.environ.get(n)]
    if missing or not os.environ.get("STOCKFLOW_HOME"):
        print("Fill in .env first. Missing:", ", ".join(missing or ["STOCKFLOW_HOME"]))
        return 2
    url, key, email, password = (os.environ[n] for n in NAMES)
    paths = AppPaths.default()
    paths.ensure()
    conn = connect(paths.db_path)
    migrate(conn, paths.backup_dir)
    gateway = SupabaseGateway(AppConfig(supabase_url=url.rstrip("/"), supabase_publishable_key=key))
    user_id = gateway.sign_in(email, password)
    if os.environ.get("STOCKFLOW_ENVIRONMENT") == "dev":
        # entries made with STOCKFLOW_DEV_ROLE have no author and would never upload: give them to the test user
        with transaction(conn):
            conn.execute("UPDATE outbox SET author_id=? WHERE author_id IS NULL", (user_id,))
    try:
        report = SyncEngine(conn, gateway, APPLIERS).run_once()
    finally:
        gateway.sign_out()
    print(f"sent={report.sent} rejected={report.rejected} conflict={report.conflict} retry={report.retry}")
    print("still in queue:", counts(conn))
    for row in conn.execute("SELECT entity, status, last_error FROM outbox WHERE status NOT IN ('done', 'cancelled')"):
        print(f"  {row['entity']}: {row['status']}: {row['last_error']}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
