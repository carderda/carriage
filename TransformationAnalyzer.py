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

import Operation

# class TransformationAnalyzer:

class EquationTransformationAnalyzer:
# self.step_a, self.step_b both STUDENT_STEP objects
    def __init__(self, step_a, step_b):
        self.step_a = step_a
        self.step_b = step_b

        self.eq_a = step_a.equation
        # Equation object
        self.eq_b = step_b.equation
        # Equation object

        T, Operation = self.analyze(step_a, step_b)
        T.operation = Operation
        self.transformation = T 
        self.operation = Operation
        

        self.update()

#############################################################################################
#                                                                                     ANALYZE

    def analyze(self, step_a, step_b):

        eq_a = self.eq_a
        eq_b = self.eq_b
        T = Transformation.Transformation(step_a, step_b)
        operation = None

#############################################################################################
#                                                                   added / subtracted a term

        lhs_delta = eq_b.lhs - eq_a.lhs
        rhs_delta = eq_b.rhs - eq_a.rhs

        if simplify(lhs_delta - rhs_delta) == 0:
            operation = Operation("add_term", lhs_delta, "both_sides")

        elif rhs_delta == 0 and lhs_delta != 0:
            operation = Operation("add_term", lhs_delta, "lhs_only")
            
        elif lhs_delta == 0 and rhs_delta != 0:
            operation = Operation("add_term", rhs_delta, "rhs_only")

##############################################################################################
#                                                           multiplied / divided by a constant

        elif eq_a.lhs != 0 and eq_a.rhs != 0:
            lhs_times = simplify(eq_b.lhs/eq_a.lhs)
            rhs_times = simplify(eq_b.rhs/eq_a.rhs)

            if lhs_times == rhs_times:
                operation = Operation("multiply", lhs_times, "both_sides")

            elif rhs_times == 1 and lhs_times != 1:
                operation = Operation("multiply", lhs_times, "lhs_only")

            elif lhs_times == 1 and rhs_times != 1:
                operation = Operation("multiply", rhs_times, "rhs_only")


##############################################################################################
#                                                                              erroneous moves

        elif lhs_delta == -rhs_delta:
            operation = Operation("move_term", abs(lhs_delta), "across_equals_sign")
            # 2+3x=5 -> 2=3x+5

        elif lhs_delta == rhs_delta == 0:
            if eq_b.num_terms < eq_a.num_terms:
                operation = Operation("combined_like_terms", 0, "HELLO")
            else:
                raise ValueError("NO CHANGE BETWEEN STEPS\n")


        return T, operation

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
            return T
 
        # goal being to update
        # T.validity = ...
        # T.logical = ...
        # T.desc_logic = ...
            
        if eq_a.is_equivalent_to(eq_b):
            T.update_validity(True)
            T.update_logical(True)
            T.update_desc_logic(str(T.operation))

        else:
            T.update_validity(False)
            if T.operation:
                T.update_logical(True)
                T.update_desc_logic(str(T.operation))
            else:
                T.update_logical(False)
                T.update_desc_logic(None)
