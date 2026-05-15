# CARGO_GG MistakeNarrative
"""Teacher-facing mistake lines from invalid step transitions.

Equation/expression tasks use :func:`invalid_operation_string` (``str(T.operation)`` only).

SOE tasks additionally use :func:`invalid_soe_operation_string`, which falls back to
Layer-1 ``transition_result`` and to ``SystemOfEquations`` track-assignment snapshots
when ``T.operation`` is missing.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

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


def invalid_operation_string(T: Any) -> Optional[str]:
    """``str(T.operation)`` when the analyzer marked this edge invalid; otherwise ``None``."""
    if T is None or getattr(T, "validity", None) is not False:
        return None
    op = getattr(T, "operation", None)
    if op is None:
        return None
    return str(op)


def invalid_soe_operation_string(
    T: Any,
    *,
    track_assignment_transition: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """
    SOE invalid-edge detail: :func:`invalid_operation_string` first, then
    ``transition_result`` fields, then track-assignment ``transition`` from
    :mod:`math_engine.SystemOfEquations`.
    """
    base = invalid_operation_string(T)
    if base:
        return base
    if T is None or getattr(T, "validity", None) is not False:
        return None
    tr = getattr(T, "transition_result", None)
    if tr:
        ot = getattr(tr, "operation_type", None)
        if ot:
            ov = getattr(tr, "operation_value_str", None)
            os_ = getattr(tr, "operation_side", None)
            bits = [f"type={ot}"]
            if ov:
                bits.append(f"value={ov}")
            if os_:
                bits.append(f"side={os_}")
            return "; ".join(bits)
        dl = getattr(tr, "desc_logic", None)
        if dl:
            return str(dl)
    if track_assignment_transition:
        ot = track_assignment_transition.get("operation_type")
        if ot:
            return f"track placement: {ot}"
        dl = track_assignment_transition.get("desc_logic")
        if dl:
            return f"track placement: {dl}"
    return None


def mistake_short_tag(task_kind: Optional[str], mistake_step: Any, T: Any) -> str:
    """Short tag: operation ``type`` when invalid + classified; else task-kind default."""
    tk = _norm_task_kind(task_kind)
    if T and getattr(T, "validity", None) is False:
        op = getattr(T, "operation", None)
        if op is not None:
            ot = (getattr(op, "type", None) or "step").replace("_", " ")
            return f"{ot} mistake"
    return _TASK_KIND_SHORT_TAG.get(tk, "algebra mistake")
