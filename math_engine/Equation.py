#CARGO_GG Equation

#!/Users/carsonderda/opt/anaconda3/bin/python

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
ROLE: Represents one equation parsed from a trimmed string: normalize implicit multiplication,
split on '=', build SymPy lhs/rhs and Eq, then expose symbolic structure for Step / analysis.

ATTRIBUTES:
Intrinsic
    print_flag
    equation_str (LATEX)
    equation_sympy_str (SYMPY)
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
    determine_has_zero_solutions | determine_has_infinitely_many_solutions |
    is_equivalent_to  |  identify_variable_to_solve_for  | 
    solve_for_variable  |  determine_is_solved_for_variable

NOT DIRECT ATTRIBUTES:

INVARIANTS:
    num_terms >= 2
    zero form == (lhs - rhs).expand
    single "=" in equation_str after validation
    degree >= 0

"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of Equation class of the form:
#       
#              -
#       Equation
#       (equation_str, equation_sympy_str, lhs, rhs, terms_lhs, terms_rhs, num_terms,
#       zero_form, vars, var, degree, has_zero_solutions, 
#       has_infinitely_many_solutions, has_exactly_one_solution)
#              -

#   self.equation_str: LATEX str
#
#   self.equation_sympy_str: SYMPY str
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

#                                                                                   VISUAL
# Domain Primitive

#                                                                           ROLE IN SYSTEM
# take in equation_str & output an Equation domain object usable by Step & Transformation
# Analysis



# output: (equation_str, equation_sympy_str, lhs, rhs, terms_lhs, terms_rhs, num_terms,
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
# • correctly identified as equation, rather than expression
#       • consider Mathpix missing eqals sign
# 

#                                                                               INVARIANTS
# num_terms >= 2
# zero form == (lhs - rhs).expand
# single "=" in equation_str after validation
# degree >= 0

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
from math_engine.Expression import Expression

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
        self.left_sympy_str = left
        self.right_sympy_str = right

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

        # Embedded Expression helpers for each side.
        # This lets equation analyzers reuse expression-level transition logic
        # (e.g., combined like terms on lhs/rhs) without duplicating rules.
        try:
            self.lhs_expression = Expression(self.left_sympy_str, print_flag=self.print_flag)
        except Exception:
            self.lhs_expression = None
        try:
            self.rhs_expression = Expression(self.right_sympy_str, print_flag=self.print_flag)
        except Exception:
            self.rhs_expression = None

        try:
            self.degree = self.determine_degree()
        except Exception as e:
            self.degree = "not a polynomial"
            # uncomment to debug: print(f"degree error: {e})


        # hello; need to consider when to call determine_has_zero_solutions & determine_has_infinitely_many_solutions
        
        self.has_zero_solutions = self.determine_has_zero_solutions()
        self.has_infinitely_many_solutions = self.determine_has_infinitely_many_solutions()
        
        
        if self.degree == 1:
            if not self.has_zero_solutions and not self.has_infinitely_many_solutions:
                self.has_exactly_one_solution = True
            else:
                self.has_exactly_one_solution = False

        self.is_solved_for_variable = self.determine_if_solved_for_variable(self.var)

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

    def is_polynomial(self):
        """
        returns True iff zero_form is a polynomial in the equation variables
        """
        try:
            vars_sorted = sorted(self.vars, key=lambda s: str(s))
            if not vars_sorted:
                return False
            Poly(self.zero_form, *vars_sorted)
            return True
        except Exception:
            return False
    
    def determine_has_infinitely_many_solutions(self):
    # returns True or False
        if self.zero_form == 0:
            return True
        else:
            return False
        
    def determine_has_zero_solutions(self):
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
        if other.zero_form == 0:
            return False

        # Strong direct checks first.
        if simplify(self.zero_form - other.zero_form) == 0:
            return True
        if simplify(self.zero_form + other.zero_form) == 0:
            return True

        # Ratio check can be undecidable; only trust explicit True.
        try:
            ratio = simplify(self.zero_form / other.zero_form)
            if ratio.is_constant() is True:
                return True
        except Exception:
            pass

        # Fallback: compare solution sets for a shared variable.
        try:
            if self.var in other.vars:
                var = self.var
            elif other.var in self.vars:
                var = other.var
            else:
                common = self.vars.intersection(other.vars)
                if not common:
                    return False
                var = next(iter(common))

            sols_a = set(solve(self.sympy_equation, var))
            sols_b = set(solve(other.sympy_equation, var))
            return sols_a == sols_b
        except Exception:
            return False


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

    def side_expression_pair(self):
        """
        Return (lhs_expression, rhs_expression) helper objects.
        Either side can be None if expression parsing fails.
        """
        return self.lhs_expression, self.rhs_expression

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

    def determine_if_solved_for_variable(self, var):
        # to check if last step is final solution, check
        # eq.lhs == x or
        # eq.rhs == x
        return (self.lhs == var and var not in self.rhs.free_symbols) or\
               (self.rhs == var and var not in self.lhs.free_symbols)

    def determine_if_solved_for_term(self, term):
        """
        True iff this equation isolates the provided term on exactly one side.

        Examples:
            2*x = 8 - 4*y       -> solved for term 2*x (True)
            x = 5               -> solved for term x (True)
            4*x + 8*y = 16      -> solved for term 4*x (False)
            2*x = 8 - 4*y + x   -> solved for term 2x (False)
        """
        if term is None:
            return False

        try:
            term_expr = self._coerce_term_to_sympy(term)
        except Exception:
            return False

        # We only treat algebraic terms with at least one symbol as "solvable terms".
        # Constants are not useful for substitution detection in system workflows.
        if not getattr(term_expr, "free_symbols", set()):
            return False

        try:
            lhs_is_term = simplify(self.lhs - term_expr) == 0
            rhs_is_term = simplify(self.rhs - term_expr) == 0
        except Exception:
            return False

        # Solved-for-term means:
        # 1) one full side is exactly the target term (e.g. 2*x),
        # 2) the opposite side has no term containing that term's variable.
        if lhs_is_term and not rhs_is_term:
            return not self._side_terms_contain_any_symbols(self.terms_rhs, term_expr.free_symbols)
        if rhs_is_term and not lhs_is_term:
            return not self._side_terms_contain_any_symbols(self.terms_lhs, term_expr.free_symbols)
        return False

    def _coerce_term_to_sympy(self, term):
        if hasattr(term, "free_symbols"):
            return term
        text = str(term).strip()
        if not text:
            raise ValueError("empty term")
        text = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', text)
        return parse_expr(text)

    def _side_terms_contain_any_symbols(self, side_terms, symbols):
        for candidate in side_terms:
            if not candidate.free_symbols.isdisjoint(symbols):
                return True
        return False
        
    def __str__(self):
        return f"{self.equation_str}"
    
    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)