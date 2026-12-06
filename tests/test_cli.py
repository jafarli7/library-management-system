from datetime import date

from library.cli import CLI


class FixedClock:
    def __init__(self, current: date) -> None:
        self.current = current

    def today(self) -> date:
        return self.current


def test_cli_full_workflow(tmp_path, capsys):
    db_file = str(tmp_path / "test_lib.db")
    clock = FixedClock(date(2026, 12, 1))
    cli = CLI(db_path=db_file, clock=clock)

    assert cli.run_command(["register", "Isa Jafarli", "isa@example.com"]) == 0
    assert cli.run_command(["add-title", "978-0132350884", "Clean Code", "Robert Martin", "--copies", "1"]) == 0
    assert cli.run_command(["search", "Clean"]) == 0
    assert cli.run_command(["borrow", "1", "978-0132350884-001"]) == 0
    assert cli.run_command(["loans", "1"]) == 0
    assert cli.run_command(["renew", "1", "1"]) == 0

    # Return 2 days overdue (due was Dec 1 + 14 + 14 = Dec 29; return Dec 31)
    clock.current = date(2026, 12, 31)
    assert cli.run_command(["return", "978-0132350884-001"]) == 0
    assert cli.run_command(["pay", "1"]) == 0

    out = capsys.readouterr().out
    assert "Registered member_id=1" in out
    assert "fine_id=1 amount=1.00" in out
    assert "Paid fine_id=1 amount=1.00" in out


def test_cli_refusal_returns_nonzero_and_names_rule(tmp_path, capsys):
    db_file = str(tmp_path / "test_err.db")
    cli = CLI(db_path=db_file, clock=FixedClock(date(2026, 12, 1)))

    assert cli.run_command(["register", "Isa", "isa@example.com"]) == 0
    assert cli.run_command(["add-title", "111", "Book", "Author", "--copies", "1"]) == 0
    assert cli.run_command(["reserve", "1", "111"]) == 1

    err = capsys.readouterr().err
    assert "BR-08" in err
