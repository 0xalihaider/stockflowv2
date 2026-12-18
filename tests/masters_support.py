"""A fake server for master uploads: applies, remembers client_doc_id, issues codes."""

from stockflow.sync.engine import SyncEngine
from stockflow.sync.worker import APPLIERS

CODES = {"sf_upsert_party": ("party_code", "P-0001"), "sf_upsert_quality": ("quality_code", "Q-01"),
         "sf_upsert_employee": ("employee_code", "E-001")}  # fmt: skip


class FakeServer:
    def __init__(self):
        self.seen: dict[str, dict] = {}
        self.calls: list[tuple[str, dict]] = []

    def call_rpc(self, rpc, params, *, as_user=None):
        payload = params["payload"]
        self.calls.append((rpc, payload))
        doc = payload["client_doc_id"]
        if doc in self.seen:
            return self.seen[doc] | {"status": "duplicate", "original_status": "applied"}
        result = {"status": "applied", "version": payload["base_version"] + 1}
        if rpc in CODES:
            result[CODES[rpc][0]] = CODES[rpc][1]
        self.seen[doc] = result
        return result


def push(conn, server):
    return SyncEngine(conn, server, APPLIERS).run_once()
