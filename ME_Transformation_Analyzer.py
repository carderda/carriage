# CARGO_GG ME_Transformation_Analyzer.py

from sympy import simplify


"""
class Transformation_Analyzer:

    def __init__(self, step_a, step_b):
        self.step_a = step_a
        self.step_b = step_b

    def analyze(step_a, step_b):
    # [1] check solution set equivalence
        pass
    # [2] detect what transformation occured

    # [3] return a TransformationResult
"""

class Transformation_Analyzer_Equations:
# step_a, step_b, both Equation objects)
    def __init__(self, step_a, step_b):
        self.step_a = step_a
        self.step_b = step_b

        self.analyze()


    def analyze(self):
    # currently handles...
    #   [2.15] adding / subtracting term(s)
    #   [2.15] multiplying / dividing by constant

        a = self.step_a
        b = self.step_b

        if not a.is_equivalent_to(b):
            # start to gather data to assess what went wrong
            lhs_change = simplify(b.lhs - a.lhs)
            rhs_change = simplify(b.rhs - a.rhs)
            lhs_ratio  = simplify(b.lhs / a.lhs)
            rhs_ratio  = simplify(b.rhs / a.rhs)
            zero_ratio = simplify(b.zero_form / a.zero_form)
            term_delta = b.num_terms - a.num_terms
            # solution_changed = solutions(A) != solutions(B)
            raise ValueError("\nINVALID STEP")
        pass


        # CHECK TERM ADDED OR SUBTRACTED
        if b.lhs - a.lhs == b.rhs - a.rhs:
            print("taken 1")
            self.transition = self.determine_term_added_or_substracted()
            return self.transition

        elif b.lhs - a.lhs == -(b.rhs - a.rhs):
            print("taken 2")
            # term moved across equals; ex:
            # 2+3x=5 -> 2=3x+5
            pass

        # CHECK MULTIPLIED / DIVIDED BY A CONSTANT
        elif b.lhs/a.lhs == b.rhs/a.rhs:
            print("taken 3")
            self.transition = self.determine_constant_multiplied_or_divided_by()
            return self.transition
        

        

    # how to determine that two of these such transitions happened at same time?
    def determine_term_added_or_substracted(self):
        dif = self.step_b.lhs - self.step_a.lhs
        if dif == 0:
            if self.step_b.num_terms < self.step_a.num_terms:
                return ("combined like terms", None)
            raise ValueError("NO CHANGE BETWEEN STEPS\n")
        
        elif dif.could_extract_minus_sign():
            return ("subtracted", -dif)
        else:
            return ("added", dif)

    def determine_constant_multiplied_or_divided_by(self):
        c = self.step_a.lhs/self.step_b.lhs
        if c == c//1:
            return ("divided by", c)
        else:
            multiplier = 1/c
            return ("multiplied by", multiplier)
        
    def __str__(self):
        return f"\nTransition from {self.step_a} to {self.step_b} is {self.transition}"