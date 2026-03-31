# CARGO_GG                                             ProcessRawClassAssignments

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

# This module is the ONLY layer allowed to read raw class files.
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

#                                              ProcessRawClassAssignments.py OWNS
#
#

#                                      ProcessRawClassAssignments.py DOES NOT OWN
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
# in: latex text file for class
#   * so at this point, it's already been divided into {num_classes}
#     many raw latex text files
# out: raw_data_class
#   * now organized by student & line
#           ** lines not yet filtered; still have student written transformations


#                                                                   ASSUMPTIONS
# • each problem has at least one step
# • work proceeds vertically, with one step per line
# • problems numbered sequentially
# • student names precede problems, of the form Name: ___
# 

#################################################################################

import re
import os

#################################################################################
#                                                                       READ FILE
def read_file(path):
    base_dir = os.path.dirname(__file__) # directory of this .py file
    full_path = os.path.join(base_dir, path)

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

def expand_compound_step_line(line):
    """
    expand a single raw line into one or more step lines

    input:
        line (string)
    output:
        list of step lines (strings)

    example:
        "5x+7+x-9 = 6x+7-9=6x-2"
    becomes:
        ["5x+7+x-9 = 6x+7-9", "6x+7-9 = 6x-2"]

    if the line does not contain a chained equality, return it unchanged
    """
    if line is None:
        return []

    raw = line.strip()
    if not raw:
        return []

    # only expand true chained equalities; preserve inequalities like <= or >=
    if raw.count("=") < 2 or "<=" in raw or ">=" in raw:
        return [line]

    parts = [part.strip() for part in raw.split("=")]
    parts = [part for part in parts if part]
    if len(parts) < 3:
        return [line]

    expanded = []
    for i in range(len(parts) - 1):
        expanded.append(f"{parts[i]} = {parts[i+1]}")
    return expanded

def split_into_problems(student_lines):
    """ 
    split student_lines into problems; problems a list of (num, ["l1", "l2", "l3"]) tuples

    input:
        student_lines
    
    output:
        problems = [(1, ["line1", "line2", ...]), (2, ["l1", "l2", ...]), ...]
    """
    
    problems = []
    current_problem_num = None
    current_problem_lines = []

    for line in student_lines:
        match = PROBLEM_RE.match(line)
        # match = (\d+)

        if match:
            # save previous problem
            if current_problem_num is not None:
                if not current_problem_lines:
                    raise ProblemError(f"Problem {current_problem_num} has no steps.")
                problems.append((current_problem_num, current_problem_lines))

            # start new problem
            current_problem_num = int(match.group(1))
            current_problem_lines = []
        else:
            if current_problem_num is not None:
                expanded_lines = expand_compound_step_line(line)
                current_problem_lines.extend(expanded_lines)

    if current_problem_num is None:
        raise StructuralError("No problems detected.")
        
    # save last problem
    problems.append((current_problem_num, current_problem_lines))

    return problems

#################################################################################
#                                                                       EXECUTION
def load_section_work(filename):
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
