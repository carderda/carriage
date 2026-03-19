# CARGO_GG                                                             Student

class Student:
    def __init__(self, name):
        self.name = name
        self.assignments = [] # capable of storing all StudentAssignments,
                              # but for pilot, only one entry per run

    def add_assignment(self, assignment):
        self.assignments.append(assignment) 