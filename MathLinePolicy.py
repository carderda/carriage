import re
import logging

logger = logging.getLogger(__name__)


def expand_compound_step_line(line, problem_form=None):
    logger.debug("expand_compound_step_line: form=%s", problem_form)
    """
    shared line normalization policy used by both ProcessRawSectionAssignments and Problem

    problem_form:
        - "equation": expand chained equalities into pairwise equation steps
        - "expression": split an equality chain into expression-only steps
        - None: conservative fallback (expand only true chains with 2+ '=')
    """
    if line is None:
        return []

    raw = line.strip()
    if not raw:
        return []

    # Never split inequalities.
    if "<=" in raw or ">=" in raw:
        return [raw]

    # Expression context: treat "=" as "next simplification form".
    if problem_form == "expression":
        if "=" not in raw:
            return [raw]
        return [part.strip() for part in raw.split("=") if part.strip()]

    # Equation context and unknown fallback share the same chain-expansion rule:
    # only expand true chained equalities.
    if raw.count("=") < 2:
        return [raw]

    parts = [part.strip() for part in raw.split("=")]
    parts = [part for part in parts if part]
    if len(parts) < 3:
        return [raw]

    expanded = []
    for i in range(len(parts) - 1):
        expanded.append(f"{parts[i]} = {parts[i+1]}")
    return expanded


def looks_like_expression_problem(lines):
    """
    Lightweight pre-scan heuristic:
    if any non-empty line has a chained equality, treat as expression workflow.
    This avoids equation-first misrouting for common simplification notation.
    """
    for line in lines:
        if not line:
            continue
        s = line.strip()
        if not s:
            continue
        if "<=" in s or ">=" in s:
            continue
        if s.count("=") >= 2:
            return True
    return False
