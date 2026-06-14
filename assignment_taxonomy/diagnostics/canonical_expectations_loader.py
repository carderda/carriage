"""Load canonical mistake-edge expectations from ``data/canonical_expectations/``."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Dict, Optional, Tuple

ExpectationKey = Tuple[str, int]
ExpectationMap = Dict[ExpectationKey, Any]

_REPO_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)
DEFAULT_EXPECTATIONS_ROOT = os.path.join(_REPO_ROOT, "data", "canonical_expectations")

TASK_KINDS = (
    "solve_for_variable",
    "simplify_expression",
    "solve_system_of_equations",
    "combine_like_terms",
    "reduce_fraction",
    "binomial_expansion",
    "factor_polynomial",
)


def nested_to_expectation_map(nested: Dict[str, Dict[str, Any]]) -> ExpectationMap:
    """Convert JSON ``{student: {problem_num: edges}}`` to ``{(student, int): edges}``."""
    out: ExpectationMap = {}
    for student, problems in (nested or {}).items():
        for problem_num, edges in (problems or {}).items():
            out[(student, int(problem_num))] = edges
    return out


def _read_json(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def _load_expectation_file(path: str) -> ExpectationMap:
    return nested_to_expectation_map(_read_json(path))


def expectations_root(root: Optional[str] = None) -> str:
    return os.path.abspath(root or DEFAULT_EXPECTATIONS_ROOT)


def load_expectations_by_task(
    task_kind: str, *, root: Optional[str] = None
) -> ExpectationMap:
    base = expectations_root(root)
    path = os.path.join(base, "by_task", f"{task_kind}.json")
    if not os.path.isfile(path):
        return {}
    return _load_expectation_file(path)


def load_expectations_by_section_basename(
    basename: str, *, root: Optional[str] = None
) -> Optional[ExpectationMap]:
    """
    Return file-specific expectations when ``by_file/<stem>.json`` exists.

    ``basename`` is typically ``os.path.basename(section_filename)``,
    e.g. ``SAMPLE_ASSIGNMENT.txt`` → ``by_file/SAMPLE_ASSIGNMENT.json``.
    """
    stem, _ext = os.path.splitext(os.path.basename(basename or ""))
    if not stem:
        return None
    base = expectations_root(root)
    path = os.path.join(base, "by_file", f"{stem}.json")
    if not os.path.isfile(path):
        return None
    return _load_expectation_file(path)


def expectations_dict_for_section(
    section_filename: Optional[str],
    task_kind: str,
    *,
    root: Optional[str] = None,
) -> ExpectationMap:
    """
    Resolve which expectation map applies to a graded section file.

    File-specific fixtures in ``by_file/`` override the task-kind default in
    ``by_task/`` (same rule as legacy ``FILE_SPECIFIC_CANONICAL_EXPECTATIONS``).
    """
    base = os.path.basename(section_filename or "")
    file_specific = load_expectations_by_section_basename(base, root=root)
    if file_specific is not None:
        return file_specific
    return load_expectations_by_task(task_kind, root=root)


def load_system_inefficiency(*, root: Optional[str] = None) -> ExpectationMap:
    """
    SOE-only metadata: ``True`` marks an inefficient work path for a student/problem.

    Keys are ``(student_name, problem_number)``; values are booleans.
    """
    base = expectations_root(root)
    path = os.path.join(base, "metadata", "system_inefficiency.json")
    if not os.path.isfile(path):
        return {}
    nested = _read_json(path)
    out: ExpectationMap = {}
    for student, problems in (nested or {}).items():
        for problem_num, flag in (problems or {}).items():
            out[(student, int(problem_num))] = bool(flag)
    return out


def clear_expectations_cache() -> None:
    """Reset memoized JSON loads (useful in tests)."""
    _load_expectation_file.cache_clear()
