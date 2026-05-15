# CARGO_GG TransformationAnalyzer

"""
ROLE: Takes in StepA & StepB & creates Transformation & Operation.

      
ATTRIBUTES:
StepA | StepB | Transformation |Operation


METHODS:
analyze | update


NOT DIRECT ATTRIBUTES:


INVARIANTS:

"""

###############################################################################################

#                                                                               DATA STRUCTURES
# instance of TransformationAnalyzer class of the form:
#
#                          -
#       (StepA, StepB) -> (Transformation)
#
#       functional object mapping (StepA, StepB)
#      to (Transformation, Operation)
#
#       mapping bundle of two Steps (analysis)
#                          -
#       
#   self.step_a : Step object
#   self.step_b : Step object
#
#   self.transformation : Transformation object
#   self.operation : Operation object ||| operation = Operation(str, MathObject, str)
# 
# see Step.py for info on Step;
#     Transformation.py for info on Transformation;
#     Operation.py for info on Operation


#                                                                                ROLE IN SYSTEM
# create Transformation object & Operation object; then update
# T.validity | T. logical | T.desc_logic


#                                                                   TransformationAnalyzer OWNS
# class TransformationAnalyzer
#   
#       subclass TransformationAnalyzerEquations
#           attributes:
#               self.step_a | self.step_b (both Step objects)
#               self.eq_a | self.eq_b (both Equation MathObjects)
#               self.transformation | self.operation
#           methods:
#               analyze | update


#                                                           TransformationAnalyzer DOES NOT OWN
# 

#                                                               TransformationAnalyzer OWNED BY
# 

#                                                          TransformationAnalyzer GIVES INFO TO
# Operation

#                                                                                     FUNCTIONS
# 

#                                                                                        ERRORS
# raise ValueError if no change between steps

#                                                                              DATA FLOW IN/OUT
# in: StepA, StepB
#   * 
# out: Transformation Object, Operation Object
#   * 


#                                                                                   ASSUMPTIONS
# currently, only handles
# addition | subtraction | multiplication | division
#
# on "both", "lhs only", or "rhs only"
# 

###############################################################################################

from sympy import simplify, expand, factor, cancel
import re

import transformation_assessment.Transformation as Transformation

from assignment_taxonomy.Operation import Operation
from transformation_assessment.EquationTransitionResult import EquationTransitionResult
from transformation_assessment.ExpressionTransitionResult import ExpressionTransitionResult
import logging

logger = logging.getLogger(__name__)


class _EquationStepStub:
    """Minimal step for Transformation / analyzer when only Equation objects exist."""

    def __init__(self, equation):
        self.equation = equation
        self.expression = None
        self.raw_step = str(equation) if equation is not None else ""
        self.prev = None
        self.next = None
        self.transformation_to_next_step = None


class _ExpressionStepStub:
    """Minimal step for expression-only transition analysis."""

    def __init__(self, expression):
        self.equation = None
        self.expression = expression
        self.raw_step = str(expression) if expression is not None else ""
        self.prev = None
        self.next = None
        self.transformation_to_next_step = None


# class TransformationAnalyzer:

class EquationTransformationAnalyzer:
# self.step_a, self.step_b both STUDENT_STEP objects
    def __init__(self, step_a, step_b):
        self.step_a = step_a
        logger.debug("EquationTransformationAnalyzer init")
        self.step_b = step_b

        self.eq_a = step_a.equation
        # Equation object
        self.eq_b = step_b.equation
        # Equation object

        T, op = self.analyze(step_a, step_b)
        T.operation = op
        self.transformation = T 
        self.operation = op
        

        self.update()
        self.transition_result = EquationTransitionResult.from_equations_and_state(
            self.eq_a,
            self.eq_b,
            self.transformation,
            self.operation,
        )
        # Keep a direct pointer on the Transformation so higher layers that only
        # keep T (not analyzer instance) can still access normalized edge facts.
        self.transformation.transition_result = self.transition_result

#############################################################################################
#                                                                                     ANALYZE

    def analyze(self, step_a, step_b):

        eq_a = self.eq_a
        eq_b = self.eq_b
        T = Transformation.Transformation(step_a, step_b)
        op = None

#############################################################################################
#                                          expression-side rewrite inside equation transition

        side_op = self._detect_expression_side_operation(eq_a, eq_b)
        if side_op is not None:
            op = side_op
            return T, op

#############################################################################################
#                                                                   added / subtracted a term

        lhs_delta = eq_b.lhs - eq_a.lhs
        rhs_delta = eq_b.rhs - eq_a.rhs

        if simplify(lhs_delta - rhs_delta) == 0 and not (lhs_delta == 0 and rhs_delta == 0):
            op = Operation("add_term", lhs_delta, "both_sides")

        elif rhs_delta == 0 and lhs_delta != 0:
            op = Operation("add_term", lhs_delta, "lhs_only")
            
        elif lhs_delta == 0 and rhs_delta != 0:
            op = Operation("add_term", rhs_delta, "rhs_only")

        if op is None:
            imb = self._detect_imbalanced_additive_term(eq_a, eq_b)
            if imb is not None:
                op = imb

##############################################################################################
#                                                           multiplied / divided by a constant

        if op is None and eq_a.lhs != 0 and eq_a.rhs != 0:
            lhs_times = simplify(eq_b.lhs/eq_a.lhs)
            rhs_times = simplify(eq_b.rhs/eq_a.rhs)

            if lhs_times == rhs_times:
                divide_value = self._integer_divisor_from_scale(lhs_times)
                if divide_value is not None:
                    op = Operation("divide", divide_value, "both_sides")
                else:
                    op = Operation("multiply", lhs_times, "both_sides")

            elif rhs_times == 1 and lhs_times != 1:
                divide_value = self._integer_divisor_from_scale(lhs_times)
                if divide_value is not None:
                    op = Operation("divide", divide_value, "lhs_only")
                else:
                    op = Operation("multiply", lhs_times, "lhs_only")

            elif lhs_times == 1 and rhs_times != 1:
                divide_value = self._integer_divisor_from_scale(rhs_times)
                if divide_value is not None:
                    op = Operation("divide", divide_value, "rhs_only")
                else:
                    op = Operation("multiply", rhs_times, "rhs_only")


##############################################################################################
#                                                                              erroneous moves

        if op is None and lhs_delta == -rhs_delta:
            op = Operation("move_term_across_equals_sign", abs(lhs_delta), "across_equals_sign")
            # 2+3x=5 -> 2=3x+5

        if op is None and lhs_delta == rhs_delta == 0:
            if eq_b.num_terms < eq_a.num_terms:
                op = Operation("combined_like_terms", 0, "HELLO")
            else:
                raise ValueError("NO CHANGE BETWEEN STEPS\n")


        return T, op

    def _detect_imbalanced_additive_term(self, eq_a, eq_b):
        """
        HS isolate: student removes or adds a single additive term on one side but the
        other side does not match the balanced arithmetic (e.g. 3x+9=24 -> 3x=16:
        removing 9 from the LHS implies rhs should be 24-9=15, not 16).

        Uses ``Equation.terms_lhs`` / ``terms_rhs`` (SymPy ``as_ordered_terms`` on
        each side). Returns an Operation when exactly one listed term explains the
        change on that side and the opposite side is wrong; otherwise None.
        """
        if eq_a is None or eq_b is None:
            return None
        try:
            if eq_a.is_equivalent_to(eq_b):
                return None
        except Exception:
            return None

        def _same(a, b):
            try:
                return simplify(a - b) == 0
            except Exception:
                return False

        # LHS: removed t  =>  eq_b.lhs == eq_a.lhs - t  ; balanced rhs == eq_a.rhs - t
        for t in eq_a.terms_lhs:
            if t == 0:
                continue
            if _same(eq_b.lhs, eq_a.lhs - t):
                expected_rhs = simplify(eq_a.rhs - t)
                if not _same(eq_b.rhs, expected_rhs):
                    return Operation("subtract_term_mismatch", t, "imbalanced_both_sides")
            # LHS: added t  =>  eq_b.lhs == eq_a.lhs + t  ; balanced rhs == eq_a.rhs + t
            if _same(eq_b.lhs, eq_a.lhs + t):
                expected_rhs = simplify(eq_a.rhs + t)
                if not _same(eq_b.rhs, expected_rhs):
                    return Operation("add_term_mismatch", t, "imbalanced_both_sides")

        for t in eq_a.terms_rhs:
            if t == 0:
                continue
            if _same(eq_b.rhs, eq_a.rhs - t):
                expected_lhs = simplify(eq_a.lhs - t)
                if not _same(eq_b.lhs, expected_lhs):
                    return Operation("subtract_term_mismatch", t, "imbalanced_both_sides")
            if _same(eq_b.rhs, eq_a.rhs + t):
                expected_lhs = simplify(eq_a.lhs + t)
                if not _same(eq_b.lhs, expected_lhs):
                    return Operation("add_term_mismatch", t, "imbalanced_both_sides")

        return None

    def _integer_divisor_from_scale(self, scale):
        """
        If scale is exactly 1/n for positive integer n, return n (for divide op).
        Otherwise return None.
        """
        try:
            p, q = scale.as_numer_denom()
            if p == 1 and q.is_Integer and q > 1:
                return q
        except Exception:
            return None
        return None

    def _detect_expression_side_operation(self, eq_a, eq_b):
        if eq_a is None or eq_b is None:
            return None

        lhs_a, rhs_a = eq_a.side_expression_pair()
        lhs_b, rhs_b = eq_b.side_expression_pair()
        if None in (lhs_a, rhs_a, lhs_b, rhs_b):
            return None

        lhs_transition = analyze_expression_transition(lhs_a, lhs_b)
        rhs_transition = analyze_expression_transition(rhs_a, rhs_b)
        if lhs_transition is None or rhs_transition is None:
            return None

        # Use raw-side text delta rather than only canonical sympy equality.
        # This catches pedagogical rewrites like 5*x+2*x -> 7*x.
        lhs_changed = lhs_a.expression_str != lhs_b.expression_str
        rhs_changed = rhs_a.expression_str != rhs_b.expression_str
        if not lhs_changed and not rhs_changed:
            return None

        lhs_op = lhs_transition.operation_type
        rhs_op = rhs_transition.operation_type

        if lhs_changed and not rhs_changed and lhs_op:
            return Operation(lhs_op, 0, "lhs_only")
        if rhs_changed and not lhs_changed and rhs_op:
            return Operation(rhs_op, 0, "rhs_only")
        if lhs_changed and rhs_changed and lhs_op and rhs_op and lhs_op == rhs_op:
            return Operation(lhs_op, 0, "both_sides")
        return None

#############################################################################################
#                                                                                      UPDATE

    def update(self):
    # MOVE TO TRANSFORMATION
          
        eq_a = self.eq_a
        eq_b = self.eq_b
        T = self.transformation

        if eq_a is None or eq_b is None:
            T.update_validity(False)
            T.update_logical(False)
            T.update_desc_logic("unsupported step form")
            T.finalize_mistake()
            return

        # goal being to update
        # T.validity = ...
        # T.logical = ...
        # T.desc_logic = ...

        if eq_a.is_equivalent_to(eq_b):
            T.update_validity(True)
            T.update_logical(True)
            T.update_desc_logic(str(T.operation))
            return

        T.update_validity(False)
        if T.operation:
            T.update_logical(True)
            T.update_desc_logic(str(T.operation))
        else:
            T.update_logical(False)
            T.update_desc_logic(None)
        T.finalize_mistake()

class ExpressionTransformationAnalyzer:
    def _count_terms_in_parenthesized_factor(self, text):
        inner = text.strip()[1:-1].strip()
        if not inner:
            return 0
        # Rough term count by top-level + and -.
        count = 1
        for i, ch in enumerate(inner):
            if ch == "+":
                count += 1
            elif ch == "-" and i > 0:
                count += 1
        return count

    def _estimated_foil_term_count_from_raw(self, raw_expr):
        """
        Heuristic for patterns like (a+b)*(c+d):
        estimated expanded term count = terms(left factor) * terms(right factor).
        """
        m = re.match(r"^\s*(\([^\)]+\))\s*\*\s*(\([^\)]+\))\s*$", raw_expr)
        if not m:
            return None
        left = self._count_terms_in_parenthesized_factor(m.group(1))
        right = self._count_terms_in_parenthesized_factor(m.group(2))
        if left <= 0 or right <= 0:
            return None
        return left * right

    def __init__(self, step_a, step_b):
        self.step_a = step_a
        self.step_b = step_b
        self.expr_a = step_a.expression
        self.expr_b = step_b.expression

        T, op = self.analyze(step_a, step_b)
        T.operation = op
        self.transformation = T
        self.operation = op
        self.update()
        self.transition_result = ExpressionTransitionResult.from_expressions_and_state(
            self.expr_a,
            self.expr_b,
            self.transformation,
            self.operation,
        )
        self.transformation.transition_result = self.transition_result

#############################################################################################
#                                                                                     ANALYZE

    def analyze(self, step_a, step_b):
        expr_a = self.expr_a
        expr_b = self.expr_b
        T = Transformation.Transformation(step_a, step_b)
        op = None

        if expr_a is None or expr_b is None:
            return T, op

        expr_a_sym = expr_a.sympy_expression
        expr_b_sym = expr_b.sympy_expression
        expanded_a = expand(expr_a_sym)
        factored_a = factor(expr_a_sym)
        cancelled_a = cancel(expr_a_sym)
        equivalent = simplify(expr_a_sym - expr_b_sym) == 0
        raw_a = getattr(step_a, "raw_step", "")
        raw_b = getattr(step_b, "raw_step", "")
        den_a = expr_a_sym.as_numer_denom()[1]
        # den_a != 1 means expression A has a non-trivial denominator (a fraction).
        has_fraction_a = den_a != 1
        expanded_term_count = len(expanded_a.as_ordered_terms())
        foil_term_estimate = self._estimated_foil_term_count_from_raw(raw_a)
        raw_terms_a = expr_a.raw_top_level_term_count()
        raw_terms_b = expr_b.raw_top_level_term_count()

#############################################################################################
#                                                                      expanded / FOILed form

        if equivalent and has_fraction_a and simplify(cancelled_a - expr_b_sym) == 0:
            op = Operation("fraction_simplified", 0, "expression_only")

#############################################################################################
#                                                                      expanded / FOILed form

        elif equivalent and simplify(expanded_a - expr_b_sym) == 0 and "(" in raw_a and "(" not in raw_b:
            if foil_term_estimate is not None and raw_terms_b < foil_term_estimate:
                op = Operation("expanded_and_combined", 0, "expression_only")
            else:
                op = Operation("expanded", 0, "expression_only")

#############################################################################################
#                                                                             factored form

        elif equivalent and simplify(factored_a - expr_b_sym) == 0 and "(" in raw_b and "(" not in raw_a:
            op = Operation("factored", 0, "expression_only")

##############################################################################################
#                                                                       combined like terms

        elif equivalent:
            # parse_expr can auto-simplify terms, so include raw-text compression heuristic.
            if raw_terms_b < raw_terms_a or expr_b.num_terms < expr_a.num_terms or len(raw_b) < len(raw_a):
                op = Operation("combined_like_terms", 0, "expression_only")
            else:
                op = Operation("equivalent_rewrite", 0, "expression_only")

        return T, op

#############################################################################################
#                                                                                      UPDATE

    def update(self):
    # MOVE TO TRANSFORMATION

        T = self.transformation
        if self.expr_a is None or self.expr_b is None:
            T.update_validity(False)
            T.update_logical(False)
            T.update_desc_logic("unsupported expression step")
            T.finalize_mistake()
            return

        if self.expr_a.is_equivalent_to(self.expr_b):
            T.update_validity(True)
            T.update_logical(True)
            T.update_desc_logic(str(T.operation))
            return

        T.update_validity(False)
        if T.operation:
            T.update_logical(True)
            T.update_desc_logic(str(T.operation))
        else:
            T.update_logical(False)
            T.update_desc_logic("non-equivalent expression rewrite")
        T.finalize_mistake()


def analyze_equation_transition(eq_a, eq_b):
    """
    Layer-1 API: compare two Equation objects without requiring full Problem/Step wiring.

    How it works:
    1) Guard missing inputs -> `EquationTransitionResult.missing_equation()`.
    2) Cheap equivalence fast-path:
       if `eq_a.is_equivalent_to(eq_b)` is True, return
       `EquationTransitionResult.equivalent_snapshot(...)`.
    3) Otherwise build lightweight Step stubs and run the existing
       `EquationTransformationAnalyzer` pipeline (analyze + update).
    4) Return `analyzer.transition_result` (a normalized snapshot).
    5) If analyzer raises ValueError (e.g., "NO CHANGE BETWEEN STEPS"), return
       `EquationTransitionResult.from_parse_error(...)`.

    Why this function exists:
    - Composite analyzers (notably `SystemOfEquations`) need equation-edge facts
      but should not depend on full Step graph construction.
    - It centralizes equation-edge semantics in one place, so higher layers can
      focus on strategy attribution instead of re-deriving validity/equivalence.
    """
    if eq_a is None or eq_b is None:
        return EquationTransitionResult.missing_equation()

    try:
        if eq_a.is_equivalent_to(eq_b):
            return EquationTransitionResult.equivalent_snapshot(eq_a, eq_b)
    except Exception:
        pass

    stub_a = _EquationStepStub(eq_a)
    stub_b = _EquationStepStub(eq_b)
    try:
        analyzer = EquationTransformationAnalyzer(stub_a, stub_b)
        return analyzer.transition_result
    except ValueError as exc:
        return EquationTransitionResult.from_parse_error(eq_a, eq_b, str(exc).strip())


def analyze_expression_transition(expr_a, expr_b):
    """
    Layer-1 API for expression-only transitions.
    Returns ExpressionTransitionResult.
    """
    if expr_a is None or expr_b is None:
        return None

    stub_a = _ExpressionStepStub(expr_a)
    stub_b = _ExpressionStepStub(expr_b)
    analyzer = ExpressionTransformationAnalyzer(stub_a, stub_b)
    return analyzer.transition_result
