"""Single entry point for SOE behavior on :class:`assignment_taxonomy.Problem.Problem`."""

from assignment_taxonomy.system_of_equations import problem_soe_step_filter
from assignment_taxonomy.system_of_equations.problem_soe_diagnostics import (
    ProblemSOEDiagnostics,
)
from assignment_taxonomy.system_of_equations.problem_soe_orchestrator import (
    ProblemSOEOrchestrator,
)


class ProblemSOEPipeline:
    def __init__(self, problem):
        self.problem = problem
        self.orchestrator = ProblemSOEOrchestrator(problem)
        self.diagnostics = ProblemSOEDiagnostics(problem)

    def setup(self):
        self.orchestrator.setup_system_state()

    def should_ignore_duplicate_system_rewrite(self, step, seen_signatures):
        return problem_soe_step_filter.should_ignore_duplicate_system_rewrite(
            self.problem.task_kind, step, seen_signatures
        )

    def note_accepted_system_step(self, step, seen_signatures):
        problem_soe_step_filter.note_accepted_system_step(
            self.problem.task_kind, step, seen_signatures
        )
