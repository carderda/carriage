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
from MathTask import build_math_task, normalize_task_kind

import re
from sympy import simplify
from MathLinePolicy import expand_compound_step_line, looks_like_expression_problem
import logging

logger = logging.getLogger(__name__)

###################################################################################
#                                                                     CLASS PROBLEM
class Problem:
    TASK_KIND_BY_NUMBER = {}
    SYSTEM_NEW_TRACK_MIN_SCORE = 3
# problem_work is a list of trimmed latex strings. ["l1", "l2", "l3"]
# instance of the class a DLL of steps

    @classmethod
    def configure_task_rubric(cls, problem_task_lookup):
        cls.TASK_KIND_BY_NUMBER = dict(problem_task_lookup or {})

    def __init__(self, problem_work, problem_num=None, task_kind=None, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("Problem init: %d raw lines", len(problem_work))
        logger.info("processing problem %s", problem_work)
        self.raw_work = problem_work
        self.problem_num = problem_num
        self.steps = []
        configured_task = None
        if self.problem_num is not None:
            configured_task = self.TASK_KIND_BY_NUMBER.get(self.problem_num)
        self.task_kind = normalize_task_kind(task_kind or configured_task)
        if self.task_kind is None:
            # Backward-compatible inference until rubric passes explicit task kinds.
            if self._prescan_form() == "expression":
                self.task_kind = "simplify_expression"
            else:
                self.task_kind = "solve_for_variable"
        self.math_task = build_math_task(self.task_kind)
        self.problem_form = self.math_task.expected_form()
        self.build_steps()
        self.link_steps()
        self.system_tracks = {}
        self.system_step_timeline = []

        i = 0
        for step in self.steps:
            i += 1
            step.num = i
            step.transformation_to_next_step = None

        if self.task_kind == "solve_system_of_equations":
            self.system_tracks = self._build_system_tracks()
            self._attach_track_transformations()
            self.system_step_timeline = self._build_system_step_timeline()
        else:
            self._attach_linear_transformations()

        _, self.problem_type = self.classify_problem() # type currently mostly placeholder

        self.raw_steps_with_transformation_mistakes = []

        # need reversed bc STEP N transformation_to_next_step.mistake_obj DEPENDENT ON STEP N+1
        for step in reversed(self.steps):
            T = step.transformation_to_next_step
            if T:
                T.mistake_obj = Transformation.TransformationMistake(T)
                T.mistake_type = T.mistake_obj.type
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
                step = Step(
                    step_text,
                    prefer_form=self.problem_form,
                    print_flag=self.print_flag,
                )
                # Drop operation-only work (e.g. "-7", "+6 +6") that does not parse as
                # an equation/expression. Keeping them breaks adjacency for transforms.
                if not step.math_object:
                    logger.debug("discarding non-math step line: %s", step_text)
                    continue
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
        if self.problem_form == "system":
            return "system", "unknown"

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

    def _attach_linear_transformations(self):
        expression_task_kinds = {
            "simplify_expression",
            "reduce_fraction",
            "binomial_expansion",
            "factor_polynomial",
            "combine_like_terms_expression",
        }
        for step in self.steps:
            if not step.next:
                continue
            if not step.math_object or not step.next.math_object:
                continue

            if self.task_kind == "solve_for_variable":
                analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(step, step.next)
            elif self.task_kind in expression_task_kinds:
                analyzer = TransformationAnalyzer.ExpressionTransformationAnalyzer(step, step.next)
            else:
                raise ValueError(f"Unsupported task kind: {self.task_kind}")

            step.update_transformation_to_next_step(analyzer.transformation)

    def _build_system_tracks(self):
        tracks = {}
        track_tails = {}
        next_track_id = 1

        for step in self.steps:
            if not step.equation:
                continue

            if not track_tails:
                track_id = next_track_id
                next_track_id += 1
            elif len(track_tails) == 1:
                # Bootstrap behavior: the second substantive equation in a system
                # is usually the other given equation, not an update to track 1.
                # Keep it separate unless it is genuinely equivalent.
                only_track_id, only_tail = next(iter(track_tails.items()))
                try:
                    equivalent_to_only_track = step.equation.is_equivalent_to(only_tail.equation)
                except Exception:
                    equivalent_to_only_track = False
                if not equivalent_to_only_track:
                    track_id = next_track_id
                    next_track_id += 1
                else:
                    track_id = only_track_id
            else:
                track_id, best_score = self._best_system_track(step, track_tails)
                # If nothing looks related enough, start a new equation track.
                # This allows derived equations (e.g. substitution/elimination
                # result lines) to branch into a 3rd track while preserving
                # chronological step order in self.steps.
                if best_score < self.SYSTEM_NEW_TRACK_MIN_SCORE:
                    track_id = next_track_id
                    next_track_id += 1

            step.system_track_id = track_id
            tracks.setdefault(track_id, []).append(step)
            track_tails[track_id] = step

        return tracks

    def _best_system_track(self, step, track_tails):
        best_track_id = None
        best_score = -10**9

        for track_id, tail_step in track_tails.items():
            score = self._score_equation_similarity(step.equation, tail_step.equation)
            if score > best_score:
                best_score = score
                best_track_id = track_id

        return best_track_id, best_score

    # determining whether a given equation is part of track A or track B
    # hello could implement zero_form similarity idea, but then this could undermine mistake identification
    def _score_equation_similarity(self, eq_a, eq_b):
        score = 0

        if eq_a.vars == eq_b.vars:
            score += 3
        elif eq_a.vars.intersection(eq_b.vars):
            score += 1
        else:
            score -= 3

        try:
            if eq_a.is_equivalent_to(eq_b):
                score += 2
        except Exception:
            pass

        try:
            if simplify(eq_a.lhs - eq_b.lhs) == 0:
                score += 1
            if simplify(eq_a.rhs - eq_b.rhs) == 0:
                score += 1
        except Exception:
            pass

        return score

    def _attach_track_transformations(self):
        for track_id, track_steps in self.system_tracks.items():
            for step in track_steps:
                step.transformation_to_next_step = None
                step.system_track_prev = None
                step.system_track_next = None

            for i in range(len(track_steps) - 1):
                step_a = track_steps[i]
                step_b = track_steps[i + 1]
                step_b.system_track_prev = step_a
                step_a.system_track_next = step_b

                if not step_a.equation or not step_b.equation:
                    continue

                analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(step_a, step_b)
                step_a.update_transformation_to_next_step(analyzer.transformation)

    def _build_system_step_timeline(self):
        """
        Chronological view of system-solving work.

        Why this exists:
        - system_tracks group equivalent equation threads (eq1, eq2, derived eq3, ...)
        - but teachers still need "what happened at step 1, step 2, ...".
        - this keeps both: global chronology + per-track transitions.
        """
        timeline = []
        for step in self.steps:
            event = {
                "step_num": getattr(step, "num", None),
                "raw_step": step.raw_step,
                "track_id": getattr(step, "system_track_id", None),
                "track_prev_step_num": getattr(getattr(step, "system_track_prev", None), "num", None),
                "track_next_step_num": getattr(getattr(step, "system_track_next", None), "num", None),
                "transition_to_next_in_track": None,
            }

            T = getattr(step, "transformation_to_next_step", None)
            if T:
                tr = getattr(T, "transition_result", None)
                event["transition_to_next_in_track"] = {
                    "validity": T.validity,
                    "logical": T.logical,
                    "operation_type": getattr(getattr(T, "operation", None), "type", None),
                    "mistake_type": T.mistake_type,
                    "equation_transition_result": tr.to_dict() if tr else None,
                }
            timeline.append(event)
        return timeline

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

        if step_a.expression and step_b.expression:
            return TransformationAnalyzer.ExpressionTransformationAnalyzer(step_a, step_b)

        raise ValueError("unsupported step pairing for transformation")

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
    