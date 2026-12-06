from datetime import datetime

from library.domain import Reservation
from library.errors import InvalidStateError, NotFoundError, RuleViolationError
from library.ports import (
    CopyRepository,
    LoanRepository,
    MemberRepository,
    Notifier,
    ReservationRepository,
    TitleRepository,
)


class ReservationService:
    def __init__(
        self,
        reservations: ReservationRepository,
        copies: CopyRepository,
        loans: LoanRepository,
        titles: TitleRepository,
        members: MemberRepository | None = None,
        notifier: Notifier | None = None,
    ) -> None:
        self._reservations = reservations
        self._copies = copies
        self._loans = loans
        self._titles = titles
        self._members = members
        self._notifier = notifier

    def reserve(self, member_id: int, isbn: str) -> Reservation:
        if self._members is not None:
            member = self._members.get(member_id)
            if member is None:
                raise NotFoundError(f"Member not found: {member_id}")
            if member.status != "ACTIVE":
                raise InvalidStateError(f"Member {member_id} is not ACTIVE.")

        title = self._titles.find_by_isbn(isbn.strip())
        if title is None:
            raise NotFoundError(f"Title not found for ISBN: {isbn}")

        if self._loans.has_active_for_title(member_id, title.title_id):
            raise RuleViolationError("BR-08", "Member already has an active loan for this title.")

        if self._copies.count_available(title.title_id) > 0:
            raise RuleViolationError("BR-08", "Cannot reserve a title when a copy is available.")

        if self._reservations.has_active_for_member_and_title(member_id, title.title_id):
            raise RuleViolationError("BR-08", "Member already has an active reservation for this title.")

        reservation = Reservation(
            reservation_id=None,
            member_id=member_id,
            title_id=title.title_id,
            held_copy_id=None,
            reserved_at=datetime.now(),
            status="WAITING",
        )
        return self._reservations.add(reservation)

    def cancel(self, member_id: int, reservation_id: int) -> Reservation:
        res = self._reservations.get(reservation_id)
        if res is None:
            raise NotFoundError(f"Reservation not found: {reservation_id}")
        if res.member_id != member_id:
            raise RuleViolationError("FR-08", "Cannot cancel another member's reservation.")
        if res.status not in ("WAITING", "READY"):
            raise InvalidStateError(f"Reservation {reservation_id} is already {res.status}.")

        held_copy_id = res.held_copy_id
        was_ready = res.status == "READY"

        res.status = "CANCELLED"
        res.held_copy_id = None
        self._reservations.save(res)

        if was_ready and held_copy_id is not None:
            next_res = self._reservations.first_waiting(res.title_id)
            if next_res is not None:
                next_res.mark_ready(held_copy_id)
                self._reservations.save(next_res)
                if self._notifier is not None:
                    title = self._titles.get(res.title_id)
                    title_name = title.name if title is not None else f"Title #{res.title_id}"
                    self._notifier.hold_ready(next_res.member_id, title_name)
            else:
                copy = self._copies.get(held_copy_id)
                if copy is not None:
                    copy.status = "AVAILABLE"
                    self._copies.save(copy)

        return res
