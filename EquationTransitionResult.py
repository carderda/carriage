# CARGO_GG EquationTransitionResult

"""
Normalized output from an equation-to-equation transition (Layer 1).
Higher layers (e.g. SystemOfEquations) consume this instead of re-deriving
algebra facts from raw Equation objects.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


def _sympy_to_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    try:
        return str(value)
    except Exception:
        return None


def _solved_map(eq) -> Dict[str, bool]:
    if eq is None:
        return {}
    out = {}
    for var in eq.vars:
        try:
            out[str(var)] = bool(eq.determine_if_solved_for_variable(var))
        except Exception:
            out[str(var)] = False
    return out


@dataclass
class EquationTransitionResult:
    """Layer-1 snapshot: one Equation -> next Equation."""

    equivalent: bool
    validity: Optional[bool]
    logical: Optional[bool]
    operation_type: Optional[str]
    operation_side: Optional[str]
    operation_value_str: Optional[str]
    vars_before: tuple
    vars_after: tuple
    solved_for_before: Dict[str, bool]
    solved_for_after: Dict[str, bool]
    num_terms_before: Optional[int]
    num_terms_after: Optional[int]
    desc_logic: Optional[str] = None
    error_message: Optional[str] = None

    @property
    def likely_equation_rewrite_issue(self) -> bool:
        """Invalid step: not an equivalence-preserving transformation."""
        if self.error_message:
            return True
        return self.validity is False and not self.equivalent

    @property
    def operation_payload(self) -> Optional[Dict[str, Any]]:
        if self.operation_type is None:
            return None
        return {
            "type": self.operation_type,
            "side": self.operation_side,
            "value": self.operation_value_str,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "equivalent": self.equivalent,
            "validity": self.validity,
            "logical": self.logical,
            "operation": self.operation_payload,
            "vars_before": list(self.vars_before),
            "vars_after": list(self.vars_after),
            "solved_for_before": dict(self.solved_for_before),
            "solved_for_after": dict(self.solved_for_after),
            "num_terms_before": self.num_terms_before,
            "num_terms_after": self.num_terms_after,
            "desc_logic": self.desc_logic,
            "likely_equation_rewrite_issue": self.likely_equation_rewrite_issue,
            "error_message": self.error_message,
        }

    @classmethod
    def from_equations_and_state(cls, eq_a, eq_b, transformation, operation) -> EquationTransitionResult:
        equivalent = False
        try:
            equivalent = eq_a is not None and eq_b is not None and eq_a.is_equivalent_to(eq_b)
        except Exception:
            equivalent = False

        op_type = operation.type if operation is not None else None
        op_side = operation.side if operation is not None else None
        op_val = _sympy_to_str(operation.value) if operation is not None else None

        vars_before = tuple(sorted(str(v) for v in (eq_a.vars if eq_a else set())))
        vars_after = tuple(sorted(str(v) for v in (eq_b.vars if eq_b else set())))

        return cls(
            equivalent=equivalent,
            validity=transformation.validity if transformation is not None else None,
            logical=transformation.logical if transformation is not None else None,
            operation_type=op_type,
            operation_side=op_side,
            operation_value_str=op_val,
            vars_before=vars_before,
            vars_after=vars_after,
            solved_for_before=_solved_map(eq_a),
            solved_for_after=_solved_map(eq_b),
            num_terms_before=eq_a.num_terms if eq_a is not None else None,
            num_terms_after=eq_b.num_terms if eq_b is not None else None,
            desc_logic=transformation.desc_logic if transformation is not None else None,
            error_message=None,
        )

    @classmethod
    def equivalent_snapshot(cls, eq_a, eq_b) -> EquationTransitionResult:
        """Same solution set; skip full analyzer when equations are already equivalent."""
        return cls(
            equivalent=True,
            validity=True,
            logical=True,
            operation_type=None,
            operation_side=None,
            operation_value_str=None,
            vars_before=tuple(sorted(str(v) for v in (eq_a.vars if eq_a else set()))),
            vars_after=tuple(sorted(str(v) for v in (eq_b.vars if eq_b else set()))),
            solved_for_before=_solved_map(eq_a),
            solved_for_after=_solved_map(eq_b),
            num_terms_before=eq_a.num_terms if eq_a is not None else None,
            num_terms_after=eq_b.num_terms if eq_b is not None else None,
            desc_logic="equivalent equations",
            error_message=None,
        )

    @classmethod
    def missing_equation(cls) -> EquationTransitionResult:
        return cls(
            equivalent=False,
            validity=False,
            logical=False,
            operation_type=None,
            operation_side=None,
            operation_value_str=None,
            vars_before=(),
            vars_after=(),
            solved_for_before={},
            solved_for_after={},
            num_terms_before=None,
            num_terms_after=None,
            desc_logic="unsupported step form",
            error_message="missing equation",
        )

    @classmethod
    def from_parse_error(cls, eq_a, eq_b, message: str) -> EquationTransitionResult:
        return cls(
            equivalent=False,
            validity=False,
            logical=False,
            operation_type=None,
            operation_side=None,
            operation_value_str=None,
            vars_before=tuple(sorted(str(v) for v in (eq_a.vars if eq_a else set()))),
            vars_after=tuple(sorted(str(v) for v in (eq_b.vars if eq_b else set()))),
            solved_for_before=_solved_map(eq_a),
            solved_for_after=_solved_map(eq_b),
            num_terms_before=eq_a.num_terms if eq_a is not None else None,
            num_terms_after=eq_b.num_terms if eq_b is not None else None,
            desc_logic=None,
            error_message=message,
        )
