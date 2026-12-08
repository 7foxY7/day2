from pathlib import Path

import pytest

from task2_tools import decorators
from task2_tools.log_reader import iter_matching_lines


def test_log_reader_yields_only_matching_lines(tmp_path: Path) -> None:
    log = tmp_path / "sample.log"
    log.write_text("INFO start\nERROR timeout\nINFO done\n", encoding="utf-8")
    assert list(iter_matching_lines(log)) == [(2, "ERROR timeout")]


def test_warning_marker_and_bom(tmp_path: Path) -> None:
    log = tmp_path / "sample.log"
    log.write_text("INFO start\nWARNING retry\nERROR timeout\n", encoding="utf-8-sig")
    assert list(iter_matching_lines(log, "WARNING")) == [(2, "WARNING retry")]


def test_generator_opens_file_only_when_consumed(tmp_path: Path) -> None:
    log = tmp_path / "later.log"
    lines = iter_matching_lines(log)
    log.write_text("ERROR late\n", encoding="utf-8")
    assert next(lines) == (1, "ERROR late")
    lines.close()


def test_retry_succeeds_after_transient_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    delays = []
    monkeypatch.setattr(decorators, "sleep", delays.append)
    calls = 0

    @decorators.retry(attempts=3, base_delay=0.1)
    def unstable() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise TimeoutError("временная ошибка")
        return "ok"

    assert unstable() == "ok"
    assert calls == 3
    assert delays == [0.1, 0.2]


@pytest.mark.parametrize("attempts", [1, 2])
def test_retry_reraises_after_last_attempt(monkeypatch: pytest.MonkeyPatch, attempts: int) -> None:
    delays = []
    monkeypatch.setattr(decorators, "sleep", delays.append)
    calls = 0

    @decorators.retry(attempts=attempts, base_delay=0.1)
    def always_fails() -> None:
        nonlocal calls
        calls += 1
        raise TimeoutError("не удалось")

    with pytest.raises(TimeoutError, match="не удалось"):
        always_fails()
    assert calls == attempts
    assert delays == [0.1] * (attempts - 1)


def test_retry_does_not_repeat_unlisted_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    delays = []
    monkeypatch.setattr(decorators, "sleep", delays.append)
    calls = 0

    @decorators.retry()
    def invalid() -> None:
        nonlocal calls
        calls += 1
        raise ValueError("не временная ошибка")

    with pytest.raises(ValueError):
        invalid()
    assert calls == 1
    assert delays == []


@pytest.mark.parametrize("kwargs", [{"attempts": 0}, {"base_delay": -1}])
def test_retry_rejects_invalid_settings(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        decorators.retry(**kwargs)


def test_cache_hits_and_rejects_unhashable_argument() -> None:
    decorators.square.cache_clear()
    assert decorators.square(7) == 49
    assert decorators.square(7) == 49
    info = decorators.square.cache_info()
    assert (info.hits, info.misses, info.maxsize) == (1, 1, 128)
    with pytest.raises(TypeError):
        decorators.square([7])
    decorators.square.cache_clear()


def test_timed_keeps_metadata_and_return_value(capsys, monkeypatch) -> None:
    ticks = iter([1.0, 1.25])
    monkeypatch.setattr(decorators, "perf_counter", lambda: next(ticks))

    @decorators.timed
    def add(a: int, b: int = 1) -> int:
        """Сумма."""
        return a + b

    assert add(2, b=3) == 5
    assert add.__name__ == "add"
    assert add.__doc__ == "Сумма."
    assert "add: 0.2500 сек." in capsys.readouterr().out


def test_timed_reports_even_when_function_raises(capsys) -> None:
    @decorators.timed
    def fail() -> None:
        raise RuntimeError("ошибка")

    with pytest.raises(RuntimeError, match="ошибка"):
        fail()
    assert "fail:" in capsys.readouterr().out
