# CARGO_GG                                                             Classroom

from StudentAssignment import StudentAssignment

# THE HUB

"""
Feb 4th, 2026 <- happy birthday CargoGetGraded ! :)
"""

"""
Classroom
 ├── Student
 │      ├── name
 │      ├── [StudentAssignment1, StudentAssignment2, ...]
 │      │       └── Problem
 │      │               ├── Step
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
    def __init__(self, raw_data_class):
        # raw_data_class = [(AA, problems), (BB, problems)]
        # already parsed by ProcessRawClassAssignments
        self.students = [
            StudentAssignment(name, problems)
            for name, problems in raw_data_class
        ]

    def full_report(self):
        # later, want to summarize:
        # successes
        #   • student strengths, functional skills, intelligent moves
        #
        # mistakes
        #   • mistakes report

        return "\n\n\n".join(
            student.report()
            for student in self.students
        )

    def transformation_report(self):
        return [s.transformation_matrix() for s in self.students]
    
    def mistake_report(self):
        return [s.mistake_matrix() for s in self.students]
        
    def mistake_stats():
        pass
    
    def __iter__(self):
        return iter(self.students)

    def __repr__(self):
        return self.full_report()