"""Filter and split raw LaTeX work lines into step candidate strings."""

import re

_LATEX_DELIMITERS = frozenset(("$$", "\\[", "\\]"))
_ASSIGNMENT_HEADER_RE = re.compile(r"^(HW|ICW|Exam)\s+\d+$")


def iter_cleaned_step_lines(raw_work):
    """
    Yield trimmed step-line strings from ``problem_work``.

    Drops empty lines, LaTeX delimiters, array begin/end markers, assignment
    headers (``HW 1``, etc.), and splits on LaTeX line breaks (``\\\\``).
    """
    for line in raw_work:
        if not line:
            continue

        s = line.strip()
        if s in _LATEX_DELIMITERS:
            continue
        if s.startswith("\\begin") or s.startswith("\\end"):
            continue
        if _ASSIGNMENT_HEADER_RE.match(s):
            continue

        for part in s.split("\\\\"):
            part = part.strip()
            if part:
                yield part
