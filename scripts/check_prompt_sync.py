"""Guard the two build prompts against drifting apart.

The repo states the build plan twice: prompts/APPLET_BUILDER_PROMPT.md is the authoritative
brief for an agent with repo access, prompts/GEMINI_BUILD_PROMPTS.md is the same plan reshaped
as paste blocks for a Google AI Studio chat. If the frozen runtime prompts or the config names
diverge between them, the two build routes produce different apps and the thing you demoed is
not the thing documented.

Design changes go into the brief first, then the affected milestone block in the chat file is
regenerated from it. Run this after doing both.

    python scripts/check_prompt_sync.py

Exit code 0 means the routes agree. This file is deliberately NOT one of the compared documents:
the markers below are long prompt lines, so a checker living inside a compared file would match
its own literals and report a false pass.
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRIEF = ROOT / "prompts" / "APPLET_BUILDER_PROMPT.md"
CHAT = ROOT / "prompts" / "GEMINI_BUILD_PROMPTS.md"
ENV_EXAMPLE = ROOT / ".env.example"

# (first line, last line) of each prompt that must be byte-identical in both files
PROMPTS = {
    "extraction": (
        "You extract eligibility facts from a competition or grant listing.",
        "Return only JSON matching the schema. No prose.",
    ),
    "narration": (
        "Below are human-confirmed facts about one opportunity, the founder's profile, and the gate",
        "Return JSON: {rationale, risks, counter_argument}.",
    ),
}

CONFIG_PATTERN = re.compile(
    r"\b(?:GEMINI|LLM|JINA|FETCH|CHUNK)_[A-Z_]+\b|\b(?:PROFILE_PATH|DATA_DIR)\b"
)


def extract_block(lines: list[str], first: str, last: str) -> str | None:
    if first not in lines:
        return None
    start = lines.index(first)
    tail = lines[start:]
    if last not in tail:
        return None
    return "\n".join(tail[: tail.index(last) + 1])


def declared_env_vars() -> set[str]:
    names: set[str] = set()
    for raw in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            names.add(line.split("=", 1)[0].strip())
    return names


def main() -> int:
    brief_lines = BRIEF.read_text(encoding="utf-8").splitlines()
    chat_lines = CHAT.read_text(encoding="utf-8").splitlines()
    failures: list[str] = []

    for label, (first, last) in PROMPTS.items():
        a = extract_block(brief_lines, first, last)
        b = extract_block(chat_lines, first, last)
        if a is None or b is None:
            failures.append(
                f"{label} prompt not found (brief={a is not None}, chat={b is not None})"
            )
        elif a != b:
            failures.append(
                f"{label} prompt differs: brief {len(a)} chars vs chat {len(b)} chars"
            )
        else:
            print(f"ok    {label} prompt identical ({len(a)} chars)")

    declared = declared_env_vars()
    undeclared = sorted(set(CONFIG_PATTERN.findall("\n".join(chat_lines))) - declared)
    if undeclared:
        failures.append(f"chat file references config names absent from .env.example: {undeclared}")
    else:
        print(f"ok    every config name in the chat file is declared ({len(declared)} in .env.example)")

    if failures:
        print("\nFAIL")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nPASS  the two build routes agree")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
