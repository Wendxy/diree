from __future__ import annotations

from pathlib import Path


class MarkdownJournalWriter:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def append_entry(self, module: str, date_str: str, line: str) -> Path:
        dir_path = self.base_dir / "journal" / module
        dir_path.mkdir(parents=True, exist_ok=True)
        file_path = dir_path / f"{date_str}.md"
        if not file_path.exists():
            file_path.write_text(f"# {module.title()} Journal {date_str}\n\n", encoding="utf-8")

        with file_path.open("a", encoding="utf-8") as fh:
            fh.write(f"- {line}\n")
        return file_path
