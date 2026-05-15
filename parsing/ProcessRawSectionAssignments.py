# CARGO_GG                                        ProcessRawSectionAssignments

"""
future: preserve full Mathpix confidence list per line. of the form

{
    "latex_styled": "2x + 3 = 7",
    "confidence": 0.94,
    "latex_list": [
        {"latex": "2x + 3 = 7", "confidence": 0.94},
        {"latex": "2x + 3 = 1", "confidence": 0.04},
        {"latex": "2x + 3 - 7", "confidence": 0.02}
    ]
}
"""

# This module is the ONLY layer allowed to read raw section files.
# All downstream modules receive structured data only.


#                                                                 DATA STRUCTURES
# raw_data_class of the form:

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
# take in raw latex (for 1+ classes of one section), 
# output:
#   raw_data_section = [(AA1, problems), (BB1, problems), ... (AA2, problems), ...]
#   raw_data_class = [(Alex Algebra, problems), (Bob Binomial, problems)]
#   raw_data_class is output from load_section_work()
#   problems is output from split_into_problems()

#                                         ProcessRawSectionAssignments.py OWNS
#
#

#                                 ProcessRawSectionAssignments.py DOES NOT OWN
#

#                                                                     FUNCTIONS
# read_file()
# load_roster()  
# load_section_work()
# group_into_classes()
# split_into_students()
# split_into_problems()

#                                                 global functions & MAIN CLASSES
# N/A

#                                                                          ERRORS
# StructuralError: missing names/problems
# ProblemError: empty problem

#                                                                DATA FLOW IN/OUT
# in: one latex text file for a **section** export (may contain multiple
#     `Class: …` hours and many students)
# out: raw_data_section / raw_data_class shapes from load_section_work() —
#      organized by class hour, then student & line; steps not yet graded


#                                                                   ASSUMPTIONS
# • each problem has at least one step
# • work proceeds vertically, with one step per line
# • problems numbered sequentially
# • student names precede problems, of the form Name: ___
# 

#################################################################################

import re
import os
from tasks.MathLinePolicy import expand_compound_step_line
from tasks.MathTask import build_math_task, normalize_task_kind
import logging

logger = logging.getLogger(__name__)

TASK_LINE_RE = re.compile(r"^\s*(?:#\s*)?task:\s*(.+?)\s*$", re.IGNORECASE)

#################################################################################
#                                                                       READ FILE
def read_file(path):
    # Resolve relative paths from repo root so module moves do not break data lookups.
    # This file now lives under parsing/, but data paths are still project-root relative.
    repo_root = os.path.dirname(os.path.dirname(__file__))
    full_path = os.path.join(repo_root, path)

    with open(full_path, "r") as f:
        return f.read().splitlines()
#################################################################################
#                                                                     LOAD ROSTER

def load_roster(filename):
    """
    input:
        Class: 1st Hour
        Alex Algebra
        Bob Binomial

        Class: 5th Hour
        Amanda Arithmetic
    
    output:
        {
            "1st_hour": ["Alex Algebra", "Bob Binomial"],
            "5th_hour": ["Amanda Arithmetic"]
        }
    """
    lines = read_file(filename)
    roster = {}
    current_class = None

    for line in lines:
        line = line.strip()
        if not line:
            continue
        class_match = CLASS_RE.match(line)
        if class_match:
            current_class = normalize_class_hour(class_match.group(1))
            roster[current_class] = []
        elif current_class is not None:
            roster[current_class].append(line)

    return roster

#################################################################################
#                                               IDENTIFY ASSIGNMENT TYPE & NUMBER

def identify_assignment_type_and_number(lines):

    HW_RE = re.compile(r"^HW\s*(.+)$", re.MULTILINE)
    ICW_RE = re.compile(r"^ICW\s*(.+)$", re.MULTILINE)
    EXAM_RE = re.compile(r"^Exam\s*(.+)$", re.MULTILINE)
    
    for line in lines:
        m = HW_RE.match(line)
        if m:
            return ("HW", m.group(1).strip())
        m = ICW_RE.match(line)
        if m:
            return ("ICW", m.group(1).strip())
        m = EXAM_RE.match(line)
        if m:
            return ("EXAM", m.group(1).strip())

    raise ValueError("CANNOT IDENTIFY ASSIGNMENT TYPE")

#################################################################################
#                                                              SPLIT INTO CLASSES
CLASS_RE = re.compile(r"^Class:\s*(.+)$")
# save whatever matches (.+)
# consider modifying this to allow for "1st" or "1st hour"

def normalize_class_hour(class_hour):
    i = 1
    while str(i) not in class_hour and i <= 8:
        i+=1
    hour = str(i)
    if hour == "1":
        hour += "st"
    elif hour == "2":
        hour += "nd"
    elif hour == "3":
        hour += "rd"
    else:
        hour += "th"
    return f"{hour}_hour"

def group_into_classes(lines):
    """
    input:
        lines is read_file(path)
    
    output:
        {
            "1st Hour": [...lines...],
            "5th Hour": [...lines...],
            "7th Hour": [...lines...]
        }
    """

    classes = {}
    current_class = None

    for line in lines:
        class_match = CLASS_RE.match(line)
        if class_match:
            current_class = normalize_class_hour(class_match.group(1))
            if current_class not in classes:
                classes[current_class] = []
        else:
            if current_class is not None:
                classes[current_class].append(line)

    if not classes:
        raise StructuralError("NO CLASS HEADER FOUND")
    
    return classes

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
      list of lines: [lines1, lines5, lines7]
      from output of group_into_classes:
      {
            "1st Hour": [...lines1...],
            "5th Hour": [...lines5...],
            "7th Hour": [...lines7...]
        }
                                                                       
     output:
          [
              ("Alex Algebra", [...untrimmed, unprocessed lines...),
              ("Bob Binomial", [...untrimmed, unprocessed lines...]),
              ...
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

def _validated_task_kind(raw_label):
    if raw_label is None or not str(raw_label).strip():
        return None
    normalized = normalize_task_kind(raw_label)
    try:
        build_math_task(normalized)
    except ValueError:
        logger.warning("unknown Task label %r — ignoring", raw_label)
        return None
    return normalized


def split_into_problems(student_lines):
    """ 
    split student_lines into problems; problems a list of (num, ["l1","l2","l3"], task_kind) tuples.
    task_kind is None unless a line matching ``Task: <kind>`` appears in that problem block.
    Compound-line expansion uses the known task's form once ``Task:`` has been seen; lines before
    that use the conservative ``problem_form=None`` rule. :class:`~assignment_taxonomy.Problem.Problem`
    still requires a resolved task_kind (explicit ``Task:`` and/or rubric default from the gradebook).

    input:
        student_lines
    
    output:
        problems = [(1, ["line1", ...], "solve_for_variable"), (2, [...], None), ...]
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
                expansion_form = None
                if current_problem_task:
                    expansion_form = build_math_task(
                        current_problem_task
                    ).expected_form()
                expanded_lines = expand_compound_step_line(line, expansion_form)
                current_problem_lines.extend(expanded_lines)

    if current_problem_num is None:
        raise StructuralError("No problems detected.")
        
    # save last problem
    problems.append((current_problem_num, current_problem_lines, current_problem_task))

    return problems

#################################################################################
#                                                                       EXECUTION
def load_section_work(filename):
    logger.debug("load_section_work: filename=%s", filename)
    """                                                               
    input:
      filename, a text file (latex)
                                                                      
    output:
      raw_data_section = [(AA1, problems), (BB1, problems), ..., (AA2, problems), ...]
      problems is output from split_into_problems()
    """
    
    lines = read_file(filename)

    assignment_type, assignment_number = identify_assignment_type_and_number(lines)

    classes_work = group_into_classes(lines)

    result = {}
    for class_name, class_lines in classes_work.items():
        students_work = split_into_students(class_lines)
        raw_data = []
        for name, student_lines in students_work:
            problems = split_into_problems(student_lines)
            raw_data.append((name, problems))
        result[class_name] = raw_data

    return result, assignment_type, assignment_number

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
