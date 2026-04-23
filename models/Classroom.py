# CARGO_GG                                                             Classroom

from models.StudentAssignment import StudentAssignment
from models.Student import Student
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

        assignment_lookup = {
            name: StudentAssignment(
                name,
                problems,
                print_flag=self.print_flag,
            )
            for name, problems in raw_data_class
        }

        # roster of the form
        # ['Alex Algebra', 'Bob Binomial', 'Carol Calculus']
        self.students = [Student(name, assignment_lookup.get(name)) for name in roster]

        # raw_data_class = [(AA, problems), (BB, problems)]
        self.all_assignments = [sa for student in self.students
                                for sa in student.assignments]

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