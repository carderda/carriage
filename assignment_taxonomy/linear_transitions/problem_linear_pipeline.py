"""Linear (non-SOE) transition attachment for Problem."""

import transformation_assessment.TransformationAnalyzer as TransformationAnalyzer

from assignment_taxonomy.linear_transitions.linear_transition_codec import (
    hydrate_transformation,
    serialize_transition_payload,
)
from assignment_taxonomy.linear_transitions.problem_linear_constants import (
    EXPRESSION_TASK_KINDS,
)
from caching.TransitionCacheService import TransitionCacheService


class ProblemLinearPipeline:
    """
    Attach cached linear transitions between consecutive steps for non-SOE tasks.

    Equation tasks use ``solve_for_variable``; expression tasks are listed in
    :data:`EXPRESSION_TASK_KINDS`.
    """

    def __init__(self, problem):
        self.problem = problem

    def attach_transformations(self):
        for step in self.problem.steps:
            if not step.next:
                continue
            if not step.math_object or not step.next.math_object:
                continue

            task_kind = self.problem.task_kind
            if task_kind == "solve_for_variable":
                transition_kind = "equation"
            elif task_kind in EXPRESSION_TASK_KINDS:
                transition_kind = "expression"
            else:
                raise ValueError(f"Unsupported task kind: {task_kind}")

            transition = self._cached_transition(step, step.next, transition_kind)
            step.update_transformation_to_next_step(transition)

    def _cached_transition(self, step_a, step_b, transition_kind):
        def _compute_payload():
            if transition_kind == "equation":
                analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(
                    step_a, step_b
                )
            else:
                analyzer = TransformationAnalyzer.ExpressionTransformationAnalyzer(
                    step_a, step_b
                )
            return serialize_transition_payload(analyzer)

        if transition_kind == "equation":
            payload = TransitionCacheService.get_or_compute_linear_eq_transition(
                step_a, step_b, _compute_payload
            )
        else:
            payload = TransitionCacheService.get_or_compute_expression_transition(
                step_a, step_b, _compute_payload
            )
        return hydrate_transformation(step_a, step_b, payload)
