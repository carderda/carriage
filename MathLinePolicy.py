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


def _raw_work_line_is_structural_noise(s):
    if not s:
        return True
    if s in ("$$", "\\[", "\\]"):
        return True
    if s.startswith("\\begin") or s.startswith("\\end"):
        return True
    if re.match(r"^(HW|ICW|Exam)\s+\d+$", s):
        return True
    if re.match(r"^Class:\s*", s):
        return True
    if re.match(r"^Name:\s*", s):
        return True
    if re.match(r"^\s*(\d+)[\.\)]", s) and len(s) < 8:
        return True
    return False


def _raw_work_contains_equation_equals(lines):
    """
    True if any substantive line looks like an equation (has '=').
    Used to distinguish vertical expression simplification (no '=') from
    solve-for-x style work.
    """
    for line in lines:
        if not line:
            continue
        s = line.strip()
        if _raw_work_line_is_structural_noise(s):
            continue
        t = re.sub(r"\\\\\s*", "", s)
        if "<=" in t or ">=" in t:
            continue
        if "=" in t:
            return True
    return False


def _raw_work_contains_expression_content(lines):
    for line in lines:
        if not line:
            continue
        s = line.strip()
        if _raw_work_line_is_structural_noise(s):
            continue
        t = re.sub(r"\\\\\s*", "", s)
        if re.search(r"[0-9a-zA-Z]", t):
            return True
    return False


def looks_like_expression_problem(lines):
    """
    Lightweight pre-scan heuristic:
    - Chained equalities on one line (a=b=c) -> expression workflow.
    - Else, if there is math-like content but no '=' lines -> vertical
      expression simplification (pilot canonical expression dataset).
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

    if _raw_work_contains_equation_equals(lines):
        return False
    return _raw_work_contains_expression_content(lines)
