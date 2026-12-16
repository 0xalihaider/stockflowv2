#!/usr/bin/env python3
"""outbox_sync_demo.py - executable model of the offline-first sync design in
references/04-offline-first-sync.md. Standard library only (sqlite3).

It simulates one or two desktop clients (local SQLite each) and a server
(another SQLite database standing in for PostgreSQL/Supabase) and asserts:

  1. a record created offline is saved locally with an outbox entry in ONE transaction
  2. offline edits queue in order and carry the base version they were made on
  3. when the network returns, the queue drains in order
  4. a failure mid-way leaves later operations pending, nothing lost
  5. a crash after the server applied an op but before the client marked it done
     is harmless: the replay is recognised by op_id (idempotency)
  6. submitting the same op twice creates one server row
  7. two clients editing the same record: the second gets a conflict, not an overwrite
  8. a server-side validation rejection is stored and surfaced, not retried forever

Run: python3 -I outbox_sync_demo.py   -> ends with ALL SYNC SCENARIOS PASSED
This is a model for reasoning and tests, not production code.
"""
from __future__ import annotations

import json
import sqlite3
import uuid


class NetworkDown(Exception):
    pass


class Server:
    """Stands in for the server API. Every write is idempotent by op_id."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE invoice(id TEXT PRIMARY KEY, no TEXT UNIQUE, amount INTEGER NOT NULL CHECK(amount > 0),
                                 version INTEGER NOT NULL);
            CREATE TABLE applied_op(op_id TEXT PRIMARY KEY, result TEXT NOT NULL);
        """)
        self.online = True
        self.fail_after_apply_once = False   # simulate response lost after commit

    def apply(self, op):
        if not self.online:
            raise NetworkDown()
        cur = self.db.cursor()
        cur.execute("BEGIN IMMEDIATE")
        try:
            row = cur.execute("SELECT result FROM applied_op WHERE op_id=?", (op["op_id"],)).fetchone()
            if row:                                   # replay: return the original result
                cur.execute("COMMIT")
                return json.loads(row[0])
            p = op["payload"]
            if p["amount"] <= 0:
                result = {"status": "rejected", "reason": "amount must be > 0"}
            elif op["kind"] == "create":
                cur.execute("INSERT INTO invoice VALUES(?,?,?,1)", (op["entity_id"], p["no"], p["amount"]))
                result = {"status": "applied", "version": 1}
            else:  # update with optimistic concurrency
                n = cur.execute("UPDATE invoice SET amount=?, version=version+1 WHERE id=? AND version=?",
                                (p["amount"], op["entity_id"], op["base_version"])).rowcount
                if n == 1:
                    v = cur.execute("SELECT version FROM invoice WHERE id=?", (op["entity_id"],)).fetchone()[0]
                    result = {"status": "applied", "version": v}
                else:
                    cur_v = cur.execute("SELECT version, amount FROM invoice WHERE id=?",
                                        (op["entity_id"],)).fetchone()
                    result = {"status": "conflict", "server_version": cur_v[0], "server_amount": cur_v[1]}
            cur.execute("INSERT INTO applied_op VALUES(?,?)", (op["op_id"], json.dumps(result)))
            cur.execute("COMMIT")
        except Exception:
            cur.execute("ROLLBACK")
            raise
        if self.fail_after_apply_once:
            self.fail_after_apply_once = False
            raise NetworkDown("response lost after server commit")
        return result


class Client:
    def __init__(self, server):
        self.server = server
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE invoice(id TEXT PRIMARY KEY, no TEXT UNIQUE, amount INTEGER NOT NULL,
                                 server_version INTEGER, sync_state TEXT NOT NULL);
            CREATE TABLE outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT, op_id TEXT UNIQUE NOT NULL,
                                entity_id TEXT NOT NULL REFERENCES invoice(id), kind TEXT NOT NULL,
                                payload TEXT NOT NULL, base_version INTEGER,
                                status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
                                last_error TEXT);
        """)

    # ---- local transactions: business row + outbox row commit together
    def create_invoice(self, no, amount):
        iid = str(uuid.uuid4())
        with_tx(self.db, lambda c: (
            c.execute("INSERT INTO invoice VALUES(?,?,?,NULL,'pending')", (iid, no, amount)),
            c.execute("INSERT INTO outbox(op_id, entity_id, kind, payload) VALUES(?,?,?,?)",
                      (str(uuid.uuid4()), iid, "create", json.dumps({"no": no, "amount": amount})))))
        return iid

    def edit_invoice(self, iid, amount):
        def tx(c):
            sv = c.execute("SELECT server_version FROM invoice WHERE id=?", (iid,)).fetchone()[0]
            c.execute("UPDATE invoice SET amount=?, sync_state='pending' WHERE id=?", (amount, iid))
            c.execute("INSERT INTO outbox(op_id, entity_id, kind, payload, base_version) VALUES(?,?,?,?,?)",
                      (str(uuid.uuid4()), iid, "update", json.dumps({"amount": amount}), sv))
        with_tx(self.db, tx)

    # ---- sync: one op at a time, in order; local mark in its own transaction
    def sync(self, crash_before_mark=False):
        while True:
            row = self.db.execute("SELECT seq, op_id, entity_id, kind, payload, base_version FROM outbox "
                                  "WHERE status='pending' ORDER BY seq LIMIT 1").fetchone()
            if not row:
                return "done"
            seq, op_id, eid, kind, payload, base = row
            if kind == "update" and base is None:   # created offline: take version from create result
                base = self.db.execute("SELECT server_version FROM invoice WHERE id=?", (eid,)).fetchone()[0]
            op = {"op_id": op_id, "entity_id": eid, "kind": kind, "payload": json.loads(payload),
                  "base_version": base}
            try:
                res = self.server.apply(op)
            except NetworkDown as e:
                self.db.execute("UPDATE outbox SET attempts=attempts+1, last_error=? WHERE seq=?", (str(e), seq))
                return "offline"            # stop; retry later with backoff
            if crash_before_mark:
                return "crashed"            # app closed: nothing marked locally
            def mark(c):
                if res["status"] == "applied":
                    c.execute("UPDATE outbox SET status='done' WHERE seq=?", (seq,))
                    left = c.execute("SELECT COUNT(*) FROM outbox WHERE entity_id=? AND status='pending'",
                                     (eid,)).fetchone()[0]
                    c.execute("UPDATE invoice SET server_version=?, sync_state=? WHERE id=?",
                              (res["version"], "synced" if left == 0 else "pending", eid))
                else:   # conflict or rejected: park it, flag the record, block later ops for this entity
                    c.execute("UPDATE outbox SET status=?, last_error=? WHERE seq=?",
                              (res["status"], json.dumps(res), seq))
                    c.execute("UPDATE invoice SET sync_state=? WHERE id=?", (res["status"], eid))
                    c.execute("UPDATE outbox SET status='blocked' WHERE entity_id=? AND status='pending'", (eid,))
            with_tx(self.db, mark)


def with_tx(db, fn):
    db.execute("BEGIN IMMEDIATE")
    try:
        fn(db)
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise


def main():
    n = 0

    def ok(label, cond):
        nonlocal n
        print(("OK  " if cond else "BAD ") + label)
        assert cond, label
        n += 1

    srv = Server()
    a = Client(srv)

    # 1 offline create
    srv.online = False
    iid = a.create_invoice("INV-1", 100)
    ok("1 create offline: local row + 1 pending outbox op", a.db.execute(
        "SELECT COUNT(*) FROM outbox WHERE status='pending'").fetchone()[0] == 1)
    # 2 offline edits queue in order
    a.edit_invoice(iid, 120)
    a.edit_invoice(iid, 130)
    ok("2 edits queued in order (3 ops)", [r[0] for r in a.db.execute(
        "SELECT kind FROM outbox ORDER BY seq")] == ["create", "update", "update"])
    ok("2 sync attempt while offline keeps ops pending", a.sync() == "offline")
    # 3 internet returns
    srv.online = True
    ok("3 queue drains", a.sync() == "done")
    ok("3 server has final amount 130, version 3",
       srv.db.execute("SELECT amount, version FROM invoice").fetchone() == (130, 3))
    ok("3 local row synced", a.db.execute("SELECT sync_state FROM invoice").fetchone()[0] == "synced")

    # 4 failure midway: two new ops, network drops after the first
    i2 = a.create_invoice("INV-2", 50)
    a.edit_invoice(i2, 60)
    srv.fail_after_apply_once = True          # first op commits on server, response lost
    ok("4 midway failure returns offline", a.sync() == "offline")
    ok("4 both ops still pending locally (nothing lost)", a.db.execute(
        "SELECT COUNT(*) FROM outbox WHERE status='pending'").fetchone()[0] == 2)
    # 5 replay after lost response / crash: idempotent
    ok("5 resync completes", a.sync() == "done")
    ok("5 server has exactly one INV-2", srv.db.execute(
        "SELECT COUNT(*) FROM invoice WHERE no='INV-2'").fetchone()[0] == 1)
    i3 = a.create_invoice("INV-3", 70)
    ok("5 app closes after server apply, before local mark", a.sync(crash_before_mark=True) == "crashed")
    ok("5 restart: replay recognised, still one INV-3", a.sync() == "done" and srv.db.execute(
        "SELECT COUNT(*) FROM invoice WHERE no='INV-3'").fetchone()[0] == 1)
    # 6 same op submitted twice directly
    op = {"op_id": "fixed-op", "entity_id": str(uuid.uuid4()), "kind": "create",
          "payload": {"no": "INV-9", "amount": 10}, "base_version": None}
    r1, r2 = srv.apply(op), srv.apply(op)
    ok("6 duplicate submit -> same result, one row", r1 == r2 and srv.db.execute(
        "SELECT COUNT(*) FROM invoice WHERE no='INV-9'").fetchone()[0] == 1)

    # 7 two users modify the same record
    b = Client(srv)
    b.db.execute("INSERT INTO invoice VALUES(?,?,?,?,?)", (iid, "INV-1", 130, 3, "synced"))
    a.edit_invoice(iid, 140)
    b.edit_invoice(iid, 150)
    a.sync()
    b.sync()
    ok("7 first writer wins on server (140)", srv.db.execute(
        "SELECT amount FROM invoice WHERE id=?", (iid,)).fetchone()[0] == 140)
    ok("7 second writer gets conflict, not overwrite", b.db.execute(
        "SELECT sync_state FROM invoice WHERE id=?", (iid,)).fetchone()[0] == "conflict")

    # 8 server rejects a change
    a.edit_invoice(i3, 0)   # violates server rule amount > 0 (local UI should also block)
    a.sync()
    ok("8 rejected op parked with reason", a.db.execute(
        "SELECT status FROM outbox ORDER BY seq DESC LIMIT 1").fetchone()[0] == "rejected")
    ok("8 record flagged for user action", a.db.execute(
        "SELECT sync_state FROM invoice WHERE id=?", (i3,)).fetchone()[0] == "rejected")
    print(f"\nALL SYNC SCENARIOS PASSED ({n} checks)")


if __name__ == "__main__":
    main()
