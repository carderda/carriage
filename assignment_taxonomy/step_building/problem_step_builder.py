"""Build the Problem step list from raw LaTeX work lines."""

import logging

from assignment_taxonomy.Step import Step
from assignment_taxonomy.step_building.raw_work_lines import iter_cleaned_step_lines
from tasks.MathLinePolicy import expand_compound_step_line

logger = logging.getLogger(__name__)


class ProblemStepBuilder:
    """Parse ``problem.raw_work`` into ``problem.steps``."""

    def __init__(self, problem):
        self.problem = problem

    def build(self):
        seen_system_equation_signatures = set()
        for line in iter_cleaned_step_lines(self.problem.raw_work):
            for step_text in expand_compound_step_line(
                line, self.problem.problem_form
            ):
                step = Step(
                    step_text,
                    prefer_form=self.problem.problem_form,
                    print_flag=self.problem.print_flag,
                )
                if not step.math_object:
                    logger.debug("discarding non-math step line: %s", step_text)
                    continue
                if self.problem.soe.should_ignore_duplicate_system_rewrite(
                    step, seen_system_equation_signatures
                ):
                    self.problem.ignored_system_rewrite_steps.append(step.raw_step)
                    logger.debug(
                        "ignoring repeated system rewrite step: %s", step.raw_step
                    )
                    continue
                self.problem.steps.append(step)
                self.problem.soe.note_accepted_system_step(
                    step, seen_system_equation_signatures
                )
