#!/usr/bin/env python3
"""Stop hook for Claude Code and Codex: runs pre-commit on changed Python files and READMEs.

If the check fails, the agent gets the messages back and has to fix them.
After MAX_ATTEMPTS the hook lets it stop anyway, so there is no endless loop
(AGENTS.md, section 14). On success it prints "{}", because Codex expects
JSON on stdout when the hook exits with 0.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_ATTEMPTS = 2
MAX_OUTPUT_CHARS = 4000
CHECKED_SUFFIXES = (".py", "README.md")


def changed_files() -> list[str]:
    """Returns all changed and new files that pre-commit checks.

    Returns:
        Paths relative to the repository root.
    """
    tracked = _git("diff", "--name-only", "HEAD")
    untracked = _git("ls-files", "--others", "--exclude-standard")
    paths = set(tracked.split() + untracked.split())
    return sorted(p for p in paths if p.endswith(CHECKED_SUFFIXES) and Path(p).exists())


def count_attempt(counter: Path) -> int:
    """Increments the counter of failed checks for this session.

    Args:
        counter: File that stores the number of attempts.

    Returns:
        Number of attempts including the current one.
    """
    attempts = int(counter.read_text()) + 1 if counter.exists() else 1
    counter.write_text(str(attempts))
    return attempts


def main() -> int:
    """Runs pre-commit and decides whether the agent may stop.

    Returns:
        0 to let the agent stop, 2 to make it fix the findings.
    """
    session_id = json.load(sys.stdin).get("session_id", "default")
    counter = Path(tempfile.gettempdir()) / f"georg_gate_{session_id}"
    files = changed_files()
    if not files:
        return _allow_stop()

    check = subprocess.run(
        ["pre-commit", "run", "--files", *files],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode == 0:
        counter.unlink(missing_ok=True)
        return _allow_stop()

    attempts = count_attempt(counter)
    if attempts > MAX_ATTEMPTS:
        print(f"Quality gate still red after {MAX_ATTEMPTS} attempts – report it.", file=sys.stderr)
        return _allow_stop()

    print(check.stdout[-MAX_OUTPUT_CHARS:], file=sys.stderr)
    print(
        f"Quality gate red (attempt {attempts}/{MAX_ATTEMPTS}). "
        "Fix only your own changes, see AGENTS.md.",
        file=sys.stderr,
    )
    return 2


def _allow_stop() -> int:
    """Lets the agent stop, with the empty JSON answer both tools accept.

    Returns:
        Exit code 0.
    """
    print("{}")
    return 0


def _git(*args: str) -> str:
    """Runs a git command and returns its output.

    Args:
        *args: Arguments for git.

    Returns:
        Standard output of the command.
    """
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout


if __name__ == "__main__":
    sys.exit(main())
