"""Compatibility wrapper for task kind helpers."""

# CARGO_GG                                                            MathTask
#
# ROLE: Canonical task_kind strings for Problem / parser (equation vs expression
# vs system). normalize_task_kind + build_math_task are the single gate for valid
# kinds. No I/O; imported by ProcessRawSectionAssignments, Problem, etc.

from dataclasses import dataclass


@dataclass(frozen=True)
class MathTask:
    task_kind: str

    def expected_form(self):
        if self.task_kind == "solve_for_variable":
            return "equation"
        if self.task_kind in {
            "simplify_expression",
            "reduce_fraction",
            "binomial_expansion",
            "factor_polynomial",
            "combine_like_terms",
        }:
            return "expression"
        if self.task_kind == "solve_system_of_equations":
            return "system"
        return None

def normalize_task_kind(task_kind):
    if task_kind is None:
        return None

    normalized = str(task_kind).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "solveforvariable": "solve_for_variable",
        "simplifyexpression": "simplify_expression",
        "reducefraction": "reduce_fraction",
        "performbinomialexpansion": "binomial_expansion",
        "binomialexpansion": "binomial_expansion",
        "factorpolynomial": "factor_polynomial",
        "combine_like_terms": "combine_like_terms",
        "combineliketerms": "combine_like_terms",
        "solvesystemofequations": "solve_system_of_equations",
        "system_of_equations": "solve_system_of_equations",
    }
    return aliases.get(normalized, normalized)


def build_math_task(task_kind):
    normalized = normalize_task_kind(task_kind)
    valid = {
        "solve_for_variable",
        "simplify_expression",
        "reduce_fraction",
        "binomial_expansion",
        "factor_polynomial",
        "combine_like_terms",
        "solve_system_of_equations",
    }
    if normalized not in valid:
        raise ValueError(
            "task_kind must be one of solve_for_variable, simplify_expression, "
            "reduce_fraction, binomial_expansion, factor_polynomial, "
            "combine_like_terms, solve_system_of_equations"
        )
    return MathTask(normalized)
