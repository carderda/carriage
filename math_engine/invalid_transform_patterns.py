"""
Registered unary invalid-but-structured equation edits.

Used when valid equivalence-based attribution fails (e.g. SOE track assignment).
Patterns return a numeric score > 0 when the tail→next pair matches; 0 means no match.

Ambiguity: callers must require a unique highest score among competing sources.
"""

from __future__ import annotations

from typing import Optional, Tuple

from sympy import simplify

def _affine_xy_rhs_triple(eq):
    """
    For a linear equation in exactly two symbols, return (a, b, c) with
    lhs − rhs = a*x + b*y − c in expanded form (same variable order each call).
    """
    vars_ = sorted(eq.vars, key=str)
    if len(vars_) != 2:
        return None
    sym_a, sym_b = vars_[0], vars_[1]
    try:
        z = simplify(eq.lhs - eq.rhs).expand()
        ca = z.coeff(sym_a)
        cb = z.coeff(sym_b)
        rem = simplify(z - ca * sym_a - cb * sym_b)
        if getattr(rem, "free_symbols", set()):
            return None
        c_rhs = simplify(-rem)
        return (simplify(ca), simplify(cb), simplify(c_rhs))
    except Exception:
        return None


class SameDeltaToCoeffs:
    """
    Invalid move: add (or subtract) the same constant from each coefficient.

    Example: x+3y=23 -> 2x+4y=24 has deltas (1,1,1).
    """

    pattern_id = "same_delta_linear_coeffs_and_rhs"
    label = "same constant added to each coefficient and RHS (invalid)"

    def match_unary(self, tail_eq, next_eq) -> float:
        t = _affine_xy_rhs_triple(tail_eq)
        n = _affine_xy_rhs_triple(next_eq)
        if t is None or n is None:
            return 0.0
        da = simplify(n[0] - t[0])
        db = simplify(n[1] - t[1])
        dc = simplify(n[2] - t[2])
        if da == 0:
            return 0.0
        if simplify(da - db) != 0:
            return 0.0
        if simplify(da - dc) != 0:
            return 0.0
        # Strength: encode magnitude so trivial float noise doesn't dominate ordering.
        try:
            mag = float(abs(da.evalf()))
        except Exception:
            mag = 1.0
        return 100.0 + min(mag, 50.0)


UNARY_INVALID_TRANSFORM_PATTERNS = [
    SameDeltaToCoeffs(),
]


def best_unary_invalid_pattern_match(tail_eq, next_eq) -> Tuple[float, Optional[str], Optional[str]]:
    """
    Best score over all registered unary patterns.
    Returns (score, pattern_id or None, pattern_label or None).
    """
    best = 0.0
    best_id = None
    best_label = None
    for pat in UNARY_INVALID_TRANSFORM_PATTERNS:
        try:
            s = float(pat.match_unary(tail_eq, next_eq))
        except Exception:
            s = 0.0
        if s > best:
            best = s
            best_id = pat.pattern_id
            best_label = pat.label
    return best, best_id, best_label
