# CARGO_GG MistakeNarrative
"""Teacher-facing mistake lines from invalid step transitions.

Primary lines use :func:`mistake_teacher_primary_tag` (machine ``task_kind`` →
teacher-readable phrase).
Optional second lines use :func:`invalid_operation_string` or SOE-specific detail.

``inferred_soe_commentary_supplement`` and ``inferred_system_mistake_edges`` are
**not** defined here: :class:`assignment_taxonomy.Problem.Problem` injects
callables implemented on ``Problem`` / :class:`assignment_taxonomy.system_of_equations.problem_soe_pipeline.ProblemSOEPipeline`
(diagnostics live on ``Problem.soe.diagnostics``)
so this module never imports ``Problem`` (avoids cycles).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Sequence

_TASK_KIND_TEACHER_READABLE = {
    "solve_system_of_equations": "SOE mistake",
    "solve_for_variable": "equation mistake",
    "simplify_expression": "simplify mistake",
    "combine_like_terms": "combine like terms mistake",
    "reduce_fraction": "fraction mistake",
    "factor_polynomial": "factoring mistake",
    "binomial_expansion": "expansion mistake",
}


def _norm_task_kind(task_kind: Optional[str]) -> str:
    return (task_kind or "").strip()


def mistake_teacher_primary_tag(
    problem_form: Optional[str], task_kind: Optional[str]
) -> str:
    """
    First-line ``… ; <tag>`` suffix: prefer explicit ``task_kind`` label, else ``problem_form``.
    """
    tk = _norm_task_kind(task_kind)
    if tk in _TASK_KIND_TEACHER_READABLE:
        return _TASK_KIND_TEACHER_READABLE[tk]
    pf = (problem_form or "").strip()
    if pf == "system":
        return "SOE mistake"
    if pf == "expression":
        return "expression mistake"
    if pf == "equation":
        return "equation mistake"
    return "unclassified mistake"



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


def _track_assignment_transition(
    system_trace: Dict[str, Any], step: Any
) -> Optional[Dict[str, Any]]:
    if getattr(step, "num", None) is None:
        return None
    assign = system_trace.get("track_assignment_by_step_num", {}).get(step.num)
    if assign:
        return assign.get("transition")
    return None


def teacher_mistake_commentary_fragments(
    *,
    problem_num: Optional[int],
    task_kind: str,
    problem_form: Optional[str],
    processed_mistakes: Sequence[Any],
    system_trace: Dict[str, Any],
    diagnostic_transition_display: Callable[[Any], str],
    inferred_system_mistake_edges: Optional[Callable[[], List[str]]] = None,
    inferred_soe_commentary_supplement: Optional[Callable[[str], Optional[str]]] = None,
) -> List[str]:
    """
    Teacher-facing commentary.
    """
    fragments: List[str] = []
    p = problem_num
    tag = mistake_teacher_primary_tag(problem_form, task_kind)

    for step in processed_mistakes:
        T = getattr(step, "transformation_to_next_step", None)
        nxt = step.next.raw_step if step.next else "<end>"
        if task_kind == "solve_system_of_equations":
            op = invalid_soe_operation_string(
                T,
                track_assignment_transition=_track_assignment_transition(
                    system_trace, step
                ),
            )
            if not op:
                disp = diagnostic_transition_display(step)
                edge = f"{step.raw_step} -> {nxt}"
                if disp and disp.strip() != edge.strip():
                    op = disp
        else:
            op = invalid_operation_string(T)
        line = (
            f"mistake Prob{p} \nStep{step.num}: {step.raw_step} -> {nxt} ; {tag}"
        )
        if op:
            line = f"{line}\n{op}"
        fragments.append(line)

    if (
        not fragments
        and problem_form == "system"
        and inferred_system_mistake_edges is not None
        and inferred_soe_commentary_supplement is not None
    ):
        inferred = inferred_system_mistake_edges()
        if inferred:
            for edge in inferred:
                line = f"P{p}: {edge} ; SOE mistake"
                extra = inferred_soe_commentary_supplement(edge)
                if extra:
                    line = f"{line}\n{extra}"
                fragments.append(line)

    return fragments


def excel_commentary_fragments(
    *,
    problem_num: Optional[int],
    task_kind: str,
    problem_form: Optional[str],
    processed_mistakes: Sequence[Any],
    system_trace: Dict[str, Any],
    diagnostic_transition_display: Callable[[Any], str],
    inferred_system_mistake_edges: Callable[[], List[str]],
    inferred_soe_commentary_supplement: Callable[[str], Optional[str]],
) -> List[str]:
    """
    Same strings as :func:`teacher_mistake_commentary_fragments` when given the same
    inputs (Excel pulls commentary from the problem layer; reporting stays separate).
    """
    return teacher_mistake_commentary_fragments(
        problem_num=problem_num,
        task_kind=task_kind,
        problem_form=problem_form,
        processed_mistakes=processed_mistakes,
        system_trace=system_trace,
        diagnostic_transition_display=diagnostic_transition_display,
        inferred_system_mistake_edges=inferred_system_mistake_edges,
        inferred_soe_commentary_supplement=inferred_soe_commentary_supplement,
    )
