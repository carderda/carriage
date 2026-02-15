# CARGO_GG Classroom.py

import Class_Assignments
from Student_Problem import Student_Problem


class Classroom:
    def __init__(self, filename="class_work.txt"):
        raw_data = Class_Assignments.load_class_work(filename)
        self.students = []

        for name, problems in raw_data:
            student = Student(name, problems)
            self.students.append(student)


class Student:
    def __init__(self, name, problems):
        self.name = name
        self.problems = [
            Student_Problem(problem_work)
            for num, problem_work in problems
        ]

classroom = Classroom()

print(classroom)

