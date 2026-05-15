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
#       "equation" | "expression" | "system" | None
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
#      ├── Step
#      |    └── Equation | Expression
#      |    └── Operation
#      |    └── Transformation (to next step)   # produced by TransformationAnalyzer
#      └── processed_mistakes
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
# 

###################################################################################

import transformation_assessment.TransformationAnalyzer as TransformationAnalyzer

import transformation_assessment.Transformation as Transformation

from mistake_processing.ProcessedMistakes import ProcessedMistakes
from mistake_processing.MistakeNarrative import mistake_short_tag
from mistake_processing.MistakeNarrative import (
    invalid_operation_string,
    invalid_soe_operation_string,
)

from assignment_taxonomy.Operation import Operation
from assignment_taxonomy.Step import Step
from assignment_taxonomy.problem_soe_diagnostics import ProblemSOEDiagnostics
from caching.TransitionCacheService import TransitionCacheService
from tasks.MathTask import build_math_task, normalize_task_kind
from math_engine.SystemOfEquations import SystemOfEquations

import re
from sympy import simplify
from tasks.MathLinePolicy import expand_compound_step_line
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

    @classmethod
    def configure_soe_cache_scope(cls, scope_key):
        cls.SOE_CACHE_SCOPE = str(scope_key or "Algebra_I")
        cls.LINEAR_TRANSITION_CACHE_BY_SCOPE.setdefault(
            cls.SOE_CACHE_SCOPE, {"equation": {}, "expression": {}}
        )

    def __init__(self, problem_work, problem_num=None, task_kind=None, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("Problem init: %d raw lines", len(problem_work))
        logger.info("processing problem %s", problem_work)
        self.raw_work = problem_work
        self.problem_num = problem_num
        self.steps = []
        self.ignored_system_rewrite_steps = []
        explicit = normalize_task_kind(task_kind)
        rubric_kind = None
        if self.problem_num is not None:
            rubric_kind = normalize_task_kind(
                self.TASK_KIND_BY_NUMBER.get(self.problem_num)
            )
        resolved = explicit or rubric_kind
        if not resolved:
            raise ValueError(
                f"Problem {self.problem_num}: task_kind is required. Add a "
                "`Task: <kind>` line for this problem in the section export, or set "
                "Problem.configure_task_rubric (e.g. SectionGradebook filename default "
                "or PILOT_PROBLEM_TASK_LOOKUP) so this problem number has a task kind."
            )
        self.math_task = build_math_task(resolved)
        self.task_kind = self.math_task.task_kind
        self.problem_form = self.math_task.expected_form()
        self.build_steps()
        self.link_steps()
        self.system_tracks = {}
        self.system_step_timeline = []
        self.system_trace = {}
        self.soe_diagnostics = ProblemSOEDiagnostics(self)

        i = 0
        for step in self.steps:
            i += 1
            step.num = i
            step.transformation_to_next_step = None

        if self.task_kind == "solve_system_of_equations":
            self.system_trace = self._build_system_trace()
            self.system_tracks = self._build_system_tracks()
            self._attach_track_transformations()
            self.system_step_timeline = self._build_system_step_timeline()
        else:
            self._attach_linear_transformations()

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

        seen_system_equation_signatures = set()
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
                if self._is_ignorable_system_rewrite_step(
                    step, seen_system_equation_signatures
                ):
                    self.ignored_system_rewrite_steps.append(step.raw_step)
                    logger.debug(
                        "ignoring repeated system rewrite step: %s", step.raw_step
                    )
                    continue
                self.steps.append(step)
                if self.task_kind == "solve_system_of_equations" and step.equation is not None:
                    seen_system_equation_signatures.add(
                        self._system_equation_signature(step.equation)
                    )

    def _is_ignorable_system_rewrite_step(self, step, seen_signatures):
        if self.task_kind != "solve_system_of_equations":
            return False
        eq = getattr(step, "equation", None)
        if eq is None:
            return False
        return self._system_equation_signature(eq) in seen_signatures

    @staticmethod
    def _system_equation_signature(eq):
        """
        Exact equation rewrite signature (orientation-insensitive):
        only suppresses truly repeated equations, not generally equivalent ones.
        """
        try:
            lhs = str(simplify(eq.lhs))
            rhs = str(simplify(eq.rhs))
            direct = f"{lhs}=={rhs}"
            flipped = f"{rhs}=={lhs}"
            return min(direct, flipped)
        except Exception:
            raw = str(getattr(eq, "sympy_equation", eq))
            return raw.replace(" ", "")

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
                transition = self._cached_linear_transition(step, step.next, "equation")
            elif self.task_kind in expression_task_kinds:
                transition = self._cached_linear_transition(step, step.next, "expression")
            else:
                raise ValueError(f"Unsupported task kind: {self.task_kind}")

            step.update_transformation_to_next_step(transition)

    def _cached_linear_transition(self, step_a, step_b, transition_kind):
        def _compute_payload():
            if transition_kind == "equation":
                analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(step_a, step_b)
            else:
                analyzer = TransformationAnalyzer.ExpressionTransformationAnalyzer(step_a, step_b)
            return self._serialize_linear_transition_payload(analyzer)

        if transition_kind == "equation":
            payload = TransitionCacheService.get_or_compute_linear_eq_transition(
                step_a, step_b, _compute_payload
            )
        else:
            payload = TransitionCacheService.get_or_compute_expression_transition(
                step_a, step_b, _compute_payload
            )
        return self._hydrate_linear_transformation(step_a, step_b, payload)

    @staticmethod
    def _serialize_linear_transition_payload(analyzer):
        T = analyzer.transformation
        op = analyzer.operation
        return {
            "validity": T.validity,
            "logical": T.logical,
            "desc_logic": T.desc_logic,
            "operation_type": getattr(op, "type", None),
            "operation_value": getattr(op, "value", None),
            "operation_side": getattr(op, "side", None),
            "transition_result": getattr(T, "transition_result", None),
        }

    @staticmethod
    def _hydrate_linear_transformation(step_a, step_b, payload):
        T = Transformation.Transformation(step_a, step_b)
        op_type = payload.get("operation_type")
        if op_type is not None:
            op = Operation(
                op_type,
                payload.get("operation_value"),
                payload.get("operation_side"),
            )
            T.operation = op
        T.update_validity(payload.get("validity"))
        T.update_logical(payload.get("logical"))
        T.update_desc_logic(payload.get("desc_logic"))
        T.transition_result = payload.get("transition_result")
        return T

    def _build_system_trace(self):
        records = []
        for step in self.steps:
            records.append(
                {
                    "step_num": getattr(step, "num", None),
                    "raw_step": step.raw_step,
                    "equation": getattr(step, "equation", None),
                }
            )
        return SystemOfEquations.build_work_trace(
            records, new_track_min_score=self.SYSTEM_NEW_TRACK_MIN_SCORE
        )

    def _build_system_tracks(self):
        tracks = {}
        step_by_num = {
            getattr(step, "num", None): step for step in self.steps if getattr(step, "num", None) is not None
        }
        for track_id, step_nums in self.system_trace.get("tracks_by_track_id", {}).items():
            tracks[track_id] = [
                step_by_num[n] for n in step_nums if n in step_by_num
            ]
        return tracks

    def _attach_track_transformations(self):
        step_by_num = {
            getattr(step, "num", None): step for step in self.steps if getattr(step, "num", None) is not None
        }

        for step in self.steps:
            step.transformation_to_next_step = None

        for track_id, track_steps in self.system_tracks.items():
            for step_a in track_steps:
                step_num = getattr(step_a, "num", None)
                if step_num is None:
                    continue
                nxt_num = self._track_next_step_num(step_num)
                if nxt_num is None:
                    continue
                step_b = step_by_num.get(nxt_num)
                if step_b is None or not step_a.equation or not step_b.equation:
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
            step_num = getattr(step, "num", None)
            assignment_meta = self.system_trace.get(
                "track_assignment_by_step_num", {}
            ).get(step_num, {})
            event = {
                "step_num": step_num,
                "raw_step": step.raw_step,
                "track_id": self._track_id_for_step_num(step_num),
                "track_prev_step_num": self._track_prev_step_num(step_num),
                "track_next_step_num": self._track_next_step_num(step_num),
                "track_assignment_mode": assignment_meta.get("mode"),
                "track_assignment_source_track_id": assignment_meta.get("source_track_id"),
                "track_assignment_source_step_num": assignment_meta.get("source_step_num"),
                "track_assignment_fallback_warning": assignment_meta.get(
                    "fallback_warning", False
                ),
                "track_assignment_warning_message": assignment_meta.get("warning_message"),
                "track_assignment_transition": assignment_meta.get("transition"),
                "track_assignment_confidence_score": assignment_meta.get("confidence_score"),
                "track_assignment_confidence_level": assignment_meta.get("confidence_level"),
                "track_assignment_confidence_reasons": assignment_meta.get(
                    "confidence_reasons", []
                ),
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
        if self.problem_form == "system" and self.diagnostic_inferred_system_mistake_edges():
            return False
        return True

    def _mistake_short_tag(self, mistake_step, T):
        """Single short tag for commentary; rich blurbs stay available for later demos."""
        return mistake_short_tag(self.task_kind, mistake_step, T)

    def _invalid_operation_string(self, T):
        return invalid_operation_string(T)

    def _invalid_soe_operation_string(self, step, T):
        soe_transition = None
        if getattr(step, "num", None) is not None:
            assign = self.system_trace.get("track_assignment_by_step_num", {}).get(
                step.num
            )
            if assign:
                soe_transition = assign.get("transition")
        return invalid_soe_operation_string(
            T, track_assignment_transition=soe_transition
        )

    def teacher_mistake_commentary_fragments(self):
        """
        Teacher-facing lines for Excel/commentary: step index, raw edge, short mistake tag.
        Example: ``mistake Prob2 Step3: 3x+9=24 -> 3x=16 ; equation mistake``
        """
        fragments = []
        if not self.processed_mistakes:
            return fragments
        p = self.problem_num if self.problem_num is not None else "?"
        for step in self.processed_mistakes:
            T = getattr(step, "transformation_to_next_step", None)
            nxt = step.next.raw_step if step.next else "<end>"
            tag = self._mistake_short_tag(step, T)
            if self.task_kind == "solve_system_of_equations":
                op = self._invalid_soe_operation_string(step, T)
                if not op:
                    disp = self.diagnostic_transition_display_for_step(step)
                    edge = f"{step.raw_step} -> {nxt}"
                    if disp and disp.strip() != edge.strip():
                        op = disp
            else:
                op = self._invalid_operation_string(T)
            line = (
                f"mistake Prob{p} Step{step.num}: {step.raw_step} -> {nxt} ; {tag}"
            )
            if op:
                line = f"{line}\n{op}"
            fragments.append(line)
        return fragments

    def excel_commentary_fragments(self):
        """
        Lines for Excel commentary: processed mistakes (tags from
        ``_mistake_short_tag``, e.g. equation mistake); for **system** problems with
        no processed mistakes, also append inferred combine edges as
        ``P{n}: <eq> ; <eq> -> <derived> ; SOE mistake`` (SOE-specific display only),
        plus a second line when the edge matches ``derived_events`` (elimination check).
        """
        base = self.teacher_mistake_commentary_fragments()
        if base:
            return base
        if self.problem_form == "system":
            inferred = self.diagnostic_inferred_system_mistake_edges()
            if inferred:
                p = self.problem_num if self.problem_num is not None else "?"
                out = []
                for edge in inferred:
                    line = f"P{p}: {edge} ; SOE mistake"
                    extra = self.soe_diagnostics.inferred_soe_commentary_supplement(edge)
                    if extra:
                        line = f"{line}\n{extra}"
                    out.append(line)
                return out
        return []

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
        return self.soe_diagnostics.system_context_transition_label(step, nxt)

    def _is_symbolic_solve_rewrite_edge(self, step, nxt):
        return self.soe_diagnostics.is_symbolic_solve_rewrite_edge(step, nxt)

    def _system_derived_attribution_for_transition(self, step, nxt):
        return self.soe_diagnostics.system_derived_attribution_for_transition(step, nxt)

    def diagnostic_system_mistake_trace(self):
        return self.soe_diagnostics.diagnostic_system_mistake_trace()

    def _track_id_for_step(self, step):
        step_num = getattr(step, "num", None)
        return self._track_id_for_step_num(step_num)

    def _track_id_for_step_num(self, step_num):
        if step_num is None:
            return None
        return self.system_trace.get("track_by_step_num", {}).get(step_num)

    def _track_prev_step_num(self, step_num):
        if step_num is None:
            return None
        return self.system_trace.get(
            "track_prev_step_num_by_step_num", {}
        ).get(step_num)

    def _track_next_step_num(self, step_num):
        if step_num is None:
            return None
        return self.system_trace.get(
            "track_next_step_num_by_step_num", {}
        ).get(step_num)

    def diagnostic_inferred_system_mistake_edges(self):
        return self.soe_diagnostics.diagnostic_inferred_system_mistake_edges()

    def _infer_bad_derived_system_edges(self):
        return self.soe_diagnostics.infer_bad_derived_system_edges()

    def _system_single_variable_assignment(self, equation):
        return self.soe_diagnostics.system_single_variable_assignment(equation)

    def _system_source_steps_for_derived_track_start(self, derived_step):
        return self.soe_diagnostics.system_source_steps_for_derived_track_start(derived_step)

    def _system_label_for_derived_track_start(self, derived_step):
        return self.soe_diagnostics.system_label_for_derived_track_start(derived_step)
        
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
    