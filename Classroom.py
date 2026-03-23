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
    def __init__(self, raw_data_class, roster, class_hour):
        # roster of the form
        """
        # data/algI_roster.txt
        Class: 1st Hour
        Alex Algebra
        Bob Binomial
        Carol Calculus

        Class: 5th Hour
        Amanda Arithmetic
        Billie Bijective
        
        """
        self.class_hour = class_hour
        self.students = roster

        # raw_data_class = [(AA, problems), (BB, problems)]
        # already parsed by ProcessRawClassAssignments
        self.student_assignments = [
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
            student_assignment.report()
            for student_assignment in self.student_assignments
        )

    def transformation_report(self):
        return [s.transformation_matrix() for s in self.student_assignments]
    
    def mistake_report(self):
        return [s.mistake_matrix() for s in self.student_assignments]
        
    def mistake_stats():
        pass
    
    def __iter__(self):
        return iter(self.student_assignments)

    def __repr__(self):
        return self.full_report()