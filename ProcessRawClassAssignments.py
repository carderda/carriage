# CARGO_GG                                             ProcessRawClassAssignments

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
#   raw_data_section is 
#   raw_data_class = [(Alex Algebra, problems), (Bob Binomial, problems)]
#   raw_data_class is output from load_section_work()
#   problems is output from split_into_problems()

#                                              ProcessRawClassAssignments.py OWNS
#
#

#                                      ProcessRawClassAssignments.py DOES NOT OWN
#

#                                                                       FUNCTIONS
# read_file()
# load_section_work()
# split_into_classes()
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
#                                                              SPLIT INTO CLASSES
CLASS_RE = re.compile(r"^Class:\s*(.+)$")
# save whatever matches (.+)
# consider modifying this to allow for "1st" or "1st hour"

def split_into_classes(lines):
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
    current_lines = []

    for line in lines:
        class_match = CLASS_RE.match(line)
        if class_match:
            if current_class is not None:
                classes[current_class] = current_lines
            current_class = class_match.group(1)
            current_lines = []
        else:
            if current_class is not None:
                current_lines.append(line)

    if current_class is None:
        raise StructuralError("No class header found.")
    
    # save last class
    classes[current_class] = current_lines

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
      lines from output of split_into_classes:
      {
            "1st Hour": [...lines...],
            "5th Hour": [...lines...],
            "7th Hour": [...lines...]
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
                current_problem_lines.append(line)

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
    class_work = split_into_classes(lines)

    result = {}
    for class_name, class_lines in class_work.items():
        students_work = split_into_students(class_lines)
        raw_data = []
        for name, student_lines in students_work:
            problems = split_into_problems(student_lines)
            raw_data.append((name, problems))
        result[class_name] = raw_data

    return result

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
