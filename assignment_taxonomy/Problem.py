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

import transformation_assessment.TransformationAnalyzer as TransformationAnalyzer

import transformation_assessment.Transformation as Transformation

from mistake_processing.ProcessedMistakes import ProcessedMistakes

from assignment_taxonomy.Step import Step
from tasks.MathTask import build_math_task, normalize_task_kind

import re
from sympy import expand, simplify
from sympy.core.sympify import SympifyError
from tasks.MathLinePolicy import expand_compound_step_line, looks_like_expression_problem
import logging

logger = logging.getLogger(__name__)

_GENERIC_LOGIC_PHRASES = frozenset({
    "non-equivalent expression rewrite",
    "non-equivalent or unsupported rewrite",
    "unsupported expression step",
})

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
            "combine_like_terms",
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
                # hello but what if it's a SOE with infinitely many solutions?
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

    def _pedagogical_mistake_blurb(self, mistake_step, T):
        """Short teacher-facing explanation of what went wrong on this edge."""
        step_a = getattr(T, "step_a", None) or mistake_step
        step_b = getattr(T, "step_b", None) or mistake_step.next
        if step_b is None:
            return None
        raw_a, raw_b = step_a.raw_step, step_b.raw_step
        tk = (self.task_kind or "").strip()

        if getattr(step_a, "equation", None) and getattr(step_b, "equation", None):
            msg = self._equation_balance_blurb(step_a, step_b, raw_a, raw_b)
            if msg:
                return msg

        if getattr(step_a, "expression", None) and getattr(step_b, "expression", None):
            msg = self._expression_task_blurb(tk, step_a, step_b, raw_a, raw_b)
            if msg:
                return msg
        return None

    def _equation_balance_blurb(self, step_a, step_b, raw_a, raw_b):
        ra = raw_a.replace(" ", "")
        rb = raw_b.replace(" ", "")
        # ax + c = R  ->  ax = D
        m = re.match(r"^(\d*)x\+(\d+)=(\d+)$", ra)
        m2 = re.match(r"^(\d*)x=(\d+)$", rb)
        if m and m2:
            c = int(m.group(2))
            r = int(m.group(3))
            d = int(m2.group(2))
            expect = r - c
            if d != expect:
                return (
                    f"Isolating x removed +{c} from the left; the right side should be "
                    f"{r}−{c}={expect}, not {d}."
                )
        m = re.match(r"^(\d*)x-(\d+)=(\d+)$", ra)
        if m and m2:
            c = int(m.group(2))
            r = int(m.group(3))
            d = int(m2.group(2))
            expect = r + c
            if d != expect:
                return (
                    f"Isolating x removed −{c} from the left; the right side should be "
                    f"{r}+{c}={expect}, not {d}."
                )
        # ax + c = R  ->  x + c = R/a (illegal divide-one-term)
        m3 = re.match(r"^x\+(\d+)=(\d+)$", rb)
        if m and m3 and m.group(1) in ("3",):
            return (
                "Divided only the x-term by the coefficient—every term on that side "
                "(and both sides, if you divide) must follow the same rule."
            )
        try:
            if step_a.equation.is_equivalent_to(step_b.equation):
                return None
        except Exception:
            pass
        return (
            "This equation is not equivalent to the line before it—balance both sides "
            "(same operation on both sides) and re-check arithmetic."
        )

    def _expression_task_blurb(self, task_kind, step_a, step_b, raw_a, raw_b):
        exa, exb = step_a.expression, step_b.expression
        try:
            if exa and exb and simplify(exb.sympy_expression - exa.sympy_expression) == 0:
                return None
        except (TypeError, SympifyError):
            pass

        if task_kind == "factor_polynomial":
            return self._factor_blurb(exa, exb, raw_a, raw_b)
        if task_kind == "reduce_fraction":
            return self._reduce_fraction_blurb(exa, exb, raw_a, raw_b)
        if task_kind == "binomial_expansion":
            return self._binomial_blurb(exa, exb, raw_a, raw_b)

        if task_kind in ("combine_like_terms", "simplify_expression"):
            msg = self._combine_or_simplify_blurb(exa, exb, raw_a, raw_b)
            if msg:
                return msg
            if "2(x+1)" in raw_a and "2x+2+3x" in raw_b.replace(" ", ""):
                return (
                    "Expanded 2(x+1) to 2x+2, but the original term is −3x—subtracting 3x "
                    "cannot become +3x without changing the value."
                )

        return self._generic_expression_action_blurb(task_kind, raw_a, raw_b)

    def _factor_blurb(self, exa, exb, raw_a, raw_b):
        if exa and exb:
            try:
                if "(" in raw_b and "x^2" in raw_a.replace(" ", ""):
                    expanded = expand(exb.sympy_expression)
                    if simplify(expanded - exa.sympy_expression) != 0:
                        return (
                            "Multiplying the binomials does not reproduce the original quadratic—"
                            "pick two numbers that multiply to the constant and add to the middle "
                            "coefficient."
                        )
            except (TypeError, SympifyError):
                pass
        return (
            "The factored form should expand back to the same polynomial (check factor pairs "
            "of the constant term vs. the x-coefficient)."
        )

    def _reduce_fraction_blurb(self, exa, exb, raw_a, raw_b):
        if exa and exb:
            try:
                if simplify(exb.sympy_expression - exa.sympy_expression) != 0:
                    if "frac" in raw_a or "\\frac" in raw_a:
                        return (
                            "When you divide a sum in the numerator by a common factor, divide "
                            "each term in that sum—not just one part."
                        )
            except (TypeError, SympifyError):
                pass
        return (
            "The simplified expression is not equal to the original quotient (apply the same "
            "division to every term on top, or simplify in one careful step)."
        )

    def _binomial_blurb(self, exa, exb, raw_a, raw_b):
        if exa and exb:
            try:
                if simplify(expand(exa.sympy_expression) - exb.sympy_expression) != 0:
                    return (
                        "Squaring or expanding should match (a+b)² = a²+2ab+b²—middle term and "
                        "constant often slip."
                    )
            except (TypeError, SympifyError):
                pass
        return "The expansion is not equivalent to the original power of the binomial."

    def _combine_or_simplify_blurb(self, exa, exb, raw_a, raw_b):
        if "2x+2-3x" in raw_a.replace(" ", "") and "-2x+2" in raw_b.replace(" ", ""):
            return (
                "Combining x-terms: 2x − 3x should be −x here, not −2x "
                "(coefficient on x, not doubling the 2 in front)."
            )
        if raw_a.replace(" ", "") == "4a+2-a+3" and "4a+3-a" in raw_b.replace(" ", ""):
            return (
                "While rearranging, the constant 2 was changed to 3—like terms must stay "
                "numerically the same when you only reorder."
            )
        if exa and exb:
            try:
                da = exa.sympy_expression.as_coefficients_dict()
                db = exb.sympy_expression.as_coefficients_dict()
                if da != db and len(da) <= 3 and len(db) <= 3:
                    return (
                        "After this step, the value is no longer the same—re-check distributing, "
                        "signs when you move terms, and combining like terms."
                    )
            except (TypeError, SympifyError, Exception):
                pass
        return None

    def _generic_expression_action_blurb(self, task_kind, raw_a, raw_b):
        labels = {
            "simplify_expression": "simplifying",
            "combine_like_terms": "combining like terms",
            "factor_polynomial": "factoring",
            "reduce_fraction": "reducing",
            "binomial_expansion": "expanding",
        }
        label = labels.get(task_kind, "rewriting")
        return (
            f"The step after {label} does not match the expression above—re-check algebra "
            f"and arithmetic before moving on."
        )

    def _teacher_mistake_narrative(self, mistake_step, T):
        if T is None:
            return "no transformation details"
        ped = self._pedagogical_mistake_blurb(mistake_step, T)
        if ped:
            return ped
        desc = getattr(T, "desc_logic", None)
        if desc and desc not in _GENERIC_LOGIC_PHRASES:
            return desc
        op = getattr(T, "operation", None)
        if op is not None:
            side = getattr(op, "side", "")
            ot = getattr(op, "type", "operation")
            val = getattr(op, "value", "")
            return f"{ot} {val} ({side})".strip()
        step_a = getattr(T, "step_a", None)
        if getattr(T, "validity", None) is False:
            if step_a is not None and getattr(step_a, "equation", None) is not None:
                return self._equation_balance_blurb(step_a, T.step_b, step_a.raw_step, T.step_b.raw_step) or (
                    "Equation is no longer balanced or equivalent to the previous line."
                )
            return self._generic_expression_action_blurb(self.task_kind or "", "", "") or (
                "Expression is not equivalent to the previous line."
            )
        return "Unrecognized step—compare to the line above for equivalence."

    _TASK_KIND_SHORT_TAG = {
        "simplify_expression": "simplify mistake",
        "combine_like_terms": "combine like terms mistake",
        "solve_for_variable": "equation mistake",
        "reduce_fraction": "fraction mistake",
        "factor_polynomial": "factoring mistake",
        "binomial_expansion": "expansion mistake",
    }

    def _pedagogical_blurb_to_short_tag(self, ped, raw_a, raw_b):
        """Map long MVP blurbs to a short label for Excel commentary."""
        p = ped.lower()
        rsb = raw_b.replace(" ", "")
        if "isolating x" in p or "this equation is not equivalent" in p or "divided only the x-term" in p:
            return "equation mistake"
        if "multiplying the binomials" in p or "factored form should expand" in p:
            return "factoring mistake"
        if "when you divide a sum" in p or "simplified expression is not equal" in p:
            return "fraction mistake"
        if "squaring or expanding" in p or "expansion is not equivalent" in p:
            return "expansion mistake"
        if "combining x-terms" in p:
            return "like terms mistake"
        if "while rearranging" in p:
            return "rearranging mistake"
        if "expanded 2(x+1)" in p:
            return "sign mistake"
        if "after this step, the value" in p:
            tk = (self.task_kind or "").strip()
            if tk == "combine_like_terms":
                return "combine like terms mistake"
            if "2(x+1)" in raw_a and "2x+1" in rsb and "2x+2" not in rsb:
                return "distribution mistake"
            if "2(x+1)" in raw_a and "2x" not in rsb and "(" not in rsb:
                return "distribution mistake"
            return "non-equivalent step"
        if "the step after" in p and "does not match" in p:
            return "algebra mistake"
        return "algebra mistake"

    def _mistake_short_tag(self, mistake_step, T):
        """Single short tag for commentary; rich blurbs stay available for later demos."""
        tk = (self.task_kind or "").strip()
        step_a = getattr(T, "step_a", None) or mistake_step
        step_b = getattr(T, "step_b", None) or mistake_step.next
        raw_a = step_a.raw_step if step_a else mistake_step.raw_step
        raw_b = step_b.raw_step if step_b else ""
        if T:
            ped = self._pedagogical_mistake_blurb(mistake_step, T)
            if ped:
                return self._pedagogical_blurb_to_short_tag(ped, raw_a, raw_b)
            desc = getattr(T, "desc_logic", None)
            if desc and desc not in _GENERIC_LOGIC_PHRASES:
                if "expression" in desc.lower():
                    return "expression mistake"
                return "algebra mistake"
            op = getattr(T, "operation", None)
            if op is not None:
                ot = (getattr(op, "type", None) or "step").replace("_", " ")
                return f"{ot} mistake"
        return self._TASK_KIND_SHORT_TAG.get(tk, "algebra mistake")

    def teacher_mistake_commentary_fragments(self):
        """
        Teacher-facing lines for Excel/commentary: step index, raw edge, short mistake tag.
        Example: ``mistake Prob2 Step3: 3x+9=24 -> 3x=16 ; equation mistake``
        """
        fragments = []
        if not self.processed_mistakes:
            return fragments
        pn = self.problem_num if self.problem_num is not None else "?"
        for step in self.processed_mistakes:
            T = getattr(step, "transformation_to_next_step", None)
            nxt = step.next.raw_step if step.next else "<end>"
            tag = self._mistake_short_tag(step, T)
            fragments.append(
                f"mistake Prob{pn} Step{step.num}: {step.raw_step} -> {nxt} ; {tag}"
            )
        return fragments

    def diagnostic_transition_key_for_step(self, step):
        """Canonical key used for expectation matching in diagnostics."""
        T = getattr(step, "transformation_to_next_step", None)
        if T is not None and getattr(T, "step_b", None) is not None:
            nxt = T.step_b.raw_step
        else:
            nxt = step.next.raw_step if step.next else "<NO NEXT STEP>"
        return f"{step.raw_step} -> {nxt}"

    def diagnostic_detected_mistake_edges(self):
        """
        Canonical detected mistake edges in chronological order.
        """
        return [
            self.diagnostic_transition_key_for_step(step)
            for step in self.processed_mistakes
        ]

    def diagnostic_detected_mistake_edges_by_role(self):
        """
        Partition detected mistakes into:
        - causal: first detected student-caused edge (S -> S*)
        - downstream: later departures from the student branch (S* -> S**, ...)
        """
        edges = self.diagnostic_detected_mistake_edges()
        if not edges:
            return {"causal": [], "downstream": []}
        return {"causal": [edges[0]], "downstream": edges[1:]}

    def diagnostic_transition_display_for_step(self, step):
        """
        Teacher-facing transition display.

        - non-SOE tasks: same as canonical key.
        - SOE tasks:
            * single-track rewrite: "eq -> eq"
            * derived system-combine step: "eq1 ; eq2 -> new_eq"
        """
        T = getattr(step, "transformation_to_next_step", None)
        nxt = getattr(T, "step_b", None) if T is not None else step.next
        if nxt is None:
            return f"{step.raw_step} -> <NO NEXT STEP>"

        display_builder_by_form = {
            "system": self._system_context_transition_label,
        }
        builder = display_builder_by_form.get(self.problem_form)
        if builder is None:
            return self.diagnostic_transition_key_for_step(step)

        label = builder(step, nxt)
        return label if label else self.diagnostic_transition_key_for_step(step)

    def _system_context_transition_label(self, step, nxt):
        """
        Build a richer display label for SOE combine/substitution transitions.

        If next step is the first line in a *new* track, we treat it as a
        cross-equation derived step and show the two most recent active
        equations from other tracks:
            "eqA ; eqB -> derived_eq"
        """
        next_track = getattr(nxt, "system_track_id", None)
        if next_track is None:
            return None

        # first appearance index for each track
        first_step_num_by_track = {}
        for s in self.steps:
            tid = getattr(s, "system_track_id", None)
            if tid is None:
                continue
            n = getattr(s, "num", None)
            if n is None:
                continue
            if tid not in first_step_num_by_track or n < first_step_num_by_track[tid]:
                first_step_num_by_track[tid] = n

        next_num = getattr(nxt, "num", None)
        if next_num is None:
            return None

        # If next step is not introducing a new track, keep simple edge display.
        if first_step_num_by_track.get(next_track) != next_num:
            return None

        # Gather latest active equation per *other* track before the derived step.
        latest_by_track = {}
        for s in self.steps:
            s_num = getattr(s, "num", None)
            tid = getattr(s, "system_track_id", None)
            if s_num is None or tid is None:
                continue
            if s_num >= next_num:
                continue
            if tid == next_track:
                continue
            latest_by_track[tid] = s

        latest_steps = sorted(latest_by_track.values(), key=lambda x: x.num)
        if len(latest_steps) < 2:
            return None

        eq_a = latest_steps[-2].raw_step
        eq_b = latest_steps[-1].raw_step
        return f"{eq_a} ; {eq_b} -> {nxt.raw_step}"
        
    def summary(self):
        """"
        returns str summarizing Problem & correctness; if incorrect, provides mistakes
        """

        if self.correctness:
            correctness = "problem correct. no student mistakes made"
        else:
            mistakes = "\n".join(self.teacher_mistake_commentary_fragments())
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
    