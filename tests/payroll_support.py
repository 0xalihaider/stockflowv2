"""Shared set-up of the Phase PY acceptance tests: the World chain plus a second weaver and a salary worker."""

from datetime import date
from decimal import Decimal

from ops_support import OWNER, World, master

from stockflow.services.masters import LOOM, MasterService
from stockflow.services.ops import DocumentService

D = Decimal
DAY = date(2026, 12, 27)


class Payroll(World):
    def __init__(self, conn, session=OWNER):
        super().__init__(conn, session)
        self.second = master(conn, "employee", {"name": "Babar", "job": "Weaver", "pay_type": "Contract"})
        self.salaried = self.salary_worker("Saleem", "30000")
        MasterService(conn, OWNER, LOOM).update(self.loom, {"weavers": {"Morning": [self.weaver]}})

    def salary_worker(self, name, rate, **more):
        data = {"name": name, "job": "Weaver", "pay_type": "Salary", "rate": rate, "joining_date": date(2026, 1, 1)}
        return master(self.conn, "employee", data | more)

    def doff(self, meters="100", **more):
        data = {"date": date(2026, 12, 11), "loom_id": self.loom, "meters": meters, "grade": "A", "weight_kg": "25"}
        return self.save("doffing", data | more)

    def advance(self, worker, amount, **more):
        data = {"date": DAY, "employee_id": worker, "amount": amount, "paid_from": self.account}
        return self.save("advance", data | more)

    def pay(self, worker, **more):
        return self.save("pay_worker", {"date": DAY, "employee_id": worker, "paid_from": self.account} | more)

    def sheet(self, *lines, **more):
        return self.save("salary_sheet", {"date": DAY, "lines": list(lines)} | more)

    def data(self, doc_id):
        return DocumentService(self.conn, OWNER).get(doc_id)["data"]

    def owed(self, worker):
        """F-41: positive = we owe the worker."""
        rows = self.conn.execute("SELECT amount FROM worker_line_live WHERE employee_id=?", (worker,))
        return sum((D(r[0]) for r in rows), D(0))

    def cash(self):
        rows = self.conn.execute("SELECT money_in, money_out FROM cash_line WHERE account_id=?", (self.account,))
        return sum((D(str(r[0])) - D(str(r[1])) for r in rows), D(0))
