# CARGO_GG                                                       Expression

"""
ROLE: Represents one expression parsed from a trimmed string: normalize implicit multiplication,
build a SymPy expression object, then expose symbolic structure for Step / analysis.

ATTRIBUTES:
Intrinsic
    print_flag
    expression_str (LATEX)
    temp_str (SYMPY)
    sympy_expression (sympy Math object)
Derived
    terms
    num_terms
    vars
    is_arithmetic_problem (bool)
    degree (either identifies pos integer or stores "not a polynomial")
    is_simplest_form (bool)

METHODS:
    normalize_algebra  |  is_valid_expression  |  determine_degree  |
    is_equivalent_to  |  determine_is_simplest_form

NOT DIRECT ATTRIBUTES:

INVARIANTS:
    num_terms >= 1
    no "=" present in expression_str after validation
    degree >= 0 (when applicable)

"""


##########################################################################################
#                                                                         DATA STRUCTURES
# instance of Expression class of the form:
#
#              -
#       Expression
#       (expression_str, temp_str, sympy_expression, terms, num_terms,
#       vars, is_arithmetic_problem, degree, is_simplest_form)
#              -

#   self.expression_str: LATEX str
#
#   self.temp_str: SYMPY str
#
#   self.sympy_expression: sympy object
#
#   self.terms: list of sympy objects
#
#   self.num_terms: int
#
#   self.vars: set of sympy objects
#
#   self.is_arithmetic_problem: bool
#
#   self.degree: int
#       either identifies pos integer or stores "not a polynomial"
#
#   self.is_simplest_form: bool

#                                                                                 VISUAL
# Domain Primitive

#                                                                         ROLE IN SYSTEM
# take in expression_str & output an Expression domain object usable by Step & routing;
# simpler than Equation — no lhs/rhs split, no solution-set logic

#  output: (expression_str, temp_str, sympy_expression, terms, num_terms,
#       vars, is_arithmetic_problem, degree, is_simplest_form)


#                                                                          Expression OWNS
#


#                                                                  Expression DOES NOT OWN
#

#                                                                      Expression OWNED BY
# Steps


#                                                                              FUNCTIONS
#

#                                                                                 ERRORS
# \consider edge cases\

# if a line raises an error message for any of the above, it may be because
# it's an operation (or may be genuine mistake);
# regardless, we will classify all these error message lines
#       {
#   "EXPRESSION CONTAINS EQUALS SIGN\n",
#       }
# as a discard case & not initialize them as a step.


#                                                                       DATA FLOW IN/OUT
# in: expression_str (in trimmed LATEX)
#
# out: Expression object


#                                                                            ASSUMPTIONS
# • expression_str well trimmed
# • correctly identified as expression, rather than equation
#       • consider Mathpix missing equals sign causing false expression classification
#


#                                                                             INVARIANTS
# num_terms >= 1
# no "=" present in expression_str after validation
# degree >= 0 (when applicable)

##########################################################################################

import re
import string

from latex2sympy2 import latex2sympy

from sympy import Poly
from sympy import Eq
from sympy import Symbol
from sympy import simplify
from sympy import expand

from sympy.parsing.sympy_parser import parse_expr

from sympy.parsing.sympy_parser import parse_expr

import logging
logger = logging.getLogger(__name__)


class Expression:
    """
    minimal expression primitive used for expression-step routing
    """

    def __init__(self, expression_str, print_flag=False):
        self.print_flag = print_flag

        self._configure_logger()

        self.expression_str = expression_str.strip()
        self.temp_str = self.normalize_algebra()

        # unlike Equation, don't need to do 
        # equation_str (LATEX) -> equation_sympy_str (SYMPY) -> sympy_equation (Math object);
        # because there's not a lhs & rhs; simply
        # expression_str (LATEX) -> sympy_expression (Math object)

        self.sympy_expression = parse_expr(self.temp_str)

        logger.debug("Expression init: raw=%s", expression_str)

        self.terms = self.sympy_expression.as_ordered_terms()

        self.num_terms = len(self.terms)
        self.vars = self.sympy_expression.free_symbols

        if not self.vars:
            self.is_arithmetic_problem = True
        else:
            self.is_arithmetic_problem = False
            try:
                self.degree = self.determine_degree()
            except Exception as e:
                self.degree = "not a polynomial"
                # uncomment to debug: print(f"degree error: {e})

        self.is_valid_expression()

        self.is_simplest_form = self.determine_is_simplest_form(self.sympy_expression)

    def normalize_algebra(self):
        expr = self.expression_str
        # \frac{a}{b} with simple (no nested brace) numerators/denominators — enough for Alg I step lines.
        frac = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")
        while True:
            m = frac.search(expr)
            if not m:
                break
            num, den = m.group(1), m.group(2)
            expr = expr[: m.start()] + f"(({num})/({den}))" + expr[m.end() :]
        # LaTeX-style exponents; SymPy parse_expr expects Python ** not ^.
        expr = expr.replace("^", "**")
        # Implicit multiplication (same family of fixes as Equation.normalize_algebra).
        expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
        expr = re.sub(r'(\d)\(', r'\1*(', expr)
        expr = re.sub(r'\)\(', r')*(', expr)
        expr = re.sub(r'([a-zA-Z])\(', r'\1*(', expr)
        return expr

    def is_valid_expression(self):
        # expression steps should not contain equals signs
        if "=" in self.expression_str:
            raise ValueError("EXPRESSION CONTAINS EQUALS SIGN")

    def is_equivalent_to(self, other):
        if simplify(self.sympy_expression - other.sympy_expression) == 0:
            return True
        logger.debug(
            "expressions not equivalent: %s vs %s",
            self.sympy_expression,
            other.sympy_expression,
        )
        return False

    def determine_is_simplest_form(self, sympy_expr):
        simplest_form = simplify(sympy_expr)
        if simplest_form == sympy_expr:
            return True
        else:
            print(f"{sympy_expr} not in simplest form {simplest_form}")
            return False

    def raw_top_level_term_count(self):
        """
        Count top-level additive terms in the original raw expression text.

        Why this exists:
        - SymPy canonicalization can combine terms immediately, so num_terms on the
          parsed expression may hide a student's intermediate step structure.
        - This count is a light heuristic for pedagogical transitions, such as
          distinguishing expanded-only vs expanded-and-combined in one step.
        """
        text = self.expression_str.replace(" ", "")
        if not text:
            return 0

        depth = 0
        count = 1
        for i, ch in enumerate(text):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            elif depth == 0 and (ch == "+" or (ch == "-" and i > 0)):
                count += 1
        return count

    def __str__(self):
        return self.expression_str

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)