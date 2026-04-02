#CARGO_GG Problem

# LOOKING AHEAD:
# potentially create class Subproblem... need to consider compound problems. ex:
# consider the equation 5x + 2 = 17. determine the value of x^2
# subproblem1: equation. solve for x for 5x + 2 = 17
# subproblem2: expression. evaluate x^2 for x = 3.

"""
ROLE: Problem parses raw latex into DLL of Steps & analyzes transformations.

ATTRIBUTES:
• steps (DLL of Step objects)
• processed_mistakes (List of Step objects where "Student Error" identified)
• correctness

NOT DIRECT ATTRIBUTES
• Equation
• TransformationAnalyzer
• Transformation

INVARIANTS
• steps linked bidirectionally
• processed mistakes <= raw_steps_with_transformation_mistakes (<= is subset notation)
"""

###################################################################################

#                                                                   DATA STRUCTURES
# instance of Problem class of the form:
#
#                   -
#       DLL = [Step1, Step2, Step3]
#                   -
#       
#   self.raw_work = problem_work : list[str]
#   
#   self.steps = list[Step]
#       DLL as above via Step.prev & Step.next
#
#   self.problem_form: str
#       "equation" | "expression" | None
#
#   self.problem_type: str
#       "polynomial" | "linear" | None
#
#   self.raw_steps_with_transformation_mistakes : list[Step]
#       steps whose transformation_to_next_step has mistake_type
#
#   self.processed_mistakes: list[Step]
#       filtered raw_s_w_t_mistakes (Mathpix mistake propagation removed)
#
#   self.correctness: bool
#       False iff self.processed_mistakes nonempty
# 
# see Step.py for info on Step Attributes

#                                                                       VISUAL
# Problem
#      |_ Step
#           |_ Equation
#           |_ Operation
#      |_ Transformation (to next step)
#         ^ produced by TransformationAnalyzer
# 
# 


#                                                                     ROLE IN SYSTEM
# take in problem_work: ["l1", "l2", "l3"],
# output: DLL of Steps
#           • linked Step objects have transformations & mistakes


#                                                                   Problem.py OWNS
# class Problem
#   attributes:
#       self.raw_work | self.steps | self.raw_steps_with_transformation_mistakes |
#       self.processed_mistakes | self.correctness
#   methods:
#       build_steps() | link_steps() | classify_problem(self) | 
#       classify_transformation() | is_problem_correct() | summary()



#                                                           Problem.py DOES NOT OWN
# Step
# MathObject (Equation / Expression)
# Transformation
# ProcessedMistakes


#                                                                         FUNCTIONS
# N/A

#                                                                            ERRORS
# not developed yet, but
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
# in: problem_work (latex lines for one problem)
#   * 
# out: DLL object of step objects
#   * each step object contains MathObject (equation or expression)
#   * each step object has Transformation attribute


#                                                                       ASSUMPTIONS
# • Problem assumes problem_work has one step per line, & proceeds top to bottom
#       • eventually this will be updated to consider expressions
# 

###################################################################################

import ClassAssignments

import TransformationAnalyzer

import Transformation

from ProcessedMistakes import ProcessedMistakes

from Step import Step

import re
from MathLinePolicy import expand_compound_step_line, looks_like_expression_problem
import logging

logger = logging.getLogger(__name__)

###################################################################################
#                                                                     CLASS PROBLEM
class Problem:
# problem_work is a list of trimmed latex strings. ["l1", "l2", "l3"]
# instance of the class a DLL of steps

    def __init__(self, problem_work, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("Problem init: %d raw lines", len(problem_work))
        logger.info("processing problem %s", problem_work)
        self.raw_work = problem_work
        self.steps = []
        self.problem_form = self._prescan_form()
        self.build_steps()
        self.link_steps()

        i = 0
        for step in self.steps:
            i += 1
            step.num = i
            step.transformation_to_next_step = None
            if not step.next:
                continue
            
            # skip operation steps
            if not step.equation or not step.next.equation:
                continue

            analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(step, step.next)
            # T a Transformation object
            T = analyzer.transformation
            step.update_transformation_to_next_step(T)

        _, self.problem_type = self.classify_problem() # type currently mostly placeholder

        self.raw_steps_with_transformation_mistakes = []

        # need reversed bc STEP N transformation_to_next_step.mistake_obj DEPENDENT ON STEP N+1
        for step in reversed(self.steps):
            T = step.transformation_to_next_step
            if T:
                T.mistake_obj = Transformation.TransformationMistake(T)
                if T.mistake_type:
                    self.raw_steps_with_transformation_mistakes.append(step)

        # reverse back to chronological order of mistakes
        self.raw_steps_with_transformation_mistakes.reverse()

        # here, classification of MISTAKE N in raw_mistakes DEPENDENT ON CLASSIFICATION OF MISTAKE N-1
        #   • consider Mathpix mistake: if MISTAKE_N.type is "Mathpix Mistake",
        #                             want MISTAKE_N+1 to not be appended to processed_mistakes
        #           (MISTAKE_N+1 is ramification of Mathpix Mistake; raw_mistakes classifies
        #           it as a "Student Mistake")
        self.processed_mistakes = ProcessedMistakes(
            self.raw_steps_with_transformation_mistakes,
            print_flag=self.print_flag,
        )

        # mistakes have been processed

        self.correctness = self.is_problem_correct()

        logger.info("%s", self)
        
    def build_steps(self):
        """
        fill self.steps

        for each step in self.steps, 
            step.prev = None
            step.next = None
            step.transformation_to_next_step = None
        """
        cleaned_lines = []

        for line in self.raw_work:
            if not line:
                continue
            
            s = line.strip()

            # filter out latex delimiters
            if s in ("$$", "\\[", "\\]"):
                continue

            # filter out array begin/end
            if s.startswith("\\begin"):
                continue
            if s.startswith("\\end"):
                continue

            # filter out assignment header lines
            if re.match(r'^(HW|ICW|Exam)\s+\d+$', s):
                continue


            # split multi-steps on latex newline
            parts = s.split("\\\\")
            for p in parts:
                p = p.strip()
                if not p:
                    continue
                cleaned_lines.append(p)

        for line in cleaned_lines:
            normalized_steps = expand_compound_step_line(line, self.problem_form)
            for step_text in normalized_steps:
                step = Step(step_text, prefer_form=self.problem_form, print_flag=self.print_flag)
                self.steps.append(step)

    def _prescan_form(self):
        """
        Lightweight pre-scan to set form before full Step parsing.
        """
        if looks_like_expression_problem(self.raw_work):
            return "expression"
        return None
    
    def link_steps(self):
        """
        for each step in self.steps,
            step.update_prev()
            step.update_next()
        """

        for i in range(len(self.steps)):
            if i>0:
                self.steps[i].update_prev(self.steps[i-1])
            if i < len(self.steps) - 1:
                self.steps[i].update_next(self.steps[i+1])


    def classify_problem(self):
        """
        determine overall problem form and type from steps

        returns:
            (form, type)
            form ∈ {"equation" | "expression" | "function" | "system" | "geometry" | None}
            type ∈ {"polynomial" | "linear" | "exponential" | "rational" | None}
        """
        if self.problem_form == "expression":
            return "expression", "unknown"

        return None, None

        if not self.steps:
            return None, None

        step1 = self.steps[0]


        if step1.equation:
            form = "equation"

            # rudimentary polynomial detection
            eq = step1.equation
            try:
                if eq.is_polynomial():
                    ptype = "polynomial"
                else:
                    ptype = "unknown"
            except ValueError:
                ptype = "unknown"

            return form, ptype

        # future: expression branch
        return None, None

    # if multiple transformations happen in one step... ?
    def classify_transformation(self, step_a, step_b):
        """
        returns "equivalent",
        • "multiplied both sides"
        • added constant
        • divided incorrectly
        • dropped term
        • solved for variable
        • etc
        """

        # if equation...
        if step_a.equation and step_b.equation:
            return TransformationAnalyzer.EquationTransformationAnalyzer(step_a, step_b)

        # if expression...
        raise ValueError("expression")

    def is_problem_correct(self):
        """
        returns True (problem correct) or False (problem incorrect)
        """

        if self.processed_mistakes:
            return False
        else:
            return True
        
    def summary(self):
        """"
        returns str summarizing Problem & correctness; if incorrect, provides mistakes
        """

        if self.correctness:
            correctness = "problem correct. no student mistakes made"
        else:
            mistakes = "; ".join(self.processed_mistakes.summary())
            correctness = f"problem incorrect. student mistakes: {mistakes}"
        str_equation = str(self)
        return f"{str_equation}\n{correctness}"
        
    def __str__(self):
        str_equation = " -> ".join(step.raw_step for step in self.steps)

        return f"{str_equation}"

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)
    