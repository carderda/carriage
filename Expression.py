# CARGO_GG                                                       Expression

import re

from sympy.parsing.sympy_parser import parse_expr


class Expression:
    """
    Minimal expression primitive used for expression-step routing.
    """

    def __init__(self, expression_str):
        self.expression_str = expression_str.strip()
        self.is_valid_expression()
        self.sympy_str = self.normalize_algebra()
        self.sympy_expr = parse_expr(self.sympy_str)

    def normalize_algebra(self):
        expr = self.expression_str
        expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
        return expr

    def is_valid_expression(self):
        # Expression steps should not contain equals signs.
        if "=" in self.expression_str:
            raise ValueError("EXPRESSION CONTAINS EQUALS SIGN")

    def __str__(self):
        return self.expression_str