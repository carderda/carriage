# CARGO_GG                                                             Transformation

"""
ROLE: given two consecutive Steps step_a & step_b, represent & evaluate the
      mathematical transformation between them, including the
      identified Operation & any associated TransformationMistake.

ATTRIBUTES:
Intrinsic
    step_a : Step
    step_b : Step
Derived
    operation : Operation
    operands
    validity : bool
    logical : bool
        note: all valid steps logical; some invalid steps logical
    self.desc_logic : str | None
    efficiency : HELLO

    mistake_obj : TransformationMistake
    mistake_type : str | None
        # a string: either "Mathpix Mistake" or "Student Mistake"
        # * see TransformationMistake, classify_mistake()

METHODS:
    update_validity | get_validity
    update_logical | get_logical
    update_desc_logic | get_desc_logic
    finalize_mistake

NOT DIRECT ATTRIBUTES:
    internal fields of mistake_obj

INVARIANTS:
• step_a != None
• step_b != None
• step_a != step_b (TransformationAnalyzer would raise ValueError("NO CHANGE BETWEEN STEPS\n")
• operation == None or instance of Operation
• validity ∈ {True, False, None}
• logical ∈ {True, False, None}
• validity == True --> logical == True
• mistake_obj != None --> validity == False
"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of Transformation class of the form:
#       
#               -
#   (Operation, TransformationMistake (optional))
#               -

#                                                                                   VISUAL
# Transformation
#   |_ Operation
#   |_ TransformationMistake (optional: only if invalid)

#                                                                           ROLE IN SYSTEM
# Take in StepA, StepB, output Operation between StepA & StepB &, if Transformation is not
# valid, initialize TransformationMistake to describe the error.



# output: (Operation, TransformationMistake (optional))


#                                                                      Transformation OWNS
# Operation
# TransformationMistake


#                                                               Transformation DOES NOT OWN
# internal fields of TransformationMistake (mistake_obj)

#                                                                   Transformation OWNED BY
# Step (namely, StepA will store the Transformation as StepA.transformation_to_next_step)


#                                                                                FUNCTIONS
#

#                                                                                   ERRORS
# 


#                                                                         DATA FLOW IN/OUT
# in: StepA, StepB
#   
# out: Transformation object 
#           containing Operation, TransformationMistake (potentially)


#                                                                              ASSUMPTIONS
# step_a, step_b valid steps
# 

#                                                                               INVARIANTS
# • step_a != None
# • step_b != None
# • step_a != step_b (TransformationAnalyzer would raise ValueError("NO CHANGE BETWEEN STEPS\n")
# • operation == None or instance of Operation
# • validity ∈ {True, False, None}
# • logical ∈ {True, False, None}
# • validity == True --> logical == True
# • mistake_obj != None --> validity == False

##########################################################################################

from assignment_taxonomy.Operation import Operation
import logging

logger = logging.getLogger(__name__)

class Transformation:
    # step_a, step_b Student_Step objects
    def __init__(self, step_a, step_b):
        self.step_a = step_a
        logger.debug("Transformation init")
        self.step_b = step_b

        self.operation = None
        # self.operation HELLO

        self.operands = None
        # self.operands HELLO

        self.validity = None
        # self.validity a boolean: True=valid, False=invalid
        self.logical = None
        # self.validity a boolean: True=logical, False=illogical
        # note: all valid steps logical; some invalid steps logical
        self.desc_logic = None
        # self.description a string. ex: "added 4 on both sides"; ""

        self.efficiency = None
        # NEED TO DEVELOP

        self.mistake_obj = None

        self.mistake_type = None
        # a string: either "Mathpix Mistake" or "Student Mistake"
        # * see TransformationMistake, classify_mistake()

    def update_validity(self, bool):
        self.validity = bool

    def get_validity(self):
        return self.validity

    def update_logical(self, bool):
        self.logical = bool

    def get_logical(self):
        return self.logical

    def update_desc_logic(self, str):
        self.desc_logic = str

    def get_desc_logic(self):
        return self.desc_logic
    
    def finalize_mistake(self):
        self.mistake_obj = TransformationMistake(self)
        self.mistake_type = self.mistake_obj.type
    
    def __str__(self):
        validity = "VALID" if self.validity else "INVALID"
        logical = "LOGICAL" if self.logical else "ILLOGICAL"
        desc_logic = self.desc_logic if self.logical else "no strategy identified"

        a = self.step_a.raw_step if self.step_a else None
        b = self.step_b.raw_step if self.step_b else None

        return (
            f"\nTransformation: {a} → {b}"  \
            f"\n{validity} STEP. {logical} transition: {desc_logic}"
        )

class TransformationMistake:
# T a transformation object
    def __init__(self, T):
        self.T = T

        self.a = T.step_a
        self.b = T.step_b

        self.operation = None

        self.type = self.classify_mistake()
        # None if no mistake, string otherwise

    def classify_mistake(self):
        # output a string: "Mathpix Mistake", "Student Mistake", or None
        T = self.T
        
        if T.validity is True:
            return None

        a = T.step_a
        b = T.step_b

        # Terminal step: no following transformation on step_b — cannot run the
        # two-step Mathpix propagation heuristic; classify from equation/expression
        # state instead.
        if not b.transformation_to_next_step:
            return self._classify_terminal_invalid_transition(T, a, b)

        if not T.logical and not b.transformation_to_next_step.logical:
            return "Mathpix Mistake"
        else:
            return "Student Mistake"

        # RIGHT NOW ONLY WORKS FOR UNIQUE CASE OF 3->8->3
    
    def _classify_terminal_invalid_transition(self, T, a, b):
        """
        T.validity is False and step_b is the last line of the problem.

        Goal:
        - If this is a solve-for-variable chain and the last equation is in solved
          form *and* is solution-equivalent to the previous equation, treat as no
          graded mistake (same conclusion as a valid transition; defensive if
          analyzer and classifier ever disagree).
        - Otherwise count a student-side error on the final line (wrong value,
          not solved, etc.). Mathpix vs student for terminals is left for richer
          taxonomy later.
        """
        eq_a = getattr(a, "equation", None)
        eq_b = getattr(b, "equation", None)

        if eq_a is not None and eq_b is not None:
            try:
                var = eq_b.var
                if eq_b.determine_if_solved_for_variable(var):
                    if eq_a.is_equivalent_to(eq_b):
                        return None
                return "Student Mistake"
            except Exception:
                return "Student Mistake"

        ex_a = getattr(a, "expression", None)
        ex_b = getattr(b, "expression", None)
        if ex_a is not None or ex_b is not None:
            return "Student Mistake"

        return "Student Mistake"

    def __str__(self):
        if self.type:
            return f"mistake between {self.a.raw_step} and {self.b.raw_step}: {self.type}"
        return "no mistake"
