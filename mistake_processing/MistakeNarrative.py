# CARGO_GG MistakeNarrative
"""Stateless teacher-facing mistake copy (blurbs, short tags, narratives).

Blurbs prefer :attr:`Transformation.transition_result` (Layer-1 snapshots from
``EquationTransformationAnalyzer`` / ``ExpressionTransformationAnalyzer``) over
raw-string heuristics. Fallbacks stay conservative when ``transition_result``
is missing (e.g. older payloads).
"""

from __future__ import annotations

from typing import Any, Optional

from sympy import expand, simplify
from sympy.core.sympify import SympifyError

from transformation_assessment.EquationTransitionResult import EquationTransitionResult
from transformation_assessment.ExpressionTransitionResult import ExpressionTransitionResult

_GENERIC_LOGIC_PHRASES = frozenset(
    {
        "non-equivalent expression rewrite",
        "non-equivalent or unsupported rewrite",
        "unsupported expression step",
    }
)

_TASK_KIND_SHORT_TAG = {
    "simplify_expression": "simplify mistake",
    "combine_like_terms": "combine like terms mistake",
    "solve_for_variable": "equation mistake",
    "reduce_fraction": "fraction mistake",
    "factor_polynomial": "factoring mistake",
    "binomial_expansion": "expansion mistake",
}


def _norm_task_kind(task_kind: Optional[str]) -> str:
    return (task_kind or "").strip()


def _get_transition(T: Any) -> Any:
    return getattr(T, "transition_result", None)


def _blurb_from_equation_transition(tr: EquationTransitionResult) -> Optional[str]:
    """Teacher copy from normalized equation edge facts (no LaTeX regex)."""
    if tr.equivalent:
        return None
    if tr.error_message:
        return (
            "This step does not preserve the same equation—re-check balancing, signs, "
            f"and arithmetic. (Analysis note: {tr.error_message})"
        )
    if not tr.likely_equation_rewrite_issue:
        return None

    ot = tr.operation_type
    side = tr.operation_side or ""

    if ot == "move_term" or side == "across_equals_sign":
        return (
            "Moving a term across the equals sign should flip its sign (or you must "
            "apply the same net change to both sides). The two lines are not equivalent."
        )
    if ot == "divide" and side in ("lhs_only", "rhs_only"):
        return (
            "When you divide to isolate the variable, the same divisor must apply to "
            "every additive term on that side (and both sides must stay balanced)."
        )
    if ot == "add_term":
        if side == "both_sides":
            return (
                "The change to the left side does not match the change to the right—"
                "whatever you add or subtract must be done to both sides."
            )
        if side in ("lhs_only", "rhs_only"):
            return (
                "Only one side was updated in a way that breaks equivalence—re-check "
                "whether the operation belongs on one side or both."
            )
    if ot in ("multiply", "divide") and side == "both_sides":
        return (
            "Scaling both sides should use the same factor on LHS and RHS—re-check the "
            "multiplier or divisor and any arithmetic that follows."
        )
    if ot == "combined_like_terms":
        return (
            "Combining like terms changed the equation's meaning—only merge coefficients "
            "of the same variable part without dropping or altering other terms."
        )

    return (
        "This equation is not equivalent to the line before it—balance both sides "
        "(same operation on both sides) and re-check arithmetic."
    )


def _blurb_from_expression_transition(
    tr: ExpressionTransitionResult,
    task_kind: str,
    step_a: Any,
    step_b: Any,
    raw_a: str,
    raw_b: str,
) -> Optional[str]:
    """Teacher copy from Layer-1 expression facts, then task-specific SymPy checks."""
    if tr.equivalent:
        return None
    if tr.error_message:
        return (
            "This expression rewrite could not be matched to a valid strategy—re-check "
            f"distribution, signs, and like terms. ({tr.error_message})"
        )

    if tr.likely_expression_rewrite_issue and tr.operation_type:
        ot = tr.operation_type
        if ot == "combined_like_terms":
            return _non_equivalent_coefficient_hint(step_a, step_b)
        if ot == "expanded":
            return (
                "Expansion should distribute to every term inside the parentheses—"
                "re-check signs and products term by term."
            )
        if ot == "expanded_and_combined":
            return (
                "After expanding, combining must keep the same value—re-check every "
                "partial product and the final sum."
            )
        if ot == "factored":
            return _factor_blurb(step_a.expression, step_b.expression, raw_a, raw_b)
        if ot == "fraction_simplified":
            return _reduce_fraction_blurb(step_a.expression, step_b.expression, raw_a, raw_b)

    if task_kind == "factor_polynomial":
        return _factor_blurb(step_a.expression, step_b.expression, raw_a, raw_b)
    if task_kind == "reduce_fraction":
        return _reduce_fraction_blurb(step_a.expression, step_b.expression, raw_a, raw_b)
    if task_kind == "binomial_expansion":
        return _binomial_blurb(step_a.expression, step_b.expression, raw_a, raw_b)

    if task_kind in ("combine_like_terms", "simplify_expression"):
        msg = _non_equivalent_coefficient_hint(step_a, step_b)
        if msg:
            return msg

    return _generic_expression_action_blurb(task_kind, raw_a, raw_b)


def _non_equivalent_coefficient_hint(step_a: Any, step_b: Any) -> Optional[str]:
    exa, exb = step_a.expression, step_b.expression
    if not (exa and exb):
        return None
    try:
        da = exa.sympy_expression.as_coefficients_dict()
        db = exb.sympy_expression.as_coefficients_dict()
        if da != db and len(da) <= 3 and len(db) <= 3:
            return (
                "After this step, the value is no longer the same—re-check distributing, "
                "signs when you move terms, and combining like terms."
            )
    except (TypeError, SympifyError, Exception):
        pass
    return None


def pedagogical_mistake_blurb(
    task_kind: Optional[str], mistake_step: Any, T: Any
) -> Optional[str]:
    """Short teacher-facing explanation of what went wrong on this edge."""
    tk = _norm_task_kind(task_kind)
    step_a = getattr(T, "step_a", None) or mistake_step
    step_b = getattr(T, "step_b", None) or mistake_step.next
    if step_b is None:
        return None
    raw_a, raw_b = step_a.raw_step, step_b.raw_step

    tr = _get_transition(T) if T is not None else None
    if isinstance(tr, EquationTransitionResult) and getattr(step_a, "equation", None):
        msg = _blurb_from_equation_transition(tr)
        if msg:
            return msg
    if isinstance(tr, ExpressionTransitionResult) and getattr(step_a, "expression", None):
        msg = _blurb_from_expression_transition(tr, tk, step_a, step_b, raw_a, raw_b)
        if msg:
            return msg

    # Legacy fallback when ``transition_result`` is absent.
    if getattr(step_a, "equation", None) and getattr(step_b, "equation", None):
        return _equation_balance_fallback(step_a, step_b, raw_a, raw_b)
    if getattr(step_a, "expression", None) and getattr(step_b, "expression", None):
        return _expression_task_fallback(tk, step_a, step_b, raw_a, raw_b)
    return None


def _equation_balance_fallback(step_a: Any, step_b: Any, raw_a: str, raw_b: str) -> Optional[str]:
    try:
        if step_a.equation.is_equivalent_to(step_b.equation):
            return None
    except Exception:
        pass
    return (
        "This equation does not have the same solution as the previous equation."
    )


def _expression_task_fallback(
    task_kind: str, step_a: Any, step_b: Any, raw_a: str, raw_b: str
) -> Optional[str]:
    exa, exb = step_a.expression, step_b.expression
    try:
        if exa and exb and simplify(exb.sympy_expression - exa.sympy_expression) == 0:
            return None
    except (TypeError, SympifyError):
        pass

    if task_kind == "factor_polynomial":
        return _factor_blurb(exa, exb, raw_a, raw_b)
    if task_kind == "reduce_fraction":
        return _reduce_fraction_blurb(exa, exb, raw_a, raw_b)
    if task_kind == "binomial_expansion":
        return _binomial_blurb(exa, exb, raw_a, raw_b)

    if task_kind in ("combine_like_terms", "simplify_expression"):
        msg = _non_equivalent_coefficient_hint(step_a, step_b)
        if msg:
            return msg

    return _generic_expression_action_blurb(task_kind, raw_a, raw_b)


def _factor_blurb(exa: Any, exb: Any, raw_a: str, raw_b: str) -> str:
    if exa and exb:
        try:
            expanded = expand(exb.sympy_expression)
            if simplify(expanded - exa.sympy_expression) != 0:
                return (
                    "Multiplying the binomials does not reproduce the original quadratic—"
                    "pick two numbers that multiply to the constant and add to the middle "
                    "coefficient."
                )
        except (TypeError, SympifyError):
            pass
    return (
        "The factored form should expand back to the same polynomial (check factor pairs "
        "of the constant term vs. the x-coefficient)."
    )


def _reduce_fraction_blurb(exa: Any, exb: Any, raw_a: str, raw_b: str) -> str:
    if exa and exb:
        try:
            if simplify(exb.sympy_expression - exa.sympy_expression) != 0:
                den_a = exa.sympy_expression.as_numer_denom()[1]
                if den_a != 1:
                    return (
                        "When you divide a sum in the numerator by a common factor, divide "
                        "each term in that sum—not just one part."
                    )
        except (TypeError, SympifyError):
            pass
    return (
        "The simplified expression is not equal to the original quotient (apply the same "
        "division to every term on top, or simplify in one careful step)."
    )


def _binomial_blurb(exa: Any, exb: Any, raw_a: str, raw_b: str) -> str:
    if exa and exb:
        try:
            if simplify(expand(exa.sympy_expression) - exb.sympy_expression) != 0:
                return (
                    "Squaring or expanding should match (a+b)² = a²+2ab+b²—middle term and "
                    "constant often slip."
                )
        except (TypeError, SympifyError):
            pass
    return "The expansion is not equivalent to the original power of the binomial."


def _generic_expression_action_blurb(task_kind: str, raw_a: str, raw_b: str) -> str:
    labels = {
        "simplify_expression": "simplifying",
        "combine_like_terms": "combining like terms",
        "factor_polynomial": "factoring",
        "reduce_fraction": "reducing",
        "binomial_expansion": "expanding",
    }
    label = labels.get(task_kind, "rewriting")
    return (
        f"The step after {label} does not match the expression above—re-check algebra "
        f"and arithmetic before moving on."
    )


def teacher_mistake_narrative(
    task_kind: Optional[str], mistake_step: Any, T: Any
) -> str:
    """Full teacher-facing line for a mistaken edge (pedagogy, then transformation fallbacks)."""
    tk = _norm_task_kind(task_kind)
    if T is None:
        return "no transformation details"
    ped = pedagogical_mistake_blurb(tk, mistake_step, T)
    if ped:
        return ped
    desc = getattr(T, "desc_logic", None)
    if desc and desc not in _GENERIC_LOGIC_PHRASES:
        return desc
    op = getattr(T, "operation", None)
    if op is not None:
        side = getattr(op, "side", "")
        ot = getattr(op, "type", "operation")
        val = getattr(op, "value", "")
        return f"{ot} {val} ({side})".strip()
    step_a = getattr(T, "step_a", None)
    if getattr(T, "validity", None) is False:
        if step_a is not None and getattr(step_a, "equation", None) is not None:
            fb = _equation_balance_fallback(step_a, T.step_b, step_a.raw_step, T.step_b.raw_step)
            return fb or "Equation is no longer balanced or equivalent to the previous line."
        return _generic_expression_action_blurb(tk, "", "") or (
            "Expression is not equivalent to the previous line."
        )
    return "Unrecognized step—compare to the line above for equivalence."


def pedagogical_blurb_to_short_tag(
    task_kind: Optional[str], ped: str, raw_a: str, raw_b: str
) -> str:
    """Map long MVP blurbs to a short label for Excel commentary."""
    tk = _norm_task_kind(task_kind)
    p = ped.lower()
    if "isolating x" in p or "this equation is not equivalent" in p or "divided only the x-term" in p:
        return "equation mistake"
    if "multiplying the binomials" in p or "factored form should expand" in p:
        return "factoring mistake"
    if "when you divide a sum" in p or "simplified expression is not equal" in p:
        return "fraction mistake"
    if "squaring or expanding" in p or "expansion is not equivalent" in p:
        return "expansion mistake"
    if "combining x-terms" in p:
        return "like terms mistake"
    if "while rearranging" in p:
        return "rearranging mistake"
    if "same divisor must apply" in p or "divide to isolate" in p:
        return "equation mistake"
    if "moving a term across the equals" in p or "flip its sign" in p:
        return "equation mistake"
    if "change to the left side does not match" in p or "only one side was updated" in p:
        return "equation mistake"
    if "scaling both sides" in p:
        return "equation mistake"
    if "combining like terms changed the equation" in p:
        return "equation mistake"
    if "expansion should distribute" in p or "partial product" in p:
        return "distribution mistake"
    if "after expanding, combining" in p:
        return "combine like terms mistake"
    if "analysis note:" in p:
        return "algebra mistake"
    if "after this step, the value" in p:
        if tk == "combine_like_terms":
            return "combine like terms mistake"
        return "non-equivalent step"
    if "the step after" in p and "does not match" in p:
        return "algebra mistake"
    return "algebra mistake"


def mistake_short_tag(task_kind: Optional[str], mistake_step: Any, T: Any) -> str:
    """Single short tag for commentary; rich blurbs stay available for later demos."""
    tk = _norm_task_kind(task_kind)
    step_a = getattr(T, "step_a", None) or mistake_step
    step_b = getattr(T, "step_b", None) or mistake_step.next
    raw_a = step_a.raw_step if step_a else mistake_step.raw_step
    raw_b = step_b.raw_step if step_b else ""
    if T:
        ped = pedagogical_mistake_blurb(tk, mistake_step, T)
        if ped:
            return pedagogical_blurb_to_short_tag(tk, ped, raw_a, raw_b)
        desc = getattr(T, "desc_logic", None)
        if desc and desc not in _GENERIC_LOGIC_PHRASES:
            if "expression" in desc.lower():
                return "expression mistake"
            return "algebra mistake"
        op = getattr(T, "operation", None)
        if op is not None:
            ot = (getattr(op, "type", None) or "step").replace("_", " ")
            return f"{ot} mistake"
        tr = _get_transition(T)
        if isinstance(tr, EquationTransitionResult) and tr.operation_type:
            return f"{str(tr.operation_type).replace('_', ' ')} mistake"
        if isinstance(tr, ExpressionTransitionResult) and tr.operation_type:
            return f"{str(tr.operation_type).replace('_', ' ')} mistake"
    return _TASK_KIND_SHORT_TAG.get(tk, "algebra mistake")
