"""
prompts.py — loads prompt and message templates from .md files.

Every use case keeps its prompts next to its code:

    use_cases/<use_case>/code/     Python
    use_cases/<use_case>/prompts/  one .md file per prompt or message template

Templates use str.format placeholders, e.g. {order_id}.
"""

from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=None)
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


class PromptLibrary:
    """Reads <name>.md from one prompts/ folder, filling placeholders if given."""

    def __init__(self, directory: Path):
        self.directory = Path(directory)

    @classmethod
    def for_module(cls, module_file: str) -> "PromptLibrary":
        """use_cases/<uc>/code/<module>.py  ->  use_cases/<uc>/prompts/"""
        return cls(Path(module_file).resolve().parent.parent / "prompts")

    def __call__(self, name: str, **values) -> str:
        text = _read(self.directory / f"{name}.md")
        return text.format(**values) if values else text
