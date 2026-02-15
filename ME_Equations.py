#CARGO_GG Equations

#!/Users/carsonderda/opt/anaconda3/bin/python


"""
questions: 
[2/4/26]: if I raise a ValueError message in init, will the class instance automatically terminate?
answer: yes


collect(): converts any algebraic equation to the form (a,b), meaning that ax + b = 0


GOALS
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
• correct / incorrect output ; if incorrect, identifying what step went wrong
• count how many terms on LHS, how many terms on RHS, operation going on
• convert to canonical form

Feb 5th, 2026
• identifying variable
•





CODE
(C: Equation formerly C: Linear_Expression)
C: Equation ||  methods: __init__ , trim, convert_latex_to_canonical,
                identify_terms, identify_variable, is_equivalent_to

"""
import re
import string

from latex2sympy2 import latex2sympy, latex2latex

from sympy import Poly
from sympy import Eq
from sympy import Symbol
from sympy import solve
from sympy import simplify

from sympy.parsing.sympy_parser import parse_expr

from datetime import datetime



class Equation:
    # GOALS: for a given equation written in trimmed LATEX...
    #   • self.equation_str (in LATEX)
    #   • self.normalized_equation_str (in SYMPY)
    #   • self.is_valid_equation()
    #   • self.lhs || self.terms_lhs
    #   • self.rhs || self.terms_rhs
    #   • self.num_terms
    #   • self.zero_form
    #   • self.vars
    #   • self.var
    #   • self.degree (either identifies pos integer or stores "not a polynomial")


    def __init__(self, equation_str, print_flag=False):
        self.equation_str = equation_str

        self.normalized_equation_str = self.normalize_algebra()
        # trimmed latex converted to sympy

        self.is_valid_equation()

        """
        self.sympy_equation = self.parse_to_sympy()
        print(self.sympy_equation)
        """

        left, right = self.normalized_equation_str.split("=")

        lhs = parse_expr(left)
        rhs = parse_expr(right)

        self.sympy_equation = Eq(lhs, rhs)

        self.lhs = lhs
        self.rhs = rhs

        self.terms_lhs = self.lhs.as_ordered_terms()
        print(f"terms lhs: {self.terms_lhs}")
        self.terms_rhs = self.rhs.as_ordered_terms()
        print(f"terms rhs: {self.terms_rhs}")
        
        self.num_terms = len(self.terms_lhs) + len(self.terms_rhs)
        print(f"number terms: {self.num_terms}")

        self.zero_form = (lhs - rhs).expand()
        print(f"zero form python out: {self.zero_form}=0")

        self.vars = self.sympy_equation.free_symbols
        if not self.vars:
            raise ValueError("NO VARIABLE\n")
        print(f"variables are: {self.vars}")
        self.var = self.identify_variable_to_solve_for()
        print(f"solve for the variable: {self.var}")

        try:
            self.degree = self.determine_degree()
        except:
            self.degree = "not a polynomial"
        print(f"polynomial of degree: {self.degree}")

        # if a line raises an error message for any of the above,
        # it may be because it's an operation (or may be genuine mistake);
        # regardless, we will classify all these error message lines as 
        # a discard case & not initialize them as a step

        # in fact, the ValueError("NO VARIALBE\n") alone should catch most operation steps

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

    
    def identify_terms(self, str):
        pattern = re.compile(r"\+|-")
        # division not an operation
        coll_terms = pattern.split(str)
        return coll_terms
    
    def is_equivalent_to(self, other):
    # returns True or False
        return simplify(self.zero_form / other.zero_form).is_constant()



    # idea: force student to write 'goal', as in "solve for x" or "convert to slope-intercept form"
    #     essentially just asking student to restate the problem which aligns with best practices
    def identify_variable_to_solve_for(self):
    # returns variable, a symbol object
        if Symbol("x") in self.vars:
            return Symbol("x")
        # just code to return random variable
        return next(iter(self.vars))
        

    def solve_for_variable(self):
        solve(self.sympy_equation, Symbol("x"))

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
        
    def solved_for_variable(self):
        # to check if last step is final solution, check
        # eq.lhs == x or
        # eq.rhs == x
        pass
        
    def __str__(self):
        return f"{self.equation_str}"
"""
start_time = datetime.now()

lin_exp = Equation("$ 6x^{-2} = 2a + 4 $")

l_e2 = Equation("$ 3x^{-2} = a + 2 $")

end_time = datetime.now()

time = end_time - start_time

print(f"{time} seconds elapsed")
"""