"""
prompts.py — loads prompts from a single Markdown prompt file per agent.

Every use case keeps its prompts next to its code:

    use_cases/<use_case>/code/                      Python
    use_cases/<use_case>/prompts/<name>_prompts.md  all prompts for that use case

Prompt file format:

    # Title and notes            (ignored)

    ## prompt_name — description
    Prompt text, with {placeholders} filled in by the code.

    ## next_prompt — ...

The prompt is looked up by the name before the dash.
"""

import re
from functools import lru_cache
from pathlib import Path

_SECTION = re.compile(r"^## +(\S+)", re.MULTILINE)


@lru_cache(maxsize=None)
def _parse(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    matches = list(_SECTION.finditer(text))
    sections = {}
    for i, m in enumerate(matches):
        start = text.index("\n", m.start()) + 1 if "\n" in text[m.start():] else len(text)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[m.group(1)] = text[start:end].strip()
    return sections


class PromptLibrary:
    """Prompts from one Markdown prompt file, filling placeholders if given."""

    def __init__(self, path: Path):
        self.path = Path(path)

    @classmethod
    def for_module(cls, module_file: str) -> "PromptLibrary":
        """use_cases/<uc>/code/<module>.py  ->  the one .md file in use_cases/<uc>/prompts/"""
        prompts_dir = Path(module_file).resolve().parent.parent / "prompts"
        files = list(prompts_dir.glob("*.md"))
        if len(files) != 1:
            raise FileNotFoundError(f"Expected exactly one prompt file in {prompts_dir}, found {len(files)}")
        return cls(files[0])

    def __call__(self, name: str, **values) -> str:
        sections = _parse(self.path)
        if name not in sections:
            raise KeyError(f"No '## {name}' section in {self.path.name}")
        text = sections[name]
        return text.format(**values) if values else text
