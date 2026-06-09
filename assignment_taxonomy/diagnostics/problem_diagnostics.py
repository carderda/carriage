"""Canonical and teacher-facing mistake-edge diagnostics for Problem."""


class ProblemDiagnostics:
    """
    Dev/canonical diagnostics adapter for Problem.

    Owns transition keys, detected-edge lists, and teacher-facing display strings.
    SOE-specific trace and inferred-edge logic stays on ``problem.soe.diagnostics``.
    """

    def __init__(self, problem):
        self.problem = problem

    def transition_key_for_step(self, step):
        """Canonical key used for expectation matching in diagnostics."""
        T = getattr(step, "transformation_to_next_step", None)
        if T is not None and getattr(T, "step_b", None) is not None:
            nxt = T.step_b.raw_step
        else:
            nxt = step.next.raw_step if step.next else "<NO NEXT STEP>"
        return f"{step.raw_step} -> {nxt}"

    def detected_mistake_edges(self):
        """Canonical detected mistake edges in chronological order."""
        return [
            self.transition_key_for_step(step)
            for step in self.problem.processed_mistakes
        ]

    def detected_mistake_edges_by_role(self):
        """
        Partition detected mistakes into:
        - causal: first detected student-caused edge (S -> S*)
        - downstream: later departures from the student branch (S* -> S**, ...)
        """
        edges = self.detected_mistake_edges()
        if not edges:
            return {"causal": [], "downstream": []}
        return {"causal": [edges[0]], "downstream": edges[1:]}

    def transition_display_for_step(self, step):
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

        if self.problem.problem_form == "system":
            label = self.problem.soe.diagnostics.system_context_transition_label(
                step, nxt
            )
            if label:
                return label
            return self.transition_key_for_step(step)

        return self.transition_key_for_step(step)

    def system_mistake_trace(self):
        return self.problem.soe.diagnostics.diagnostic_system_mistake_trace()

    def inferred_system_mistake_edges(self):
        return self.problem.soe.diagnostics.diagnostic_inferred_system_mistake_edges()
