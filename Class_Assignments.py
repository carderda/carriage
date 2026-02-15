#CARGO_GG Class_Assignments

import re
import os

# READ FILE
def read_file(filename):
    base_dir = os.path.dirname(__file__)
    full_path = os.path.join(base_dir, filename)

    with open(full_path, "r") as f:
        return f.read().splitlines()
    
# SPLIT INTO STUDENT ASSIGNMENTS
NAME_RE = re.compile(r"^Name:\s*(.+)$")
# save whatever matches (.+)
# ^ = start of line
# Name: = Name:
# \s* = blank space
# (.+) = Alex Algebra
# $ = end of line

# group(0) = entire match = "Name: Alex Algebra"
# group(1) = first capture = "Alex Algebra"

def split_into_students(lines):
    students = []
    current_name = None
    current_lines = []

    for line in lines:
        name_match = NAME_RE.match(line)
        # name_match = (.+)

        if name_match:
            # save previous student
            if current_name is not None:
                students.append((current_name, current_lines))

            # start new student
            current_name = name_match.group(1)
            current_lines = []
        else:
            if current_name is not None:
                current_lines.append(line)

    
    if current_name is None:
        raise StructuralError("No student name found.")
    
    # save last student
    students.append((current_name, current_lines))

    return students

"""
OUTPUT:
[
    ("Alex Algebra", [...lines...]),
    ("Bob Binomial", [...lines...])
]

"""

#SPLIT STUDENT ASSIGNMENT INTO STUDENT PROBLEMS
PROBLEM_RE = re.compile(r"^\s*(\d+)[\.\)]")
# save whatever matches (\d+)

def split_into_problems(student_lines):
# returns problems, a list of (current_problem_num, current_problem_lines) tuples;
# current_problem_lines a list of lines
    problems = []
    current_problem_num = None
    current_problem_lines = []

    for line in student_lines:
        match = PROBLEM_RE.match(line)
        # match = (\d+)

        if match:
            # save previous problem
            if current_problem_num is not None:
                problems.append((current_problem_num, current_problem_lines))

            # start new problem
            current_problem_num = int(match.group(1))
            current_problem_lines = []
        else:
            if current_problem_num is not None:
                current_problem_lines.append(line)

    if current_problem_num is None:
        raise StructuralError("No problems detected.")
        
    # save last problem
    problems.append((current_problem_num, current_problem_lines))

    return problems

# trim_problem() returns problem_work (input to Student_Problem)
def trim_problem(problem_lines):
    arrays = re.findall(r"\\begin{array}{.*?}(.*?)\\end{array}", problem_lines,re.DOTALL)

    steps = []

    for block in arrays:
        lines = block.split(r"\\")
        for line in lines:
            cleaned = line.replace(" ", "").strip()
            if cleaned:
                steps.append(cleaned)

    return steps

# EXECUTION
def load_class_work(filename="class_work.txt"):
    lines = read_file("class_work.txt")

    students = split_into_students(lines)

    class_trimmed = []

    for name, student_lines in students:
        problems = split_into_problems(student_lines)

        trimmed_problems = []

        for num, problem_lines in problems:
            untrimmed_problem = "\n".join(problem_lines)
            trimmed_problem = trim_problem(untrimmed_problem)
            trimmed_problems.append((num, trimmed_problem))

        # trimmed_problems = [(1, ["x+8=6", "-8=-8", "x=-2"]), (2, [...]), ...]
        # note that the steps have not yet been initialized as Student_Step ,
        # so operations are still included

        class_trimmed.append((name, trimmed_problems))

    # class_trimmed = [("Alex Algebra", [(1, ["x+8=6", "-8=-8", "x=-2"]), (2, [...]), ...])]), ("Bob Binomial", [1, ...])

    return class_trimmed

print(load_class_work())


    




class ParseError(Exception):
    pass

class StructuralError(ParseError):
    pass

class ProblemError(ParseError):
    pass

class StepError(ParseError):
    pass
