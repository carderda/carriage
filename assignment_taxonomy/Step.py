# CARGO_GG                                                                     Step

"""
ROLE: Parses step_text, a line of trimmed latex code.

ATTRIBUTES:
• raw_step (trimmed_latex_step)
• equation (Equation object) 
    * (needs to be expanded to some kind of "type, form" thing)
• prev (previous Step)
• next (next Step)
• transformation_to_next_step (Transformation Object)

NOT DIRECT ATTRIBUTES:


INVARIANTS:
"""

###################################################################################

#                                                                   DATA STRUCTURES
# instance of Step class of the form:
#
#                   -
#             Step stores...
#               • raw_step
#               • equation
#               • pointers to PrevStep, NextStep
#               • transformation_to_next_step
#                   -
#       
#   self.raw_step = str in problem_work
#   
#   self.equation = Equation(Step)
#       Equation object (or None); later will be updated to self.type, self.form to include Expressions
#
#   self.expression = Expression(Step)
#       Expression object (or None)
#
#   self.prev = PrevStep
#       * FirstStep.prev = None
#
#   self.next = NextStep
#       * LastStep.next = None
#
#   self.transformation_to_next_step = Transformation(Step, NextStep)
# 
# see Equation.py for info on Equation Attributes,
#     Expression.py for info on Expression Attributes,
#     Transformation.py for info on Transformation


#                                                                             VISUAL
# Step
#   |_ Equation | Expression
#   |_ Transformation
#               |_ Operation

#                                                                     ROLE IN SYSTEM
# take in raw_step: "l1"
# output: Step (now modeled mathematically)


#                                                                          Step OWNS
# Equation
# Expression
# Transformation


#                                                                  Step DOES NOT OWN
# Transformation owns Operation


#                                                                         FUNCTIONS
# 

#                                                                            ERRORS
# UNSUPPORTED FORM ERROR when step cannot be parsed as:
#   • equation
#   • expression
#
# UNSUPPORTED TYPE ERROR when classify_transformation() cannot identify type;
# equation or expression not of a supported type.
#
# TRANSFORMATION CLASSIFICATION ERROR when analyzer cannot classify transformation

# supported types: linear | polynomial | rational | composition of functions | etc

#                                                                  DATA FLOW IN/OUT
# in: step_work (one latex line of one problem)
#   * 
# out: Step object
#   * each step object contains MathObject (equation or expression)
#   * each step object has Transformation attribute


#                                                                       ASSUMPTIONS
# • Step assumes trimmed_latex_step is a latex string
# 

#                                                                         INVARIANT
# if Step is LastStep in its Problem, Step.transformation_to_next_step = None

###################################################################################


# Step contains MathObject (Equation or Expression)

# MathObject
#   form: equation | expression
#   type: linear | polynomial | rational | composition of functions | etc

# then, TransformationAnalyzer
#   dispatches by form
#       then applies rules by type

###################################################################################


from math_engine.Equation import Equation
from math_engine.Expression import Expression

import transformation_assessment.Transformation as Transformation

import re
import logging

logger = logging.getLogger(__name__)

#################################################################################

class Step: 
    def __init__(
        self,
        trimmed_latex_step,
        prev=None,
        next=None,
        transformation_to_next_step=None,
        prefer_form=None,
        print_flag=False,
    ):
        self.print_flag = print_flag
        self._configure_logger()
        self.raw_step = trimmed_latex_step
        logger.debug("Step init: raw_step=%s prefer_form=%s", trimmed_latex_step, prefer_form)

        self.equation = None
        self.expression = None
        # In expression mode, avoid equation-first misrouting.
        if prefer_form != "expression":
            try:
                self.equation = Equation(self.raw_step, print_flag=self.print_flag)
            except Exception:
                self.equation = None

        if prefer_form != "equation":
            try:
                self.expression = Expression(self.raw_step, print_flag=self.print_flag)
            except Exception:
                self.expression = None

        self.prev = prev
        self.next = next
        self.transformation_to_next_step = transformation_to_next_step

    def get_step(self):
        return self.raw_step
    
    def get_prev(self):
        return self.prev
    
    def update_prev(self, new_prev):
        self.prev = new_prev

    def get_next(self):
        return self.next
    
    def update_next(self, new_next):
        self.next = new_next

    def update_transformation_to_next_step(self, T):
        self.transformation_to_next_step = T

    def is_equivalent_to(self, other):
    # calls method from appropriate class
        pass

    def __str__(self):
        prev = self.prev.raw_step if self.prev else None
        next = self.next.raw_step if self.next else None

        if self.transformation_to_next_step:
            T = self.transformation_to_next_step
            t_summary = f"[{'VALID' if T.validity else 'INVALID'}]"
        else:
            t_summary = None

        return f"\nNode:(step: {self.raw_step}, prev: {prev}, next: {next}, T: {t_summary})"

    @property
    def math_object(self):
        return self.equation or self.expression

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)
