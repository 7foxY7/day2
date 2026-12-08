from collections.abc import Iterator
from pathlib import Path


def iter_matching_lines(path: Path, marker: str = "ERROR") -> Iterator[tuple[int, str]]:
    """Потоково выдаёт номер и текст каждой строки с marker."""
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if marker in line:
                yield line_number, line.rstrip("\r\n")


if __name__ == "__main__":
    for number, text in iter_matching_lines(Path(__file__).with_name("app.log")):
        print(f"{number}: {text}")
