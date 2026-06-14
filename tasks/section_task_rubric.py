"""Section-level default task kinds for Problem.configure_task_rubric."""

import os

# Pilot override: problem number -> task_kind (merged on top of filename inference).
PILOT_PROBLEM_TASK_LOOKUP = {}

_TASK_KIND_TOKENS_BY_SPECIFICITY = (
    "solve_system_of_equations",
    "simplify_expression",
    "solve_for_variable",
    "combine_like_terms",
    "binomial_expansion",
    "factor_polynomial",
    "reduce_fraction",
)


def infer_task_kind_from_section_filename(filename):
    """
    Optional default for **whole-file drill** exports (e.g. ``solve_for_variable.txt``).

    For a **standard mixed-skill assignment**, do not rely on this: put a
    ``Task: <kind>`` line inside each problem block (parsed in
    ProcessRawSectionAssignments), and/or pass a ``pilot_task_lookup`` with
    per-problem numbers. Explicit per-problem task (from the file or rubric)
    wins inside :class:`assignment_taxonomy.Problem.Problem` because it is
    passed as ``task_kind=``.

    When this function returns a kind, callers typically seed
    ``Problem.TASK_KIND_BY_NUMBER`` for numbers 1..30 so problems **without**
    an explicit ``Task:`` line still pick up the file default.
    """
    if not filename:
        return None
    base = os.path.basename(filename).lower()
    for kind in _TASK_KIND_TOKENS_BY_SPECIFICITY:
        if kind in base:
            return kind
    return None


def build_problem_task_lookup(filename, pilot_task_lookup=None):
    """
    Build ``problem_num -> task_kind`` for :meth:`Problem.configure_task_rubric`.

    Filename inference spreads one kind across problems 1..30; ``pilot_task_lookup``
    entries override by problem number.
    """
    inferred = infer_task_kind_from_section_filename(filename)
    spread = {i: inferred for i in range(1, 31)} if inferred else {}
    pilot = dict(pilot_task_lookup or PILOT_PROBLEM_TASK_LOOKUP or {})
    return {**spread, **pilot}
