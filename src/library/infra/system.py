from datetime import date
import logging

logger = logging.getLogger("library")


class SystemClock:
    def today(self) -> date:
        return date.today()


class ConsoleNotifier:
    def hold_ready(self, member_id: int, title_name: str) -> None:
        msg = f"Hold ready for member_id={member_id}: '{title_name}'"
        logger.info(msg)
        print(msg)
