# CARGO_GG                                                      ClassAssignments

# Parsing helpers for a **single-class** LaTeX text export: read_file,
# split_into_students, split_into_problems, load_class_work.
# Task-line parsing reuses TASK_LINE_RE / _validated_task_kind from
# ProcessRawSectionAssignments so labels stay aligned with the main pipeline.
#
# Full **section** files (HW/ICW/EXAM header, roster, multiple `Class: …` hours)
# are owned by ProcessRawSectionAssignments.py — not this module.

#                                                                 DATA STRUCTURES
# output, raw_data_class, of the form:
# raw_data_class:
#   [
#       ("Alex Algebra",
#           [
#               (1, ["2x+3=7", "2x=4", "x=2"]),
#               (2, [...]),
#                ...
#           ]
#       ),

#       ("Bob Binomial",
#           [
#               (1, ["2x+3=7", "2x=4", "x=2"]),
#               (2, [...]),
#                ...
#           ]
#       ),
#       ...
#   ]

#                                                                  ROLE IN SYSTEM
# take in raw latex (for one class file),
# output:
#   raw_data_class = [(Alex Algebra, problems), (Bob Binomial, problems)]
#   raw_data_class is output from load_class_work()
#   problems is output from split_into_problems()

#                                                   ClassAssignments.py OWNS
# read_file()
# split_into_problems()
# split_into_students()
# load_class_work()

#                                               ClassAssignments.py DOES NOT OWN
# section roster, multi-hour grouping, assignment-type header parsing

#                                                                       FUNCTIONS
# read_file()
# split_into_students()
# load_class_work()

#                                                 global functions & MAIN CLASSES
# N/A

#                                                                          ERRORS
# StructuralError: missing names/problems
# ProblemError: empty problem

#                                                                DATA FLOW IN/OUT
# in: one latex text file for a single class export
# out: raw_data_class — organized by student & line;
#      lines not yet filtered; still carry student-written steps (not yet graded)

#                                                                   ASSUMPTIONS
# • each problem has at least one step
# • work proceeds vertically, with one step per line
# • problems numbered sequentially
# • student names precede problems, of the form Name: ___
#

#################################################################################

import re
import os
import logging

from parsing.ProcessRawSectionAssignments import TASK_LINE_RE, _validated_task_kind

logger = logging.getLogger(__name__)

#################################################################################
#                                                                       READ FILE
def read_file(path):
    # Resolve paths from repo root so module relocation under models/ stays stable.
    repo_root = os.path.dirname(os.path.dirname(__file__))
    full_path = os.path.join(repo_root, path)

    with open(full_path, "r") as f:
        return f.read().splitlines()
    
#################################################################################
#                                                  SPLIT INTO STUDENT ASSIGNMENTS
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
    """
    input:
      lines
      lines is read_file(path)
                                                                       
     output:
          [
              ("Alex Algebra", [...lines...]),
              ("Bob Binomial", [...lines...])
          ]
    """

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

#################################################################################
#                                   SPLIT STUDENT ASSIGNMENT INTO STUDENT PROBLEMS

PROBLEM_RE = re.compile(r"^\s*(\d+)[\.\)]")
# save whatever matches (\d+)

def split_into_problems(student_lines):
    """ 
    split student_lines into problems; problems a list of (num, ["l1", "l2", "l3"]) tuples

    input:
        student_lines
    
    output:
        problems = [(1, ["line1", "line2", ...], None), ...]
    """
    
    problems = []
    current_problem_num = None
    current_problem_lines = []
    current_problem_task = None

    for line in student_lines:
        match = PROBLEM_RE.match(line)
        # match = (\d+)

        if match:
            # save previous problem
            if current_problem_num is not None:
                if not current_problem_lines:
                    raise ProblemError(f"Problem {current_problem_num} has no steps.")
                problems.append(
                    (current_problem_num, current_problem_lines, current_problem_task)
                )

            # start new problem
            current_problem_num = int(match.group(1))
            current_problem_lines = []
            current_problem_task = None
        else:
            if current_problem_num is not None:
                task_match = TASK_LINE_RE.match(line.strip())
                if task_match:
                    current_problem_task = _validated_task_kind(task_match.group(1))
                    continue
                current_problem_lines.append(line)

    if current_problem_num is None:
        raise StructuralError("No problems detected.")
        
    # save last problem
    problems.append((current_problem_num, current_problem_lines, current_problem_task))

    return problems

#################################################################################
#                                                                       EXECUTION
def load_class_work(filename):
    logger.debug("load_class_work: filename=%s", filename)
    """                                                               
    input:
      filename, a text file (latex)
                                                                      
    output:
      raw_data_class = [(Alex Algebra, problems), (Bob Binomial, problems)]
      problems is output from split_into_problems()
    """
    
    lines = read_file(filename)

    students_work = split_into_students(lines)

    raw_data_class = []

    for name, student_lines in students_work:
        problems = split_into_problems(student_lines)

        raw_data_class.append((name, problems))

    return raw_data_class

#################################################################################
#                                                                          ERRORS

class ParseError(Exception):
    pass

class StructuralError(ParseError):
    pass

class ProblemError(ParseError):
    pass

class StepError(ParseError):
    pass
