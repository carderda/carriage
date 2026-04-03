#CARGO_GG Equation

#!/Users/carsonderda/opt/anaconda3/bin/python

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
ROLE: Represents one equation parsed from a trimmed string: normalize implicit multiplication,
split on '=', build SymPy lhs/rhs and Eq, then expose symbolic structure for Step / analysis.

ATTRIBUTES (as implemented in __init__):
    print_flag : bool
    equation_str : str          # original trimmed input
    equation_sympy_str : str    # after normalize_algebra() (implicit * inserted; still "lhs=rhs")
    sympy_equation : Eq         # SymPy Eq(lhs, rhs)
    lhs, rhs : Expr
    terms_lhs, terms_rhs : list # as_ordered_terms() on each side
    num_terms : int             # len(terms_lhs) + len(terms_rhs)
    zero_form : Expr            # (lhs - rhs).expand()
    vars : set                  # sympy_equation.free_symbols (non-empty or __init__ raises)
    var : Symbol                # variable chosen by identify_variable_to_solve_for()
    degree : int | str          # Poly(zero_form, var).degree() or "not a polynomial"
    has_exactly_one_solution : bool   # only set when degree == 1; see note below

METHODS (callers invoke these; they are not mirrored as same-named instance attributes):
    normalize_algebra | is_valid_equation | determine_degree
    has_zero_solutions | has_infinitely_many_solutions   # booleans from zero_form
    is_equivalent_to | identify_variable_to_solve_for | solve_for_variable | is_solved_for_variable

NOT YET ATTRIBUTES (listed in older commentary; compute via methods if needed):
    has_zero_solutions, has_infinitely_many_solutions as cached self.* flags — optional optimization

NOTE: If degree != 1, has_exactly_one_solution is never assigned in current code; treat as a gap or
initialize defaults in __init__.

INVARIANTS (intended):
    single '=' in equation_str after validation
    zero_form == (lhs - rhs).expand()
    vars non-empty for a valid Equation used as a step (raises NO VARIABLE otherwise)
"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of Equation class (core fields after __init__):
#
#   print_flag
#   equation_str, equation_sympy_str
#   sympy_equation, lhs, rhs
#   terms_lhs, terms_rhs, num_terms
#   zero_form, vars, var
#   degree
#   has_exactly_one_solution   (only when degree == 1 in current code)
#
#   Predicate logic is on methods has_zero_solutions() and has_infinitely_many_solutions(),
#   not stored as self.has_zero_solutions unless you add that assignment.

#                                                                                   VISUAL
# Domain Primitive

#                                                                           ROLE IN SYSTEM
# take in equation_str & output an Equation domain object usable by Step & Transformation
# Analysis



# output: Equation with sympy_equation, lhs, rhs, terms_*, zero_form, vars, var, degree,
#         and optionally has_exactly_one_solution for linear case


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
# • correctly identified as equation, rather than expression
#       • consider Mathpix missing eqals sign
# 

#                                                                               INVARIANTS
# single '=', vars non-empty for step-worthy equations
# zero_form == (lhs - rhs).expand
# degree is int or "not a polynomial"

##########################################################################################

import re
import string

from latex2sympy2 import latex2sympy

from sympy import Poly
from sympy import Eq
from sympy import Symbol
from sympy import solve
from sympy import simplify
from sympy import expand

from sympy.parsing.sympy_parser import parse_expr

from datetime import datetime

import logging
logger = logging.getLogger(__name__)

##########################################################################################

class Equation:

    def __init__(self, equation_str, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()

        self.equation_str = equation_str.strip()

        logger.debug("Equation init: raw=%s", equation_str)

        self.equation_sympy_str = self.normalize_algebra()
        # trimmed latex converted to sympy

        self.is_valid_equation()

        """
        self.sympy_equation = self.parse_to_sympy()
        print(self.sympy_equation)
        """

        left, right = self.equation_sympy_str.split("=")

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
        logger.debug("vars: %s", self.vars)
        if not self.vars:
            raise ValueError("NO VARIABLE\n")
        self.var = self.identify_variable_to_solve_for()
        logger.debug("solve var: %s (%s)", self.var, type(self.var).__name__)

        try:
            self.degree = self.determine_degree()
        except Exception as e:
            self.degree = "not a polynomial"
            # uncomment to debug: print(f"degree error: {e})


        # hello; need to consider when to call has_zero_solutions & has_infinitely_many_solutions
        """
        self.has_zero_solutions = self.has_zero_solutions()
        self.has_infinitely_many_solutions = self.has_infinitely_many_solutions()
        """
        
        if self.degree == 1:
            if not self.has_zero_solutions() and not self.has_infinitely_many_solutions():
                self.has_exactly_one_solution = True
            else:
                self.has_exactly_one_solution = False

        # if a line raises an error message for any of the above,
        # it may be because it's an operation (or may be genuine mistake);
        # regardless, we will classify all these error message lines as 
        # a discard case & not initialize them as a step

        # in fact, the ValueError("NO VARIALBE\n") alone should catch most operation steps

    # hello need to consider cases beyond 3x -> 3*x
    def normalize_algebra(self):
        # trimmed latex to sympy
        # 3x -> 3*x
        expr = self.equation_str
        expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
        return expr

    def is_valid_equation(self):
        counter = 0
        for char in self.equation_str:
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
    
    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)