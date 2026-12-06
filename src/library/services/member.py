from library.domain import Member
from library.errors import DuplicateEmailError
from library.ports import Clock, MemberRepository


class MemberService:
    def __init__(self, members: MemberRepository, clock: Clock) -> None:
        self._members = members
        self._clock = clock

    def register(self, name: str, email: str) -> Member:
        clean_email = email.strip().lower()
        clean_name = name.strip()
        if not clean_name or not clean_email:
            raise ValueError("Name and email must not be empty.")
        if self._members.find_by_email(clean_email) is not None:
            raise DuplicateEmailError(f"Email already registered: {clean_email}")
        member = Member(
            member_id=None,
            name=clean_name,
            email=clean_email,
            status="ACTIVE",
            registered_on=self._clock.today(),
        )
        return self._members.add(member)
