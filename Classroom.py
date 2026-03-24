# CARGO_GG                                                             Classroom

from StudentAssignment import StudentAssignment
from Student import Student

# THE HUB

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
Classroom
 ├── [Student1, Student2, ...]
 │      ├── name
 │      ├── [StudentAssignment1, StudentAssignment2, ...]
 │      │       └── [Problem1, Problem2, ...]
 │      │               ├── [Step1, Step2, ...]
 │      │               │     ├── MathObject (Equation | Expression)                
 │      │               │     └── Transformation
 │      │               │              ├── Operation
 |      │               |              └── TransformationMistake (potentially)
 │      │               └── ProcessedMistakes
 |      └── StudentExcel
 └── ExcelReport
 

 Domain primitives
    Equation
    Expression
    Operation

Domain structures
    Step
    Transformation

Aggregates
    Problem
    StudentAssignment
    Classroom
"""

class Classroom:
    def __init__(self, raw_data_class, roster, class_hour):

        self.class_hour = class_hour

        assignment_lookup = {
            name: StudentAssignment(name, problems)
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