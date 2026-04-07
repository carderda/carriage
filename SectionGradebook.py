# CARGO_GG                                                             SectionGradebook

"""
ROLE: Take in class data (from ProcessRawClassAssignments), & initializes Classroom. 
      Later, it will update Classroom, but because I currently do one entry per run, 
      each run greates fresh Classroom objects from scratch.

      
ATTRIBUTES:
Sections, & Classroom is an attribute of Sections


METHODS:
full_report

NOT DIRECT ATTRIBUTES:


INVARIANTS:
    each Classroom in self.classrooms in the same section (e.g. AlgI)
    len(self.classrooms) >= 1
"""

###############################################################################################

#                                                                               DATA STRUCTURES
# instance of SectionGradebook class of the form:
#
#                          -
#       (Classroom1, Classroom2, ...)
#
#   self.classrooms = dictionary of Classrooms
# 
#   see Classroom.py for info on Classroom


#                                                                                ROLE IN SYSTEM
# Gradebook for classes in the same section; next step is to make Gradebook for all sections (post pilot)


#                                                                         SectionGradebook OWNS
# class SectionGradebook
# class Classroom


#                                                                 SectionGradebook DOES NOT OWN
# 

#                                                                     SectionGradebook OWNED BY
# 

#                                                                                     FUNCTIONS
# 

#                                                                                        ERRORS
# 

#                                                                              DATA FLOW IN/OUT
# in: text files
#   * 
# out: Excel Sheet updated
#   * 


#                                                                                   ASSUMPTIONS
# 

###############################################################################################

import ProcessRawSectionAssignments
from Classroom import Classroom
from ExcelReport import ExcelReport
from Problem import Problem
import re
import logging

logger = logging.getLogger(__name__)

SECTION_FILE = "data/algI_raw_section_assignments/algI_raw_expression.txt"
SECTION_ROSTER = "data/algI_roster.txt"

# Pilot teacher rubric: problem number -> task kind
# task kind options:
# - solve_for_variable
# - simplify_expression
# - solve_system_of_equations
PILOT_PROBLEM_TASK_LOOKUP = {}

"""
PILOT_PROBLEM_TASK_LOOKUP = {
    1: "solve_for_variable",
    2: "simplify_expression",
    3: "solve_system_of_equations",
}
"""

class SectionGradebook:
    def __init__(self, filename=SECTION_FILE, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("SectionGradebook init: filename=%s", filename)
        try:
            raw_section_data, assignment_type, assignment_number = ProcessRawSectionAssignments.load_section_work(filename)
            roster = ProcessRawSectionAssignments.load_roster(SECTION_ROSTER)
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
            
        except ValueError as e:
            logger.info("could not load file %s", e)
            logger.info("ensure file starts with 'HW #, ICW #, or EXAM #'")
            return
        self.assignment_type = assignment_type
        self.assignment_number = assignment_number

        # Pilot: teacher rubric selected task kind by problem number.
        Problem.configure_task_rubric(PILOT_PROBLEM_TASK_LOOKUP)

        self.classrooms = {
            class_hour: Classroom(
                raw_data,
                roster.get(class_hour, []),
                class_hour,
                print_flag=self.print_flag,
            )
            for class_hour, raw_data in raw_section_data.items()
        }

    def full_report(self):
        # hello update class_hour so that it takes
        # 1, 1st Hour, 1st & normalizes it to 1st_hour
        # this will help in naming the file; see ExcelReport
        for class_hour, classroom in self.classrooms.items():
            report = ExcelReport(classroom, class_hour, 
                                 self.assignment_type, self.assignment_number,
                                 print_flag=self.print_flag)
            report.build()
            report.save()
            # generate ExcelReport for each section

    def __repr__(self):
        lines = []
        for class_hour, classroom in self.classrooms.items():
            lines.append(f"{class_hour}: {len(classroom.students)} students")
        return "\n".join(lines)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)