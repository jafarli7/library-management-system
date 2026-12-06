from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
import sqlite3
from typing import Iterator

from library.domain import Copy, Fine, Loan, Member, Reservation, Title

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS member (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    registered_on TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS title (
    title_id INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    author TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS copy (
    copy_id INTEGER PRIMARY KEY AUTOINCREMENT,
    barcode TEXT NOT NULL UNIQUE,
    title_id INTEGER NOT NULL REFERENCES title(title_id),
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS loan (
    loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES member(member_id),
    copy_id INTEGER NOT NULL REFERENCES copy(copy_id),
    loan_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    renewal_count INTEGER NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservation (
    reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES member(member_id),
    title_id INTEGER NOT NULL REFERENCES title(title_id),
    held_copy_id INTEGER REFERENCES copy(copy_id),
    reserved_at TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fine (
    fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id INTEGER NOT NULL UNIQUE REFERENCES loan(loan_id),
    amount TEXT NOT NULL,
    status TEXT NOT NULL,
    created_on TEXT NOT NULL,
    paid_on TEXT
);
"""


def connect_sqlite(db_path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


class SqliteMemberRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, member: Member) -> Member:
        reg = (member.registered_on or date.today()).isoformat()
        cur = self._conn.execute(
            "INSERT INTO member (name, email, status, registered_on) VALUES (?, ?, ?, ?)",
            (member.name, member.email, member.status, reg),
        )
        member.member_id = cur.lastrowid
        member.registered_on = date.fromisoformat(reg)
        return member

    def get(self, member_id: int) -> Member | None:
        row = self._conn.execute("SELECT * FROM member WHERE member_id = ?", (member_id,)).fetchone()
        return self._to_entity(row) if row else None

    def find_by_email(self, email: str) -> Member | None:
        row = self._conn.execute("SELECT * FROM member WHERE email = ?", (email,)).fetchone()
        return self._to_entity(row) if row else None

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Member:
        return Member(
            member_id=row["member_id"],
            name=row["name"],
            email=row["email"],
            status=row["status"],
            registered_on=date.fromisoformat(row["registered_on"]),
        )


class SqliteTitleRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, title: Title) -> Title:
        cur = self._conn.execute(
            "INSERT INTO title (isbn, name, author) VALUES (?, ?, ?)",
            (title.isbn, title.name, title.author),
        )
        title.title_id = cur.lastrowid
        return title

    def get(self, title_id: int) -> Title | None:
        row = self._conn.execute("SELECT * FROM title WHERE title_id = ?", (title_id,)).fetchone()
        return self._to_entity(row) if row else None

    def find_by_isbn(self, isbn: str) -> Title | None:
        row = self._conn.execute("SELECT * FROM title WHERE isbn = ?", (isbn,)).fetchone()
        return self._to_entity(row) if row else None

    def search(self, text: str) -> list[Title]:
        pattern = f"%{text}%"
        rows = self._conn.execute(
            "SELECT * FROM title WHERE name LIKE ? OR author LIKE ? ORDER BY title_id",
            (pattern, pattern),
        ).fetchall()
        return [self._to_entity(r) for r in rows]

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Title:
        return Title(
            title_id=row["title_id"],
            isbn=row["isbn"],
            name=row["name"],
            author=row["author"],
        )


class SqliteCopyRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, copy: Copy) -> Copy:
        cur = self._conn.execute(
            "INSERT INTO copy (barcode, title_id, status) VALUES (?, ?, ?)",
            (copy.barcode, copy.title_id, copy.status),
        )
        copy.copy_id = cur.lastrowid
        return copy

    def get(self, copy_id: int) -> Copy | None:
        row = self._conn.execute("SELECT * FROM copy WHERE copy_id = ?", (copy_id,)).fetchone()
        return self._to_entity(row) if row else None

    def get_by_barcode(self, barcode: str) -> Copy | None:
        row = self._conn.execute("SELECT * FROM copy WHERE barcode = ?", (barcode,)).fetchone()
        return self._to_entity(row) if row else None

    def count_available(self, title_id: int) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS cnt FROM copy WHERE title_id = ? AND status = 'AVAILABLE'",
            (title_id,),
        ).fetchone()
        return int(row["cnt"])

    def save(self, copy: Copy) -> None:
        self._conn.execute(
            "UPDATE copy SET status = ? WHERE copy_id = ?",
            (copy.status, copy.copy_id),
        )

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Copy:
        return Copy(
            copy_id=row["copy_id"],
            barcode=row["barcode"],
            title_id=row["title_id"],
            status=row["status"],
        )


class SqliteLoanRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, loan: Loan) -> Loan:
        cur = self._conn.execute(
            """
            INSERT INTO loan (member_id, copy_id, loan_date, due_date, return_date, renewal_count, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                loan.member_id,
                loan.copy_id,
                loan.loan_date.isoformat(),
                loan.due_date.isoformat(),
                loan.return_date.isoformat() if loan.return_date else None,
                loan.renewal_count,
                loan.status,
            ),
        )
        loan.loan_id = cur.lastrowid
        return loan

    def get(self, loan_id: int) -> Loan | None:
        row = self._conn.execute("SELECT * FROM loan WHERE loan_id = ?", (loan_id,)).fetchone()
        return self._to_entity(row) if row else None

    def find_active_by_copy(self, copy_id: int) -> Loan | None:
        row = self._conn.execute(
            "SELECT * FROM loan WHERE copy_id = ? AND status = 'ACTIVE'",
            (copy_id,),
        ).fetchone()
        return self._to_entity(row) if row else None

    def count_active(self, member_id: int) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS cnt FROM loan WHERE member_id = ? AND status = 'ACTIVE'",
            (member_id,),
        ).fetchone()
        return int(row["cnt"])

    def has_active_for_title(self, member_id: int, title_id: int) -> bool:
        row = self._conn.execute(
            """
            SELECT 1 FROM loan l
            JOIN copy c ON l.copy_id = c.copy_id
            WHERE l.member_id = ? AND c.title_id = ? AND l.status = 'ACTIVE'
            LIMIT 1
            """,
            (member_id, title_id),
        ).fetchone()
        return row is not None

    def list_active_by_member(self, member_id: int) -> list[Loan]:
        rows = self._conn.execute(
            "SELECT * FROM loan WHERE member_id = ? AND status = 'ACTIVE' ORDER BY due_date",
            (member_id,),
        ).fetchall()
        return [self._to_entity(r) for r in rows]

    def save(self, loan: Loan) -> None:
        self._conn.execute(
            """
            UPDATE loan
            SET due_date = ?, return_date = ?, renewal_count = ?, status = ?
            WHERE loan_id = ?
            """,
            (
                loan.due_date.isoformat(),
                loan.return_date.isoformat() if loan.return_date else None,
                loan.renewal_count,
                loan.status,
                loan.loan_id,
            ),
        )

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Loan:
        return Loan(
            loan_id=row["loan_id"],
            member_id=row["member_id"],
            copy_id=row["copy_id"],
            loan_date=date.fromisoformat(row["loan_date"]),
            due_date=date.fromisoformat(row["due_date"]),
            return_date=date.fromisoformat(row["return_date"]) if row["return_date"] else None,
            renewal_count=row["renewal_count"],
            status=row["status"],
        )


class SqliteReservationRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, reservation: Reservation) -> Reservation:
        cur = self._conn.execute(
            """
            INSERT INTO reservation (member_id, title_id, held_copy_id, reserved_at, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                reservation.member_id,
                reservation.title_id,
                reservation.held_copy_id,
                reservation.reserved_at.isoformat(),
                reservation.status,
            ),
        )
        reservation.reservation_id = cur.lastrowid
        return reservation

    def get(self, reservation_id: int) -> Reservation | None:
        row = self._conn.execute(
            "SELECT * FROM reservation WHERE reservation_id = ?",
            (reservation_id,),
        ).fetchone()
        return self._to_entity(row) if row else None

    def first_waiting(self, title_id: int) -> Reservation | None:
        row = self._conn.execute(
            """
            SELECT * FROM reservation
            WHERE title_id = ? AND status = 'WAITING'
            ORDER BY reserved_at ASC, reservation_id ASC
            LIMIT 1
            """,
            (title_id,),
        ).fetchone()
        return self._to_entity(row) if row else None

    def active_for_title(self, title_id: int) -> list[Reservation]:
        rows = self._conn.execute(
            """
            SELECT * FROM reservation
            WHERE title_id = ? AND status IN ('WAITING', 'READY')
            ORDER BY reserved_at ASC, reservation_id ASC
            """,
            (title_id,),
        ).fetchall()
        return [self._to_entity(r) for r in rows]

    def find_ready_for_member_and_title(self, member_id: int, title_id: int) -> Reservation | None:
        row = self._conn.execute(
            """
            SELECT * FROM reservation
            WHERE member_id = ? AND title_id = ? AND status = 'READY'
            LIMIT 1
            """,
            (member_id, title_id),
        ).fetchone()
        return self._to_entity(row) if row else None

    def has_active_for_member_and_title(self, member_id: int, title_id: int) -> bool:
        row = self._conn.execute(
            """
            SELECT 1 FROM reservation
            WHERE member_id = ? AND title_id = ? AND status IN ('WAITING', 'READY')
            LIMIT 1
            """,
            (member_id, title_id),
        ).fetchone()
        return row is not None

    def save(self, reservation: Reservation) -> None:
        self._conn.execute(
            """
            UPDATE reservation
            SET held_copy_id = ?, status = ?
            WHERE reservation_id = ?
            """,
            (reservation.held_copy_id, reservation.status, reservation.reservation_id),
        )

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Reservation:
        return Reservation(
            reservation_id=row["reservation_id"],
            member_id=row["member_id"],
            title_id=row["title_id"],
            held_copy_id=row["held_copy_id"],
            reserved_at=datetime.fromisoformat(row["reserved_at"]),
            status=row["status"],
        )


class SqliteFineRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, fine: Fine) -> Fine:
        created = (fine.created_on or date.today()).isoformat()
        cur = self._conn.execute(
            """
            INSERT INTO fine (loan_id, amount, status, created_on, paid_on)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                fine.loan_id,
                str(fine.amount),
                fine.status,
                created,
                fine.paid_on.isoformat() if fine.paid_on else None,
            ),
        )
        fine.fine_id = cur.lastrowid
        fine.created_on = date.fromisoformat(created)
        return fine

    def get(self, fine_id: int) -> Fine | None:
        row = self._conn.execute("SELECT * FROM fine WHERE fine_id = ?", (fine_id,)).fetchone()
        return self._to_entity(row) if row else None

    def find_by_loan(self, loan_id: int) -> Fine | None:
        row = self._conn.execute("SELECT * FROM fine WHERE loan_id = ?", (loan_id,)).fetchone()
        return self._to_entity(row) if row else None

    def unpaid_for_member(self, member_id: int) -> list[Fine]:
        rows = self._conn.execute(
            """
            SELECT f.* FROM fine f
            JOIN loan l ON f.loan_id = l.loan_id
            WHERE l.member_id = ? AND f.status = 'UNPAID'
            ORDER BY f.fine_id ASC
            """,
            (member_id,),
        ).fetchall()
        return [self._to_entity(r) for r in rows]

    def save(self, fine: Fine) -> None:
        self._conn.execute(
            "UPDATE fine SET status = ?, paid_on = ? WHERE fine_id = ?",
            (
                fine.status,
                fine.paid_on.isoformat() if fine.paid_on else None,
                fine.fine_id,
            ),
        )

    @staticmethod
    def _to_entity(row: sqlite3.Row) -> Fine:
        return Fine(
            fine_id=row["fine_id"],
            loan_id=row["loan_id"],
            amount=Decimal(row["amount"]),
            status=row["status"],
            created_on=date.fromisoformat(row["created_on"]),
            paid_on=date.fromisoformat(row["paid_on"]) if row["paid_on"] else None,
        )


class SqliteRepositories:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.connection = connect_sqlite(db_path)
        self.members = SqliteMemberRepository(self.connection)
        self.titles = SqliteTitleRepository(self.connection)
        self.copies = SqliteCopyRepository(self.connection)
        self.loans = SqliteLoanRepository(self.connection)
        self.reservations = SqliteReservationRepository(self.connection)
        self.fines = SqliteFineRepository(self.connection)

    @contextmanager
    def transaction(self) -> Iterator[None]:
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def close(self) -> None:
        self.connection.close()
