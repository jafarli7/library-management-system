from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal


@dataclass
class Member:
    member_id: int | None
    name: str
    email: str
    status: str = "ACTIVE"
    registered_on: date | None = None


@dataclass
class Title:
    title_id: int | None
    isbn: str
    name: str
    author: str


@dataclass
class Copy:
    copy_id: int | None
    barcode: str
    title_id: int
    status: str = "AVAILABLE"

    def is_available(self) -> bool:
        return self.status == "AVAILABLE"


@dataclass
class Loan:
    loan_id: int | None
    member_id: int
    copy_id: int
    loan_date: date
    due_date: date
    return_date: date | None = None
    renewal_count: int = 0
    status: str = "ACTIVE"

    def is_overdue(self, today: date) -> bool:
        return self.status == "ACTIVE" and today > self.due_date

    def days_overdue(self, today: date) -> int:
        if self.status == "RETURNED" and self.return_date is not None:
            delta = (self.return_date - self.due_date).days
            return max(0, delta)
        if self.status == "ACTIVE":
            delta = (today - self.due_date).days
            return max(0, delta)
        return 0

    def extend(self, days: int) -> None:
        self.due_date = self.due_date + timedelta(days=days)
        self.renewal_count += 1


@dataclass
class Reservation:
    reservation_id: int | None
    member_id: int
    title_id: int
    held_copy_id: int | None
    reserved_at: datetime
    status: str = "WAITING"

    def mark_ready(self, copy_id: int) -> None:
        self.held_copy_id = copy_id
        self.status = "READY"


@dataclass
class Fine:
    fine_id: int | None
    loan_id: int
    amount: Decimal
    status: str = "UNPAID"
    created_on: date | None = None
    paid_on: date | None = None

    def mark_paid(self, paid_on: date) -> None:
        self.status = "PAID"
        self.paid_on = paid_on
