#CARGO_GG Equation

#!/Users/carsonderda/opt/anaconda3/bin/python

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
ROLE: Represents a mathematical equation parsed from trimmed LaTeX and exposes symbolic 
structure & algebraic properties (lhs, rhs, terms, variables, degree, equivalence).

ATTRIBUTES:
Intrinsic
    equation_str (LATEX)
    sympy_str (SYMPY)
    lhs | rhs
Derived
    terms_lhs | terms_rhs
    num_terms
    zero_form
    vars | var
    degree (either identifies pos integer or stores "not a polynomial")
    has_zero_solutions (bool)
    has_infinitely_many_solutions (bool)
    has_exactly_one_solution (bool)

METHODS:
    normalize_algebra  |  is_valid_equation |  determine_degree  |  
    has_zero_solutions | has_infinitely_many_solutions |
    is_equivalent_to  |  identify_variable_to_solve_for  | 
    solve_for_variable  |  is_solved_for_variable

NOT DIRECT ATTRIBUTES:

INVARIANTS:
    num_terms >= 2
    zero form : (lhs - rhs).expand
    degree >= 0

"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of Equation class of the form:
#       
#              -
#       Equation
#       (equation_str, sympy_str, lhs, rhs, terms_lhs, terms_rhs, num_terms,
#       zero_form, vars, var, degree)
#              -

#   self.equation_str: LATEX str
#
#   self.sympy_str: SYMPY str
#
#   self.lhs | self.rhs : sympy object
#
#   self.terms_lhs | self.terms_rhs : list of sympy objects
#
#   self.num_terms: int
#
#   self.zero_form: sympy object
#
#   vars: set of sympy objects
#  
#   var: sympy object
#
#   degree: int
#       either identifies pos integer or stores "not a polynomial"
#
#   self.has_zero_solutions: bool
#
#   self.has_infinitely_many_solutions: bool
#
#   self.has_exactly_one_solution: bool

#

#                                                                                   VISUAL
# Domain Primitive

#                                                                           ROLE IN SYSTEM
# take in equation_str & output an Equation domain object usable by Step & Transformation
# Analysis



# output: (equation_str, sympy_str, lhs, rhs, terms_lhs, terms_rhs, num_terms,
#       zero_form, vars, var, degree, has_zero_solutions, 
#       has_infinitely_many_solutions, has_exactly_one_solution)


#                                                                            Equation OWNS
# 


#                                                                    Equation DOES NOT OWN
# 

#                                                                        Equation OWNED BY
# Steps


#                                                                                FUNCTIONS
#

#                                                                                   ERRORS
# \consider edge cases\

# if a line raises an error message for any of the above, it may be because
# it's an operation (or may be genuine mistake);
# regardless, we will classify all these error message lines 
#       {
#   "NO VARIABLE\n", "NO EQUALS SIGN\n", "MULTIPLE EQUALS SIGNS\n",
#       } 
# as a discard case & not initialize them as a step. 


#                                                                         DATA FLOW IN/OUT
# in: equation_str (in trimmed LATEX)
#   
# out: Equation object


#                                                                              ASSUMPTIONS
# • equation_str well trimmed
# • correclty identified as equation, rather than expression
#       • consider Mathpix missing eqals sign
# 

#                                                                               INVARIANTS
# num_terms >= 2
# zero form : (lhs - rhs).expand
# degree >= 0

##########################################################################################

import re
import logging

from latex2sympy2 import latex2sympy

from sympy import Poly
from sympy import Eq
from sympy import Symbol
from sympy import solve
from sympy import simplify
from sympy import expand

from sympy.parsing.sympy_parser import parse_expr

logger = logging.getLogger(__name__)

##########################################################################################




class Equation:

    def __init__(self, equation_str, print_flag=False):
        self.equation_str = equation_str
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("Equation init: raw=%s", equation_str)

        self.sympy_str = self.normalize_algebra()
        # trimmed latex converted to sympy

        self.is_valid_equation(self.sympy_str)

        """
        self.sympy_equation = self.parse_to_sympy()
        print(self.sympy_equation)
        """

        left, right = self.sympy_str.split("=")

        lhs = parse_expr(left)
        rhs = parse_expr(right)

        self.sympy_equation = Eq(lhs, rhs)

        self.lhs = lhs
        self.rhs = rhs

        self.terms_lhs = self.lhs.as_ordered_terms()
        self.terms_rhs = self.rhs.as_ordered_terms()
        
        self.num_terms = len(self.terms_lhs) + len(self.terms_rhs)

        self.zero_form = (lhs - rhs).expand()
        self.vars = self.sympy_equation.free_symbols
        if not self.vars:
            raise ValueError("NO VARIABLE\n")
        self.var = self.identify_variable_to_solve_for()

        try:
            self.degree = self.determine_degree()
        except Exception:
            self.degree = "not a polynomial"
            logger.debug("degree error while classifying polynomial", exc_info=True)


        # hello; need to consider when to call has_zero_solutions & has_infinitely_many_solutions
        """
        self.has_zero_solutions = self.has_zero_solutions()
        self.has_infinitely_many_solutions = self.has_infinitely_many_solutions()
        """
        
        self.has_exactly_one_solution = (
            self.degree == 1
            and not self.has_zero_solutions()
            and not self.has_infinitely_many_solutions()
        )

        # if a line raises an error message for any of the above,
        # it may be because it's an operation (or may be genuine mistake);
        # regardless, we will classify all these error message lines as 
        # a discard case & not initialize them as a step

        # in fact, the ValueError("NO VARIALBE\n") alone should catch most operation steps

    # hello need to consider cases beyond 3x -> 3*x
    def normalize_algebra(self):
        """
        Convert an equation string into a sympy-parsable "left=right" string.
        Falls back to lightweight regex normalization when latex conversion fails.
        """
        expr = self.equation_str.strip()

        # Fallback path for already-near-sympy inputs (e.g., "3x+1=7")
        fallback_expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)

        if "=" not in expr:
            return fallback_expr

        left_raw, right_raw = expr.split("=", 1)
        try:
            left_sym = latex2sympy(left_raw)
            right_sym = latex2sympy(right_raw)
            return f"{left_sym}={right_sym}"
        except Exception:
            logger.debug("latex2sympy failed in normalize_algebra; using fallback", exc_info=True)
            left_fb = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', left_raw)
            right_fb = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', right_raw)
            return f"{left_fb}={right_fb}"

    def is_valid_equation(self, equation_text=None):
        equation_text = self.equation_str if equation_text is None else equation_text
        counter = 0
        for char in equation_text:
            if char == "=":
                counter += 1
        if counter == 0:
            raise ValueError("NO EQUALS SIGN\n")
        elif counter != 1:
            raise ValueError("MULTIPLE EQUALS SIGNS\n")

    def determine_degree(self):
        # doesn't work bc it doens't know what variable to check for
        poly = Poly(self.zero_form, self.var)
        return poly.degree()
    
    def has_infinitely_many_solutions(self):
    # returns True or False
        if self.zero_form == 0:
            return True
        else:
            return False
        
    def has_zero_solutions(self):
    # returns True or False
        if self.zero_form.is_constant() and self.zero_form != 0:
            return True
        else:
            return False

    
    def is_equivalent_to(self, other):
    # returns True or False
        if self.zero_form == 0:
            if other.zero_form == 0:
                return True
            elif other.zero_form != 0:
                return False
        return expand(self.zero_form / other.zero_form).is_constant()

    # idea: force student to write 'goal', as in "solve for x" or "convert to slope-intercept form"
    #     essentially just asking student to restate the problem which aligns with best practices
    # ^ could do this via cluster analysis
    # ^ going to implement via teacher rubric


    def identify_variable_to_solve_for(self):
    # returns variable, a symbol object
        if Symbol("x") in self.vars:
            return Symbol("x")
        # just code to return random variable
        return next(iter(self.vars))
        

    def solve_for_variable(self):
        return solve(self.sympy_equation, self.var)

    # compare:
    # set(solve(eq1, x)) == set(solve(eq2, x))

    # I_I_T_S_S_S_A needs updating!
    # two equations equivalent iff:
    #   simplify(expr1 - expr2) == 0

    # expr expected to be LATEX input

    """
    def is_in_the_same_solution_set_as(self, expr):
        canonical_form = self.convert_latex_to_canonical()
        expr_canonical = expr.convert_latex_to_canonical()
        if canonical_form == expr_canonical:
            print(f"both expressions in the equivalence class of {canonical_form}")
            return True
        else:
            print(f"not equivalent: {self.latex_output} in eq class of {canonical_form}, \
                  whereas {expr} in eq class of {expr_canonical}")
            return False
    """

    def is_solved_for_variable(self):
        # to check if last step is final solution, check
        # eq.lhs == x or
        # eq.rhs == x
        pass
        
    def __str__(self):
        return f"{self.equation_str}"

    def _debug(self, message):
        if self.print_flag:
            print(message)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)