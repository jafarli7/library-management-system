import argparse
import sys

from library.errors import LibraryError
from library.infra.sqlite import SqliteRepositories
from library.infra.system import ConsoleNotifier, SystemClock
from library.policies import CappedFinePolicy
from library.rules import Rules
from library.services.catalog import CatalogService
from library.services.fine import FineService
from library.services.loan import LoanService
from library.services.member import MemberService
from library.services.reservation import ReservationService


class CLI:
    def __init__(self, db_path: str = "library.db", clock=None, notifier=None) -> None:
        self._db_path = db_path
        self._clock = clock or SystemClock()
        self._notifier = notifier or ConsoleNotifier()
        self._rules = Rules()

    def _build_services(self, repos: SqliteRepositories):
        members = MemberService(repos.members, self._clock)
        catalog = CatalogService(repos.titles, repos.copies)
        fines = FineService(repos.fines, CappedFinePolicy(self._rules.fine_per_day, self._rules.max_fine), self._clock)
        loans = LoanService(
            repos.loans,
            repos.copies,
            repos.reservations,
            fines,
            self._rules,
            self._clock,
            self._notifier,
            repos.members,
            repos.titles,
        )
        reservations = ReservationService(
            repos.reservations,
            repos.copies,
            repos.loans,
            repos.titles,
            repos.members,
            self._notifier,
        )
        return members, catalog, fines, loans, reservations

    @staticmethod
    def build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog="library", description="Community Library Management CLI")
        parser.add_argument("--db", default="library.db", help="Path to SQLite database file")
        sub = parser.add_subparsers(dest="command", required=True)

        p_reg = sub.add_parser("register", help="Register a new member")
        p_reg.add_argument("name")
        p_reg.add_argument("email")

        p_add = sub.add_parser("add-title", help="Add a book title with N copies")
        p_add.add_argument("isbn")
        p_add.add_argument("name")
        p_add.add_argument("author")
        p_add.add_argument("--copies", type=int, default=1)

        p_search = sub.add_parser("search", help="Search titles by name or author")
        p_search.add_argument("text")

        p_borrow = sub.add_parser("borrow", help="Borrow a copy")
        p_borrow.add_argument("member_id", type=int)
        p_borrow.add_argument("barcode")

        p_ret = sub.add_parser("return", help="Return a copy")
        p_ret.add_argument("barcode")

        p_renew = sub.add_parser("renew", help="Renew an active loan")
        p_renew.add_argument("member_id", type=int)
        p_renew.add_argument("loan_id", type=int)

        p_res = sub.add_parser("reserve", help="Reserve a title by ISBN")
        p_res.add_argument("member_id", type=int)
        p_res.add_argument("isbn")

        p_can = sub.add_parser("cancel-reservation", help="Cancel a reservation")
        p_can.add_argument("member_id", type=int)
        p_can.add_argument("reservation_id", type=int)

        p_pay = sub.add_parser("pay", help="Pay a fine")
        p_pay.add_argument("fine_id", type=int)

        p_loans = sub.add_parser("loans", help="List active loans for a member")
        p_loans.add_argument("member_id", type=int)

        p_lost = sub.add_parser("lost", help="Mark a copy as lost")
        p_lost.add_argument("barcode")

        return parser

    def run_command(self, args: list[str] | None = None) -> int:
        parser = self.build_parser()
        ns = parser.parse_args(args)
        repos = SqliteRepositories(ns.db if ns.db != "library.db" else self._db_path)
        try:
            members, catalog, fines, loans, reservations = self._build_services(repos)
            with repos.transaction():
                if ns.command == "register":
                    m = members.register(ns.name, ns.email)
                    print(f"Registered member_id={m.member_id}")
                elif ns.command == "add-title":
                    t = catalog.add_title(ns.isbn, ns.name, ns.author, copies=ns.copies)
                    print(f"Added title_id={t.title_id} isbn={t.isbn} copies={ns.copies}")
                elif ns.command == "search":
                    results = catalog.search(ns.text)
                    for t in results:
                        print(f"{t.title_id}: {t.name} by {t.author} (ISBN {t.isbn})")
                    if not results:
                        print("No matching titles.")
                elif ns.command == "borrow":
                    loan = loans.borrow(ns.member_id, ns.barcode)
                    print(f"Borrowed loan_id={loan.loan_id} due={loan.due_date.isoformat()}")
                elif ns.command == "return":
                    loan = loans.return_copy(ns.barcode)
                    fine = repos.fines.find_by_loan(loan.loan_id)
                    if fine is not None:
                        print(f"Returned loan_id={loan.loan_id} fine_id={fine.fine_id} amount={fine.amount}")
                    else:
                        print(f"Returned loan_id={loan.loan_id} fine=0.00")
                elif ns.command == "renew":
                    loan = loans.renew(ns.member_id, ns.loan_id)
                    print(f"Renewed loan_id={loan.loan_id} new_due={loan.due_date.isoformat()}")
                elif ns.command == "reserve":
                    res = reservations.reserve(ns.member_id, ns.isbn)
                    print(f"Reserved reservation_id={res.reservation_id} status={res.status}")
                elif ns.command == "cancel-reservation":
                    res = reservations.cancel(ns.member_id, ns.reservation_id)
                    print(f"Cancelled reservation_id={res.reservation_id}")
                elif ns.command == "pay":
                    fine = fines.pay(ns.fine_id)
                    print(f"Paid fine_id={fine.fine_id} amount={fine.amount}")
                elif ns.command == "loans":
                    active = loans.list_active_loans(ns.member_id)
                    for ln in active:
                        print(f"loan_id={ln.loan_id} copy_id={ln.copy_id} due={ln.due_date.isoformat()} renewals={ln.renewal_count}")
                    if not active:
                        print("No active loans.")
                elif ns.command == "lost":
                    copy = catalog.mark_lost(ns.barcode)
                    print(f"Marked lost barcode={copy.barcode}")
            return 0
        except (LibraryError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        finally:
            repos.close()

    def main(self) -> None:
        raise SystemExit(self.run_command())


if __name__ == "__main__":
    CLI().main()
