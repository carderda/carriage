# CARGO_GG                                                             Student

class Student:
    def __init__(self, name, assignment=[]):
        self.name = name
        self.assignments = [] # capable of storing all StudentAssignments,
                              # but for pilot, only one entry per run
        if assignment is not None:
            self.add_assignment(assignment)


    def add_assignment(self, assignment):
        self.assignments.append(assignment) 