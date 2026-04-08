"""
Normalized Layer-1 payload for one expression transition.

This mirrors EquationTransitionResult but for expression workflows:
expr_before -> expr_after.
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


@dataclass
class ExpressionTransitionResult:
    equivalent: bool
    validity: Optional[bool]
    logical: Optional[bool]
    operation_type: Optional[str]
    operation_side: Optional[str]
    operation_value_str: Optional[str]
    vars_before: tuple
    vars_after: tuple
    num_terms_before: Optional[int]
    num_terms_after: Optional[int]
    desc_logic: Optional[str] = None
    error_message: Optional[str] = None

    @property
    def likely_expression_rewrite_issue(self) -> bool:
        if self.error_message:
            return True
        return self.validity is False and not self.equivalent

    def to_dict(self) -> Dict[str, Any]:
        return {
            "equivalent": self.equivalent,
            "validity": self.validity,
            "logical": self.logical,
            "operation": {
                "type": self.operation_type,
                "side": self.operation_side,
                "value": self.operation_value_str,
            }
            if self.operation_type is not None
            else None,
            "vars_before": list(self.vars_before),
            "vars_after": list(self.vars_after),
            "num_terms_before": self.num_terms_before,
            "num_terms_after": self.num_terms_after,
            "desc_logic": self.desc_logic,
            "likely_expression_rewrite_issue": self.likely_expression_rewrite_issue,
            "error_message": self.error_message,
        }

    @classmethod
    def from_expressions_and_state(cls, expr_a, expr_b, transformation, operation):
        equivalent = False
        try:
            equivalent = expr_a is not None and expr_b is not None and expr_a.is_equivalent_to(expr_b)
        except Exception:
            equivalent = False

        return cls(
            equivalent=equivalent,
            validity=transformation.validity if transformation is not None else None,
            logical=transformation.logical if transformation is not None else None,
            operation_type=operation.type if operation is not None else None,
            operation_side=operation.side if operation is not None else None,
            operation_value_str=_sympy_to_str(operation.value) if operation is not None else None,
            vars_before=tuple(sorted(str(v) for v in (expr_a.vars if expr_a else set()))),
            vars_after=tuple(sorted(str(v) for v in (expr_b.vars if expr_b else set()))),
            num_terms_before=expr_a.num_terms if expr_a is not None else None,
            num_terms_after=expr_b.num_terms if expr_b is not None else None,
            desc_logic=transformation.desc_logic if transformation is not None else None,
            error_message=None,
        )
