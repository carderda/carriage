# CARGO_GG                                                             Classroom

from models.StudentAssignment import StudentAssignment
from models.Student import Student
from assignment_taxonomy.Problem import Problem
from caching.TransitionCacheService import TransitionCacheService
import multiprocessing as mp
import os
import logging

logger = logging.getLogger(__name__)

# THE HUB

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
Classroom
 ├── [Student1, Student2, ...]
 │      ├── name
 │      ├── [StudentAssignment1, StudentAssignment2, ...]
 │      │       └── [Problem1, Problem2, ...]        ← problem_num selects rubric (task kind)
 │      │               ├── MathTask (on Problem)
 │      │               │     solve_for_variable | simplify_expression | solve_system_of_equations
 │      │               ├── [Step1, Step2, ...]      ← each line: Equation *or* Expression
 │      │               │     ├── Equation  (solve / system tracks — one eq per step)
 │      │               │     ├── Expression (simplify)
 │      │               │     └── Transformation (edge Step_{i} → Step_{i+1}; on system tasks, per track)
 │      │               │              ├── Operation
 │      │               │              └── TransformationMistake (optional)
 │      │               ├── system_tracks (Problem; solve_system_of_equations only)
 │      │               └── ProcessedMistakes   ← derived from mistaken Step edges
 │      └── StudentExcel
 └── ExcelReport

 Supporting / analysis (not owned by Step as “the line type”)
    SystemOfEquations  — multi-line system snapshot / transition helpers
    EquationTransitionResult — normalized equation-edge facts for higher layers

 Domain primitives
    Equation
    Expression
    Operation

 Domain structures
    Step
    Transformation
    MathTask

 Aggregates
    Problem
    StudentAssignment
    Classroom
"""

class Classroom:
    def __init__(self, raw_data_class, roster, class_hour, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()

        self.class_hour = class_hour
        logger.debug("Classroom init: %s roster=%d submissions=%d", class_hour, len(roster), len(raw_data_class))

        assignment_lookup = self._build_assignment_lookup(raw_data_class)

        # roster of the form
        # ['Alex Algebra', 'Bob Binomial', 'Carol Calculus']
        self.students = [Student(name, assignment_lookup.get(name)) for name in roster]

        # raw_data_class = [(AA, problems), (BB, problems)]
        self.all_assignments = [sa for student in self.students
                                for sa in student.assignments]

    def _build_assignment_lookup(self, raw_data_class):
        if len(raw_data_class) <= 1:
            return {
                name: StudentAssignment(name, problems, print_flag=self.print_flag)
                for name, problems in raw_data_class
            }

        workers = max(1, min(len(raw_data_class), (os.cpu_count() or 2) - 1))
        rubric = dict(Problem.TASK_KIND_BY_NUMBER)
        scope = TransitionCacheService.get_active_scope()
        payload = [
            (name, problems, self.print_flag, rubric, scope)
            for name, problems in raw_data_class
        ]
        try:
            ctx = mp.get_context("spawn")
            with ctx.Pool(processes=workers) as pool:
                built = pool.map(_build_student_assignment_worker, payload)
            return {name: assignment for name, assignment in built}
        except Exception:
            logger.exception("Parallel student analysis failed; falling back to serial.")
            return {
                name: StudentAssignment(name, problems, print_flag=self.print_flag)
                for name, problems in raw_data_class
            }

    def full_report(self):
        # later, want to summarize:
        # successes
        #   • student strengths, functional skills, intelligent moves
        #
        # mistakes
        #   • mistakes report

        return "\n\n\n".join(
            sa.report()
            for student in self.students
            for sa in student.assignments
        )

    def transformation_report(self):
        return [sa.transformation_matrix()
                for student in self.students
                for sa in student.assignments]
    
    def mistake_report(self):
        return [s.mistake_matrix() for s in self.student_assignments]
        
    def mistake_stats():
        pass
    
    def __iter__(self):
        return iter(self.student_assignments)

    def __repr__(self):
        return self.full_report()

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)


def _build_student_assignment_worker(payload):
    name, problems, print_flag, rubric, scope = payload
    Problem.configure_task_rubric(rubric)
    TransitionCacheService.set_active_scope(scope)
    assignment = StudentAssignment(name, problems, print_flag=print_flag)
    return name, assignment