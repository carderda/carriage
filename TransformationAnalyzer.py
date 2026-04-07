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

from sympy import simplify

import Transformation

from Operation import Operation
from EquationTransitionResult import EquationTransitionResult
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

#############################################################################################
#                                                                                     ANALYZE

    def analyze(self, step_a, step_b):

        eq_a = self.eq_a
        eq_b = self.eq_b
        T = Transformation.Transformation(step_a, step_b)
        op = None

#############################################################################################
#                                                                   added / subtracted a term

        lhs_delta = eq_b.lhs - eq_a.lhs
        rhs_delta = eq_b.rhs - eq_a.rhs

        if simplify(lhs_delta - rhs_delta) == 0:
            op = Operation("add_term", lhs_delta, "both_sides")

        elif rhs_delta == 0 and lhs_delta != 0:
            op = Operation("add_term", lhs_delta, "lhs_only")
            
        elif lhs_delta == 0 and rhs_delta != 0:
            op = Operation("add_term", rhs_delta, "rhs_only")

##############################################################################################
#                                                           multiplied / divided by a constant

        elif eq_a.lhs != 0 and eq_a.rhs != 0:
            lhs_times = simplify(eq_b.lhs/eq_a.lhs)
            rhs_times = simplify(eq_b.rhs/eq_a.rhs)

            if lhs_times == rhs_times:
                op = Operation("multiply", lhs_times, "both_sides")

            elif rhs_times == 1 and lhs_times != 1:
                op = Operation("multiply", lhs_times, "lhs_only")

            elif lhs_times == 1 and rhs_times != 1:
                op = Operation("multiply", rhs_times, "rhs_only")


##############################################################################################
#                                                                              erroneous moves

        elif lhs_delta == -rhs_delta:
            op = Operation("move_term", abs(lhs_delta), "across_equals_sign")
            # 2+3x=5 -> 2=3x+5

        elif lhs_delta == rhs_delta == 0:
            if eq_b.num_terms < eq_a.num_terms:
                op = Operation("combined_like_terms", 0, "HELLO")
            else:
                raise ValueError("NO CHANGE BETWEEN STEPS\n")


        return T, op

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
    def __init__(self, step_a, step_b):
        self.step_a = step_a
        self.step_b = step_b
        self.expr_a = step_a.expression
        self.expr_b = step_b.expression

        T = Transformation.Transformation(step_a, step_b)
        T.operation = None
        self.transformation = T
        self.update()

    def update(self):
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
            T.update_desc_logic("equivalent expression rewrite")
            return

        T.update_validity(False)
        T.update_logical(False)
        T.update_desc_logic("non-equivalent expression rewrite")
        T.finalize_mistake()


def analyze_equation_transition(eq_a, eq_b):
    """
    Layer-1 API: compare two Equation domain objects without full Step parsing.

    Use this from SystemOfEquations or any composite task so equation-level
    facts stay in one place.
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
