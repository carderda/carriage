"""SOE step-list filtering during Problem step building."""

from sympy import simplify

SOE_TASK_KIND = "solve_system_of_equations"


def system_equation_signature(eq):
    """
    Exact equation rewrite signature (orientation-insensitive):
    only suppresses truly repeated equations, not generally equivalent ones.
    """
    try:
        lhs = str(simplify(eq.lhs))
        rhs = str(simplify(eq.rhs))
        direct = f"{lhs}=={rhs}"
        flipped = f"{rhs}=={lhs}"
        return min(direct, flipped)
    except Exception:
        raw = str(getattr(eq, "sympy_equation", eq))
        return raw.replace(" ", "")


def should_ignore_duplicate_system_rewrite(task_kind, step, seen_signatures):
    if task_kind != SOE_TASK_KIND:
        return False
    eq = getattr(step, "equation", None)
    if eq is None:
        return False
    return system_equation_signature(eq) in seen_signatures


def note_accepted_system_step(task_kind, step, seen_signatures):
    if task_kind != SOE_TASK_KIND:
        return
    eq = getattr(step, "equation", None)
    if eq is None:
        return
    seen_signatures.add(system_equation_signature(eq))
