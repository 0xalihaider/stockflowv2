"""Masters > Parties (PRD §7.1): the shared master screen with balances from the ledger."""

from __future__ import annotations

import sqlite3

from stockflow.domain.session import Session
from stockflow.services.party_service import PARTY, PartyService
from stockflow.ui.pages.master_page import MasterPage


class PartiesPage(MasterPage):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__(conn, session, PARTY, PartyService(conn, session))
        self.name = self.form.field("party_name").editor
        self.roles = self.form.field("roles").editor
